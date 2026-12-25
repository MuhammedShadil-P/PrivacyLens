"""Platform and UI preference endpoints."""

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.config import Settings, get_settings
from app.database.session import get_db
from app.schemas.settings import SettingsResponse, SettingsUpdateRequest
from app.services.settings_service import get_platform_settings, update_platform_settings

router = APIRouter(prefix="/settings", tags=["settings"])


@router.get("", response_model=SettingsResponse)
def read_settings(
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> SettingsResponse:
    return get_platform_settings(db=db, settings=settings)


@router.patch("", response_model=SettingsResponse)
def patch_settings(
    payload: SettingsUpdateRequest,
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> SettingsResponse:
    return update_platform_settings(db=db, payload=payload, settings=settings)
