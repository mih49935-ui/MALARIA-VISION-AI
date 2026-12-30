"""Single-use, HMAC-SHA256 OTP password recovery for active accounts across all roles."""
import hashlib
import hmac
import os
import secrets
import smtplib
import ssl
from email.message import EmailMessage

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, ConfigDict, EmailStr, Field

from audit_service import insert_audit_log
from db import DBError, get_connection, get_user_by_email
from notification_service import PASSWORD_CHANGED, notify_user
from rate_limits import RollingLimit, rate_exceeded, request_source
from security import SECRET_KEY, hash_password, revoke_user_sessions

router = APIRouter(prefix="/api/auth/password-reset", tags=["Password recovery"])
requests_by_ip = RollingLimit(10, 3600)
requests_by_email = RollingLimit(3, 3600)
validations_by_ip = RollingLimit(20, 3600)
validations_by_email = RollingLimit(15, 3600)
resets_by_ip = RollingLimit(10, 3600)

OTP_TTL_MINUTES = 5
OTP_TTL_SECONDS = OTP_TTL_MINUTES * 60
OTP_MAX_ATTEMPTS = 5
RESET_TOKEN_TTL_MINUTES = 10
RESET_TOKEN_TTL_SECONDS = RESET_TOKEN_TTL_MINUTES * 60

GENERIC_REQUEST_MESSAGE = (
    "Nếu email đã được đăng ký và đang hoạt động, mã xác thực sẽ được gửi đến hộp thư của bạn."
)
INVALID_OTP_MESSAGE = "Mã xác thực không hợp lệ hoặc đã hết hạn."
SMTP_NOT_CONFIGURED_MESSAGE = (
    "Dịch vụ gửi email khôi phục mật khẩu chưa được cấu hình SMTP. "
    "Vui lòng cấu hình SMTP trước khi sử dụng."
)


class EmailRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    email: EmailStr = Field(max_length=150)


class VerifyRequest(EmailRequest):
    otp: str = Field(pattern=r"^[0-9]{6}$")


class ResetRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    reset_token: str = Field(min_length=40, max_length=128)
    new_password: str = Field(min_length=8, max_length=128)
    confirm_password: str = Field(min_length=8, max_length=128)


def _hmac_key() -> bytes:
    dedicated = (os.getenv("PASSWORD_RESET_HMAC_KEY") or "").strip()
    base_secret = dedicated if len(dedicated) >= 32 else SECRET_KEY
    return hmac.new(
        base_secret.encode("utf-8"),
        b"malaria-vision-ai:password-reset:v1",
        hashlib.sha256,
    ).digest()


def digest(value: str) -> str:
    return hmac.new(_hmac_key(), value.encode("utf-8"), hashlib.sha256).hexdigest()


def _smtp_config() -> dict:
    mode = (os.getenv("PASSWORD_RESET_EMAIL_MODE") or "").strip().lower()
    host = (os.getenv("SMTP_HOST") or "").strip()
    sender = (os.getenv("SMTP_FROM") or "").strip()
    port_raw = (os.getenv("SMTP_PORT") or "587").strip()
    username = (os.getenv("SMTP_USERNAME") or "").strip()
    password = os.getenv("SMTP_PASSWORD") or ""
    use_ssl_raw = (os.getenv("SMTP_USE_SSL") or "").strip().lower()
    starttls_raw = (os.getenv("SMTP_STARTTLS") or "true").strip().lower()

    try:
        port = int(port_raw)
    except ValueError as exc:
        raise HTTPException(status_code=503, detail=SMTP_NOT_CONFIGURED_MESSAGE) from exc

    if mode != "smtp" or not host or not sender or port <= 0 or port > 65535:
        raise HTTPException(status_code=503, detail=SMTP_NOT_CONFIGURED_MESSAGE)
    if username and not password:
        raise HTTPException(status_code=503, detail=SMTP_NOT_CONFIGURED_MESSAGE)

    return {
        "host": host,
        "port": port,
        "sender": sender,
        "username": username,
        "password": password,
        "use_ssl": use_ssl_raw == "true" or port == 465,
        "starttls": starttls_raw != "false",
    }


