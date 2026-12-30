import os
import re
from datetime import datetime, timedelta, timezone
import uuid

import jwt
from pwdlib import PasswordHash
from fastapi import HTTPException, Depends, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from jwt.exceptions import InvalidTokenError

from db import DBError, HOSTED, get_connection, get_doctor_profile_by_user_id, row_to_dict
import runtime_environment

SECRET_KEY = os.getenv("JWT_SECRET_KEY")

if not SECRET_KEY or len(SECRET_KEY.strip()) < 32 or (HOSTED and len(set(SECRET_KEY)) < 12):
    raise RuntimeError(
        "JWT_SECRET_KEY phai co it nhat 32 ky tu"
    )

ALGORITHM = "HS256"
TOKEN_EXPIRE_MINUTES = 60 if HOSTED else 60 * 24

password_hash = PasswordHash.recommended()
bearer_scheme = HTTPBearer(auto_error=False)

JWT_ISSUER = "malaria-vision-ai:demo" if runtime_environment.DEMO_MODE else (
    "malaria-vision-ai:production" if HOSTED else "malaria-vision-ai:main"
)
JWT_AUDIENCE = f"{JWT_ISSUER}:api"

def hash_password(password: str):
    return password_hash.hash(password)


def verify_password(password: str, hashed: str):
    try:
        return password_hash.verify(password, hashed)
    except Exception:
        return False


def session_unavailable():
    return HTTPException(
        status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
        detail="Khong the xac thuc phien dang nhap qua SQL Server",
    )


def invalid_session():
    return HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Phien dang nhap khong hop le")


def lock_session_user(cursor, user_id: int):
    row = cursor.execute(
        'SELECT "UserID", "FullName", "Email", "PasswordHash", "Role", "IsActive" '
        'FROM dbo."Users" WHERE "UserID"=? FOR UPDATE',
        user_id,
    ).fetchone()
    return row_to_dict(cursor, row)


def issue_access_token(cursor, user_id: int):
    """Insert into the caller's transaction while the account row is locked or newly created."""
    issued = datetime.now(timezone.utc).replace(microsecond=0)
    expires = issued + timedelta(minutes=TOKEN_EXPIRE_MINUTES)
    token_id = str(uuid.uuid4())
    token = jwt.encode(
        {"sub": str(user_id), "exp": expires, "iat": issued, "jti": token_id,
         "iss": JWT_ISSUER, "aud": JWT_AUDIENCE},
        SECRET_KEY, algorithm=ALGORITHM,
    )
    cursor.execute(
        'INSERT INTO dbo."AuthSessions"("TokenID","UserID","IssuedAt","ExpiresAt") VALUES (CAST(? AS uuid),?,?,?)',
        token_id, user_id, issued.replace(tzinfo=None), expires.replace(tzinfo=None),
    )
    return token


def create_access_token(user_id: str):
    """Issue a persisted session for fixtures and callers outside a login transaction."""
    try:
        with get_connection() as connection:
            cursor = connection.cursor()
            user = lock_session_user(cursor, int(user_id))
            if not user or not user["IsActive"]:
                raise invalid_session()
            token = issue_access_token(cursor, user["UserID"])
            connection.commit()
    except (DBError, RuntimeError):
        raise session_unavailable() from None
    return token


def decode_access_token(token: str):
    payload = jwt.decode(
        token, SECRET_KEY, algorithms=[ALGORITHM], issuer=JWT_ISSUER, audience=JWT_AUDIENCE,
        options={"require": ["sub", "jti", "iat", "exp", "iss", "aud"], "strict_aud": True},
    )
    subject, token_id = payload["sub"], payload["jti"]
    if not isinstance(subject, str) or not re.fullmatch(r"[1-9][0-9]{0,9}", subject):
        raise ValueError("Invalid session subject")
    if int(subject) > 2147483647:
        raise ValueError("Invalid session subject")
    if not isinstance(token_id, str) or len(token_id) != 36:
        raise ValueError("Invalid session identifier")
    identifier = uuid.UUID(token_id)
    if identifier.version != 4 or str(identifier) != token_id:
        raise ValueError("Invalid session identifier")
    issued, expires = payload["iat"], payload["exp"]
    if type(issued) is not int or type(expires) is not int or not 0 < expires - issued <= TOKEN_EXPIRE_MINUTES * 60:
        raise ValueError("Invalid session lifetime")
    return payload


