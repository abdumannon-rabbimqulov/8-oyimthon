"""Resume CRUD va PDF yuklash."""

from typing import Annotated

from fastapi import APIRouter, File, UploadFile, status
from fastapi.responses import FileResponse
from sqlalchemy import func, select, update

from app.api.deps import CurrentUser, DbSession, PaginationDep
from app.core.exceptions import NotFoundError, PermissionDeniedError
from app.models.apply import Apply
from app.models.enums import Role
from app.models.profile import CompanyProfile
from app.models.resume import Resume
from app.models.user import User
from app.models.vacancy import Vacancy
from app.schemas.common import Message, PageOut
from app.schemas.resume import ResumeCreate, ResumeOut, ResumeUpdate
from app.services import storage

router = APIRouter(prefix="/resumes", tags=["Resume"])


def _serialize(resume: Resume) -> ResumeOut:
    out = ResumeOut.model_validate(resume)
    out.file_url = storage.build_url(resume.file_path)
    return out


async def _get_resume(db: DbSession, resume_id: int) -> Resume:
    resume = await db.get(Resume, resume_id)
    if resume is None:
        raise NotFoundError("Resume topilmadi")
    return resume


async def _ensure_can_view(db: DbSession, user: User, resume: Resume) -> None:
    """Egasi, admin, yoki shu resume bilan ariza kelgan vakansiya HR i ko'ra oladi."""
    if user.role == Role.ADMIN or resume.candidate_id == user.id:
        return

    if user.role == Role.HR:
        linked = await db.scalar(
            select(Apply.id)
            .join(Vacancy, Apply.vacancy_id == Vacancy.id)
            .join(CompanyProfile, Vacancy.company_id == CompanyProfile.id)
            .where(Apply.resume_id == resume.id, CompanyProfile.user_id == user.id)
            .limit(1)
        )
        if linked is not None:
            return

    raise PermissionDeniedError("Bu resume'ni ko'rishga ruxsatingiz yo'q")


def _ensure_owner(user: User, resume: Resume) -> None:
    if resume.candidate_id != user.id and user.role != Role.ADMIN:
        raise PermissionDeniedError("Bu resume sizga tegishli emas")


async def _reset_primary(db: DbSession, candidate_id: int, keep_id: int | None = None) -> None:
    """Bitta candidate'da faqat bitta asosiy resume bo'lishi kerak."""
    stmt = update(Resume).where(
        Resume.candidate_id == candidate_id, Resume.is_primary.is_(True)
    )
    if keep_id is not None:
        stmt = stmt.where(Resume.id != keep_id)
    await db.execute(stmt.values(is_primary=False))


@router.get(
    "/",
    response_model=PageOut[ResumeOut],
    summary="Mening resume'larim",
)
async def list_resumes(
    user: CurrentUser, db: DbSession, pagination: PaginationDep
) -> PageOut[ResumeOut]:
    base = select(Resume).where(Resume.candidate_id == user.id)
    total = await db.scalar(
        select(func.count()).select_from(base.with_only_columns(Resume.id).subquery())
    )
    result = await db.execute(
        base.order_by(Resume.is_primary.desc(), Resume.created_at.desc())
        .offset(pagination.offset)
        .limit(pagination.limit)
    )
    items = [_serialize(resume) for resume in result.scalars().all()]
    return PageOut.create(items, total or 0, pagination.page, pagination.page_size)


@router.post(
    "/",
    response_model=ResumeOut,
    status_code=status.HTTP_201_CREATED,
    summary="Resume yaratish",
    description="Resume matn ko'rinishida yaratiladi; PDF keyin `/upload/` orqali biriktiriladi.",
)
async def create_resume(payload: ResumeCreate, user: CurrentUser, db: DbSession) -> ResumeOut:
    if user.role == Role.HR:
        raise PermissionDeniedError("Resume faqat nomzodlar uchun")

    resume = Resume(candidate_id=user.id, **payload.model_dump())
    db.add(resume)
    await db.flush()

    if resume.is_primary:
        await _reset_primary(db, user.id, keep_id=resume.id)

    await db.commit()
    await db.refresh(resume)
    return _serialize(resume)


@router.get("/{resume_id}/", response_model=ResumeOut, summary="Resume'ni ko'rish")
async def get_resume(resume_id: int, user: CurrentUser, db: DbSession) -> ResumeOut:
    resume = await _get_resume(db, resume_id)
    await _ensure_can_view(db, user, resume)
    return _serialize(resume)


@router.put("/{resume_id}/", response_model=ResumeOut, summary="Resume'ni yangilash")
async def update_resume(
    resume_id: int, payload: ResumeUpdate, user: CurrentUser, db: DbSession
) -> ResumeOut:
    resume = await _get_resume(db, resume_id)
    _ensure_owner(user, resume)

    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(resume, field, value)

    if resume.is_primary:
        await _reset_primary(db, resume.candidate_id, keep_id=resume.id)

    await db.commit()
    await db.refresh(resume)
    return _serialize(resume)


@router.delete(
    "/{resume_id}/",
    response_model=Message,
    summary="Resume'ni o'chirish",
)
async def delete_resume(resume_id: int, user: CurrentUser, db: DbSession) -> Message:
    resume = await _get_resume(db, resume_id)
    _ensure_owner(user, resume)

    storage.delete_file(resume.file_path)
    await db.delete(resume)
    await db.commit()
    return Message(detail="Resume o'chirildi")


@router.post(
    "/{resume_id}/upload/",
    response_model=ResumeOut,
    summary="PDF fayl yuklash",
    description=(
        "Faqat PDF (`.pdf` kengaytmasi va `%PDF` sarlavhasi tekshiriladi), "
        "maksimal hajm 5 MB. Eski fayl almashtiriladi."
    ),
)
async def upload_resume_file(
    resume_id: int,
    user: CurrentUser,
    db: DbSession,
    file: Annotated[UploadFile, File(description="PDF resume fayli")],
) -> ResumeOut:
    resume = await _get_resume(db, resume_id)
    _ensure_owner(user, resume)

    saved = await storage.save_pdf(file)
    storage.delete_file(resume.file_path)

    resume.file_path = saved.path
    resume.file_name = saved.name
    resume.file_size = saved.size

    await db.commit()
    await db.refresh(resume)
    return _serialize(resume)


@router.get(
    "/{resume_id}/download/",
    response_class=FileResponse,
    summary="PDF faylni yuklab olish",
)
async def download_resume(resume_id: int, user: CurrentUser, db: DbSession) -> FileResponse:
    resume = await _get_resume(db, resume_id)
    await _ensure_can_view(db, user, resume)

    if not resume.file_path:
        raise NotFoundError("Bu resume'ga PDF fayl biriktirilmagan")

    path = storage.absolute_path(resume.file_path)
    if not path.exists():
        raise NotFoundError("Fayl serverda topilmadi")

    return FileResponse(
        path,
        media_type="application/pdf",
        filename=resume.file_name or path.name,
    )
