"""Resume schema'lari."""

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class ResumeCreate(BaseModel):
    title: str = Field(min_length=3, max_length=150, examples=["Python Backend Developer"])
    summary: str | None = Field(default=None, examples=["3 yillik tajriba, FastAPI/Django"])
    education: str | None = None
    experience: str | None = None
    skills: str | None = Field(
        default=None,
        max_length=500,
        description="Vergul bilan ajratilgan ko'nikmalar",
        examples=["python, postgresql"],
    )


class ResumeUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=3, max_length=150)
    summary: str | None = None
    education: str | None = None
    experience: str | None = None
    skills: str | None = Field(default=None, max_length=500)


class ResumeOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    candidate_id: int
    title: str
    summary: str | None
    education: str | None
    experience: str | None
    skills: str | None
    file_url: str | None = Field(
        default=None, description="Yuklangan PDF ga havola (mavjud bo'lsa)"
    )
    created_at: datetime


class ResumeShortOut(BaseModel):
    """Apply ichida ko'rsatiladigan qisqa resume."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    title: str