def send_otp_smtp(email: str, otp: str) -> None:
    cfg = _smtp_config()
    message = EmailMessage()
    message["Subject"] = "MALARIA VISION AI - Mã xác thực đặt lại mật khẩu"
    message["From"] = cfg["sender"]
    message["To"] = email
    message.set_content(
        "Xin chào,\n\n"
        f"Mã xác thực OTP để đặt lại mật khẩu tài khoản MALARIA VISION AI của bạn là: {otp}\n\n"
        f"Mã có hiệu lực trong {OTP_TTL_MINUTES} phút và chỉ được sử dụng một lần.\n"
        "Nếu bạn không thực hiện yêu cầu này, vui lòng bỏ qua email này.\n",
        charset="utf-8",
    )

    context = ssl.create_default_context()
    if cfg["use_ssl"]:
        with smtplib.SMTP_SSL(cfg["host"], cfg["port"], timeout=10, context=context) as smtp:
            if cfg["username"]:
                smtp.login(cfg["username"], cfg["password"])
            smtp.send_message(message)
        return

    with smtplib.SMTP(cfg["host"], cfg["port"], timeout=10) as smtp:
        smtp.ehlo()
        if cfg["starttls"]:
            smtp.starttls(context=context)
            smtp.ehlo()
        if cfg["username"]:
            smtp.login(cfg["username"], cfg["password"])
        smtp.send_message(message)


def get_otp_sender():
    """Dependency hook allowing isolated tests to inject an in-memory sender."""
    return send_otp_smtp


def _reserve_dual_limits(primary_limiter, primary_key, secondary_limiter, secondary_key):
    primary_ticket, primary_delay = primary_limiter.reserve(primary_key)
    if primary_delay is not None:
        raise rate_exceeded(primary_delay)
    secondary_ticket, secondary_delay = secondary_limiter.reserve(secondary_key)
    if secondary_delay is not None:
        primary_limiter.refund(primary_key, primary_ticket)
        raise rate_exceeded(secondary_delay)


@router.post("/request")
def request_reset(data: EmailRequest, request: Request, otp_sender=Depends(get_otp_sender)):
    if otp_sender is send_otp_smtp:
        _smtp_config()

    email = str(data.email).strip().lower()
    _reserve_dual_limits(requests_by_ip, request_source(request), requests_by_email, email)

    try:
        user = get_user_by_email(email)
        if user and user["IsActive"]:
            otp = f"{secrets.randbelow(1_000_000):06d}"
            reset_id = None
            with get_connection() as conn:
                cur = conn.cursor()
                locked = cur.execute(
                    'SELECT "UserID" FROM dbo."Users" WHERE "UserID"=? AND "IsActive"=1 FOR UPDATE',
                    user["UserID"],
                ).fetchone()
                if locked:
                    cur.execute(
                        'UPDATE dbo."PasswordResetTokens" SET "UsedAt"=(CURRENT_TIMESTAMP AT TIME ZONE \'UTC\') '
                        'WHERE "UserID"=? AND "UsedAt" IS NULL',
                        user["UserID"],
                    )
                    reset_id = cur.execute(
                        'INSERT INTO dbo."PasswordResetTokens"("UserID", "OtpHash", "ExpiresAt") '
                        'VALUES(?, ?, (CURRENT_TIMESTAMP AT TIME ZONE \'UTC\') + (? * INTERVAL \'1 minute\')) '
                        'RETURNING "ResetID"',
                        user["UserID"],
                        digest(otp),
                        OTP_TTL_MINUTES,
                    ).fetchval()
                    conn.commit()
            if reset_id is not None:
                try:
                    otp_sender(email, otp)
                except HTTPException:
                    with get_connection() as conn:
                        conn.cursor().execute(
                            'UPDATE dbo."PasswordResetTokens" SET "UsedAt"=(CURRENT_TIMESTAMP AT TIME ZONE \'UTC\') '
                            'WHERE "ResetID"=? AND "UsedAt" IS NULL',
                            reset_id,
                        )
                        conn.commit()
                    raise
                except Exception:
                    with get_connection() as conn:
                        conn.cursor().execute(
                            'UPDATE dbo."PasswordResetTokens" SET "UsedAt"=(CURRENT_TIMESTAMP AT TIME ZONE \'UTC\') '
                            'WHERE "ResetID"=? AND "UsedAt" IS NULL',
                            reset_id,
                        )
                        conn.commit()
                    raise HTTPException(
                        status_code=503,
                        detail="Không thể gửi email xác thực. Vui lòng thử lại sau.",
                    ) from None
    except HTTPException:
        raise
    except (DBError, RuntimeError):
        raise HTTPException(
            status_code=503,
            detail="Chưa thể xử lý yêu cầu. Vui lòng thử lại sau.",
        ) from None

    return {"message": GENERIC_REQUEST_MESSAGE, "expires_in": OTP_TTL_SECONDS}


