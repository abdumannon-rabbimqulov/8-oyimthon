"""Apply schema'lari."""

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

from app.models.enums import ApplyStatus
from app.schemas.auth import UserOut
from app.schemas.resume import ResumeShortOut
from app.schemas.vacancy import VacancyShortOut


class ApplyCreate(BaseModel):
    resume_id: int | None = Field(
        default=None,
        description="Ixtiyoriy. Berilmasa, candidate'ning oxirgi resume'si biriktiriladi.",
    )
    cover_letter: str | None = Field(
        default=None, max_length=5000, examples=["Ushbu lavozimga qiziqaman, chunki..."]
    )


class ApplyStatusUpdate(BaseModel):
    status: ApplyStatus = Field(examples=[ApplyStatus.REVIEWED])


class ApplyOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    vacancy: VacancyShortOut
    candidate: UserOut
    resume: ResumeShortOut | None
    cover_letter: str | None
    status: ApplyStatus
    created_at: datetime