def get_user_by_session(user_id: int, token_id: str, issued: int, expires: int):
    with get_connection() as connection:
        cursor = connection.cursor()
        row = cursor.execute(
            'SELECT u."UserID",u."FullName",u."Email",u."PasswordHash",u."Role",u."IsActive",u."CreatedAt",'
            'COALESCE(u."UpdatedAt",u."CreatedAt") AS "UpdatedAt",u."LastLoginAt",CAST(s."TokenID" AS text) AS "SessionTokenID" '
            'FROM dbo."AuthSessions" s JOIN dbo."Users" u ON u."UserID"=s."UserID" '
            'WHERE s."TokenID"=CAST(? AS uuid) AND s."UserID"=? AND s."IssuedAt"=? AND s."ExpiresAt"=? '
            'AND s."RevokedAt" IS NULL AND s."ExpiresAt">(CURRENT_TIMESTAMP AT TIME ZONE \'UTC\') AND u."IsActive"=1',
            token_id, user_id, datetime.fromtimestamp(issued, timezone.utc).replace(tzinfo=None),
            datetime.fromtimestamp(expires, timezone.utc).replace(tzinfo=None),
        ).fetchone()
        return row_to_dict(cursor, row)


def get_current_user(credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme)):
    if credentials is None:
        raise invalid_session()
    try:
        claims = decode_access_token(credentials.credentials)
        user = get_user_by_session(int(claims["sub"]), claims["jti"], claims["iat"], claims["exp"])
    except (InvalidTokenError, ValueError, TypeError, OverflowError):
        raise invalid_session() from None
    except (DBError, RuntimeError):
        raise session_unavailable() from None
    if not user:
        raise invalid_session()
    return user


def revoke_session(cursor, user_id: int, token_id: str):
    cursor.execute(
        'UPDATE dbo."AuthSessions" SET "RevokedAt"=(CURRENT_TIMESTAMP AT TIME ZONE \'UTC\') '
        'WHERE "TokenID"=CAST(? AS uuid) AND "UserID"=? AND "RevokedAt" IS NULL',
        str(token_id), user_id,
    )
    return cursor.rowcount == 1


def revoke_user_sessions(cursor, user_id: int):
    cursor.execute(
        'UPDATE dbo."AuthSessions" SET "RevokedAt"=(CURRENT_TIMESTAMP AT TIME ZONE \'UTC\') '
        'WHERE "UserID"=? AND "RevokedAt" IS NULL AND "ExpiresAt">(CURRENT_TIMESTAMP AT TIME ZONE \'UTC\')',
        user_id,
    )


def require_admin(current_user=Depends(get_current_user)):
    role = str(current_user.get("Role") or "").strip().lower()
    if role != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Chi tai khoan Admin duoc truy cap",
        )
    return current_user


def require_roles(*allowed_roles):
    allowed = {str(role).strip().lower() for role in allowed_roles}

    def dependency(current_user=Depends(get_current_user)):
        role = str(current_user.get("Role") or "").strip().lower()
        if role not in allowed:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Tai khoan khong co quyen truy cap",
            )
        return current_user

    return dependency


def require_doctor(current_user=Depends(get_current_user)):
    role = str(current_user.get("Role") or "").strip().lower()
    if role != "doctor":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Chi tai khoan Doctor duoc truy cap",
        )
    return current_user


def require_doctor_or_user(current_user=Depends(get_current_user)):
    role = str(current_user.get("Role") or "").strip().lower()
    if role not in {"doctor", "user"}:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Chi tai khoan Doctor hoac User duoc truy cap",
        )
    return current_user


def require_user(current_user=Depends(get_current_user)):
    role = str(current_user.get("Role") or "").strip().lower()
    if role != "user":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Chi tai khoan User duoc truy cap",
        )
    return current_user


def require_user_or_admin(current_user=Depends(get_current_user)):
    role = str(current_user.get("Role") or "").strip().lower()
    if role not in {"user", "admin"}:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Tai khoan Doctor khong co quyen truy cap khu vuc nguoi dung",
        )
    return current_user


def doctor_can_access(profile, account_active=True):
    return bool(
        profile and account_active and profile.get("IsActive")
        and str(profile.get("VerificationStatus") or "").strip().upper() == "VERIFIED"
        and (
            profile.get("IsDemo") == 0
            or (profile.get("IsDemo") == 1 and runtime_environment.DEMO_MODE
                and runtime_environment.DEMO_CLINICAL_ACCESS)
        )
    )


def require_verified_doctor(current_user=Depends(require_doctor)):
    profile = get_doctor_profile_by_user_id(int(current_user["UserID"]))
    if not doctor_can_access(profile):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Tài khoản bác sĩ chưa được xác minh cho phép sử dụng dữ liệu thật hoặc chỉ là tài khoản demo",
        )
    enriched = dict(current_user)
    enriched["doctor_profile"] = profile
    return enriched
