"""Ilova xatoliklari va ularning global handlerlari."""

from fastapi import FastAPI, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException


class AppError(Exception):
    """Barcha biznes-mantiq xatoliklari uchun asos."""

    status_code: int = status.HTTP_400_BAD_REQUEST
    detail: str = "Xatolik yuz berdi"

    def __init__(self, detail: str | None = None) -> None:
        if detail:
            self.detail = detail
        super().__init__(self.detail)


class NotFoundError(AppError):
    status_code = status.HTTP_404_NOT_FOUND
    detail = "Topilmadi"


class PermissionDeniedError(AppError):
    status_code = status.HTTP_403_FORBIDDEN
    detail = "Bu amalni bajarishga ruxsatingiz yo'q"


class UnauthorizedError(AppError):
    status_code = status.HTTP_401_UNAUTHORIZED
    detail = "Autentifikatsiya talab qilinadi"


class ConflictError(AppError):
    status_code = status.HTTP_409_CONFLICT
    detail = "Bunday yozuv allaqachon mavjud"


class ValidationError(AppError):
    status_code = status.HTTP_400_BAD_REQUEST
    detail = "Ma'lumotlar noto'g'ri"


class FileTooLargeError(AppError):
    status_code = status.HTTP_413_REQUEST_ENTITY_TOO_LARGE
    detail = "Fayl hajmi juda katta"


def register_exception_handlers(app: FastAPI) -> None:
    """Barcha xatoliklarni bir xil `{"detail": ...}` formatida qaytaradi."""

    @app.exception_handler(AppError)
    async def _app_error(_: Request, exc: AppError) -> JSONResponse:
        return JSONResponse(status_code=exc.status_code, content={"detail": exc.detail})

    @app.exception_handler(StarletteHTTPException)
    async def _http_error(_: Request, exc: StarletteHTTPException) -> JSONResponse:
        return JSONResponse(
            status_code=exc.status_code,
            content={"detail": exc.detail},
            headers=getattr(exc, "headers", None),
        )

    @app.exception_handler(RequestValidationError)
    async def _validation_error(_: Request, exc: RequestValidationError) -> JSONResponse:
        errors = [
            {
                "field": ".".join(str(part) for part in err["loc"][1:]) or "body",
                "message": err["msg"],
            }
            for err in exc.errors()
        ]
        return JSONResponse(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            content={"detail": "Validatsiya xatosi", "errors": errors},
        )
