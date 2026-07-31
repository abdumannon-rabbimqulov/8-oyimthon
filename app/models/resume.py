"""Resume modeli."""

from __future__ import annotations

from typing import TYPE_CHECKING

from sqlalchemy import ForeignKey, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin

if TYPE_CHECKING:
    from app.models.apply import Apply
    from app.models.user import User


class Resume(Base, TimestampMixin):
    __tablename__ = "resumes"

    id: Mapped[int] = mapped_column(primary_key=True)
    candidate_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )

    title: Mapped[str] = mapped_column(String(150), nullable=False)
    summary: Mapped[str | None] = mapped_column(Text)
    education: Mapped[str | None] = mapped_column(Text)
    experience: Mapped[str | None] = mapped_column(Text)
    # Ko'nikmalar vergul bilan ajratilgan matn sifatida saqlanadi: "python, sql".
    skills: Mapped[str | None] = mapped_column(Text)
    # PDF fayl (ixtiyoriy — resume avval matn sifatida yaratiladi, keyin fayl yuklanadi).
    file_path: Mapped[str | None] = mapped_column(String(255))

    candidate: Mapped[User] = relationship(back_populates="resumes")
    applies: Mapped[list[Apply]] = relationship(back_populates="resume")
