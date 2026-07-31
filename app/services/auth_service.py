"""Auth biznes-mantiqi: token juftligini berish va yangilash."""

import jwt
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.exceptions import UnauthorizedError
from app.core.security import create_access_token, create_refresh_token, decode_token
from app.models.user import User
from app.schemas.auth import TokenPair


def issue_tokens(user: User) -> TokenPair:
    """Foydalanuvchi uchun access + refresh juftligini yaratadi."""
    return TokenPair(
        access_token=create_access_token(user.id, user.role.value),
        refresh_token=create_refresh_token(user.id, user.role.value),
        expires_in=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
    )


async def rotate_tokens(db: AsyncSession, refresh_token: str) -> TokenPair:
    """Refresh tokenni tekshirib, yangi juftlik qaytaradi."""
    try:
        payload = decode_token(refresh_token, expected_type="refresh")
    except jwt.ExpiredSignatureError as exc:
        raise UnauthorizedError("Refresh token muddati tugagan") from exc
    except jwt.PyJWTError as exc:
        raise UnauthorizedError("Refresh token yaroqsiz") from exc

    user = await db.get(User, int(payload["sub"]))
    if user is None or not user.is_active:
        raise UnauthorizedError("Foydalanuvchi mavjud emas yoki bloklangan")

    return issue_tokens(user)
