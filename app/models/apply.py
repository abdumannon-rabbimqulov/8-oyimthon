"""Apply (vakansiyaga ariza) modeli."""

from __future__ import annotations

from typing import TYPE_CHECKING

from sqlalchemy import ForeignKey, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin
from app.models.enums import ApplyStatus, pg_enum

if TYPE_CHECKING:
    from app.models.resume import Resume
    from app.models.user import User
    from app.models.vacancy import Vacancy


class Apply(Base, TimestampMixin):
    __tablename__ = "applies"
    __table_args__ = (
        # Bitta candidate bitta vakansiyaga faqat bir marta apply qila oladi.
        UniqueConstraint("vacancy_id", "candidate_id", name="uq_apply_vacancy_candidate"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    vacancy_id: Mapped[int] = mapped_column(
        ForeignKey("vacancies.id", ondelete="CASCADE"), nullable=False, index=True
    )
    candidate_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    resume_id: Mapped[int | None] = mapped_column(
        ForeignKey("resumes.id", ondelete="SET NULL"), index=True
    )

    cover_letter: Mapped[str | None] = mapped_column(Text)
    status: Mapped[ApplyStatus] = mapped_column(
        pg_enum(ApplyStatus, "apply_status_enum"),
        default=ApplyStatus.PENDING,
        nullable=False,
        index=True,
    )
    hr_note: Mapped[str | None] = mapped_column(Text)

    vacancy: Mapped[Vacancy] = relationship(back_populates="applies", lazy="selectin")
    candidate: Mapped[User] = relationship(back_populates="applies", lazy="selectin")
    resume: Mapped[Resume | None] = relationship(back_populates="applies", lazy="selectin")
