"""Profile schema'lari."""

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, HttpUrl

from app.schemas.auth import UserOut


class CandidateUpdate(BaseModel):
    """Nomzod o'zi haqidagi ma'lumotni `users` jadvalida yangilaydi."""

    full_name: str | None = Field(default=None, min_length=3, max_length=150)
    phone: str | None = Field(default=None, max_length=32, examples=["+998901234567"])
    city: str | None = Field(default=None, max_length=80, examples=["Tashkent"])


class CompanyProfileUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=2, max_length=150)
    description: str | None = None
    website: HttpUrl | None = Field(default=None, examples=["https://jobify.uz"])
    city: str | None = Field(default=None, max_length=80)


class CompanyProfileOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    user_id: int
    name: str
    description: str | None
    website: str | None
    city: str | None
    logo: str | None
    created_at: datetime


class CompanyShortOut(BaseModel):
    """Vakansiya ichida ko'rsatiladigan qisqa kompaniya ma'lumoti."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    logo: str | None
    city: str | None


class ProfileUpdate(CandidateUpdate, CompanyProfileUpdate):
    """`PUT /api/profile/update/` uchun umumiy body.

    Candidate uchun: `full_name`, `phone`, `city`.
    HR uchun: `name`, `description`, `website`, `city`.
    Rolga tegishli bo'lmagan maydon yuborilsa 400 qaytariladi.
    """


class ProfileOut(BaseModel):
    """`GET /api/profile/` javobi — HR bo'lsa kompaniya profili ham qo'shiladi."""

    user: UserOut
    company_profile: CompanyProfileOut | None = None
