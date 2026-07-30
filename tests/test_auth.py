"""Auth oqimi testlari."""

import pytest
from httpx import AsyncClient

pytestmark = pytest.mark.asyncio


async def test_register_creates_candidate_profile(client: AsyncClient) -> None:
    response = await client.post(
        "/api/auth/register/",
        json={
            "email": "new@test.uz",
            "full_name": "Yangi Nomzod",
            "password": "Parol123",
            "role": "candidate",
        },
    )
    assert response.status_code == 201
    assert response.json()["role"] == "candidate"


async def test_register_duplicate_email(client: AsyncClient, candidate_headers) -> None:
    response = await client.post(
        "/api/auth/register/",
        json={
            "email": "candidate@test.uz",
            "full_name": "Takror",
            "password": "Parol123",
            "role": "candidate",
        },
    )
    assert response.status_code == 409


async def test_register_hr_requires_company_name(client: AsyncClient) -> None:
    response = await client.post(
        "/api/auth/register/",
        json={
            "email": "hr2@test.uz",
            "full_name": "HR Menejer",
            "password": "Parol123",
            "role": "hr",
        },
    )
    assert response.status_code == 400


async def test_weak_password_rejected(client: AsyncClient) -> None:
    response = await client.post(
        "/api/auth/register/",
        json={
            "email": "weak@test.uz",
            "full_name": "Zaif Parol",
            "password": "parolsiz",
            "role": "candidate",
        },
    )
    assert response.status_code == 422


async def test_login_wrong_password(client: AsyncClient, candidate_headers) -> None:
    response = await client.post(
        "/api/auth/login/", json={"email": "candidate@test.uz", "password": "Xato123"}
    )
    assert response.status_code == 400


async def test_refresh_rotates_and_revokes_old(client: AsyncClient) -> None:
    await client.post(
        "/api/auth/register/",
        json={
            "email": "rotate@test.uz",
            "full_name": "Rotatsiya",
            "password": "Parol123",
            "role": "candidate",
        },
    )
    login = await client.post(
        "/api/auth/login/", json={"email": "rotate@test.uz", "password": "Parol123"}
    )
    old_refresh = login.json()["refresh_token"]

    first = await client.post("/api/auth/refresh/", json={"refresh_token": old_refresh})
    assert first.status_code == 200

    # Eski token qayta ishlatilmaydi.
    second = await client.post("/api/auth/refresh/", json={"refresh_token": old_refresh})
    assert second.status_code == 401


async def test_me_requires_token(client: AsyncClient) -> None:
    assert (await client.get("/api/auth/me/")).status_code == 401


async def test_change_password_and_logout(
    client: AsyncClient, candidate_headers: dict[str, str]
) -> None:
    response = await client.post(
        "/api/auth/change-password/",
        headers=candidate_headers,
        json={"old_password": "Parol123", "new_password": "YangiParol1"},
    )
    assert response.status_code == 200

    old_login = await client.post(
        "/api/auth/login/", json={"email": "candidate@test.uz", "password": "Parol123"}
    )
    assert old_login.status_code == 400

    new_login = await client.post(
        "/api/auth/login/", json={"email": "candidate@test.uz", "password": "YangiParol1"}
    )
    assert new_login.status_code == 200

    tokens = new_login.json()
    logout = await client.post(
        "/api/auth/logout/",
        headers={"Authorization": f"Bearer {tokens['access_token']}"},
        json={"refresh_token": tokens["refresh_token"]},
    )
    assert logout.status_code == 200

    refresh = await client.post(
        "/api/auth/refresh/", json={"refresh_token": tokens["refresh_token"]}
    )
    assert refresh.status_code == 401
