"""Parol hashlash va JWT tokenlar bilan ishlash."""

import uuid
from datetime import UTC, datetime, timedelta
from typing import Any, Literal

import bcrypt
import jwt

from app.core.config import settings

TokenType = Literal["access", "refresh"]

# bcrypt parolning faqat dastlabki 72 baytini hisobga oladi.
BCRYPT_MAX_BYTES = 72


def hash_password(password: str) -> str:
    """Parolni bcrypt bilan hashlaydi."""
    payload = password.encode("utf-8")[:BCRYPT_MAX_BYTES]
    return bcrypt.hashpw(payload, bcrypt.gensalt()).decode("utf-8")


def verify_password(password: str, hashed: str) -> bool:
    """Parol hashga mos kelishini tekshiradi."""
    try:
        return bcrypt.checkpw(
            password.encode("utf-8")[:BCRYPT_MAX_BYTES], hashed.encode("utf-8")
        )
    except ValueError:
        # Buzilgan yoki noto'g'ri formatdagi hash
        return False


def _create_token(
    subject: str | int,
    token_type: TokenType,
    expires_delta: timedelta,
    extra: dict[str, Any] | None = None,
) -> str:
    now = datetime.now(UTC)
    payload: dict[str, Any] = {
        "sub": str(subject),
        "type": token_type,
        "iat": now,
        "exp": now + expires_delta,
        "jti": uuid.uuid4().hex,
    }
    if extra:
        payload.update(extra)
    return jwt.encode(payload, settings.SECRET_KEY, algorithm=settings.JWT_ALGORITHM)


def create_access_token(user_id: int, role: str) -> str:
    return _create_token(
        user_id,
        "access",
        timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES),
        {"role": role},
    )


def create_refresh_token(user_id: int, role: str) -> tuple[str, datetime]:
    """Refresh token va uning tugash vaqtini qaytaradi (DB ga yozish uchun)."""
    expires_delta = timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS)
    token = _create_token(user_id, "refresh", expires_delta, {"role": role})
    return token, datetime.now(UTC) + expires_delta


def decode_token(token: str, expected_type: TokenType | None = None) -> dict[str, Any]:
    """Tokenni dekod qiladi. Yaroqsiz bo'lsa `jwt.PyJWTError` ko'taradi."""
    payload = jwt.decode(token, settings.SECRET_KEY, algorithms=[settings.JWT_ALGORITHM])
    if expected_type and payload.get("type") != expected_type:
        raise jwt.InvalidTokenError(f"'{expected_type}' turidagi token kutilgan edi")
    return payload
