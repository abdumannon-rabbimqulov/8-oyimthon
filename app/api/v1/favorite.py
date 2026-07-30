"""Favorite (sevimli vakansiyalar) endpointlari."""

from fastapi import APIRouter, status
from sqlalchemy import func, select
from sqlalchemy.orm import selectinload

from app.api.deps import CurrentUser, DbSession, PaginationDep
from app.core.exceptions import ConflictError, NotFoundError
from app.models.favorite import Favorite
from app.models.vacancy import Vacancy
from app.schemas.common import Message, PageOut
from app.schemas.favorite import FavoriteOut
from app.services import vacancy_service

router = APIRouter(prefix="/favorites", tags=["Favorite"])


@router.get("/", response_model=PageOut[FavoriteOut], summary="Sevimli vakansiyalarim")
async def list_favorites(
    user: CurrentUser, db: DbSession, pagination: PaginationDep
) -> PageOut[FavoriteOut]:
    base = select(Favorite).where(Favorite.user_id == user.id)
    total = await db.scalar(
        select(func.count()).select_from(base.with_only_columns(Favorite.id).subquery())
    )
    result = await db.execute(
        base.options(selectinload(Favorite.vacancy).selectinload(Vacancy.company))
        .order_by(Favorite.created_at.desc())
        .offset(pagination.offset)
        .limit(pagination.limit)
    )
    items = [FavoriteOut.model_validate(item) for item in result.scalars().all()]
    return PageOut.create(items, total or 0, pagination.page, pagination.page_size)


@router.post(
    "/{vacancy_id}/",
    response_model=FavoriteOut,
    status_code=status.HTTP_201_CREATED,
    summary="Sevimlilarga qo'shish",
)
async def add_favorite(vacancy_id: int, user: CurrentUser, db: DbSession) -> FavoriteOut:
    await vacancy_service.get_vacancy_or_404(db, vacancy_id)

    exists = await db.scalar(
        select(Favorite).where(
            Favorite.user_id == user.id, Favorite.vacancy_id == vacancy_id
        )
    )
    if exists is not None:
        raise ConflictError("Bu vakansiya allaqachon sevimlilarda")

    favorite = Favorite(user_id=user.id, vacancy_id=vacancy_id)
    db.add(favorite)
    await db.commit()

    created = await db.scalar(
        select(Favorite)
        .where(Favorite.id == favorite.id)
        .options(selectinload(Favorite.vacancy).selectinload(Vacancy.company))
    )
    return FavoriteOut.model_validate(created)


@router.delete(
    "/{vacancy_id}/",
    response_model=Message,
    summary="Sevimlilardan olib tashlash",
)
async def remove_favorite(vacancy_id: int, user: CurrentUser, db: DbSession) -> Message:
    favorite = await db.scalar(
        select(Favorite).where(
            Favorite.user_id == user.id, Favorite.vacancy_id == vacancy_id
        )
    )
    if favorite is None:
        raise NotFoundError("Bu vakansiya sevimlilarda yo'q")

    await db.delete(favorite)
    await db.commit()
    return Message(detail="Sevimlilardan olib tashlandi")
