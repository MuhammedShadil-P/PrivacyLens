"""Aggregate API v1 router."""

from fastapi import APIRouter

from app.api.v1.endpoints import (
    analyses,
    apps,
    auth,
    health,
    permissions,
    phase5,
    phase6,
    security_intel,
    settings,
    uploads,
)

api_router = APIRouter()
api_router.include_router(health.router)
api_router.include_router(auth.router)
api_router.include_router(apps.router)
api_router.include_router(analyses.router)
api_router.include_router(permissions.router)
api_router.include_router(security_intel.router)
api_router.include_router(phase5.router)
api_router.include_router(phase6.router)
api_router.include_router(uploads.router)
api_router.include_router(settings.router)
