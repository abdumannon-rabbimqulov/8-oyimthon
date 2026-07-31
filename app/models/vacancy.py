"""Vacancy modeli."""

from __future__ import annotations

from datetime import date
from typing import TYPE_CHECKING

from sqlalchemy import Boolean, Date, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin
from app.models.enums import EmploymentType, pg_enum

if TYPE_CHECKING:
    from app.models.apply import Apply
    from app.models.profile import CompanyProfile


class Vacancy(Base, TimestampMixin):
    __tablename__ = "vacancies"

    id: Mapped[int] = mapped_column(primary_key=True)
    company_id: Mapped[int] = mapped_column(
        ForeignKey("company_profiles.id", ondelete="CASCADE"), nullable=False, index=True
    )

    title: Mapped[str] = mapped_column(String(200), nullable=False, index=True)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    requirements: Mapped[str | None] = mapped_column(Text)
    employment_type: Mapped[EmploymentType] = mapped_column(
        pg_enum(EmploymentType, "employment_type_enum"),
        default=EmploymentType.FULL_TIME,
        nullable=False,
        index=True,
    )
    salary_min: Mapped[int | None] = mapped_column(Integer)
    salary_max: Mapped[int | None] = mapped_column(Integer)
    city: Mapped[str | None] = mapped_column(String(80), index=True)
    deadline: Mapped[date | None] = mapped_column(Date)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False, index=True)

    company: Mapped[CompanyProfile] = relationship(back_populates="vacancies", lazy="selectin")
    applies: Mapped[list[Apply]] = relationship(
        back_populates="vacancy", cascade="all, delete-orphan"
    )

    @property
    def is_expired(self) -> bool:
        return self.deadline is not None and self.deadline < date.today()

    @property
    def is_open(self) -> bool:
        """Apply qilish mumkinmi."""
        return self.is_active and not self.is_expired
