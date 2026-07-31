"""Vacancy schema'lari."""

from datetime import date, datetime

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from app.models.enums import EmploymentType
from app.schemas.profile import CompanyShortOut


class _SalaryCheckMixin(BaseModel):
    @model_validator(mode="after")
    def _check_salary(self):
        low, high = self.salary_min, self.salary_max
        if low is not None and high is not None and low > high:
            raise ValueError("salary_min qiymati salary_max dan katta bo'lmasligi kerak")
        return self


class VacancyCreate(_SalaryCheckMixin):
    title: str = Field(min_length=3, max_length=200, examples=["Python Backend Developer"])
    description: str = Field(min_length=10)
    requirements: str | None = Field(default=None, examples=["Python, FastAPI, PostgreSQL"])
    employment_type: EmploymentType = EmploymentType.FULL_TIME
    salary_min: int | None = Field(default=None, ge=0, examples=[5_000_000])
    salary_max: int | None = Field(default=None, ge=0, examples=[12_000_000])
    city: str | None = Field(default=None, max_length=80, examples=["Tashkent"])
    deadline: date | None = Field(default=None, examples=["2026-12-31"])

    @field_validator("deadline")
    @classmethod
    def _future_deadline(cls, value: date | None) -> date | None:
        if value and value < date.today():
            raise ValueError("Deadline o'tmishda bo'lishi mumkin emas")
        return value


class VacancyUpdate(_SalaryCheckMixin):
    title: str | None = Field(default=None, min_length=3, max_length=200)
    description: str | None = Field(default=None, min_length=10)
    requirements: str | None = None
    employment_type: EmploymentType | None = None
    salary_min: int | None = Field(default=None, ge=0)
    salary_max: int | None = Field(default=None, ge=0)
    city: str | None = Field(default=None, max_length=80)
    deadline: date | None = None
    is_active: bool | None = None


class VacancyOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    company: CompanyShortOut
    title: str
    description: str
    requirements: str | None
    employment_type: EmploymentType
    salary_min: int | None
    salary_max: int | None
    city: str | None
    deadline: date | None
    is_active: bool
    is_expired: bool
    created_at: datetime

    # Ro'yxatda foydalanuvchiga tegishli qo'shimcha belgilar (autentifikatsiya bo'lsa).
    applies_count: int | None = None
    is_applied: bool | None = None


class VacancyShortOut(BaseModel):
    """Apply ichida ko'rsatiladigan qisqa vakansiya."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    title: str
    city: str | None
    employment_type: EmploymentType
    salary_min: int | None
    salary_max: int | None
    deadline: date | None
    is_active: bool
    company: CompanyShortOut
