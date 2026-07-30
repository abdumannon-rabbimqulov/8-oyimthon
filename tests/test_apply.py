"""Apply tizimi validatsiyalari."""

from datetime import date, timedelta

import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.vacancy import Vacancy
from tests.conftest import register_and_login

pytestmark = pytest.mark.asyncio


async def test_apply_success(
    client: AsyncClient,
    candidate_headers: dict[str, str],
    vacancy_id: int,
    resume_id: int,
) -> None:
    response = await client.post(
        f"/api/apply/{vacancy_id}/",
        headers=candidate_headers,
        json={"resume_id": resume_id, "cover_letter": "Ushbu lavozimga qiziqaman"},
    )
    assert response.status_code == 201

    data = response.json()
    assert data["status"] == "pending"
    assert data["resume"]["id"] == resume_id


async def test_apply_twice_conflict(
    client: AsyncClient,
    candidate_headers: dict[str, str],
    vacancy_id: int,
    resume_id: int,
) -> None:
    first = await client.post(f"/api/apply/{vacancy_id}/", headers=candidate_headers, json={})
    assert first.status_code == 201

    second = await client.post(f"/api/apply/{vacancy_id}/", headers=candidate_headers, json={})
    assert second.status_code == 409


async def test_apply_without_resume_rejected(
    client: AsyncClient, candidate_headers: dict[str, str], vacancy_id: int
) -> None:
    response = await client.post(
        f"/api/apply/{vacancy_id}/", headers=candidate_headers, json={}
    )
    assert response.status_code == 400
    assert "resume" in response.json()["detail"].lower()


async def test_apply_expired_deadline(
    client: AsyncClient,
    candidate_headers: dict[str, str],
    hr_headers: dict[str, str],
    resume_id: int,
    vacancy_id: int,
    db_session: AsyncSession,
) -> None:
    vacancy = await db_session.get(Vacancy, vacancy_id)
    vacancy.deadline = date.today() - timedelta(days=1)
    await db_session.commit()

    response = await client.post(
        f"/api/apply/{vacancy_id}/", headers=candidate_headers, json={}
    )
    assert response.status_code == 400
    assert "muddat" in response.json()["detail"].lower()


async def test_apply_to_closed_vacancy(
    client: AsyncClient,
    candidate_headers: dict[str, str],
    hr_headers: dict[str, str],
    resume_id: int,
    vacancy_id: int,
) -> None:
    await client.delete(f"/api/vacancies/{vacancy_id}/", headers=hr_headers)

    response = await client.post(
        f"/api/apply/{vacancy_id}/", headers=candidate_headers, json={}
    )
    assert response.status_code == 400


async def test_cannot_use_someone_elses_resume(
    client: AsyncClient, vacancy_id: int, resume_id: int
) -> None:
    other = await register_and_login(client, "other-candidate@test.uz", "candidate")
    await client.post(
        "/api/resumes/", headers=other, json={"title": "Boshqa resume", "skills": []}
    )

    response = await client.post(
        f"/api/apply/{vacancy_id}/", headers=other, json={"resume_id": resume_id}
    )
    assert response.status_code == 403


async def test_hr_changes_status_and_candidate_gets_notification(
    client: AsyncClient,
    candidate_headers: dict[str, str],
    hr_headers: dict[str, str],
    vacancy_id: int,
    resume_id: int,
) -> None:
    apply = await client.post(f"/api/apply/{vacancy_id}/", headers=candidate_headers, json={})
    apply_id = apply.json()["id"]

    response = await client.patch(
        f"/api/apply/{apply_id}/status/",
        headers=hr_headers,
        json={"status": "interview", "hr_note": "Dushanba kuni suhbat"},
    )
    assert response.status_code == 200
    assert response.json()["status"] == "interview"

    notifications = await client.get("/api/notifications/", headers=candidate_headers)
    titles = [item["title"] for item in notifications.json()["items"]]
    assert "Ariza holati o'zgardi" in titles


async def test_candidate_cannot_change_status(
    client: AsyncClient,
    candidate_headers: dict[str, str],
    vacancy_id: int,
    resume_id: int,
) -> None:
    apply = await client.post(f"/api/apply/{vacancy_id}/", headers=candidate_headers, json={})
    apply_id = apply.json()["id"]

    response = await client.patch(
        f"/api/apply/{apply_id}/status/",
        headers=candidate_headers,
        json={"status": "accepted"},
    )
    assert response.status_code == 403


async def test_hr_sees_applies_for_own_vacancy(
    client: AsyncClient,
    candidate_headers: dict[str, str],
    hr_headers: dict[str, str],
    vacancy_id: int,
    resume_id: int,
) -> None:
    await client.post(f"/api/apply/{vacancy_id}/", headers=candidate_headers, json={})

    response = await client.get(f"/api/vacancies/{vacancy_id}/applies/", headers=hr_headers)
    assert response.status_code == 200
    assert response.json()["total"] == 1


async def test_cancel_only_pending(
    client: AsyncClient,
    candidate_headers: dict[str, str],
    hr_headers: dict[str, str],
    vacancy_id: int,
    resume_id: int,
) -> None:
    apply = await client.post(f"/api/apply/{vacancy_id}/", headers=candidate_headers, json={})
    apply_id = apply.json()["id"]

    await client.patch(
        f"/api/apply/{apply_id}/status/", headers=hr_headers, json={"status": "reviewed"}
    )
    blocked = await client.delete(f"/api/apply/{apply_id}/", headers=candidate_headers)
    assert blocked.status_code == 400
