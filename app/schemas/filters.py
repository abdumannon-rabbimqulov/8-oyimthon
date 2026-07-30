"""Query parametrlari orqali keladigan filtrlar (FastAPI dependency sifatida)."""

from dataclasses import asdict, dataclass
from typing import Annotated

from fastapi import Depends, Query

from app.models.enums import ApplyStatus, EmploymentType, ExperienceLevel, Role, WorkMode

VACANCY_ORDERING = [
    "-created_at",
    "created_at",
    "-salary_max",
    "salary_max",
    "-views_count",
    "title",
]


@dataclass(slots=True)
class VacancyFilter:
    """`GET /api/vacancies/` uchun qidiruv va filtr parametrlari."""

    search: str | None = None
    country: str | None = None
    city: str | None = None
    employment_type: EmploymentType | None = None
    work_mode: WorkMode | None = None
    experience_level: ExperienceLevel | None = None
    salary_min: int | None = None
    salary_max: int | None = None
    company_id: int | None = None
    skills: list[str] | None = None
    is_active: bool | None = None
    ordering: str = "-created_at"

    def cache_key(self) -> str:
        parts = sorted(f"{k}={v}" for k, v in asdict(self).items() if v is not None)
        return "|".join(parts)


def vacancy_filter_params(
    search: Annotated[
        str | None,
        Query(description="Sarlavha, tavsif yoki kompaniya nomi bo'yicha qidiruv"),
    ] = None,
    country: Annotated[str | None, Query(description="Davlat")] = None,
    city: Annotated[str | None, Query(description="Shahar")] = None,
    employment_type: Annotated[EmploymentType | None, Query()] = None,
    work_mode: Annotated[WorkMode | None, Query()] = None,
    experience_level: Annotated[ExperienceLevel | None, Query()] = None,
    salary_min: Annotated[
        int | None, Query(ge=0, description="Maoshning quyi chegarasi (dan)")
    ] = None,
    salary_max: Annotated[
        int | None, Query(ge=0, description="Maoshning yuqori chegarasi (gacha)")
    ] = None,
    company_id: Annotated[int | None, Query(description="Kompaniya profili ID si")] = None,
    skills: Annotated[
        list[str] | None,
        Query(description="Ko'nikmalar; bir nechta marta yuborish mumkin: ?skills=python&skills=sql"),
    ] = None,
    is_active: Annotated[
        bool | None,
        Query(description="Faqat admin uchun; oddiy foydalanuvchiga har doim faol vakansiyalar"),
    ] = None,
    ordering: Annotated[
        str, Query(description=f"Saralash: {', '.join(VACANCY_ORDERING)}")
    ] = "-created_at",
) -> VacancyFilter:
    return VacancyFilter(
        search=search,
        country=country,
        city=city,
        employment_type=employment_type,
        work_mode=work_mode,
        experience_level=experience_level,
        salary_min=salary_min,
        salary_max=salary_max,
        company_id=company_id,
        skills=[s.strip().lower() for s in skills if s.strip()] if skills else None,
        is_active=is_active,
        ordering=ordering if ordering in VACANCY_ORDERING else "-created_at",
    )


VacancyFilterDep = Annotated[VacancyFilter, Depends(vacancy_filter_params)]


@dataclass(slots=True)
class ApplyFilter:
    status: ApplyStatus | None = None
    vacancy_id: int | None = None
    search: str | None = None


def apply_filter_params(
    status: Annotated[ApplyStatus | None, Query(description="Ariza holati")] = None,
    vacancy_id: Annotated[int | None, Query()] = None,
    search: Annotated[str | None, Query(description="Vakansiya sarlavhasi bo'yicha")] = None,
) -> ApplyFilter:
    return ApplyFilter(status=status, vacancy_id=vacancy_id, search=search)


ApplyFilterDep = Annotated[ApplyFilter, Depends(apply_filter_params)]


@dataclass(slots=True)
class UserFilter:
    search: str | None = None
    role: Role | None = None
    is_blocked: bool | None = None


def user_filter_params(
    search: Annotated[str | None, Query(description="Email yoki ism bo'yicha")] = None,
    role: Annotated[Role | None, Query()] = None,
    is_blocked: Annotated[bool | None, Query()] = None,
) -> UserFilter:
    return UserFilter(search=search, role=role, is_blocked=is_blocked)


UserFilterDep = Annotated[UserFilter, Depends(user_filter_params)]
