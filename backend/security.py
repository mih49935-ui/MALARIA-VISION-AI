import os
from pathlib import Path
from datetime import datetime, timedelta, timezone
import uuid

import jwt
from dotenv import load_dotenv
from pwdlib import PasswordHash
from fastapi import HTTPException, Depends, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from jwt.exceptions import InvalidTokenError

from db import get_user_by_id

load_dotenv(Path(__file__).resolve().with_name(".env"))

SECRET_KEY = os.getenv("JWT_SECRET_KEY")

if not SECRET_KEY or len(SECRET_KEY) < 32:
    raise RuntimeError(
        "JWT_SECRET_KEY phai co it nhat 32 ky tu"
    )

ALGORITHM = "HS256"
TOKEN_EXPIRE_MINUTES = 60 * 24

password_hash = PasswordHash.recommended()
bearer_scheme = HTTPBearer(auto_error=False)

_revoked_jtis = set()


def hash_password(password: str):
    return password_hash.hash(password)


def verify_password(password: str, hashed: str):
    try:
        return password_hash.verify(password, hashed)
    except Exception:
        return False


def create_access_token(user_id: str):
    expire = datetime.now(timezone.utc) + timedelta(
        minutes=TOKEN_EXPIRE_MINUTES
    )

    jti = str(uuid.uuid4())

    payload = {
        "sub": str(user_id),
        "exp": expire,
        "jti": jti,
        "iat": datetime.now(timezone.utc),
    }

    return jwt.encode(
        payload,
        SECRET_KEY,
        algorithm=ALGORITHM
    )


def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme)
):
    if credentials is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Phien dang nhap khong hop le",
        )

    token = credentials.credentials

    try:
        payload = jwt.decode(
            token,
            SECRET_KEY,
            algorithms=[ALGORITHM]
        )

        user_id = payload.get("sub")
        jti = payload.get("jti")

        if not user_id:
            raise ValueError("Token khong hop le")

        try:
            user_id = int(user_id)
        except (TypeError, ValueError):
            raise ValueError("Token khong hop le")

        if jti in _revoked_jtis:
            raise ValueError("Token da bi thu hoi")

        user = get_user_by_id(user_id)

        if not user or not bool(user.get("IsActive", True)):
            raise ValueError("Tai khoan khong hop le")

        return user

    except (InvalidTokenError, ValueError):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Phien dang nhap khong hop le",
        )


def require_admin(current_user=Depends(get_current_user)):
    role = str(current_user.get("Role") or "").strip().lower()
    if role != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Chi tai khoan Admin duoc truy cap",
        )
    return current_user


def logout(jti: str):
    _revoked_jtis.add(jti)


def revoke_access_token(credentials: HTTPAuthorizationCredentials | None):
    if credentials is None:
        return
    try:
        payload = jwt.decode(credentials.credentials, SECRET_KEY, algorithms=[ALGORITHM])
        jti = payload.get("jti")
        if jti:
            _revoked_jtis.add(str(jti))
    except Exception:
        pass


def revoke_access_token_string(token: str | None):
    if not token:
        return
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        jti = payload.get("jti")
        if jti:
            _revoked_jtis.add(str(jti))
    except Exception:
        pass