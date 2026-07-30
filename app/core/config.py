"""Ilova sozlamalari — barcha qiymatlar `.env` fayldan o'qiladi."""

from functools import lru_cache
from pathlib import Path
from typing import Annotated

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, NoDecode, SettingsConfigDict

BASE_DIR = Path(__file__).resolve().parent.parent.parent


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=BASE_DIR / ".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # --- Umumiy ---
    PROJECT_NAME: str = "Jobify API"
    VERSION: str = "1.0.0"
    DEBUG: bool = True
    API_PREFIX: str = "/api"

    # --- Ma'lumotlar bazasi ---
    POSTGRES_USER: str = "jobify"
    POSTGRES_PASSWORD: str = "jobify"
    POSTGRES_DB: str = "jobify"
    POSTGRES_HOST: str = "localhost"
    POSTGRES_PORT: int = 5432
    # To'liq DSN berilsa (masalan deploy paytida) — yuqoridagilar e'tiborsiz qoldiriladi.
    DATABASE_URL: str | None = None

    # --- Xavfsizlik ---
    SECRET_KEY: str = "change-me-in-production"
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7

    # --- CORS ---
    # NoDecode: `.env` dagi qiymat JSON sifatida emas, quyidagi validator orqali o'qiladi.
    CORS_ORIGINS: Annotated[list[str], NoDecode] = Field(default_factory=lambda: ["*"])

    # --- Fayllar ---
    MEDIA_ROOT: Path = BASE_DIR / "media"
    MEDIA_URL: str = "/media"
    MAX_UPLOAD_SIZE: int = 5 * 1024 * 1024  # 5 MB

    # --- Redis / Celery ---
    REDIS_URL: str = "redis://localhost:6379/0"
    CELERY_BROKER_URL: str | None = None
    CELERY_RESULT_BACKEND: str | None = None
    CACHE_TTL: int = 60  # sekund

    # --- Email (SMTP) ---
    EMAILS_ENABLED: bool = False
    SMTP_HOST: str = "smtp.gmail.com"
    SMTP_PORT: int = 587
    SMTP_USER: str = ""
    SMTP_PASSWORD: str = ""
    EMAIL_FROM: str = "no-reply@jobify.uz"

    @field_validator("CORS_ORIGINS", mode="before")
    @classmethod
    def _split_origins(cls, value: object) -> object:
        """`.env` da vergul bilan ajratilgan qatorni ro'yxatga aylantiradi."""
        if isinstance(value, str) and not value.startswith("["):
            return [item.strip() for item in value.split(",") if item.strip()]
        return value

    @property
    def sqlalchemy_url(self) -> str:
        """Async (asyncpg) drayveri uchun DSN."""
        if self.DATABASE_URL:
            return self.DATABASE_URL.replace("postgresql://", "postgresql+asyncpg://")
        return (
            f"postgresql+asyncpg://{self.POSTGRES_USER}:{self.POSTGRES_PASSWORD}"
            f"@{self.POSTGRES_HOST}:{self.POSTGRES_PORT}/{self.POSTGRES_DB}"
        )

    @property
    def sqlalchemy_sync_url(self) -> str:
        """Alembic va sinxron skriptlar uchun DSN."""
        return self.sqlalchemy_url.replace("+asyncpg", "")

    @property
    def broker_url(self) -> str:
        return self.CELERY_BROKER_URL or self.REDIS_URL

    @property
    def result_backend(self) -> str:
        return self.CELERY_RESULT_BACKEND or self.REDIS_URL


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
settings.MEDIA_ROOT.mkdir(parents=True, exist_ok=True)
