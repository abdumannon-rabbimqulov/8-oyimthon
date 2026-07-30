"""v1 API routerlarini yig'ish."""

from fastapi import APIRouter

from app.api.v1 import admin, apply, auth, favorite, notification, profile, resume, vacancy

api_router = APIRouter()

api_router.include_router(auth.router)
api_router.include_router(profile.router)
api_router.include_router(resume.router)
api_router.include_router(vacancy.router)
api_router.include_router(apply.router)
api_router.include_router(favorite.router)
api_router.include_router(notification.router)
api_router.include_router(admin.router)
