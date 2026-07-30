"""Apply tizimi biznes-mantiqi va validatsiyalari."""

from datetime import date

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.exceptions import (
    ConflictError,
    NotFoundError,
    PermissionDeniedError,
    ValidationError,
)
from app.models.apply import Apply
from app.models.enums import ApplyStatus, NotificationType, Role
from app.models.resume import Resume
from app.models.user import User
from app.models.vacancy import Vacancy
from app.schemas.apply import ApplyCreate
from app.services.notification import notify

# Candidate faqat shu holatdagi arizani bekor qila oladi.
CANCELABLE_STATUSES = {ApplyStatus.PENDING}


async def validate_vacancy_open(vacancy: Vacancy) -> None:
    """Vakansiya apply qilish uchun ochiqmi."""
    if not vacancy.is_active:
        raise ValidationError("Bu vakansiya yopilgan")
    if vacancy.deadline is not None and vacancy.deadline < date.today():
        raise ValidationError(
            f"Vakansiyaga ariza topshirish muddati tugagan ({vacancy.deadline})"
        )


async def resolve_resume(
    db: AsyncSession, candidate: User, resume_id: int | None
) -> Resume | None:
    """Arizaga biriktiriladigan resume'ni tanlaydi va egaligini tekshiradi."""
    if resume_id is not None:
        resume = await db.get(Resume, resume_id)
        if resume is None:
            raise NotFoundError("Resume topilmadi")
        if resume.candidate_id != candidate.id:
            raise PermissionDeniedError("Bu resume sizga tegishli emas")
        return resume

    # Berilmasa — asosiy resume, u ham bo'lmasa eng oxirgisi.
    return await db.scalar(
        select(Resume)
        .where(Resume.candidate_id == candidate.id)
        .order_by(Resume.is_primary.desc(), Resume.created_at.desc())
        .limit(1)
    )


async def create_apply(
    db: AsyncSession,
    candidate: User,
    vacancy: Vacancy,
    payload: ApplyCreate,
) -> Apply:
    """Arizani yaratadi: takrorlanish, deadline va resume tekshiruvlari bilan."""
    await validate_vacancy_open(vacancy)

    existing = await db.scalar(
        select(Apply).where(
            Apply.vacancy_id == vacancy.id, Apply.candidate_id == candidate.id
        )
    )
    if existing is not None:
        raise ConflictError("Siz bu vakansiyaga allaqachon ariza topshirgansiz")

    resume = await resolve_resume(db, candidate, payload.resume_id)
    if resume is None:
        raise ValidationError("Ariza topshirish uchun avval resume yarating")

    apply = Apply(
        vacancy_id=vacancy.id,
        candidate_id=candidate.id,
        resume_id=resume.id,
        cover_letter=payload.cover_letter,
        status=ApplyStatus.PENDING,
    )
    db.add(apply)
    await db.flush()

    hr_user = await db.get(User, vacancy.company.user_id)
    if hr_user is not None:
        await notify(
            db,
            hr_user,
            title="Yangi ariza",
            message=(
                f"{candidate.full_name} «{vacancy.title}» vakansiyasiga ariza topshirdi."
            ),
            type_=NotificationType.APPLY,
            link=f"/api/apply/{apply.id}/",
        )

    await db.commit()
    return await get_apply_or_404(db, apply.id)


async def get_apply_or_404(db: AsyncSession, apply_id: int) -> Apply:
    stmt = (
        select(Apply)
        .where(Apply.id == apply_id)
        .options(
            selectinload(Apply.vacancy).selectinload(Vacancy.company),
            selectinload(Apply.candidate),
            selectinload(Apply.resume),
        )
    )
    apply = await db.scalar(stmt)
    if apply is None:
        raise NotFoundError("Ariza topilmadi")
    return apply


def ensure_can_view(user: User, apply: Apply) -> None:
    """Arizani candidate (egasi), vakansiya HR i yoki admin ko'ra oladi."""
    if user.role == Role.ADMIN:
        return
    if apply.candidate_id == user.id:
        return
    if apply.vacancy.company.user_id == user.id:
        return
    raise PermissionDeniedError("Bu arizani ko'rishga ruxsatingiz yo'q")


def ensure_is_vacancy_owner(user: User, apply: Apply) -> None:
    """Status o'zgartirish faqat vakansiya egasi (HR) yoki admin uchun."""
    if user.role == Role.ADMIN:
        return
    if apply.vacancy.company.user_id != user.id:
        raise PermissionDeniedError("Faqat vakansiya egasi ariza holatini o'zgartira oladi")


async def update_status(
    db: AsyncSession,
    apply: Apply,
    status: ApplyStatus,
    hr_note: str | None,
) -> Apply:
    apply.status = status
    if hr_note is not None:
        apply.hr_note = hr_note
    await db.flush()

    await notify(
        db,
        apply.candidate,
        title="Ariza holati o'zgardi",
        message=(
            f"«{apply.vacancy.title}» vakansiyasidagi arizangiz holati: {status.value}."
            + (f"\nHR izohi: {hr_note}" if hr_note else "")
        ),
        type_=NotificationType.APPLY_STATUS,
        link=f"/api/apply/{apply.id}/",
    )

    await db.commit()
    return await get_apply_or_404(db, apply.id)


def ensure_can_cancel(user: User, apply: Apply) -> None:
    if apply.candidate_id != user.id and user.role != Role.ADMIN:
        raise PermissionDeniedError("Faqat ariza egasi uni bekor qila oladi")
    if apply.status not in CANCELABLE_STATUSES and user.role != Role.ADMIN:
        raise ValidationError(
            "Faqat 'pending' holatidagi arizani bekor qilish mumkin"
        )
