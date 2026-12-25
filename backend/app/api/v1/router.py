"""Aggregate API v1 router."""

from fastapi import APIRouter

from app.api.v1.endpoints import analyses, apps, health, settings, uploads

api_router = APIRouter()
api_router.include_router(health.router)
api_router.include_router(apps.router)
api_router.include_router(analyses.router)
api_router.include_router(uploads.router)
api_router.include_router(settings.router)
