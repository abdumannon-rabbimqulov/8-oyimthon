"""Vacancy CRUD, qidiruv, filtr va sahifalash."""

from fastapi import APIRouter, status
from sqlalchemy import func, select
from sqlalchemy.orm import selectinload

from app.api.deps import (
    CurrentHR,
    CurrentUser,
    DbSession,
    OptionalUser,
    PaginationDep,
)
from app.core.exceptions import PermissionDeniedError
from app.models.apply import Apply
from app.models.enums import Role
from app.models.vacancy import Vacancy
from app.schemas.apply import ApplyOut
from app.schemas.common import Message, PageOut
from app.schemas.filters import VacancyFilter, VacancyFilterDep
from app.schemas.vacancy import VacancyCreate, VacancyOut, VacancyUpdate
from app.services import cache, vacancy_service

router = APIRouter(prefix="/vacancies", tags=["Vacancy"])


@router.get(
    "/",
    response_model=PageOut[VacancyOut],
    summary="Vakansiyalar ro'yxati (ochiq)",
    description=(
        "Qidiruv, filtr, saralash va sahifalash bilan. Token yuborilsa javobda "
        "`is_applied` va `is_favorite` belgilari ham qaytadi. "
        "Oddiy foydalanuvchiga faqat faol vakansiyalar ko'rinadi."
    ),
)
async def list_vacancies(
    db: DbSession,
    filters: VacancyFilterDep,
    pagination: PaginationDep,
    user: OptionalUser,
) -> PageOut[VacancyOut]:
    # `is_active` filtri faqat admin uchun; qolganlarga har doim faol vakansiyalar.
    if user is None or user.role != Role.ADMIN:
        filters.is_active = True

    # Anonim so'rovlar uchun natija cache'lanadi (foydalanuvchiga bog'liq maydonlar yo'q).
    cacheable = user is None
    key = vacancy_service.cache_key(filters, pagination)
    if cacheable and (cached := await cache.get_json(key)) is not None:
        return PageOut[VacancyOut].model_validate(cached)

    vacancies, total = await vacancy_service.list_vacancies(db, filters, pagination)
    items = await vacancy_service.serialize_many(db, vacancies, user)
    page = PageOut.create(items, total, pagination.page, pagination.page_size)

    if cacheable:
        await cache.set_json(key, page.model_dump(mode="json"))
    return page


@router.get(
    "/my/",
    response_model=PageOut[VacancyOut],
    summary="Mening vakansiyalarim (HR)",
)
async def my_vacancies(
    user: CurrentHR,
    db: DbSession,
    filters: VacancyFilterDep,
    pagination: PaginationDep,
) -> PageOut[VacancyOut]:
    company = await vacancy_service.get_user_company(db, user)
    filters.company_id = company.id
    vacancies, total = await vacancy_service.list_vacancies(db, filters, pagination)
    items = await vacancy_service.serialize_many(db, vacancies, user)
    return PageOut.create(items, total, pagination.page, pagination.page_size)


@router.post(
    "/create/",
    response_model=VacancyOut,
    status_code=status.HTTP_201_CREATED,
    summary="Vakansiya joylash (HR)",
)
async def create_vacancy(
    payload: VacancyCreate, user: CurrentHR, db: DbSession
) -> VacancyOut:
    company = await vacancy_service.get_user_company(db, user)

    vacancy = Vacancy(company_id=company.id, **payload.model_dump())
    db.add(vacancy)
    await db.commit()

    await cache.invalidate(vacancy_service.CACHE_PREFIX)
    created = await vacancy_service.get_vacancy_or_404(db, vacancy.id)
    return vacancy_service.serialize(created, applies_count=0)


@router.get(
    "/{vacancy_id}/",
    response_model=VacancyOut,
    summary="Vakansiya tafsilotlari",
    description="Har bir ochilishda `views_count` bittaga oshadi.",
)
async def get_vacancy(vacancy_id: int, db: DbSession, user: OptionalUser) -> VacancyOut:
    vacancy = await vacancy_service.get_vacancy_or_404(db, vacancy_id)

    if not vacancy.is_active and (user is None or user.role != Role.ADMIN):
        # Yopilgan vakansiyani faqat egasi va admin ko'ra oladi.
        if user is None or vacancy.company.user_id != user.id:
            raise PermissionDeniedError("Bu vakansiya faol emas")

    vacancy.views_count += 1
    await db.commit()
    await db.refresh(vacancy)

    counts, applied, favorites = await vacancy_service.annotations_for(
        db, [vacancy.id], user
    )
    return vacancy_service.serialize(
        vacancy,
        applies_count=counts.get(vacancy.id, 0),
        is_applied=vacancy.id in applied if user else None,
        is_favorite=vacancy.id in favorites if user else None,
    )


@router.put(
    "/{vacancy_id}/",
    response_model=VacancyOut,
    summary="Vakansiyani yangilash (egasi yoki admin)",
)
async def update_vacancy(
    vacancy_id: int, payload: VacancyUpdate, user: CurrentUser, db: DbSession
) -> VacancyOut:
    vacancy = await vacancy_service.get_vacancy_or_404(db, vacancy_id)
    vacancy_service.ensure_can_manage(user, vacancy)

    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(vacancy, field, value)

    await db.commit()
    await db.refresh(vacancy)
    await cache.invalidate(vacancy_service.CACHE_PREFIX)

    counts, _, _ = await vacancy_service.annotations_for(db, [vacancy.id], None)
    return vacancy_service.serialize(vacancy, applies_count=counts.get(vacancy.id, 0))


@router.delete(
    "/{vacancy_id}/",
    response_model=Message,
    summary="Vakansiyani o'chirish (soft delete)",
    description="Vakansiya `is_active=false` qilinadi — mavjud arizalar saqlanib qoladi.",
)
async def delete_vacancy(vacancy_id: int, user: CurrentUser, db: DbSession) -> Message:
    vacancy = await vacancy_service.get_vacancy_or_404(db, vacancy_id)
    vacancy_service.ensure_can_manage(user, vacancy)

    vacancy.is_active = False
    await db.commit()
    await cache.invalidate(vacancy_service.CACHE_PREFIX)
    return Message(detail="Vakansiya arxivlandi")


@router.get(
    "/{vacancy_id}/applies/",
    response_model=PageOut[ApplyOut],
    summary="Vakansiyaga kelgan arizalar (HR)",
)
async def vacancy_applies(
    vacancy_id: int,
    user: CurrentUser,
    db: DbSession,
    pagination: PaginationDep,
) -> PageOut[ApplyOut]:
    vacancy = await vacancy_service.get_vacancy_or_404(db, vacancy_id)
    vacancy_service.ensure_can_manage(user, vacancy)

    base = select(Apply).where(Apply.vacancy_id == vacancy_id)
    total = await db.scalar(
        select(func.count()).select_from(base.with_only_columns(Apply.id).subquery())
    )
    result = await db.execute(
        base.options(
            selectinload(Apply.vacancy).selectinload(Vacancy.company),
            selectinload(Apply.candidate),
            selectinload(Apply.resume),
        )
        .order_by(Apply.created_at.desc())
        .offset(pagination.offset)
        .limit(pagination.limit)
    )
    items = [ApplyOut.model_validate(apply) for apply in result.scalars().all()]
    return PageOut.create(items, total or 0, pagination.page, pagination.page_size)
