"""Loyihada ishlatiladigan enum turlari."""

from enum import StrEnum

from sqlalchemy import Enum as SAEnum


def pg_enum(enum_cls: type[StrEnum], name: str) -> SAEnum:
    """Enum ustunini qiymatlari (nomlari emas) bilan saqlaydigan tur."""
    return SAEnum(
        enum_cls,
        name=name,
        values_callable=lambda e: [item.value for item in e],
        native_enum=False,  # SQLite bilan ham ishlashi uchun VARCHAR + CHECK
        length=32,
    )


class Role(StrEnum):
    ADMIN = "admin"
    HR = "hr"
    CANDIDATE = "candidate"


class EmploymentType(StrEnum):
    FULL_TIME = "full_time"
    PART_TIME = "part_time"
    CONTRACT = "contract"
    INTERNSHIP = "internship"


class ApplyStatus(StrEnum):
    PENDING = "pending"
    REVIEWED = "reviewed"
    INTERVIEW = "interview"
    ACCEPTED = "accepted"
    REJECTED = "rejected"
