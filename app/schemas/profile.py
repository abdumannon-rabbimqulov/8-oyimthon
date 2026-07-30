"""Profile schema'lari."""

from datetime import date, datetime

from pydantic import BaseModel, ConfigDict, Field, HttpUrl, field_validator

from app.schemas.auth import UserOut


class CandidateProfileUpdate(BaseModel):
    phone: str | None = Field(default=None, max_length=32, examples=["+998901234567"])
    birth_date: date | None = None
    country: str | None = Field(default=None, max_length=80, examples=["Uzbekistan"])
    city: str | None = Field(default=None, max_length=80, examples=["Tashkent"])
    address: str | None = Field(default=None, max_length=255)
    bio: str | None = None
    position: str | None = Field(default=None, max_length=120, examples=["Python Developer"])
    experience_years: int | None = Field(default=None, ge=0, le=60)
    skills: list[str] | None = Field(default=None, examples=[["python", "fastapi"]])
    linkedin: str | None = Field(default=None, max_length=255)
    github: str | None = Field(default=None, max_length=255)
    telegram: str | None = Field(default=None, max_length=255)

    @field_validator("birth_date")
    @classmethod
    def _not_future(cls, value: date | None) -> date | None:
        if value and value >= date.today():
            raise ValueError("Tug'ilgan sana o'tmishda bo'lishi kerak")
        return value

    @field_validator("skills")
    @classmethod
    def _clean_skills(cls, value: list[str] | None) -> list[str] | None:
        if value is None:
            return None
        return sorted({item.strip().lower() for item in value if item.strip()})


class CandidateProfileOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    user_id: int
    phone: str | None
    birth_date: date | None
    country: str | None
    city: str | None
    address: str | None
    bio: str | None
    position: str | None
    experience_years: int
    skills: list[str]
    avatar: str | None
    linkedin: str | None
    github: str | None
    telegram: str | None
    created_at: datetime
    updated_at: datetime


class CompanyProfileUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=2, max_length=150)
    description: str | None = None
    website: HttpUrl | None = Field(default=None, examples=["https://jobify.uz"])
    industry: str | None = Field(default=None, max_length=120, examples=["IT"])
    company_size: str | None = Field(default=None, max_length=50, examples=["50-200"])
    founded_year: int | None = Field(default=None, ge=1800, le=date.today().year)
    country: str | None = Field(default=None, max_length=80)
    city: str | None = Field(default=None, max_length=80)
    address: str | None = Field(default=None, max_length=255)
    phone: str | None = Field(default=None, max_length=32)


class CompanyProfileOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    user_id: int
    name: str
    description: str | None
    website: str | None
    industry: str | None
    company_size: str | None
    founded_year: int | None
    logo: str | None
    country: str | None
    city: str | None
    address: str | None
    phone: str | None
    is_verified: bool
    created_at: datetime
    updated_at: datetime


class CompanyShortOut(BaseModel):
    """Vakansiya ichida ko'rsatiladigan qisqa kompaniya ma'lumoti."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    logo: str | None
    industry: str | None
    city: str | None
    is_verified: bool


class ProfileUpdate(CandidateProfileUpdate, CompanyProfileUpdate):
    """`PUT /api/profile/update/` uchun umumiy body.

    Rolga tegishli maydonlargina qabul qilinadi: candidate uchun `position`,
    `skills`, `experience_years`, ...; HR uchun `name`, `industry`, `website`, ...
    Boshqa rolga tegishli maydon yuborilsa 400 qaytariladi.
    """


class ProfileOut(BaseModel):
    """`GET /api/profile/` javobi — rolga qarab bittasi to'ldiriladi."""

    user: UserOut
    candidate_profile: CandidateProfileOut | None = None
    company_profile: CompanyProfileOut | None = None
