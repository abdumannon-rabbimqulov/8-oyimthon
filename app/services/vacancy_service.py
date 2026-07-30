"""Vacancy biznes-mantiqi: filtrlash, ruxsat tekshiruvi, serializatsiya."""

from typing import Any

from sqlalchemy import Select, Text, cast, func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.api.deps import Pagination
from app.core.exceptions import NotFoundError, PermissionDeniedError
from app.models.apply import Apply
from app.models.enums import Role
from app.models.favorite import Favorite
from app.models.profile import CompanyProfile
from app.models.user import User
from app.models.vacancy import Vacancy
from app.schemas.filters import VacancyFilter
from app.schemas.vacancy import VacancyOut

CACHE_PREFIX = "vacancies:list:"


def apply_filters(stmt: Select, filters: VacancyFilter) -> Select:
    """Query'ga qidiruv va filtrlarni qo'shadi."""
    if filters.search:
        pattern = f"%{filters.search.strip()}%"
        stmt = stmt.where(
            or_(
                Vacancy.title.ilike(pattern),
                Vacancy.description.ilike(pattern),
                CompanyProfile.name.ilike(pattern),
            )
        )
    if filters.country:
        stmt = stmt.where(Vacancy.country.ilike(filters.country))
    if filters.city:
        stmt = stmt.where(Vacancy.city.ilike(filters.city))
    if filters.employment_type:
        stmt = stmt.where(Vacancy.employment_type == filters.employment_type)
    if filters.work_mode:
        stmt = stmt.where(Vacancy.work_mode == filters.work_mode)
    if filters.experience_level:
        stmt = stmt.where(Vacancy.experience_level == filters.experience_level)
    if filters.salary_min is not None:
        stmt = stmt.where(Vacancy.salary_max >= filters.salary_min)
    if filters.salary_max is not None:
        stmt = stmt.where(Vacancy.salary_min <= filters.salary_max)
    if filters.company_id:
        stmt = stmt.where(Vacancy.company_id == filters.company_id)
    if filters.skills:
        # JSON massivni matnga aylantirib qidiramiz — PostgreSQL va SQLite'da bir xil ishlaydi.
        for skill in filters.skills:
            stmt = stmt.where(cast(Vacancy.skills, Text).ilike(f'%"{skill}"%'))
    if filters.is_active is not None:
        stmt = stmt.where(Vacancy.is_active.is_(filters.is_active))
    return stmt


def apply_ordering(stmt: Select, ordering: str) -> Select:
    column_name = ordering.lstrip("-")
    column = getattr(Vacancy, column_name, Vacancy.created_at)
    return stmt.order_by(column.desc() if ordering.startswith("-") else column.asc())


async def list_vacancies(
    db: AsyncSession,
    filters: VacancyFilter,
    pagination: Pagination,
) -> tuple[list[Vacancy], int]:
    """Filtrlangan va sahifalangan vakansiyalar ro'yxati hamda umumiy soni."""
    base = select(Vacancy).join(CompanyProfile, Vacancy.company_id == CompanyProfile.id)
    base = apply_filters(base, filters)

    total = await db.scalar(
        select(func.count()).select_from(base.with_only_columns(Vacancy.id).subquery())
    )

    stmt = apply_ordering(base, filters.ordering)
    stmt = stmt.options(selectinload(Vacancy.company))
    stmt = stmt.offset(pagination.offset).limit(pagination.limit)

    result = await db.execute(stmt)
    return list(result.scalars().unique().all()), total or 0


async def get_vacancy_or_404(db: AsyncSession, vacancy_id: int) -> Vacancy:
    stmt = (
        select(Vacancy)
        .where(Vacancy.id == vacancy_id)
        .options(selectinload(Vacancy.company))
    )
    vacancy = await db.scalar(stmt)
    if vacancy is None:
        raise NotFoundError("Vakansiya topilmadi")
    return vacancy


def ensure_can_manage(user: User, vacancy: Vacancy) -> None:
    """Vakansiyani faqat uni joylagan kompaniya HR i yoki admin o'zgartira oladi."""
    if user.role == Role.ADMIN:
        return
    if vacancy.company.user_id != user.id:
        raise PermissionDeniedError("Bu vakansiya sizning kompaniyangizga tegishli emas")


async def get_user_company(db: AsyncSession, user: User) -> CompanyProfile:
    company = await db.scalar(
        select(CompanyProfile).where(CompanyProfile.user_id == user.id)
    )
    if company is None:
        raise NotFoundError("Avval kompaniya profilini to'ldiring")
    return company


async def annotations_for(
    db: AsyncSession, vacancy_ids: list[int], user: User | None
) -> tuple[dict[int, int], set[int], set[int]]:
    """Ro'yxat uchun: arizalar soni, foydalanuvchi apply qilganlari va sevimlilari."""
    if not vacancy_ids:
        return {}, set(), set()

    counts_result = await db.execute(
        select(Apply.vacancy_id, func.count(Apply.id))
        .where(Apply.vacancy_id.in_(vacancy_ids))
        .group_by(Apply.vacancy_id)
    )
    counts = {row[0]: row[1] for row in counts_result.all()}

    applied: set[int] = set()
    favorites: set[int] = set()
    if user is not None:
        applied_rows = await db.execute(
            select(Apply.vacancy_id).where(
                Apply.vacancy_id.in_(vacancy_ids), Apply.candidate_id == user.id
            )
        )
        applied = set(applied_rows.scalars().all())

        favorite_rows = await db.execute(
            select(Favorite.vacancy_id).where(
                Favorite.vacancy_id.in_(vacancy_ids), Favorite.user_id == user.id
            )
        )
        favorites = set(favorite_rows.scalars().all())

    return counts, applied, favorites


def serialize(
    vacancy: Vacancy,
    *,
    applies_count: int | None = None,
    is_applied: bool | None = None,
    is_favorite: bool | None = None,
) -> VacancyOut:
    out = VacancyOut.model_validate(vacancy)
    out.applies_count = applies_count
    out.is_applied = is_applied
    out.is_favorite = is_favorite
    return out


async def serialize_many(
    db: AsyncSession, vacancies: list[Vacancy], user: User | None
) -> list[VacancyOut]:
    ids = [vacancy.id for vacancy in vacancies]
    counts, applied, favorites = await annotations_for(db, ids, user)
    return [
        serialize(
            vacancy,
            applies_count=counts.get(vacancy.id, 0),
            is_applied=vacancy.id in applied if user else None,
            is_favorite=vacancy.id in favorites if user else None,
        )
        for vacancy in vacancies
    ]


def cache_key(filters: VacancyFilter, pagination: Pagination) -> str:
    return f"{CACHE_PREFIX}{filters.cache_key()}|page={pagination.page}|size={pagination.page_size}"


def dump_page(items: list[VacancyOut]) -> list[dict[str, Any]]:
    return [item.model_dump(mode="json") for item in items]
