"""Vacancy CRUD, permission va filtr testlari."""

import pytest
from httpx import AsyncClient

pytestmark = pytest.mark.asyncio


async def test_candidate_cannot_create_vacancy(
    client: AsyncClient, candidate_headers: dict[str, str]
) -> None:
    response = await client.post(
        "/api/vacancies/create/",
        headers=candidate_headers,
        json={"title": "Ish", "description": "Tavsif matni yetarli uzunlikda"},
    )
    assert response.status_code == 403


async def test_list_is_public_and_paginated(client: AsyncClient, vacancy_id: int) -> None:
    response = await client.get("/api/vacancies/?page=1&page_size=5")
    assert response.status_code == 200

    data = response.json()
    assert data["total"] == 1
    assert data["page"] == 1
    assert data["pages"] == 1
    assert data["items"][0]["company"]["name"] == "Test LLC"


@pytest.mark.parametrize(
    ("query", "expected"),
    [
        ("search=python", 1),
        ("search=java", 0),
        ("city=Tashkent", 1),
        ("city=Samarqand", 0),
        ("work_mode=remote", 1),
        ("work_mode=onsite", 0),
        ("experience_level=middle", 1),
        ("employment_type=internship", 0),
        ("salary_min=10000000", 1),
        ("salary_min=20000000", 0),
        ("skills=fastapi", 1),
        ("skills=django", 0),
    ],
)
async def test_search_and_filters(
    client: AsyncClient, vacancy_id: int, query: str, expected: int
) -> None:
    response = await client.get(f"/api/vacancies/?{query}")
    assert response.status_code == 200
    assert response.json()["total"] == expected


async def test_detail_increments_views(client: AsyncClient, vacancy_id: int) -> None:
    first = await client.get(f"/api/vacancies/{vacancy_id}/")
    second = await client.get(f"/api/vacancies/{vacancy_id}/")
    assert second.json()["views_count"] == first.json()["views_count"] + 1


async def test_other_hr_cannot_update(
    client: AsyncClient, vacancy_id: int
) -> None:
    from tests.conftest import register_and_login

    stranger = await register_and_login(
        client, "other-hr@test.uz", "hr", company_name="Boshqa LLC"
    )
    response = await client.put(
        f"/api/vacancies/{vacancy_id}/",
        headers=stranger,
        json={"title": "O'g'irlangan vakansiya"},
    )
    assert response.status_code == 403


async def test_owner_can_update_and_soft_delete(
    client: AsyncClient, vacancy_id: int, hr_headers: dict[str, str]
) -> None:
    update = await client.put(
        f"/api/vacancies/{vacancy_id}/",
        headers=hr_headers,
        json={"title": "Senior Python Developer"},
    )
    assert update.status_code == 200
    assert update.json()["title"] == "Senior Python Developer"

    delete = await client.delete(f"/api/vacancies/{vacancy_id}/", headers=hr_headers)
    assert delete.status_code == 200

    # Soft delete: ochiq ro'yxatda ko'rinmaydi.
    listing = await client.get("/api/vacancies/")
    assert listing.json()["total"] == 0


async def test_salary_validation(client: AsyncClient, hr_headers: dict[str, str]) -> None:
    response = await client.post(
        "/api/vacancies/create/",
        headers=hr_headers,
        json={
            "title": "Noto'g'ri maosh",
            "description": "Tavsif matni yetarli uzunlikda",
            "salary_min": 9000000,
            "salary_max": 1000000,
        },
    )
    assert response.status_code == 422


async def test_past_deadline_rejected(client: AsyncClient, hr_headers: dict[str, str]) -> None:
    response = await client.post(
        "/api/vacancies/create/",
        headers=hr_headers,
        json={
            "title": "Eski vakansiya",
            "description": "Tavsif matni yetarli uzunlikda",
            "deadline": "2020-01-01",
        },
    )
    assert response.status_code == 422
