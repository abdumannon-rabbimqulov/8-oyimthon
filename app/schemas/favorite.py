"""Favorite schema'lari."""

from datetime import datetime

from pydantic import BaseModel, ConfigDict

from app.schemas.vacancy import VacancyShortOut


class FavoriteOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    vacancy: VacancyShortOut
    created_at: datetime
