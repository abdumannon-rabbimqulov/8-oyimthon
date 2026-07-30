"""Fayllarni lokal diskka saqlash va validatsiya qilish."""

import uuid
from dataclasses import dataclass
from pathlib import Path

import aiofiles
from fastapi import UploadFile

from app.core.config import settings
from app.core.exceptions import FileTooLargeError, ValidationError

CHUNK_SIZE = 1024 * 1024  # 1 MB
PDF_MAGIC = b"%PDF"
IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp"}


@dataclass(slots=True)
class SavedFile:
    """Saqlangan fayl haqidagi ma'lumot."""

    path: str  # MEDIA_ROOT ga nisbatan yo'l, masalan "resumes/uuid.pdf"
    name: str  # foydalanuvchi yuklagan asl nom
    size: int

    @property
    def url(self) -> str:
        return f"{settings.MEDIA_URL}/{self.path}"

    @property
    def absolute(self) -> Path:
        return settings.MEDIA_ROOT / self.path


def build_url(relative_path: str | None) -> str | None:
    """DB dagi nisbiy yo'ldan to'liq URL yasaydi."""
    return f"{settings.MEDIA_URL}/{relative_path}" if relative_path else None


def absolute_path(relative_path: str) -> Path:
    return settings.MEDIA_ROOT / relative_path


async def save_upload(
    upload: UploadFile,
    folder: str,
    *,
    allowed_extensions: set[str],
    max_size: int | None = None,
    magic: bytes | None = None,
) -> SavedFile:
    """Faylni tekshirib, `MEDIA_ROOT/<folder>/` ichiga UUID nom bilan saqlaydi.

    Fayl bo'laklab o'qiladi — 5 MB limitidan oshsa, yozib bo'lingan qism o'chiriladi.
    """
    original_name = Path(upload.filename or "file").name
    extension = Path(original_name).suffix.lower()
    if extension not in allowed_extensions:
        allowed = ", ".join(sorted(allowed_extensions))
        raise ValidationError(f"Faqat {allowed} kengaytmali fayllar qabul qilinadi")

    limit = max_size or settings.MAX_UPLOAD_SIZE
    target_dir = settings.MEDIA_ROOT / folder
    target_dir.mkdir(parents=True, exist_ok=True)

    # Asl nomni ishlatmaymiz — path traversal va nom to'qnashuvining oldini oladi.
    relative_path = f"{folder}/{uuid.uuid4().hex}{extension}"
    destination = settings.MEDIA_ROOT / relative_path

    size = 0
    first_chunk = True
    await upload.seek(0)
    try:
        async with aiofiles.open(destination, "wb") as out:
            while chunk := await upload.read(CHUNK_SIZE):
                if first_chunk:
                    if magic and not chunk.startswith(magic):
                        raise ValidationError(
                            "Fayl mazmuni mos emas — haqiqiy PDF fayl yuklang"
                        )
                    first_chunk = False
                size += len(chunk)
                if size > limit:
                    raise FileTooLargeError(
                        f"Fayl hajmi {limit // (1024 * 1024)} MB dan oshmasligi kerak"
                    )
                await out.write(chunk)
    except Exception:
        destination.unlink(missing_ok=True)
        raise

    if size == 0:
        destination.unlink(missing_ok=True)
        raise ValidationError("Bo'sh fayl yuklab bo'lmaydi")

    return SavedFile(path=relative_path, name=original_name, size=size)


async def save_pdf(upload: UploadFile, folder: str = "resumes") -> SavedFile:
    """Faqat PDF: kengaytma + magic bytes + hajm tekshiruvi."""
    if upload.content_type and upload.content_type not in {
        "application/pdf",
        "application/octet-stream",
    }:
        raise ValidationError("Faqat PDF fayl yuklash mumkin")
    return await save_upload(
        upload,
        folder,
        allowed_extensions={".pdf"},
        magic=PDF_MAGIC,
    )


async def save_image(upload: UploadFile, folder: str) -> SavedFile:
    return await save_upload(
        upload,
        folder,
        allowed_extensions=IMAGE_EXTENSIONS,
        max_size=2 * 1024 * 1024,
    )


def delete_file(relative_path: str | None) -> None:
    """Faylni diskdan o'chiradi (bo'lmasa jim o'tadi)."""
    if not relative_path:
        return
    absolute_path(relative_path).unlink(missing_ok=True)
