"""Rollar, profil va admin panel ruxsatlari."""

import pytest
from httpx import AsyncClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.enums import Role
from app.models.user import User
from tests.conftest import register_and_login

pytestmark = pytest.mark.asyncio


async def admin_headers(client: AsyncClient, db_session: AsyncSession) -> dict[str, str]:
    """Admin faqat DB orqali tayinlanadi — register orqali admin bo'lib bo'lmaydi."""
    headers = await register_and_login(client, "admin@test.uz", "candidate")
    user = await db_session.scalar(select(User).where(User.email == "admin@test.uz"))
    user.role = Role.ADMIN
    await db_session.commit()
    return headers


async def test_cannot_self_register_as_admin(client: AsyncClient) -> None:
    response = await client.post(
        "/api/auth/register/",
        json={
            "email": "root@test.uz",
            "full_name": "Root",
            "password": "Parol123",
            "role": "admin",
        },
    )
    assert response.status_code == 422


async def test_admin_endpoints_forbidden_for_candidate(
    client: AsyncClient, candidate_headers: dict[str, str]
) -> None:
    response = await client.get("/api/admin/stats/", headers=candidate_headers)
    assert response.status_code == 403


async def test_admin_stats_and_block(
    client: AsyncClient, db_session: AsyncSession, vacancy_id: int
) -> None:
    headers = await admin_headers(client, db_session)

    stats = await client.get("/api/admin/stats/", headers=headers)
    assert stats.status_code == 200
    assert stats.json()["total_vacancies"] == 1

    users = await client.get("/api/admin/users/?role=hr", headers=headers)
    hr_id = users.json()["items"][0]["id"]

    blocked = await client.patch(
        f"/api/admin/users/{hr_id}/block/", headers=headers, json={"is_blocked": True}
    )
    assert blocked.json()["is_active"] is False

    # Bloklangan foydalanuvchi tizimga kira olmaydi.
    login = await client.post(
        "/api/auth/login/", json={"email": "hr@test.uz", "password": "Parol123"}
    )
    assert login.status_code == 400


async def test_candidate_cannot_send_company_fields(
    client: AsyncClient, candidate_headers: dict[str, str]
) -> None:
    response = await client.put(
        "/api/profile/update/", headers=candidate_headers, json={"description": "IT"}
    )
    assert response.status_code == 400


async def test_profile_update_by_role(
    client: AsyncClient, candidate_headers: dict[str, str], hr_headers: dict[str, str]
) -> None:
    candidate = await client.put(
        "/api/profile/update/",
        headers=candidate_headers,
        json={"city": "Tashkent", "phone": "+998901234567"},
    )
    assert candidate.status_code == 200
    assert candidate.json()["user"]["city"] == "Tashkent"

    company = await client.put(
        "/api/profile/update/",
        headers=hr_headers,
        json={"name": "Jobify LLC", "website": "https://jobify.uz"},
    )
    assert company.status_code == 200
    assert company.json()["company_profile"]["name"] == "Jobify LLC"
