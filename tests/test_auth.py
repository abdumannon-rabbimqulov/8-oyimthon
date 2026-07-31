"""Auth oqimi testlari."""

import pytest
from httpx import AsyncClient

pytestmark = pytest.mark.asyncio


async def test_register_candidate(client: AsyncClient) -> None:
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


async def test_refresh_returns_new_tokens(client: AsyncClient) -> None:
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
    refresh_token = login.json()["refresh_token"]

    response = await client.post(
        "/api/auth/refresh/", json={"refresh_token": refresh_token}
    )
    assert response.status_code == 200
    assert response.json()["access_token"]

    # Yaroqsiz token qabul qilinmaydi.
    invalid = await client.post("/api/auth/refresh/", json={"refresh_token": "aaa.bbb.ccc"})
    assert invalid.status_code == 401


async def test_me_requires_token(client: AsyncClient) -> None:
    assert (await client.get("/api/auth/me/")).status_code == 401


async def test_change_password(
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
    assert new_login.json()["access_token"]
