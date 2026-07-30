"""Umumiy FastAPI dependency'lari: autentifikatsiya, rollar, sahifalash."""

from collections.abc import Callable
from dataclasses import dataclass
from typing import Annotated

import jwt
from fastapi import Depends, Query
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import PermissionDeniedError, UnauthorizedError
from app.core.security import decode_token
from app.db.session import get_db
from app.models.enums import Role
from app.models.user import User

bearer_scheme = HTTPBearer(auto_error=False, description="JWT access token")

DbSession = Annotated[AsyncSession, Depends(get_db)]


async def get_current_user(
    db: DbSession,
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer_scheme)],
) -> User:
    """Access token orqali joriy foydalanuvchini qaytaradi."""
    if credentials is None:
        raise UnauthorizedError("Access token yuborilmadi")

    try:
        payload = decode_token(credentials.credentials, expected_type="access")
    except jwt.ExpiredSignatureError as exc:
        raise UnauthorizedError("Token muddati tugagan") from exc
    except jwt.PyJWTError as exc:
        raise UnauthorizedError("Token yaroqsiz") from exc

    user = await db.get(User, int(payload["sub"]))
    if user is None:
        raise UnauthorizedError("Foydalanuvchi topilmadi")
    if user.is_blocked:
        raise PermissionDeniedError("Hisobingiz bloklangan")
    if not user.is_active:
        raise PermissionDeniedError("Hisobingiz faol emas")
    return user


CurrentUser = Annotated[User, Depends(get_current_user)]


async def get_optional_user(
    db: DbSession,
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer_scheme)],
) -> User | None:
    """Ochiq endpointlarda: token bo'lsa foydalanuvchi, bo'lmasa None."""
    if credentials is None:
        return None
    try:
        return await get_current_user(db, credentials)
    except (UnauthorizedError, PermissionDeniedError):
        return None


OptionalUser = Annotated[User | None, Depends(get_optional_user)]


def require_roles(*roles: Role) -> Callable[[User], User]:
    """Berilgan rollardan biri talab qilinadigan dependency yaratadi.

    Admin har doim ruxsatga ega.
    """

    allowed = set(roles) | {Role.ADMIN}

    def dependency(user: CurrentUser) -> User:
        if user.role not in allowed:
            names = ", ".join(sorted(role.value for role in roles))
            raise PermissionDeniedError(f"Bu amal faqat {names} roli uchun mavjud")
        return user

    return dependency


CurrentCandidate = Annotated[User, Depends(require_roles(Role.CANDIDATE))]
CurrentHR = Annotated[User, Depends(require_roles(Role.HR))]
CurrentAdmin = Annotated[User, Depends(require_roles(Role.ADMIN))]


@dataclass(slots=True)
class Pagination:
    page: int
    page_size: int

    @property
    def offset(self) -> int:
        return (self.page - 1) * self.page_size

    @property
    def limit(self) -> int:
        return self.page_size


def pagination_params(
    page: Annotated[int, Query(ge=1, description="Sahifa raqami")] = 1,
    page_size: Annotated[int, Query(ge=1, le=100, description="Sahifadagi yozuvlar soni")] = 10,
) -> Pagination:
    return Pagination(page=page, page_size=page_size)


PaginationDep = Annotated[Pagination, Depends(pagination_params)]
