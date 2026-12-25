"""Applications discovery and Google Play URL inspection endpoints."""

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.schemas.app import (
    ApplicationListResponse,
    ApplicationSummary,
    PlayUrlInspectRequest,
    PlayUrlInspectResponse,
)
from app.services.app_service import (
    get_application_by_id,
    inspect_play_store_url,
    list_applications,
)

router = APIRouter(prefix="/apps", tags=["applications"])


@router.get("", response_model=ApplicationListResponse)
def get_apps(
    q: str | None = Query(default=None, max_length=120, description="Search by app name, package name, or developer."),
    category: str | None = Query(default=None, max_length=60),
    include_demo: bool = Query(default=True),
    limit: int = Query(default=25, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
) -> ApplicationListResponse:
    return list_applications(
        db=db,
        q=q,
        category=category,
        include_demo=include_demo,
        limit=limit,
        offset=offset,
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
