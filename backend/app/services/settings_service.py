"""Per-user and per-guest settings read/update service."""

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.core.ownership import build_preference_key
from app.core.security import ALLOWED_EXTENSIONS
from app.models import UserPreference
from app.schemas.settings import SettingsResponse, SettingsUpdateRequest
from app.services.inline_runner import is_inline_worker_running


def _analyzer_status_info(settings: Settings) -> tuple[str, str]:
    backend = settings.queue_backend.lower()
    if backend == "inline":
        if is_inline_worker_running():
            return (
                "active",
                "Single-job isolated static APK analyzer is active in this service (one job at a time).",
            )
        return (
            "standby",
            "Inline static APK analyzer is configured and starts on demand for the first upload.",
        )
    if backend == "celery":
        return (
            "active",
            "Static APK analysis is dispatched to the dedicated Celery/Redis isolated worker container.",
        )
    return (
        "unavailable",
        "Automated background APK analysis worker is not enabled in this environment. "
        "DEMO reports, permission catalog, SDK intelligence, comparisons, and PDF export remain available.",
    )


def _get_pref_for_owner(
    db: Session,
    settings: Settings,
    owner_key: str | None,
    create: bool = False,
) -> UserPreference | None:
    if not owner_key:
        return None
    pref_key = build_preference_key(owner_key)
    pref = db.scalar(select(UserPreference).where(UserPreference.preference_key == pref_key))
    if not pref and create:
        pref = UserPreference(
            preference_key=pref_key,
            owner_key=owner_key,
            theme_mode="system",
            experience_mode="simple",
            demo_mode_enabled=settings.demo_mode_enabled,
            notifications_enabled=True,
        )
        db.add(pref)
        db.commit()
        db.refresh(pref)
    return pref


def get_platform_settings(
    db: Session,
    settings: Settings,
    owner_key: str | None = None,
) -> SettingsResponse:
    pref = _get_pref_for_owner(db, settings, owner_key, create=False)
    engine_status, engine_message = _analyzer_status_info(settings)
    return SettingsResponse(
        app_name=settings.app_name,
        version=settings.app_version,
        phase=settings.app_phase,
        environment=settings.environment,
        theme_mode=(pref.theme_mode if pref else "system"),  # type: ignore[arg-type]
        experience_mode=(pref.experience_mode if pref else "simple"),  # type: ignore[arg-type]
        demo_mode_enabled=(
            (pref.demo_mode_enabled if pref else True) and settings.demo_mode_enabled
        ),
        notifications_enabled=(pref.notifications_enabled if pref else True),
        max_upload_size_mb=settings.max_upload_size_mb,
        allowed_extensions=list(ALLOWED_EXTENSIONS),
        queue_backend=settings.queue_backend,
        analysis_engine_status=engine_status,
        analysis_engine_message=engine_message,
    )


def update_platform_settings(
    db: Session,
    payload: SettingsUpdateRequest,
    settings: Settings,
    owner_key: str,
) -> SettingsResponse:
    pref = _get_pref_for_owner(db, settings, owner_key, create=True)
    assert pref is not None
    if payload.theme_mode is not None:
        pref.theme_mode = payload.theme_mode
    if payload.experience_mode is not None:
        pref.experience_mode = payload.experience_mode
    if payload.notifications_enabled is not None:
        pref.notifications_enabled = payload.notifications_enabled
    db.commit()
    db.refresh(pref)
    return get_platform_settings(db, settings, owner_key=owner_key)
