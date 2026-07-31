"""Profile endpointlari (nomzod va kompaniya)."""

from typing import Annotated

from fastapi import APIRouter, File, UploadFile

from app.api.deps import CurrentHR, CurrentUser, DbSession
from app.core.exceptions import NotFoundError, ValidationError
from app.models.enums import Role
from app.models.profile import CompanyProfile
from app.models.user import User
from app.schemas.profile import (
    CompanyProfileOut,
    ProfileOut,
    ProfileUpdate,
)
from app.services import storage

router = APIRouter(prefix="/profile", tags=["Profile"])

# Rol bo'yicha tahrirlash mumkin bo'lgan maydonlar.
CANDIDATE_FIELDS = {"full_name", "phone", "city"}
COMPANY_FIELDS = {"name", "description", "website", "city"}


async def _get_company(db: DbSession, user: User) -> CompanyProfile:
    """HR ning kompaniya profilini qaytaradi, bo'lmasa yaratadi."""
    company = user.company_profile
    if company is None:
        company = CompanyProfile(user_id=user.id, name=user.full_name)
        db.add(company)
        await db.commit()
        await db.refresh(company)
    return company


async def _build_profile(db: DbSession, user: User) -> ProfileOut:
    if user.role != Role.HR:
        return ProfileOut(user=user)
    company = await _get_company(db, user)
    return ProfileOut(user=user, company_profile=CompanyProfileOut.model_validate(company))


@router.get(
    "/",
    response_model=ProfileOut,
    summary="Mening profilim",
    description="Foydalanuvchi ma'lumotlari; HR uchun kompaniya profili ham qaytadi.",
)
async def get_profile(user: CurrentUser, db: DbSession) -> ProfileOut:
    return await _build_profile(db, user)


@router.put(
    "/update/",
    response_model=ProfileOut,
    summary="Profilni yangilash",
    description=(
        "Faqat yuborilgan maydonlar yangilanadi. Rolga tegishli bo'lmagan maydon "
        "yuborilsa 400 qaytariladi (masalan nomzod `name` yubora olmaydi)."
    ),
)
async def update_profile(
    payload: ProfileUpdate,
    user: CurrentUser,
    db: DbSession,
) -> ProfileOut:
    data = payload.model_dump(exclude_unset=True)
    allowed = COMPANY_FIELDS if user.role == Role.HR else CANDIDATE_FIELDS

    unknown = set(data) - allowed
    if unknown:
        raise ValidationError(
            "Sizning rolingiz uchun mavjud bo'lmagan maydonlar: " + ", ".join(sorted(unknown))
        )
    if data.get("website") is not None:
        data["website"] = str(data["website"])

    target = await _get_company(db, user) if user.role == Role.HR else user
    for field, value in data.items():
        setattr(target, field, value)

    await db.commit()
    await db.refresh(target)
    return await _build_profile(db, user)


@router.post(
    "/upload-image/",
    response_model=CompanyProfileOut,
    summary="Kompaniya logotipini yuklash (HR)",
    description="jpg/png/webp, maksimal 2 MB. Eski rasm almashtiriladi.",
)
async def upload_logo(
    user: CurrentHR,
    db: DbSession,
    file: Annotated[UploadFile, File(description="Rasm fayli")],
) -> CompanyProfileOut:
    company = await _get_company(db, user)
    saved = await storage.save_image(file, "logos")

    storage.delete_file(company.logo)
    company.logo = saved.path

    await db.commit()
    await db.refresh(company)
    return CompanyProfileOut.model_validate(company)


@router.get(
    "/companies/{company_id}/",
    response_model=CompanyProfileOut,
    summary="Kompaniya profili (ochiq)",
    description="Har qanday foydalanuvchi kompaniya sahifasini ko'ra oladi.",
)
async def get_company(company_id: int, db: DbSession) -> CompanyProfile:
    company = await db.get(CompanyProfile, company_id)
    if company is None:
        raise NotFoundError("Kompaniya topilmadi")
    return company