@router.post("/resend")
def resend(data: EmailRequest, request: Request, otp_sender=Depends(get_otp_sender)):
    return request_reset(data, request, otp_sender=otp_sender)


@router.post("/verify")
def verify(data: VerifyRequest, request: Request):
    email = str(data.email).strip().lower()
    _reserve_dual_limits(validations_by_ip, request_source(request), validations_by_email, email)

    try:
        with get_connection() as conn:
            cur = conn.cursor()
            row = cur.execute(
                'SELECT r."ResetID", r."UserID", r."OtpHash", r."ExpiresAt", r."Attempts", '
                '(CURRENT_TIMESTAMP AT TIME ZONE \'UTC\') AS "UtcNow" '
                'FROM dbo."PasswordResetTokens" r '
                'JOIN dbo."Users" u ON u."UserID" = r."UserID" '
                'WHERE LOWER(u."Email") = LOWER(?) AND u."IsActive" = 1 AND r."UsedAt" IS NULL '
                'ORDER BY r."ResetID" DESC LIMIT 1 FOR UPDATE OF r',
                email,
            ).fetchone()

            if not row or row.Attempts >= OTP_MAX_ATTEMPTS or row.ExpiresAt <= row.UtcNow:
                if row:
                    cur.execute(
                        'UPDATE dbo."PasswordResetTokens" SET "UsedAt"=(CURRENT_TIMESTAMP AT TIME ZONE \'UTC\') '
                        'WHERE "ResetID"=? AND "UsedAt" IS NULL',
                        row.ResetID,
                    )
                conn.commit()
                raise HTTPException(status_code=400, detail=INVALID_OTP_MESSAGE)

            if not hmac.compare_digest(row.OtpHash, digest(data.otp)):
                cur.execute(
                    'UPDATE dbo."PasswordResetTokens" '
                    'SET "Attempts" = "Attempts" + 1, '
                    '"UsedAt" = CASE WHEN "Attempts" + 1 >= ? THEN (CURRENT_TIMESTAMP AT TIME ZONE \'UTC\') ELSE "UsedAt" END '
                    'WHERE "ResetID"=? AND "UsedAt" IS NULL',
                    OTP_MAX_ATTEMPTS,
                    row.ResetID,
                )
                conn.commit()
                raise HTTPException(status_code=400, detail=INVALID_OTP_MESSAGE)

            token = secrets.token_urlsafe(48)
            cur.execute(
                'UPDATE dbo."PasswordResetTokens" '
                'SET "UsedAt"=(CURRENT_TIMESTAMP AT TIME ZONE \'UTC\'), "ResetTokenHash"=?, '
                '"ResetTokenExpiresAt"=(CURRENT_TIMESTAMP AT TIME ZONE \'UTC\') + (? * INTERVAL \'1 minute\') '
                'WHERE "ResetID"=? AND "UsedAt" IS NULL',
                digest(token),
                RESET_TOKEN_TTL_MINUTES,
                row.ResetID,
            )
            if cur.rowcount != 1:
                conn.rollback()
                raise HTTPException(status_code=400, detail=INVALID_OTP_MESSAGE)
            conn.commit()
            return {"reset_token": token, "expires_in": RESET_TOKEN_TTL_SECONDS}
    except HTTPException:
        raise
    except (DBError, RuntimeError):
        raise HTTPException(
            status_code=503,
            detail="Chưa thể xác thực mã. Vui lòng thử lại.",
        ) from None


