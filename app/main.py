"""FastAPI ilovasining kirish nuqtasi."""

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from app.api.v1.router import api_router
from app.core.config import settings
from app.core.exceptions import register_exception_handlers
from app.services import cache

DESCRIPTION = """
**Jobify** — ish beruvchilar (HR / Company) va ish qidiruvchilar (Candidate) uchun platforma API si.

### Rollar
| Rol | Imkoniyatlar |
|---|---|
| `candidate` | Resume yaratish, vakansiyalarga ariza topshirish, sevimlilar |
| `hr` | Kompaniya profili, vakansiya joylash, arizalarni ko'rib chiqish |
| `admin` | Foydalanuvchilar, vakansiyalar va statistikani boshqarish |

### Avtorizatsiya
1. `POST /api/auth/register/` — ro'yxatdan o'tish
2. `POST /api/auth/login/` — `access_token` olish
3. O'ng yuqoridagi **Authorize** tugmasi orqali tokenni kiriting
"""

TAGS_METADATA = [
    {"name": "Auth", "description": "Ro'yxatdan o'tish, kirish, token yangilash, parol"},
    {"name": "Profile", "description": "Nomzod va kompaniya profillari"},
    {"name": "Resume", "description": "Resume CRUD va PDF yuklash (≤ 5 MB)"},
    {"name": "Vacancy", "description": "Vakansiya CRUD, qidiruv, filtr, sahifalash"},
    {"name": "Apply", "description": "Ariza topshirish va holatini boshqarish"},
    {"name": "Favorite", "description": "Sevimli vakansiyalar"},
    {"name": "Notification", "description": "Bildirishnomalar"},
    {"name": "Admin", "description": "Admin panel"},
]


@asynccontextmanager
async def lifespan(_: FastAPI):
    settings.MEDIA_ROOT.mkdir(parents=True, exist_ok=True)
    yield
    await cache.close()


app = FastAPI(
    title=settings.PROJECT_NAME,
    version=settings.VERSION,
    description=DESCRIPTION,
    openapi_tags=TAGS_METADATA,
    docs_url="/docs",
    redoc_url="/redoc",
    lifespan=lifespan,
    contact={"name": "Jobify Backend"},
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

register_exception_handlers(app)

app.include_router(api_router, prefix=settings.API_PREFIX)
app.mount(
    settings.MEDIA_URL,
    StaticFiles(directory=settings.MEDIA_ROOT),
    name="media",
)


@app.get("/", tags=["Health"], summary="Ilova holati")
async def root() -> dict[str, str]:
    return {
        "app": settings.PROJECT_NAME,
        "version": settings.VERSION,
        "docs": "/docs",
        "status": "ok",
    }


@app.get("/health/", tags=["Health"], summary="Healthcheck")
async def health() -> dict[str, str]:
    return {"status": "healthy"}
