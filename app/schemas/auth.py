"""Auth moduli schema'lari."""

import re
from datetime import datetime
from typing import Annotated

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator

from app.models.enums import Role

PASSWORD_PATTERN = re.compile(r"^(?=.*[A-Za-z])(?=.*\d).+$")
Password = Annotated[str, Field(min_length=8, max_length=64, examples=["Parol123"])]


def _validate_password(value: str) -> str:
    if not PASSWORD_PATTERN.match(value):
        raise ValueError("Parol kamida bitta harf va bitta raqamdan iborat bo'lishi kerak")
    return value


class RegisterIn(BaseModel):
    email: EmailStr = Field(examples=["candidate@jobify.uz"])
    full_name: str = Field(min_length=3, max_length=150, examples=["Ali Valiyev"])
    password: Password
    role: Role = Field(
        default=Role.CANDIDATE,
        description="`candidate` yoki `hr`. `admin` roli faqat admin panel orqali beriladi.",
    )
    # HR ro'yxatdan o'tayotganda kompaniya nomi majburiy.
    company_name: str | None = Field(
        default=None, max_length=150, examples=["Jobify LLC"]
    )

    _check_password = field_validator("password")(_validate_password)

    @field_validator("role")
    @classmethod
    def _no_self_admin(cls, value: Role) -> Role:
        if value == Role.ADMIN:
            raise ValueError("Admin rolida o'zini ro'yxatdan o'tkazish mumkin emas")
        return value

    @field_validator("company_name")
    @classmethod
    def _strip(cls, value: str | None) -> str | None:
        return value.strip() if value else None


class LoginIn(BaseModel):
    email: EmailStr = Field(examples=["candidate@jobify.uz"])
    password: str = Field(examples=["Parol123"])


class TokenPair(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    expires_in: int = Field(description="Access token amal qilish muddati (sekund)")


class RefreshIn(BaseModel):
    refresh_token: str


class ChangePasswordIn(BaseModel):
    old_password: str
    new_password: Password

    _check_password = field_validator("new_password")(_validate_password)


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    email: EmailStr
    full_name: str
    role: Role
    phone: str | None
    city: str | None
    is_active: bool
    created_at: datetime
