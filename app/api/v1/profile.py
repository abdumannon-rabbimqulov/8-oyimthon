"""Profile endpointlari (candidate va company)."""

from typing import Annotated

from fastapi import APIRouter, File, UploadFile
from sqlalchemy import inspect

from app.api.deps import CurrentUser, DbSession
from app.core.exceptions import NotFoundError, ValidationError
from app.models.enums import Role
from app.models.profile import CandidateProfile, CompanyProfile
from app.models.user import User
from app.schemas.profile import (
    CandidateProfileOut,
    CompanyProfileOut,
    ProfileOut,
    ProfileUpdate,
)
from app.services import storage

router = APIRouter(prefix="/profile", tags=["Profile"])

# Foydalanuvchi o'zi o'zgartira olmaydigan ustunlar.
_READONLY_FIELDS = {"id", "user_id", "created_at", "updated_at", "is_verified", "logo", "avatar"}


def _editable_fields(model: type) -> set[str]:
    """Profil modelidagi tahrirlash mumkin bo'lgan ustunlar nomlari."""
    return {column.key for column in inspect(model).mapper.column_attrs} - _READONLY_FIELDS


async def _get_own_profile(db: DbSession, user: User) -> CandidateProfile | CompanyProfile:
    """Foydalanuvchi roliga mos profilni qaytaradi, bo'lmasa yaratadi."""
    if user.role == Role.HR:
        profile = user.company_profile
        if profile is None:
            profile = CompanyProfile(user_id=user.id, name=user.full_name)
            db.add(profile)
            await db.commit()
            await db.refresh(profile)
        return profile

    profile = user.candidate_profile
    if profile is None:
        profile = CandidateProfile(user_id=user.id)
        db.add(profile)
        await db.commit()
        await db.refresh(profile)
    return profile


@router.get(
    "/",
    response_model=ProfileOut,
    summary="Mening profilim",
    description="Foydalanuvchi ma'lumotlari va roliga mos profil (candidate yoki company).",
)
async def get_profile(user: CurrentUser, db: DbSession) -> ProfileOut:
    profile = await _get_own_profile(db, user)
    if isinstance(profile, CompanyProfile):
        return ProfileOut(
            user=user, company_profile=CompanyProfileOut.model_validate(profile)
        )
    return ProfileOut(
        user=user, candidate_profile=CandidateProfileOut.model_validate(profile)
    )


@router.put(
    "/update/",
    response_model=ProfileOut,
    summary="Profilni yangilash",
    description=(
        "Faqat yuborilgan maydonlar yangilanadi. Rolga tegishli bo'lmagan maydon "
        "yuborilsa 400 qaytariladi (masalan candidate `industry` yubora olmaydi)."
    ),
)
async def update_profile(
    payload: ProfileUpdate,
    user: CurrentUser,
    db: DbSession,
) -> ProfileOut:
    profile = await _get_own_profile(db, user)

    data = payload.model_dump(exclude_unset=True)
    unknown = set(data) - _editable_fields(type(profile))
    if unknown:
        raise ValidationError(
            "Sizning rolingiz uchun mavjud bo'lmagan maydonlar: "
            + ", ".join(sorted(unknown))
        )
    if data.get("website") is not None:
        data["website"] = str(data["website"])

    for field, value in data.items():
        setattr(profile, field, value)

    await db.commit()
    await db.refresh(profile)

    if isinstance(profile, CompanyProfile):
        return ProfileOut(
            user=user, company_profile=CompanyProfileOut.model_validate(profile)
        )
    return ProfileOut(
        user=user, candidate_profile=CandidateProfileOut.model_validate(profile)
    )


@router.post(
    "/upload-image/",
    response_model=ProfileOut,
    summary="Avatar / logo yuklash",
    description="Candidate uchun avatar, HR uchun kompaniya logotipi (jpg/png/webp, ≤ 2 MB).",
)
async def upload_image(
    user: CurrentUser,
    db: DbSession,
    file: Annotated[UploadFile, File(description="Rasm fayli")],
) -> ProfileOut:
    profile = await _get_own_profile(db, user)
    folder = "logos" if isinstance(profile, CompanyProfile) else "avatars"
    saved = await storage.save_image(file, folder)

    if isinstance(profile, CompanyProfile):
        storage.delete_file(profile.logo)
        profile.logo = saved.path
    else:
        storage.delete_file(profile.avatar)
        profile.avatar = saved.path

    await db.commit()
    await db.refresh(profile)

    if isinstance(profile, CompanyProfile):
        return ProfileOut(
            user=user, company_profile=CompanyProfileOut.model_validate(profile)
        )
    return ProfileOut(
        user=user, candidate_profile=CandidateProfileOut.model_validate(profile)
    )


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
