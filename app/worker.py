"""Celery ilovasi va fon vazifalari.

Ishga tushirish:
    celery -A app.worker.celery_app worker --loglevel=info
"""

import logging
import smtplib
from email.message import EmailMessage

from celery import Celery

from app.core.config import settings

logger = logging.getLogger(__name__)

celery_app = Celery(
    "jobify",
    broker=settings.broker_url,
    backend=settings.result_backend,
)

celery_app.conf.update(
    task_serializer="json",
    result_serializer="json",
    accept_content=["json"],
    timezone="Asia/Tashkent",
    enable_utc=True,
    task_track_started=True,
    task_time_limit=120,
    broker_connection_retry_on_startup=True,
    # Broker ishlamay qolsa API so'rovi kutib qolmasligi uchun.
    task_publish_retry=False,
    broker_transport_options={"socket_timeout": 3, "socket_connect_timeout": 3},
)


@celery_app.task(name="jobify.send_email", bind=True, max_retries=3, default_retry_delay=30)
def send_email_task(self, to: str, subject: str, body: str) -> str:
    """Email yuboradi. SMTP o'chirilgan bo'lsa faqat logga yozadi."""
    if not settings.EMAILS_ENABLED or not settings.SMTP_USER:
        logger.info("[EMAIL o'chirilgan] to=%s subject=%s", to, subject)
        return "skipped"

    message = EmailMessage()
    message["From"] = settings.EMAIL_FROM
    message["To"] = to
    message["Subject"] = subject
    message.set_content(body)

    try:
        with smtplib.SMTP(settings.SMTP_HOST, settings.SMTP_PORT, timeout=30) as server:
            server.starttls()
            server.login(settings.SMTP_USER, settings.SMTP_PASSWORD)
            server.send_message(message)
    except Exception as exc:  # pragma: no cover - tarmoqqa bog'liq
        logger.warning("Email yuborilmadi (%s): %s", to, exc)
        raise self.retry(exc=exc) from exc

    logger.info("Email yuborildi: %s", to)
    return "sent"


@celery_app.task(name="jobify.cleanup_expired_tokens")
def cleanup_expired_tokens() -> int:
    """Muddati o'tgan refresh tokenlarni tozalaydi (periodic task sifatida ishlatiladi)."""
    from datetime import UTC, datetime

    from sqlalchemy import create_engine, delete
    from sqlalchemy.orm import Session

    from app.models.user import RefreshToken

    engine = create_engine(settings.sqlalchemy_sync_url)
    with Session(engine) as session:
        result = session.execute(
            delete(RefreshToken).where(RefreshToken.expires_at < datetime.now(UTC))
        )
        session.commit()
    engine.dispose()
    return result.rowcount or 0
