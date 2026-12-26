"""Settings read/update service."""

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.core.security import ALLOWED_EXTENSIONS
from app.models import UserPreference
from app.schemas.settings import SettingsResponse, SettingsUpdateRequest


def _get_or_create_default_pref(db: Session, settings: Settings) -> UserPreference:
    pref = db.scalar(select(UserPreference).where(UserPreference.preference_key == "default"))
    if not pref:
        pref = UserPreference(
            preference_key="default",
            theme_mode="system",
            experience_mode="simple",
            demo_mode_enabled=settings.demo_mode_enabled,
            notifications_enabled=True,
        )
        db.add(pref)
        db.commit()
        db.refresh(pref)
    return pref


def get_platform_settings(db: Session, settings: Settings) -> SettingsResponse:
    pref = _get_or_create_default_pref(db, settings)
    return SettingsResponse(
        app_name=settings.app_name,
        version=settings.app_version,
        phase=settings.app_phase,
        environment=settings.environment,
        theme_mode=pref.theme_mode,  # type: ignore[arg-type]
        experience_mode=pref.experience_mode,  # type: ignore[arg-type]
        demo_mode_enabled=pref.demo_mode_enabled and settings.demo_mode_enabled,
        notifications_enabled=pref.notifications_enabled,
        max_upload_size_mb=settings.max_upload_size_mb,
        allowed_extensions=list(ALLOWED_EXTENSIONS),
        queue_backend=settings.queue_backend,
        analysis_engine_status="active_phase_4",
        analysis_engine_message=(
            "Phase 4 active: isolated static APK analyzer, Privacy Intelligence, "
            "DEX inspection, SDK signature detection, and App Identity & Clone Watch. "
            "Comparison Studio, PDF reports, and AI explanations are planned for Phases 5–6."
        ),
    )


def update_platform_settings(
    db: Session,
    payload: SettingsUpdateRequest,
    settings: Settings,
) -> SettingsResponse:
    pref = _get_or_create_default_pref(db, settings)
    if payload.theme_mode is not None:
        pref.theme_mode = payload.theme_mode
    if payload.experience_mode is not None:
        pref.experience_mode = payload.experience_mode
    if payload.notifications_enabled is not None:
        pref.notifications_enabled = payload.notifications_enabled
    db.commit()
    db.refresh(pref)
    return get_platform_settings(db, settings)
