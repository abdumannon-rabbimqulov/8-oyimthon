"""Apply (ariza) tizimi endpointlari."""

from fastapi import APIRouter, status
from sqlalchemy import func, or_, select
from sqlalchemy.orm import selectinload

from app.api.deps import CurrentCandidate, CurrentUser, DbSession, PaginationDep
from app.models.apply import Apply
from app.models.enums import Role
from app.models.profile import CompanyProfile
from app.models.vacancy import Vacancy
from app.schemas.apply import ApplyCreate, ApplyOut, ApplyStatusUpdate
from app.schemas.common import Message, PageOut
from app.schemas.filters import ApplyFilterDep
from app.services import apply_service, vacancy_service

router = APIRouter(prefix="/apply", tags=["Apply"])


@router.post(
    "/{vacancy_id}/",
    response_model=ApplyOut,
    status_code=status.HTTP_201_CREATED,
    summary="Vakansiyaga ariza topshirish (candidate)",
    description=(
        "Validatsiyalar:\n"
        "- bir vakansiyaga faqat **1 marta** ariza topshirish mumkin (409);\n"
        "- deadline o'tgan yoki yopilgan vakansiyaga ariza topshirib bo'lmaydi (400);\n"
        "- `resume_id` berilmasa asosiy resume avtomatik biriktiriladi;\n"
        "- resume boshqa nomzodga tegishli bo'lsa 403.\n\n"
        "Ariza qabul qilingach vakansiya HR iga bildirishnoma va email yuboriladi."
    ),
)
async def create_apply(
    vacancy_id: int,
    payload: ApplyCreate,
    user: CurrentCandidate,
    db: DbSession,
) -> ApplyOut:
    vacancy = await vacancy_service.get_vacancy_or_404(db, vacancy_id)
    apply = await apply_service.create_apply(db, user, vacancy, payload)
    return ApplyOut.model_validate(apply)


@router.get(
    "/my/",
    response_model=PageOut[ApplyOut],
    summary="Mening arizalarim (candidate)",
)
async def my_applies(
    user: CurrentUser,
    db: DbSession,
    filters: ApplyFilterDep,
    pagination: PaginationDep,
) -> PageOut[ApplyOut]:
    base = select(Apply).join(Vacancy, Apply.vacancy_id == Vacancy.id)

    if user.role == Role.HR:
        # HR uchun — o'z kompaniyasiga kelgan barcha arizalar.
        company = await vacancy_service.get_user_company(db, user)
        base = base.where(Vacancy.company_id == company.id)
    elif user.role != Role.ADMIN:
        base = base.where(Apply.candidate_id == user.id)

    if filters.status:
        base = base.where(Apply.status == filters.status)
    if filters.vacancy_id:
        base = base.where(Apply.vacancy_id == filters.vacancy_id)
    if filters.search:
        pattern = f"%{filters.search.strip()}%"
        base = base.join(CompanyProfile, Vacancy.company_id == CompanyProfile.id).where(
            or_(Vacancy.title.ilike(pattern), CompanyProfile.name.ilike(pattern))
        )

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
    items = [ApplyOut.model_validate(apply) for apply in result.scalars().unique().all()]
    return PageOut.create(items, total or 0, pagination.page, pagination.page_size)


@router.get(
    "/{apply_id}/",
    response_model=ApplyOut,
    summary="Ariza tafsilotlari",
    description="Arizani uning egasi, vakansiya HR i yoki admin ko'ra oladi.",
)
async def get_apply(apply_id: int, user: CurrentUser, db: DbSession) -> ApplyOut:
    apply = await apply_service.get_apply_or_404(db, apply_id)
    apply_service.ensure_can_view(user, apply)
    return ApplyOut.model_validate(apply)


@router.patch(
    "/{apply_id}/status/",
    response_model=ApplyOut,
    summary="Ariza holatini o'zgartirish (HR)",
    description=(
        "Holatlar: `pending`, `reviewed`, `interview`, `accepted`, `rejected`. "
        "O'zgarish haqida nomzodga bildirishnoma va email boradi."
    ),
)
async def change_status(
    apply_id: int,
    payload: ApplyStatusUpdate,
    user: CurrentUser,
    db: DbSession,
) -> ApplyOut:
    apply = await apply_service.get_apply_or_404(db, apply_id)
    apply_service.ensure_is_vacancy_owner(user, apply)
    updated = await apply_service.update_status(db, apply, payload.status, payload.hr_note)
    return ApplyOut.model_validate(updated)


@router.delete(
    "/{apply_id}/",
    response_model=Message,
    summary="Arizani bekor qilish (candidate)",
    description="Faqat `pending` holatidagi arizani bekor qilish mumkin.",
)
async def cancel_apply(apply_id: int, user: CurrentUser, db: DbSession) -> Message:
    apply = await apply_service.get_apply_or_404(db, apply_id)
    apply_service.ensure_can_cancel(user, apply)

    await db.delete(apply)
    await db.commit()
    return Message(detail="Ariza bekor qilindi")
