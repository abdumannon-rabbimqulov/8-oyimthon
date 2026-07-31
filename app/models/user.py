"""User modeli."""

from __future__ import annotations

from typing import TYPE_CHECKING

from sqlalchemy import Boolean, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin
from app.models.enums import Role, pg_enum

if TYPE_CHECKING:
    from app.models.apply import Apply
    from app.models.profile import CompanyProfile
    from app.models.resume import Resume


class User(Base, TimestampMixin):
    """Platformaning barcha foydalanuvchilari (admin, hr, candidate)."""

    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True)
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True, nullable=False)
    full_name: Mapped[str] = mapped_column(String(150), nullable=False)
    hashed_password: Mapped[str] = mapped_column(String(255), nullable=False)
    role: Mapped[Role] = mapped_column(
        pg_enum(Role, "role_enum"), default=Role.CANDIDATE, nullable=False, index=True
    )
    phone: Mapped[str | None] = mapped_column(String(32))
    city: Mapped[str | None] = mapped_column(String(80))
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    company_profile: Mapped[CompanyProfile | None] = relationship(
        back_populates="user", cascade="all, delete-orphan", uselist=False, lazy="selectin"
    )
    resumes: Mapped[list[Resume]] = relationship(
        back_populates="candidate", cascade="all, delete-orphan"
    )
    applies: Mapped[list[Apply]] = relationship(
        back_populates="candidate", cascade="all, delete-orphan"
    )

    @property
    def is_admin(self) -> bool:
        return self.role == Role.ADMIN

    def __repr__(self) -> str:  # pragma: no cover - faqat debug uchun
        return f"<User {self.id} {self.email} ({self.role})>"
