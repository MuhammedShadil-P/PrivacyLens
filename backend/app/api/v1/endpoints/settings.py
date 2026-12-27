"""Per-user and per-guest UI preference endpoints."""

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.config import Settings, get_settings
from app.core.ownership import get_or_create_owner_key, get_owner_key
from app.database.session import get_db
from app.schemas.settings import SettingsResponse, SettingsUpdateRequest
from app.services.settings_service import get_platform_settings, update_platform_settings

router = APIRouter(prefix="/settings", tags=["settings"])


@router.get("", response_model=SettingsResponse)
def read_settings(
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
    owner_key: str | None = Depends(get_owner_key),
) -> SettingsResponse:
    return get_platform_settings(db=db, settings=settings, owner_key=owner_key)


@router.patch("", response_model=SettingsResponse)
def patch_settings(
    payload: SettingsUpdateRequest,
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
    owner_key: str = Depends(get_or_create_owner_key),
) -> SettingsResponse:
    return update_platform_settings(db=db, payload=payload, settings=settings, owner_key=owner_key)
