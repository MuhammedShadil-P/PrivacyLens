"""Health check endpoint reporting service and PostgreSQL connectivity."""

from datetime import datetime, timezone
import time

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.config import Settings, get_settings
from app.database.session import get_db, ping_database
from app.schemas.health import DatabaseStatus, HealthResponse

router = APIRouter(tags=["health"])

_START_TIME = time.monotonic()


@router.get("/health", response_model=HealthResponse)
def get_health(
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> HealthResponse:
    bind = db.get_bind()
    db_ok, db_err = ping_database(bind)
    return HealthResponse(
        status="ok" if db_ok else "degraded",
        service=settings.app_name,
        version=settings.app_version,
        phase=settings.app_phase,
        environment=settings.environment,
        analysis_engine_available=True,
        analysis_engine_note=(
            "Phase 6 active: full PrivacyLens pipeline — static APK analyzer, Privacy Intelligence, "
            "DEX/SDK/Identity, Comparison Studio, Privacy Timeline, PDF reports, hybrid accounts, "
            "watchlists, and Ask PrivacyLens grounded assistant."
        ),
        database=DatabaseStatus(
            status="connected" if db_ok else "error",
            error_type=db_err,
        ),
        uptime_seconds=round(time.monotonic() - _START_TIME, 2),
        timestamp=datetime.now(timezone.utc),
    )
