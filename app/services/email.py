"""Email yuborishni Celery navbatiga qo'yish."""

import logging

from app.core.config import settings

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
