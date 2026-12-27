"""Real app discovery (Google Play + F-Droid), open-report, and Play URL inspection endpoints."""

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.core.config import Settings, get_settings
from app.database.session import get_db
from app.schemas.app import (
    ApplicationListResponse,
    ApplicationSummary,
    OpenAppRequest,
    OpenAppResponse,
    PlayUrlInspectRequest,
    PlayUrlInspectResponse,
)
from app.services.app_service import (
    get_application_by_id,
    inspect_play_store_url,
    list_applications,
    open_catalog_app_report,
)

router = APIRouter(prefix="/apps", tags=["applications"])


@router.get("", response_model=ApplicationListResponse)
def get_apps(
    q: str | None = Query(default=None, max_length=120, description="Search by app name, package name, or developer."),
    category: str | None = Query(default=None, max_length=60),
    source: str = Query(default="all", description="all, google_play, or fdroid"),
    include_demo: bool = Query(default=False, description="Hide DEMO records by default."),
    limit: int = Query(default=25, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> ApplicationListResponse:
    return list_applications(
        db=db,
        q=q,
        category=category,
        source=source,
        include_demo=include_demo,
        limit=limit,
        offset=offset,
        settings=settings,
    )


@router.post("/open", response_model=OpenAppResponse)
def post_open_app_report(
    payload: OpenAppRequest,
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> OpenAppResponse:
    return open_catalog_app_report(
        db=db,
        package_name=payload.package_name,
        source=payload.source,
        settings=settings,
    )


@router.post("/play-url-inspect", response_model=PlayUrlInspectResponse)
def post_play_url_inspect(
    payload: PlayUrlInspectRequest,
    db: Session = Depends(get_db),
) -> PlayUrlInspectResponse:
    return inspect_play_store_url(db=db, url=payload.url)


@router.get("/{app_id}", response_model=ApplicationSummary)
def get_app(app_id: str, db: Session = Depends(get_db)) -> ApplicationSummary:
    app_record = get_application_by_id(db=db, app_id=app_id)
    if not app_record:
        raise HTTPException(status_code=404, detail="Application not found.")
    return app_record