@router.post("/reset")
def reset(data: ResetRequest, request: Request):
    resets_by_ip.require(request_source(request))

    if data.new_password != data.confirm_password:
        raise HTTPException(status_code=400, detail="Mật khẩu xác nhận không khớp.")
    if not data.new_password.strip():
        raise HTTPException(status_code=400, detail="Mật khẩu không được chỉ gồm khoảng trắng.")

    try:
        with get_connection() as conn:
            cur = conn.cursor()
            row = cur.execute(
                'SELECT r."ResetID", r."UserID" '
                'FROM dbo."PasswordResetTokens" r '
                'JOIN dbo."Users" u ON u."UserID" = r."UserID" '
                'WHERE r."ResetTokenHash" = ? '
                'AND r."UsedAt" IS NOT NULL '
                'AND r."ResetTokenHash" IS NOT NULL '
                'AND r."ResetTokenExpiresAt" > (CURRENT_TIMESTAMP AT TIME ZONE \'UTC\') '
                'AND u."IsActive" = 1 '
                'LIMIT 1 FOR UPDATE OF r',
                digest(data.reset_token),
            ).fetchone()
            if not row:
                raise HTTPException(
                    status_code=400,
                    detail="Phiên đặt lại mật khẩu không hợp lệ hoặc đã hết hạn.",
                )

            cur.execute(
                'UPDATE dbo."Users" SET "PasswordHash"=?, "UpdatedAt"=(CURRENT_TIMESTAMP AT TIME ZONE \'UTC\') '
                'WHERE "UserID"=? AND "IsActive"=1',
                hash_password(data.new_password),
                row.UserID,
            )
            if cur.rowcount != 1:
                conn.rollback()
                raise HTTPException(
                    status_code=400,
                    detail="Không thể đặt lại mật khẩu cho tài khoản này.",
                )

            cur.execute(
                'UPDATE dbo."PasswordResetTokens" '
                'SET "ResetTokenHash"=NULL, "ResetTokenExpiresAt"=NULL '
                'WHERE "ResetID"=? AND "ResetTokenHash" IS NOT NULL',
                row.ResetID,
            )
            if cur.rowcount != 1:
                conn.rollback()
                raise HTTPException(
                    status_code=400,
                    detail="Phiên đặt lại mật khẩu không hợp lệ hoặc đã hết hạn.",
                )

            cur.execute(
                'UPDATE dbo."PasswordResetTokens" '
                'SET "UsedAt"=COALESCE("UsedAt", (CURRENT_TIMESTAMP AT TIME ZONE \'UTC\')), '
                '"ResetTokenHash"=NULL, "ResetTokenExpiresAt"=NULL '
                'WHERE "UserID"=? AND ("UsedAt" IS NULL OR "ResetTokenHash" IS NOT NULL)',
                row.UserID,
            )

            revoke_user_sessions(cur, row.UserID)
            notify_user(cur, row.UserID, PASSWORD_CHANGED)
            insert_audit_log(
                cur,
                row.UserID,
                "PASSWORD_RESET",
                "Security",
                "Người dùng đã đặt lại mật khẩu qua mã OTP.",
            )
            conn.commit()
    except HTTPException:
        raise
    except (DBError, RuntimeError):
        raise HTTPException(
            status_code=503,
            detail="Chưa thể đặt lại mật khẩu. Vui lòng thử lại.",
        ) from None

    return {"message": "Đặt lại mật khẩu thành công. Vui lòng đăng nhập lại."}
