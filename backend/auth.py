import secrets

from fastapi import APIRouter, HTTPException, Depends, Request
import runtime_environment
from login_rate_limit import login_failures, login_requests, registration_requests
from rate_limits import rate_exceeded, request_source

from db import (
    DBError,
    DBUniqueViolation,
    get_user_by_email,
    get_user_by_id,
    get_connection,
    update_user_profile,
    get_doctor_profile_by_user_id,
)
from schemas import (
    RegisterRequest,
    LoginRequest,
    UpdateProfileRequest,
    ChangePasswordRequest,
)
from security import (
    hash_password,
    verify_password,
    issue_access_token,
    lock_session_user,
    session_unavailable,
    get_current_user,
    revoke_session,
    revoke_user_sessions,
    doctor_can_access,
)
from audit_service import insert_audit_log, write_audit_log
from notification_service import DOCTOR_REGISTERED, PASSWORD_CHANGED, broadcast_notice, notify_user, record_login_limit

DUMMY_PASSWORD_HASH = hash_password(secrets.token_urlsafe(32))

router = APIRouter(
    prefix="/api/auth",
    tags=["Authentication"]
)


def user_response(user):
    user_id = user.get("UserID") if "UserID" in user else user.get("user_id")
    role = str(user.get("Role") or user.get("role") or "User").strip().lower()
    role = {"admin":"Admin","doctor":"Doctor","user":"User"}.get(role, "User")
    return {
        "id": str(user_id),
        "UserID": user_id,
        "user_id": str(user_id),
        "full_name": user.get("FullName") or user.get("full_name"),
        "email": user.get("Email") or user.get("email"),
        "role": role,
        "Role": role,
        "IsActive": bool(user.get("IsActive", True)),
    }


def doctor_verification_summary(user):
    role = str(user.get("Role") or user.get("role") or "User").strip().lower()
    if role != "doctor":
        return None
    user_id = int(user.get("UserID") if "UserID" in user else user.get("user_id"))
    profile = get_doctor_profile_by_user_id(user_id)
    if not profile:
        return {
            "has_profile": False,
            "verification_status": "UNVERIFIED",
            "is_verified": False,
            "is_active": False,
            "is_demo": False,
            "can_access_clinical_features": False,
            "verified_at": None,
            "verification_note": None,
        }
    status_value = str(profile.get("VerificationStatus") or "PENDING").strip().upper()
    profile_active = bool(profile.get("IsActive", False))
    account_active = bool(user.get("IsActive", True))
    is_demo = profile.get("IsDemo") != 0
    is_verified = status_value == "VERIFIED" and profile_active and account_active and not is_demo
    return {
        "has_profile": True,
        "doctor_id": profile.get("DoctorID"),
        "verification_status": status_value,
        "is_verified": is_verified,
        "is_active": profile_active and account_active,
        "is_demo": is_demo,
        "can_access_clinical_features": doctor_can_access(profile, account_active),
        "verified_at": profile["VerifiedAt"].isoformat() if profile.get("VerifiedAt") else None,
        "verification_note": profile.get("VerificationNote"),
    }


@router.post("/register")
def register(data: RegisterRequest, request: Request):
    registration_requests.require(request_source(request))
    email = str(data.email).strip().lower()
    full_name = data.full_name.strip()

    if len(full_name) < 2:
        raise HTTPException(
            status_code=400,
            detail="Ho ten phai co it nhat 2 ky tu"
        )

    if get_user_by_email(email):
        write_audit_log(None, "REGISTER_FAILED", "Authentication", "Email đã tồn tại", "Failure")
        raise HTTPException(
            status_code=400,
            detail="Email da duoc dang ky"
        )

    try:
        with get_connection() as connection:
            cursor = connection.cursor()
            if not cursor.execute(
                "SELECT 1 FROM information_schema.columns WHERE table_schema='dbo' AND table_name='Users' AND column_name='Phone'"
            ).fetchval():
                raise HTTPException(503, "Đăng ký chưa sẵn sàng trong môi trường này.")
            user_id = cursor.execute(
                'INSERT INTO dbo."Users"("FullName","Email","Phone","PasswordHash","Role") VALUES(?,?,?,?,?) RETURNING "UserID"',
                full_name, email, data.phone, hash_password(data.password), data.role,
            ).fetchval()
            if data.role == "Doctor":
                cursor.execute(
                    'INSERT INTO dbo."DoctorProfiles"("UserID","FullName","Specialization","Qualification","Workplace","YearsOfExperience",'
                    '"Biography","VerificationStatus","IsDemo") VALUES(?,?,?,?,?,?,?,\'PENDING\',?)',
                    user_id, full_name, data.specialization.strip(), data.qualification.strip(),
                    data.workplace.strip(), data.years_of_experience, data.biography.strip(), runtime_environment.DEMO_MODE,
                )
                broadcast_notice(cursor, DOCTOR_REGISTERED)
            insert_audit_log(cursor, user_id, "REGISTER", "Authentication", "Tài khoản mới đã đăng ký thành công")
            token = issue_access_token(cursor, user_id)
            connection.commit()
        new_user = get_user_by_id(user_id)
    except DBUniqueViolation:
        raise HTTPException(
            status_code=400,
            detail="Email da duoc dang ky"
        ) from None
    except DBError:
        raise HTTPException(500, "Không thể hoàn tất đăng ký tài khoản.") from None

    return {
        "message": "Dang ky thanh cong",
        "access_token": token,
        "token_type": "bearer",
        "user": user_response(new_user),
        "doctor_verification": doctor_verification_summary(new_user),
    }


