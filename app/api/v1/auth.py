"""Auth endpointlari."""

from fastapi import APIRouter, status
from sqlalchemy import select

from app.api.deps import CurrentUser, DbSession
from app.core.exceptions import ConflictError, ValidationError
from app.core.security import hash_password, verify_password
from app.models.enums import Role
from app.models.profile import CompanyProfile
from app.models.user import User
from app.schemas.auth import (
    ChangePasswordIn,
    LoginIn,
    RefreshIn,
    RegisterIn,
    TokenPair,
    UserOut,
)
from app.schemas.common import Message
from app.services import auth_service

router = APIRouter(prefix="/auth", tags=["Auth"])


@router.post(
    "/register/",
    response_model=UserOut,
    status_code=status.HTTP_201_CREATED,
    summary="Ro'yxatdan o'tish",
    description=(
        "Yangi foydalanuvchi yaratadi. `hr` roli uchun `company_name` majburiy — "
        "unga mos kompaniya profili avtomatik ochiladi."
    ),
)
async def register(payload: RegisterIn, db: DbSession) -> User:
    exists = await db.scalar(select(User).where(User.email == payload.email.lower()))
    if exists is not None:
        raise ConflictError("Bu email allaqachon ro'yxatdan o'tgan")

    if payload.role == Role.HR and not payload.company_name:
        raise ValidationError("HR roli uchun `company_name` majburiy")

    user = User(
        email=payload.email.lower(),
        full_name=payload.full_name.strip(),
        hashed_password=hash_password(payload.password),
        role=payload.role,
    )
    db.add(user)
    await db.flush()

    if payload.role == Role.HR:
        db.add(CompanyProfile(user_id=user.id, name=payload.company_name))

    await db.commit()
    await db.refresh(user)
    return user


@router.post(
    "/login/",
    response_model=TokenPair,
    summary="Tizimga kirish",
    description="Email va parol orqali access + refresh token juftligini oladi.",
)
async def login(payload: LoginIn, db: DbSession) -> TokenPair:
    user = await db.scalar(select(User).where(User.email == payload.email.lower()))
    if user is None or not verify_password(payload.password, user.hashed_password):
        # Qaysi maydon xato ekanini oshkor qilmaymiz.
        raise ValidationError("Email yoki parol noto'g'ri")
    if not user.is_active:
        raise ValidationError("Hisobingiz bloklangan")

    return auth_service.issue_tokens(user)


@router.post(
    "/refresh/",
    response_model=TokenPair,
    summary="Tokenni yangilash",
    description="Refresh token orqali yangi access + refresh juftligini oladi.",
)
async def refresh(payload: RefreshIn, db: DbSession) -> TokenPair:
    return await auth_service.rotate_tokens(db, payload.refresh_token)


@router.post(
    "/change-password/",
    response_model=Message,
    summary="Parolni o'zgartirish",
)
async def change_password(
    payload: ChangePasswordIn, user: CurrentUser, db: DbSession
) -> Message:
    if not verify_password(payload.old_password, user.hashed_password):
        raise ValidationError("Joriy parol noto'g'ri")
    if payload.old_password == payload.new_password:
        raise ValidationError("Yangi parol eskisidan farq qilishi kerak")

    user.hashed_password = hash_password(payload.new_password)
    await db.commit()
    return Message(detail="Parol o'zgartirildi")


@router.get(
    "/me/",
    response_model=UserOut,
    summary="Joriy foydalanuvchi",
)
async def me(user: CurrentUser) -> User:
    return user
