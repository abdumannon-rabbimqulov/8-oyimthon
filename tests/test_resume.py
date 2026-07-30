"""Resume CRUD va PDF yuklash validatsiyalari."""

import pytest
from httpx import AsyncClient

from app.core.config import settings
from tests.conftest import register_and_login

pytestmark = pytest.mark.asyncio

MINIMAL_PDF = b"%PDF-1.4\n1 0 obj\n<<>>\nendobj\ntrailer\n<<>>\n%%EOF\n"


async def test_crud_flow(client: AsyncClient, candidate_headers: dict[str, str]) -> None:
    created = await client.post(
        "/api/resumes/",
        headers=candidate_headers,
        json={"title": "Backend Developer", "skills": ["Python", "SQL"]},
    )
    assert created.status_code == 201
    # Ko'nikmalar normallashtiriladi (kichik harf, tartiblangan, takrorsiz).
    assert created.json()["skills"] == ["python", "sql"]

    resume_id = created.json()["id"]

    updated = await client.put(
        f"/api/resumes/{resume_id}/",
        headers=candidate_headers,
        json={"title": "Senior Backend Developer"},
    )
    assert updated.json()["title"] == "Senior Backend Developer"

    listing = await client.get("/api/resumes/", headers=candidate_headers)
    assert listing.json()["total"] == 1

    deleted = await client.delete(f"/api/resumes/{resume_id}/", headers=candidate_headers)
    assert deleted.status_code == 200

    missing = await client.get(f"/api/resumes/{resume_id}/", headers=candidate_headers)
    assert missing.status_code == 404


async def test_other_candidate_cannot_view(
    client: AsyncClient, resume_id: int
) -> None:
    other = await register_and_login(client, "peek@test.uz", "candidate")
    response = await client.get(f"/api/resumes/{resume_id}/", headers=other)
    assert response.status_code == 403


async def test_upload_pdf(
    client: AsyncClient, candidate_headers: dict[str, str], resume_id: int
) -> None:
    response = await client.post(
        f"/api/resumes/{resume_id}/upload/",
        headers=candidate_headers,
        files={"file": ("cv.pdf", MINIMAL_PDF, "application/pdf")},
    )
    assert response.status_code == 200

    data = response.json()
    assert data["file_name"] == "cv.pdf"
    assert data["file_url"].startswith(settings.MEDIA_URL)

    download = await client.get(
        f"/api/resumes/{resume_id}/download/", headers=candidate_headers
    )
    assert download.status_code == 200
    assert download.headers["content-type"] == "application/pdf"


async def test_non_pdf_rejected(
    client: AsyncClient, candidate_headers: dict[str, str], resume_id: int
) -> None:
    response = await client.post(
        f"/api/resumes/{resume_id}/upload/",
        headers=candidate_headers,
        files={"file": ("cv.docx", b"PK\x03\x04fake", "application/pdf")},
    )
    assert response.status_code == 400


async def test_fake_pdf_extension_rejected(
    client: AsyncClient, candidate_headers: dict[str, str], resume_id: int
) -> None:
    # Kengaytmasi .pdf, lekin mazmuni PDF emas.
    response = await client.post(
        f"/api/resumes/{resume_id}/upload/",
        headers=candidate_headers,
        files={"file": ("cv.pdf", b"bu oddiy matn", "application/pdf")},
    )
    assert response.status_code == 400


async def test_file_larger_than_5mb_rejected(
    client: AsyncClient, candidate_headers: dict[str, str], resume_id: int
) -> None:
    oversized = MINIMAL_PDF + b"0" * (6 * 1024 * 1024)
    response = await client.post(
        f"/api/resumes/{resume_id}/upload/",
        headers=candidate_headers,
        files={"file": ("big.pdf", oversized, "application/pdf")},
    )
    assert response.status_code == 413


async def test_hr_can_view_resume_after_apply(
    client: AsyncClient,
    candidate_headers: dict[str, str],
    hr_headers: dict[str, str],
    vacancy_id: int,
    resume_id: int,
) -> None:
    denied = await client.get(f"/api/resumes/{resume_id}/", headers=hr_headers)
    assert denied.status_code == 403

    await client.post(f"/api/apply/{vacancy_id}/", headers=candidate_headers, json={})

    allowed = await client.get(f"/api/resumes/{resume_id}/", headers=hr_headers)
    assert allowed.status_code == 200
