"""Admin panel endpointlari — barchasi `admin` rolini talab qiladi."""

from fastapi import APIRouter
from sqlalchemy import func, or_, select

from app.api.deps import CurrentAdmin, DbSession, PaginationDep
from app.core.exceptions import NotFoundError, ValidationError
from app.models.apply import Apply
from app.models.enums import ApplyStatus, Role
from app.models.profile import CompanyProfile
from app.models.resume import Resume
from app.models.user import User
from app.models.vacancy import Vacancy
from app.schemas.admin import BlockUpdate, RoleUpdate, StatsOut
from app.schemas.auth import UserOut
from app.schemas.common import Message, PageOut
from app.schemas.filters import UserFilterDep, VacancyFilterDep
from app.schemas.profile import CompanyProfileOut
from app.schemas.vacancy import VacancyOut
from app.services import cache, vacancy_service

router = APIRouter(prefix="/admin", tags=["Admin"])


@router.get(
    "/stats/",
    response_model=StatsOut,
    summary="Platforma statistikasi",
)
async def stats(admin: CurrentAdmin, db: DbSession) -> StatsOut:
    async def count(model, *conditions) -> int:
        stmt = select(func.count()).select_from(model)
        if conditions:
            stmt = stmt.where(*conditions)
        return await db.scalar(stmt) or 0

    status_rows = await db.execute(
        select(Apply.status, func.count(Apply.id)).group_by(Apply.status)
    )
    applies_by_status = {status.value: 0 for status in ApplyStatus}
    for status_value, amount in status_rows.all():
        applies_by_status[
            status_value.value if hasattr(status_value, "value") else str(status_value)
        ] = amount

    return StatsOut(
        total_users=await count(User),
        candidates=await count(User, User.role == Role.CANDIDATE),
        hr_users=await count(User, User.role == Role.HR),
        admins=await count(User, User.role == Role.ADMIN),
        blocked_users=await count(User, User.is_blocked.is_(True)),
        companies=await count(CompanyProfile),
        resumes=await count(Resume),
        total_vacancies=await count(Vacancy),
        active_vacancies=await count(Vacancy, Vacancy.is_active.is_(True)),
        total_applies=await count(Apply),
        applies_by_status=applies_by_status,
    )


@router.get(
    "/users/",
    response_model=PageOut[UserOut],
    summary="Foydalanuvchilar ro'yxati",
)
async def list_users(
    admin: CurrentAdmin,
    db: DbSession,
    filters: UserFilterDep,
    pagination: PaginationDep,
) -> PageOut[UserOut]:
    base = select(User)
    if filters.search:
        pattern = f"%{filters.search.strip()}%"
        base = base.where(or_(User.email.ilike(pattern), User.full_name.ilike(pattern)))
    if filters.role:
        base = base.where(User.role == filters.role)
    if filters.is_blocked is not None:
        base = base.where(User.is_blocked.is_(filters.is_blocked))

    total = await db.scalar(
        select(func.count()).select_from(base.with_only_columns(User.id).subquery())
    )
    result = await db.execute(
        base.order_by(User.created_at.desc()).offset(pagination.offset).limit(pagination.limit)
    )
    items = [UserOut.model_validate(user) for user in result.scalars().all()]
    return PageOut.create(items, total or 0, pagination.page, pagination.page_size)


@router.patch(
    "/users/{user_id}/block/",
    response_model=UserOut,
    summary="Foydalanuvchini bloklash / blokdan chiqarish",
)
async def block_user(
    user_id: int, payload: BlockUpdate, admin: CurrentAdmin, db: DbSession
) -> UserOut:
    user = await _get_user(db, user_id)
    if user.id == admin.id:
        raise ValidationError("O'zingizni bloklay olmaysiz")

    user.is_blocked = payload.is_blocked
    await db.commit()
    await db.refresh(user)
    return UserOut.model_validate(user)


@router.patch(
    "/users/{user_id}/role/",
    response_model=UserOut,
    summary="Foydalanuvchi rolini o'zgartirish",
)
async def change_role(
    user_id: int, payload: RoleUpdate, admin: CurrentAdmin, db: DbSession
) -> UserOut:
    user = await _get_user(db, user_id)
    if user.id == admin.id:
        raise ValidationError("O'z rolingizni o'zgartira olmaysiz")

    user.role = payload.role
    await db.commit()
    await db.refresh(user)
    return UserOut.model_validate(user)


@router.delete(
    "/users/{user_id}/",
    response_model=Message,
    summary="Foydalanuvchini o'chirish",
    description="Bog'liq profil, resume, ariza va bildirishnomalar ham o'chadi (cascade).",
)
async def delete_user(user_id: int, admin: CurrentAdmin, db: DbSession) -> Message:
    user = await _get_user(db, user_id)
    if user.id == admin.id:
        raise ValidationError("O'zingizni o'chira olmaysiz")

    await db.delete(user)
    await db.commit()
    return Message(detail="Foydalanuvchi o'chirildi")


@router.get(
    "/vacancies/",
    response_model=PageOut[VacancyOut],
    summary="Barcha vakansiyalar (faol bo'lmaganlari ham)",
)
async def list_all_vacancies(
    admin: CurrentAdmin,
    db: DbSession,
    filters: VacancyFilterDep,
    pagination: PaginationDep,
) -> PageOut[VacancyOut]:
    vacancies, total = await vacancy_service.list_vacancies(db, filters, pagination)
    items = await vacancy_service.serialize_many(db, vacancies, admin)
    return PageOut.create(items, total, pagination.page, pagination.page_size)


@router.patch(
    "/vacancies/{vacancy_id}/toggle/",
    response_model=VacancyOut,
    summary="Vakansiyani yoqish / o'chirish",
)
async def toggle_vacancy(vacancy_id: int, admin: CurrentAdmin, db: DbSession) -> VacancyOut:
    vacancy = await vacancy_service.get_vacancy_or_404(db, vacancy_id)
    vacancy.is_active = not vacancy.is_active
    await db.commit()
    await db.refresh(vacancy)
    await cache.invalidate(vacancy_service.CACHE_PREFIX)
    return vacancy_service.serialize(vacancy)


@router.patch(
    "/companies/{company_id}/verify/",
    response_model=CompanyProfileOut,
    summary="Kompaniyani tasdiqlash",
)
async def verify_company(
    company_id: int, admin: CurrentAdmin, db: DbSession
) -> CompanyProfileOut:
    company = await db.get(CompanyProfile, company_id)
    if company is None:
        raise NotFoundError("Kompaniya topilmadi")

    company.is_verified = not company.is_verified
    await db.commit()
    await db.refresh(company)
    return CompanyProfileOut.model_validate(company)


async def _get_user(db: DbSession, user_id: int) -> User:
    user = await db.get(User, user_id)
    if user is None:
        raise NotFoundError("Foydalanuvchi topilmadi")
    return user
