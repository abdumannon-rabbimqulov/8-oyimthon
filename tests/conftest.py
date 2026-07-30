"""Test fixture'lari — SQLite (aiosqlite) ustida ishlaydigan izolyatsiyalangan API."""

import asyncio
from collections.abc import AsyncGenerator

import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.core.config import settings
from app.db.base import Base
from app.db.session import get_db
from app.main import app
from app.models import User  # noqa: F401 — barcha modellar ro'yxatga olinsin

TEST_DATABASE_URL = "sqlite+aiosqlite:///:memory:"


@pytest.fixture(autouse=True)
def temp_media(tmp_path, monkeypatch):
    """Testlarda yuklangan fayllar loyihaning `media/` papkasiga tushmasin."""
    monkeypatch.setattr(settings, "MEDIA_ROOT", tmp_path / "media")
    (tmp_path / "media").mkdir()


@pytest.fixture(scope="session")
def event_loop():
    loop = asyncio.new_event_loop()
    yield loop
    loop.close()


@pytest_asyncio.fixture
async def db_session() -> AsyncGenerator[AsyncSession, None]:
    engine = create_async_engine(TEST_DATABASE_URL, connect_args={"check_same_thread": False})
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    session_factory = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)
    async with session_factory() as session:
        yield session

    await engine.dispose()


@pytest_asyncio.fixture
async def client(db_session: AsyncSession) -> AsyncGenerator[AsyncClient, None]:
    async def override_get_db() -> AsyncGenerator[AsyncSession, None]:
        yield db_session

    app.dependency_overrides[get_db] = override_get_db
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac
    app.dependency_overrides.clear()


async def register_and_login(
    client: AsyncClient,
    email: str,
    role: str = "candidate",
    company_name: str | None = None,
) -> dict[str, str]:
    """Foydalanuvchi yaratadi va Authorization header qaytaradi."""
    payload = {
        "email": email,
        "full_name": "Test Foydalanuvchi",
        "password": "Parol123",
        "role": role,
    }
    if company_name:
        payload["company_name"] = company_name

    response = await client.post("/api/auth/register/", json=payload)
    assert response.status_code == 201, response.text

    response = await client.post(
        "/api/auth/login/", json={"email": email, "password": "Parol123"}
    )
    assert response.status_code == 200, response.text
    return {"Authorization": f"Bearer {response.json()['access_token']}"}


@pytest_asyncio.fixture
async def candidate_headers(client: AsyncClient) -> dict[str, str]:
    return await register_and_login(client, "candidate@test.uz", "candidate")


@pytest_asyncio.fixture
async def hr_headers(client: AsyncClient) -> dict[str, str]:
    return await register_and_login(client, "hr@test.uz", "hr", company_name="Test LLC")


@pytest_asyncio.fixture
async def vacancy_id(client: AsyncClient, hr_headers: dict[str, str]) -> int:
    response = await client.post(
        "/api/vacancies/create/",
        headers=hr_headers,
        json={
            "title": "Python Backend Developer",
            "description": "FastAPI loyihasida backend yozish uchun dasturchi kerak",
            "employment_type": "full_time",
            "work_mode": "remote",
            "experience_level": "middle",
            "salary_min": 5000000,
            "salary_max": 12000000,
            "city": "Tashkent",
            "country": "Uzbekistan",
            "skills": ["python", "fastapi"],
            "deadline": "2030-12-31",
        },
    )
    assert response.status_code == 201, response.text
    return response.json()["id"]


@pytest_asyncio.fixture
async def resume_id(client: AsyncClient, candidate_headers: dict[str, str]) -> int:
    response = await client.post(
        "/api/resumes/",
        headers=candidate_headers,
        json={"title": "Python Developer", "skills": ["python"], "is_primary": True},
    )
    assert response.status_code == 201, response.text
    return response.json()["id"]
