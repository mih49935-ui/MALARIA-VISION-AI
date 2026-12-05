from datetime import datetime, timezone

from fastapi import APIRouter, HTTPException, Depends, Request
from fastapi.security import HTTPAuthorizationCredentials
from login_rate_limit import is_blocked, record_failure, clear_failures

from db import (
    get_user_by_email,
    get_user_by_id,
    create_user,
    update_user_profile,
    update_user_password,
    update_user_last_login,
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
    create_access_token,
    get_current_user,
    revoke_access_token,
    revoke_access_token_string,
)
from audit_service import write_audit_log

router = APIRouter(
    prefix="/api/auth",
    tags=["Authentication"]
)


def user_response(user):
    user_id = user.get("UserID") if "UserID" in user else user.get("user_id")
    role = str(user.get("Role") or user.get("role") or "User").strip().lower()
    role = "Admin" if role == "admin" else "User"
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


@router.post("/register")
def register(data: RegisterRequest):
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
        new_user = create_user(full_name, email, hash_password(data.password))
    except Exception as exc:
        if "UQ" in str(exc) or "duplicate" in str(exc).lower():
            raise HTTPException(
                status_code=400,
                detail="Email da duoc dang ky"
            )
        raise

    token = create_access_token(
        str(new_user["UserID"])
    )

    write_audit_log(
        new_user["UserID"],
        "REGISTER",
        "Authentication",
        "Tài khoản mới đã đăng ký thành công",
        "Success"
    )

    return {
        "message": "Dang ky thanh cong",
        "access_token": token,
        "token_type": "bearer",
        "user": user_response(new_user),
    }


@router.post("/login")
def login(data: LoginRequest, request: Request):
    email = str(data.email).strip().lower()
    source = str(request.client.host if request.client else "unknown")

    if is_blocked(email, source):
        write_audit_log(None, "LOGIN_RATE_LIMITED", "Security", "Vượt giới hạn đăng nhập sai", "Failure")
        raise HTTPException(status_code=429, detail="Quá nhiều lần đăng nhập thất bại. Vui lòng thử lại sau 15 phút")

    user = get_user_by_email(email)

    if not user or not verify_password(data.password, user.get("PasswordHash", "")):
        record_failure(email, source)
        write_audit_log(None, "LOGIN_FAILED", "Authentication", "Đăng nhập thất bại do thông tin không hợp lệ", "Failure")
        raise HTTPException(status_code=401, detail="Email hoac mat khau khong dung")

    if not bool(user.get("IsActive", True)):
        record_failure(email, source)
        write_audit_log(user["UserID"], "LOGIN_FAILED", "Authentication", "Tài khoản bị khóa không thể đăng nhập", "Failure")
        raise HTTPException(status_code=403, detail="Tai khoan da bi khoa")

    clear_failures(email, source)
    token = create_access_token(str(user["UserID"]))
    update_user_last_login(user["UserID"])
    user = get_user_by_id(user["UserID"])
    write_audit_log(user["UserID"], "LOGIN", "Authentication", "Đăng nhập thành công", "Success")

    return {
        "message": "Dang nhap thanh cong",
        "access_token": token,
        "token_type": "bearer",
        "user": user_response(user),
    }


@router.get("/me")
def get_me(current_user=Depends(get_current_user)):
    return {
        "user": user_response(current_user)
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
    update_user_password(current_user["UserID"], new_password_hash)

    updated_user = get_user_by_id(current_user["UserID"])
    updated_hash = updated_user.get("PasswordHash", "") if updated_user else ""
    if not updated_user or not verify_password(data.new_password, updated_hash):
        raise HTTPException(
            status_code=500,
            detail="Mat khau da cap nhat nhung khong the xac thuc lai",
        )

    return {"message": "Doi mat khau thanh cong"}


@router.post("/logout")
def logout(request: Request, current_user=Depends(get_current_user)):
    authorization = request.headers.get("authorization", "")
    token = authorization[7:].strip() if authorization.lower().startswith("bearer ") else None
    revoke_access_token_string(token)
    write_audit_log(current_user["UserID"], "LOGOUT", "Authentication", "Người dùng đã đăng xuất", "Success")
    return {"message": "Dang xuat thanh cong"}