@router.post("/login")
def login(data: LoginRequest, request: Request):
    email = str(data.email).strip().lower()
    source = request_source(request)
    login_requests.require(source)
    key = (email, source)
    ticket, delay = login_failures.reserve(key)
    if delay is not None:
        try:
            account = get_user_by_email(email)
        except (DBError, RuntimeError):
            account = None
        record_login_limit(account["UserID"] if account else None)
        raise rate_exceeded(delay)

    try:
        user = get_user_by_email(email)
        password_valid = verify_password(data.password, user["PasswordHash"] if user else DUMMY_PASSWORD_HASH)
    except (DBError, RuntimeError):
        login_failures.refund(key, ticket)
        raise session_unavailable() from None

    if not user or not password_valid or not user["IsActive"]:
        write_audit_log(None, "LOGIN_FAILED", "Authentication", "Dang nhap that bai", "Failure")
        raise HTTPException(status_code=401, detail="Email hoac mat khau khong dung")

    login_failures.refund(key, ticket)
    try:
        with get_connection() as connection:
            cursor = connection.cursor()
            account = lock_session_user(cursor, user["UserID"])
            if not account or account["PasswordHash"] != user["PasswordHash"]:
                raise HTTPException(401, "Email hoac mat khau khong dung")
            if not account["IsActive"]:
                raise HTTPException(401, "Email hoac mat khau khong dung")
            token = issue_access_token(cursor, account["UserID"])
            cursor.execute(
                'UPDATE dbo."Users" SET "LastLoginAt"=(CURRENT_TIMESTAMP AT TIME ZONE \'UTC\'), "UpdatedAt"=(CURRENT_TIMESTAMP AT TIME ZONE \'UTC\') WHERE "UserID"=?',
                account["UserID"],
            )
            insert_audit_log(cursor, account["UserID"], "LOGIN", "Authentication", "Đăng nhập thành công")
            connection.commit()
            user = account
    except (DBError, RuntimeError):
        raise session_unavailable() from None

    return {
        "message": "Dang nhap thanh cong",
        "access_token": token,
        "token_type": "bearer",
        "user": user_response(user),
        "doctor_verification": doctor_verification_summary(user),
    }


@router.get("/me")
def get_me(current_user=Depends(get_current_user)):
    return {
        "user": user_response(current_user),
        "doctor_verification": doctor_verification_summary(current_user),
    }


@router.put("/profile")
def update_profile(
    data: UpdateProfileRequest,
    current_user=Depends(get_current_user),
):
    full_name = data.full_name.strip()
    update_user_profile(current_user["UserID"], full_name)
    updated_user = get_user_by_id(current_user["UserID"])
    return {
        "message": "Cap nhat thong tin thanh cong",
        "user": user_response(updated_user)
    }


@router.put("/change-password")
def change_password(
    data: ChangePasswordRequest,
    current_user=Depends(get_current_user),
):
    password_hash = current_user.get("PasswordHash", "")

    if not verify_password(data.current_password, password_hash):
        raise HTTPException(
            status_code=400,
            detail="Mat khau hien tai khong dung",
        )

    if data.confirm_new_password is not None and data.new_password != data.confirm_new_password:
        raise HTTPException(
            status_code=400,
            detail="Xac nhan mat khau moi khong khop",
        )

    if data.current_password == data.new_password:
        raise HTTPException(
            status_code=400,
            detail="Mat khau moi phai khac mat khau hien tai",
        )

    new_password_hash = hash_password(data.new_password)
    user_id = current_user["UserID"]
    try:
        with get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(
                'UPDATE dbo."Users" SET "PasswordHash"=?,"UpdatedAt"=(CURRENT_TIMESTAMP AT TIME ZONE \'UTC\') '
                'WHERE "UserID"=? AND "IsActive"=1 AND "PasswordHash" = ?',
                new_password_hash, user_id, password_hash,
            )
            if cursor.rowcount != 1:
                raise HTTPException(409, "Thông tin tài khoản đã thay đổi. Vui lòng thử lại.")
            revoke_user_sessions(cursor, user_id)
            notify_user(cursor, user_id, PASSWORD_CHANGED)
            insert_audit_log(cursor, user_id, "CHANGE_CREDENTIAL", "Security", "Người dùng đã đổi thông tin đăng nhập.")
            conn.commit()
    except DBError:
        raise HTTPException(500, "Không thể hoàn tất thay đổi mật khẩu.") from None

    return {"message": "Doi mat khau thanh cong", "requires_sign_in": True}


@router.post("/logout")
def logout(current_user=Depends(get_current_user)):
    user_id = current_user["UserID"]
    try:
        with get_connection() as connection:
            cursor = connection.cursor()
            if revoke_session(cursor, user_id, current_user["SessionTokenID"]):
                insert_audit_log(cursor, user_id, "LOGOUT", "Authentication", "Người dùng đã đăng xuất")
            connection.commit()
    except (DBError, RuntimeError):
        raise session_unavailable() from None
    return {"message": "Dang xuat thanh cong"}
