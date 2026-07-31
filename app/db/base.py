"""Barcha modellar uchun umumiy asos."""

from datetime import datetime

from sqlalchemy import DateTime, func
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    """Deklarativ asos — Alembic metadata shu yerdan oladi."""


class TimestampMixin:
    """Yozuv yaratilgan vaqt ustuni."""

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
