from typing import Literal
from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator, model_validator


class RegisterRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=False)
    full_name: str = Field(min_length=2, max_length=100)
    email: EmailStr = Field(max_length=150)
    phone: str = Field(pattern=r"^\+?[0-9][0-9 .()-]{6,24}$", max_length=30)
    password: str = Field(min_length=8, max_length=128)
    confirm_password: str = Field(min_length=8, max_length=128)
    role: Literal["User", "Doctor"] = "User"
    accept_terms: bool = False
    specialization: str | None = Field(default=None, max_length=200)
    qualification: str | None = Field(default=None, max_length=200)
    workplace: str | None = Field(default=None, max_length=250)
    years_of_experience: int | None = Field(default=None, ge=0, le=70)
    biography: str | None = Field(default=None, max_length=4000)

    @model_validator(mode="after")
    def check_registration(self):
        if not self.password.strip():
            raise ValueError("Mat khau khong duoc chi gom khoang trang.")
        if self.password != self.confirm_password:
            raise ValueError("Mật khẩu xác nhận không khớp.")
        if self.role == "User" and not self.accept_terms:
            raise ValueError("Bạn cần đồng ý điều khoản sử dụng.")
        if self.role == "Doctor" and (self.years_of_experience is None or not all(
            value and value.strip() for value in (self.specialization, self.qualification, self.workplace, self.biography)
        )):
            raise ValueError("Vui lòng nhập đầy đủ hồ sơ chuyên môn.")
        return self


class LoginRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    email: EmailStr = Field(max_length=150)
    password: str = Field(min_length=1, max_length=1024)


class UpdateProfileRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    full_name: str = Field(min_length=2, max_length=100)


class ChangePasswordRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    current_password: str = Field(min_length=1, max_length=1024)
    new_password: str = Field(min_length=8, max_length=128)
    confirm_new_password: str | None = Field(default=None, min_length=8, max_length=128)

    @field_validator("new_password")
    @classmethod
    def reject_blank_password(cls, value):
        if not value.strip():
            raise ValueError("Mat khau khong duoc chi gom khoang trang.")
        return value
