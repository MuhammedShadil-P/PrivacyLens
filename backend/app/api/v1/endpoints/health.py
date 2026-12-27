"""Health check endpoint reporting service, database, and real analyzer availability."""

from datetime import datetime, timezone
import time

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.config import Settings, get_settings
from app.database.session import get_db, ping_database
from app.schemas.health import DatabaseStatus, HealthResponse
from app.services.inline_runner import is_inline_worker_running

router = APIRouter(tags=["health"])

_START_TIME = time.monotonic()


def _check_analyzer_availability(settings: Settings) -> tuple[bool, str]:
    backend = settings.queue_backend.lower()
    if backend == "inline":
        if is_inline_worker_running():
            return (
                True,
                "Single-job isolated static APK analyzer is running inside this service (serialized FIFO queue).",
            )
        return (
            False,
            "Inline static APK analyzer is configured, but the background thread is not currently running.",
        )

    if backend == "celery":
        try:
            import redis

            client = redis.from_url(
                settings.redis_url,
                socket_connect_timeout=1.5,
                socket_timeout=1.5,
            )
            try:
                if client.ping():
                    return (
                        True,
                        "Celery/Redis queue broker is reachable for dedicated isolated APK analyzer workers.",
                    )
            finally:
                client.close()
        except Exception:
            pass
        return (
            False,
            "Celery queue backend is configured, but the Redis broker is currently unreachable.",
        )

    return (
        False,
        "No background APK analyzer worker is active in this environment (queue_backend=db).",
    )


@router.get("/health", response_model=HealthResponse)
def get_health(
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> HealthResponse:
    bind = db.get_bind()
    db_ok, db_err = ping_database(bind)
    analyzer_ok, analyzer_note = _check_analyzer_availability(settings)
    return HealthResponse(
        status="ok" if db_ok else "degraded",
        service=settings.app_name,
        version=settings.app_version,
        phase=settings.app_phase,
        environment=settings.environment,
        analysis_engine_available=analyzer_ok,
        analysis_engine_note=analyzer_note,
        database=DatabaseStatus(
            status="connected" if db_ok else "error",
            error_type=db_err,
        ),
        uptime_seconds=round(time.monotonic() - _START_TIME, 2),
        timestamp=datetime.now(timezone.utc),
    )
