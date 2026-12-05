from datetime import date, timedelta
from pydantic import BaseModel, EmailStr, Field, field_validator


class RegisterRequest(BaseModel):
    full_name: str = Field(min_length=2, max_length=100)
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)


class LoginRequest(BaseModel):
    email: EmailStr
    password: str


class UpdateProfileRequest(BaseModel):
    full_name: str = Field(min_length=2, max_length=100)


class ChangePasswordRequest(BaseModel):
    current_password: str = Field(min_length=8, max_length=128)
    new_password: str = Field(min_length=8, max_length=128)
    confirm_new_password: str | None = Field(default=None, min_length=8, max_length=128)


class PatientCreateRequest(BaseModel):
    patient_code: str = Field(min_length=0, max_length=100)
    full_name: str = Field(min_length=2, max_length=200)
    date_of_birth: date | None = None
    gender: str | None = Field(default=None, max_length=20)
    phone: str | None = Field(default=None, max_length=30)
    address: str | None = Field(default=None, max_length=500)
    notes: str | None = None

    @field_validator('date_of_birth')
    def validate_date_of_birth(cls, value):
        if value is None:
            return None
        today = date.today()
        if value > today:
            raise ValueError("Ngày sinh không được lớn hơn ngày hiện tại")
        if value < today - timedelta(days=150*366):
            raise ValueError("Ngày sinh không hợp lệ")
        return value


class PatientUpdateRequest(BaseModel):
    patient_code: str = Field(min_length=0, max_length=100)
    full_name: str = Field(min_length=2, max_length=200)
    date_of_birth: date | None = None
    gender: str | None = Field(default=None, max_length=20)
    phone: str | None = Field(default=None, max_length=30)
    address: str | None = Field(default=None, max_length=500)
    notes: str | None = None

    @field_validator('date_of_birth')
    @classmethod
    def validate_update_date_of_birth(cls, value):
        if value is None:
            return None
        if value > date.today():
            raise ValueError("Ngày sinh không được lớn hơn ngày hiện tại")
        if value < date.today() - timedelta(days=150*366):
            raise ValueError("Ngày sinh không hợp lệ")
        return value