"""Admin panel schema'lari."""

from pydantic import BaseModel, Field

from app.models.enums import Role


class StatsOut(BaseModel):
    """Platforma umumiy statistikasi."""

    total_users: int
    candidates: int
    hr_users: int
    admins: int
    blocked_users: int
    companies: int
    resumes: int
    total_vacancies: int
    active_vacancies: int
    total_applies: int
    applies_by_status: dict[str, int]


class RoleUpdate(BaseModel):
    role: Role = Field(examples=[Role.HR])


class BlockUpdate(BaseModel):
    is_blocked: bool = Field(
        examples=[True], description="`true` — hisob bloklanadi (`is_active=false`)"
    )
