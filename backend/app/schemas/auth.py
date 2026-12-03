"""Auth and user schemas."""
from datetime import datetime

from pydantic import BaseModel, EmailStr, Field


class LoginRequest(BaseModel):
    identifier: str = Field(min_length=3, max_length=120)
    password: str = Field(min_length=1, max_length=128)


class TokenResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    role: str
    full_name: str
    public_id: str


class RefreshRequest(BaseModel):
    refresh_token: str


class ForgotPasswordRequest(BaseModel):
    identifier: str = Field(min_length=3, max_length=120)


class OtpVerifyRequest(BaseModel):
    identifier: str
    code: str = Field(min_length=6, max_length=6)


class ResetPasswordRequest(BaseModel):
    identifier: str
    code: str
    new_password: str = Field(min_length=8, max_length=128)


class PatientRegisterRequest(BaseModel):
    full_name: str = Field(min_length=2, max_length=120)
    username: str = Field(min_length=3, max_length=64)
    email: EmailStr | None = None
    mobile: str | None = Field(default=None, pattern=r"^\+?[0-9]{7,15}$")
    password: str = Field(min_length=8, max_length=128)
    date_of_birth: datetime | None = None
    gender: str | None = None
    address: str | None = None
    blood_group: str | None = None
    emergency_contact: str | None = None
    consent: bool = False


class AdminCreateUserRequest(BaseModel):
    """Admin creates any role account from the Users page."""

    full_name: str = Field(min_length=2, max_length=120)
    username: str = Field(min_length=3, max_length=64)
    email: EmailStr | None = None
    mobile: str | None = Field(default=None, pattern=r"^\+?[0-9]{7,15}$")
    password: str = Field(min_length=8, max_length=128)
    role: str = Field(pattern=r"^(PATIENT|DOCTOR|NURSE|PHARMACIST|ADMIN)$")
    # Role extras (optional; only applied to the matching profile).
    specialization: str | None = Field(default=None, max_length=120)
    department_id: int | None = None
    ward: str | None = Field(default=None, max_length=64)
    shift: str | None = Field(default=None, max_length=32)


class AdminEditUserRequest(BaseModel):
    """Admin edits another user's profile details (full_name, username, email, mobile)."""

    full_name: str | None = Field(default=None, min_length=2, max_length=120)
    username: str | None = Field(default=None, min_length=3, max_length=64)
    email: EmailStr | None = Field(default=None, max_length=120)
    mobile: str | None = Field(default=None, pattern=r"^\+?[0-9]{7,15}$")


class AdminResetPasswordRequest(BaseModel):
    new_password: str = Field(min_length=8, max_length=128)


class UserOut(BaseModel):
    public_id: str
    username: str
    full_name: str
    role: str
    email: str | None = None
    mobile: str | None = None
    is_active: bool

    model_config = {"from_attributes": True}
