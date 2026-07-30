"""Auth biznes-mantiqi: token juftligini berish, rotatsiya va bekor qilish."""

from datetime import UTC, datetime

import jwt
from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.exceptions import UnauthorizedError
from app.core.security import create_access_token, create_refresh_token, decode_token
from app.models.user import RefreshToken, User
from app.schemas.auth import TokenPair


async def issue_tokens(db: AsyncSession, user: User) -> TokenPair:
    """Access + refresh juftligini yaratadi va refresh'ni DB ga yozadi."""
    access = create_access_token(user.id, user.role.value)
    refresh, expires_at = create_refresh_token(user.id, user.role.value)

    db.add(RefreshToken(user_id=user.id, token=refresh, expires_at=expires_at))
    await db.flush()

    return TokenPair(
        access_token=access,
        refresh_token=refresh,
        expires_in=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
    )


async def rotate_tokens(db: AsyncSession, refresh_token: str) -> TokenPair:
    """Refresh tokenni tekshiradi, eskisini bekor qilib yangi juftlik beradi."""
    try:
        payload = decode_token(refresh_token, expected_type="refresh")
    except jwt.ExpiredSignatureError as exc:
        raise UnauthorizedError("Refresh token muddati tugagan") from exc
    except jwt.PyJWTError as exc:
        raise UnauthorizedError("Refresh token yaroqsiz") from exc

    stored = await db.scalar(select(RefreshToken).where(RefreshToken.token == refresh_token))
    if stored is None:
        raise UnauthorizedError("Refresh token topilmadi")
    if stored.revoked:
        raise UnauthorizedError("Refresh token bekor qilingan")
    if stored.expires_at.replace(tzinfo=stored.expires_at.tzinfo or UTC) < datetime.now(UTC):
        raise UnauthorizedError("Refresh token muddati tugagan")

    user = await db.get(User, int(payload["sub"]))
    if user is None or user.is_blocked or not user.is_active:
        raise UnauthorizedError("Foydalanuvchi mavjud emas yoki bloklangan")

    stored.revoked = True  # rotatsiya: eski token qayta ishlatilmaydi
    tokens = await issue_tokens(db, user)
    await db.commit()
    return tokens


async def revoke_token(db: AsyncSession, refresh_token: str) -> None:
    stored = await db.scalar(select(RefreshToken).where(RefreshToken.token == refresh_token))
    if stored is not None:
        stored.revoked = True
        await db.commit()


async def revoke_all(db: AsyncSession, user_id: int) -> None:
    """Foydalanuvchining barcha sessiyalarini yopadi (parol o'zgarganda)."""
    await db.execute(
        update(RefreshToken)
        .where(RefreshToken.user_id == user_id, RefreshToken.revoked.is_(False))
        .values(revoked=True)
    )
