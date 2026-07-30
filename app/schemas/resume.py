"""Resume schema'lari."""

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, field_validator


class ResumeCreate(BaseModel):
    title: str = Field(min_length=3, max_length=150, examples=["Python Backend Developer"])
    summary: str | None = Field(default=None, examples=["3 yillik tajriba, FastAPI/Django"])
    education: str | None = None
    experience: str | None = None
    skills: list[str] = Field(default_factory=list, examples=[["python", "postgresql"]])
    is_primary: bool = False

    @field_validator("skills")
    @classmethod
    def _clean_skills(cls, value: list[str]) -> list[str]:
        return sorted({item.strip().lower() for item in value if item.strip()})


class ResumeUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=3, max_length=150)
    summary: str | None = None
    education: str | None = None
    experience: str | None = None
    skills: list[str] | None = None
    is_primary: bool | None = None

    @field_validator("skills")
    @classmethod
    def _clean_skills(cls, value: list[str] | None) -> list[str] | None:
        if value is None:
            return None
        return sorted({item.strip().lower() for item in value if item.strip()})


class ResumeOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    candidate_id: int
    title: str
    summary: str | None
    education: str | None
    experience: str | None
    skills: list[str]
    is_primary: bool
    file_name: str | None
    file_size: int | None
    file_url: str | None = Field(
        default=None, description="Yuklangan PDF ga havola (mavjud bo'lsa)"
    )
    created_at: datetime
    updated_at: datetime


class ResumeShortOut(BaseModel):
    """Apply ichida ko'rsatiladigan qisqa resume."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    title: str
    file_name: str | None
