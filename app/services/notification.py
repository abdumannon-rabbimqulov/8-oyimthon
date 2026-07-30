"""Notification yaratish va email yuborishni navbatga qo'yish."""

import logging

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.models.enums import NotificationType
from app.models.notification import Notification
from app.models.user import User

logger = logging.getLogger(__name__)


def queue_email(to: str, subject: str, body: str) -> None:
    """Email yuborishni Celery navbatiga qo'yadi.

    `EMAILS_ENABLED=False` bo'lsa brokerga umuman murojaat qilinmaydi — shu sababli
    Redis'siz muhitda (lokal ishga tushirish, testlar) ilova sekinlashmaydi.
    """
    if not settings.EMAILS_ENABLED:
        logger.info("[EMAIL o'chirilgan] to=%s subject=%s", to, subject)
        return

    try:
        from app.worker import send_email_task

        send_email_task.delay(to, subject, body)
    except Exception as exc:  # pragma: no cover - brokerga bog'liq
        logger.warning("Email navbatga qo'yilmadi (%s): %s", to, exc)


async def notify(
    db: AsyncSession,
    user: User,
    *,
    title: str,
    message: str,
    type_: NotificationType = NotificationType.SYSTEM,
    link: str | None = None,
    send_email: bool = True,
) -> Notification:
    """DB ga notification yozadi va (ixtiyoriy) email jo'natadi.

    `commit` chaqiruvchi tomonda bajariladi.
    """
    notification = Notification(
        user_id=user.id,
        title=title,
        message=message,
        type=type_,
        link=link,
    )
    db.add(notification)
    await db.flush()

    if send_email:
        queue_email(user.email, title, message)

    return notification
