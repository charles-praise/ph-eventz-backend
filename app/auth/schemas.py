from pydantic import BaseModel, EmailStr, Field

from app.profile.enums import AccountStatus, UserRole


class RegisterIn(BaseModel):
    email: EmailStr
    password: str = Field(min_length=6, max_length=128)
    display_name: str = Field(default="", max_length=120)
    phone: str = Field(default="", max_length=32)
    bio: str = Field(default="", max_length=1000)
    role: UserRole = UserRole.VISITOR


class LoginIn(BaseModel):
    email: EmailStr
    password: str


class TokenOut(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_in: int
    user: "UserOut"


class ForgotPasswordIn(BaseModel):
    email: EmailStr


class ResetPasswordIn(BaseModel):
    token: str = Field(min_length=10)
    password: str = Field(min_length=6, max_length=128)


# Resolve forward reference after imports
from app.profile.schemas import UserOut  # noqa: E402

TokenOut.model_rebuild()