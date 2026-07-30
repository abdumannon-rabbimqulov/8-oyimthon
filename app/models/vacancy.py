"""Vacancy modeli."""

from __future__ import annotations

from datetime import date
from typing import TYPE_CHECKING, Any

from sqlalchemy import Boolean, Date, ForeignKey, Index, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin
from app.models.enums import EmploymentType, ExperienceLevel, WorkMode, pg_enum
from app.models.types import JSONList

if TYPE_CHECKING:
    from app.models.apply import Apply
    from app.models.favorite import Favorite
    from app.models.profile import CompanyProfile


class Vacancy(Base, TimestampMixin):
    __tablename__ = "vacancies"
    __table_args__ = (
        Index("ix_vacancies_active_created", "is_active", "created_at"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    company_id: Mapped[int] = mapped_column(
        ForeignKey("company_profiles.id", ondelete="CASCADE"), nullable=False, index=True
    )

    title: Mapped[str] = mapped_column(String(200), nullable=False, index=True)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    requirements: Mapped[str | None] = mapped_column(Text)
    responsibilities: Mapped[str | None] = mapped_column(Text)

    employment_type: Mapped[EmploymentType] = mapped_column(
        pg_enum(EmploymentType, "employment_type_enum"),
        default=EmploymentType.FULL_TIME,
        nullable=False,
        index=True,
    )
    work_mode: Mapped[WorkMode] = mapped_column(
        pg_enum(WorkMode, "work_mode_enum"),
        default=WorkMode.ONSITE,
        nullable=False,
        index=True,
    )
    experience_level: Mapped[ExperienceLevel] = mapped_column(
        pg_enum(ExperienceLevel, "experience_level_enum"),
        default=ExperienceLevel.JUNIOR,
        nullable=False,
        index=True,
    )

    salary_min: Mapped[int | None] = mapped_column(Integer)
    salary_max: Mapped[int | None] = mapped_column(Integer)
    currency: Mapped[str] = mapped_column(String(10), default="UZS", nullable=False)

    country: Mapped[str | None] = mapped_column(String(80), index=True)
    city: Mapped[str | None] = mapped_column(String(80), index=True)
    skills: Mapped[list[Any]] = mapped_column(JSONList, default=list, nullable=False)

    deadline: Mapped[date | None] = mapped_column(Date, index=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False, index=True)
    views_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)

    company: Mapped[CompanyProfile] = relationship(back_populates="vacancies", lazy="selectin")
    applies: Mapped[list[Apply]] = relationship(
        back_populates="vacancy", cascade="all, delete-orphan"
    )
    favorites: Mapped[list[Favorite]] = relationship(
        back_populates="vacancy", cascade="all, delete-orphan"
    )

    @property
    def is_expired(self) -> bool:
        return self.deadline is not None and self.deadline < date.today()

    @property
    def is_open(self) -> bool:
        """Apply qilish mumkinmi."""
        return self.is_active and not self.is_expired
