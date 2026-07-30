"""Notification endpointlari."""

from typing import Annotated

from fastapi import APIRouter, Query
from sqlalchemy import func, select, update

from app.api.deps import CurrentUser, DbSession, PaginationDep
from app.core.exceptions import NotFoundError
from app.models.notification import Notification
from app.schemas.common import Message, PageOut
from app.schemas.notification import NotificationOut, UnreadCountOut

router = APIRouter(prefix="/notifications", tags=["Notification"])


@router.get(
    "/",
    response_model=PageOut[NotificationOut],
    summary="Bildirishnomalarim",
)
async def list_notifications(
    user: CurrentUser,
    db: DbSession,
    pagination: PaginationDep,
    is_read: Annotated[bool | None, Query(description="O'qilgan/o'qilmagan bo'yicha filtr")] = None,
) -> PageOut[NotificationOut]:
    base = select(Notification).where(Notification.user_id == user.id)
    if is_read is not None:
        base = base.where(Notification.is_read.is_(is_read))

    total = await db.scalar(
        select(func.count()).select_from(base.with_only_columns(Notification.id).subquery())
    )
    result = await db.execute(
        base.order_by(Notification.created_at.desc())
        .offset(pagination.offset)
        .limit(pagination.limit)
    )
    items = [NotificationOut.model_validate(item) for item in result.scalars().all()]
    return PageOut.create(items, total or 0, pagination.page, pagination.page_size)


@router.get(
    "/unread-count/",
    response_model=UnreadCountOut,
    summary="O'qilmagan bildirishnomalar soni",
)
async def unread_count(user: CurrentUser, db: DbSession) -> UnreadCountOut:
    total = await db.scalar(
        select(func.count(Notification.id)).where(
            Notification.user_id == user.id, Notification.is_read.is_(False)
        )
    )
    return UnreadCountOut(unread=total or 0)


@router.patch(
    "/{notification_id}/read/",
    response_model=NotificationOut,
    summary="Bildirishnomani o'qilgan deb belgilash",
)
async def mark_read(
    notification_id: int, user: CurrentUser, db: DbSession
) -> NotificationOut:
    notification = await db.scalar(
        select(Notification).where(
            Notification.id == notification_id, Notification.user_id == user.id
        )
    )
    if notification is None:
        raise NotFoundError("Bildirishnoma topilmadi")

    notification.is_read = True
    await db.commit()
    await db.refresh(notification)
    return NotificationOut.model_validate(notification)


@router.patch(
    "/read-all/",
    response_model=Message,
    summary="Barchasini o'qilgan deb belgilash",
)
async def mark_all_read(user: CurrentUser, db: DbSession) -> Message:
    result = await db.execute(
        update(Notification)
        .where(Notification.user_id == user.id, Notification.is_read.is_(False))
        .values(is_read=True)
    )
    await db.commit()
    return Message(detail=f"{result.rowcount or 0} ta bildirishnoma o'qilgan deb belgilandi")
