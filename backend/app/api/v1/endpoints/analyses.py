"""Analyses endpoints: start jobs, poll status, retrieve results, permissions, and metadata."""

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.core.config import Settings, get_settings
from app.database.session import get_db
from app.schemas.analysis import (
    AnalysisDetailResponse,
    AnalysisListResponse,
    AnalysisMetadataResponse,
    AnalysisPermissionsResponse,
    AnalysisStatusResponse,
    StartAnalysisRequest,
)
from app.services.analysis_service import (
    enqueue_analysis_job,
    get_analysis_detail,
    get_analysis_dex,
    get_analysis_identity,
    get_analysis_intelligence,
    get_analysis_metadata,
    get_analysis_permissions,
    get_analysis_sdks,
    get_analysis_status,
    list_analyses,
    retry_analysis_job,
)

router = APIRouter(prefix="/analyses", tags=["analyses"])


@router.get("", response_model=AnalysisListResponse)
def get_analyses(
    include_demo: bool = Query(default=True),
    limit: int = Query(default=25, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
) -> AnalysisListResponse:
    return list_analyses(db=db, include_demo=include_demo, limit=limit, offset=offset)


@router.post("", response_model=AnalysisStatusResponse, status_code=status.HTTP_202_ACCEPTED)
def start_analysis(
    payload: StartAnalysisRequest,
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> AnalysisStatusResponse:
    return enqueue_analysis_job(db=db, apk_file_id=payload.apk_file_id, settings=settings)


@router.get("/{analysis_id}/status", response_model=AnalysisStatusResponse)
def read_analysis_status(analysis_id: str, db: Session = Depends(get_db)) -> AnalysisStatusResponse:
    status_info = get_analysis_status(db=db, analysis_id=analysis_id)
    if not status_info:
        raise HTTPException(status_code=404, detail="Analysis record not found.")
    return status_info


@router.post("/{analysis_id}/retry", response_model=AnalysisStatusResponse, status_code=status.HTTP_202_ACCEPTED)
def post_retry_analysis(
    analysis_id: str,
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> AnalysisStatusResponse:
    return retry_analysis_job(db=db, analysis_id=analysis_id, settings=settings)


@router.get("/{analysis_id}/permissions", response_model=AnalysisPermissionsResponse)
def read_analysis_permissions(
    analysis_id: str,
    db: Session = Depends(get_db),
) -> AnalysisPermissionsResponse:
    result = get_analysis_permissions(db=db, analysis_id=analysis_id)
    if not result:
        raise HTTPException(status_code=404, detail="Analysis record not found.")
    return result


@router.get("/{analysis_id}/metadata", response_model=AnalysisMetadataResponse)
def read_analysis_metadata(
    analysis_id: str,
    db: Session = Depends(get_db),
) -> AnalysisMetadataResponse:
    result = get_analysis_metadata(db=db, analysis_id=analysis_id)
    if not result:
        raise HTTPException(status_code=404, detail="Analysis record not found.")
    return result


@router.get("/{analysis_id}/intelligence")
def read_analysis_intelligence(analysis_id: str, db: Session = Depends(get_db)) -> dict:
    result = get_analysis_intelligence(db=db, analysis_id=analysis_id)
    if not result:
        raise HTTPException(status_code=404, detail="Analysis record not found.")
    return result


@router.get("/{analysis_id}/dex")
def read_analysis_dex(analysis_id: str, db: Session = Depends(get_db)) -> dict:
    result = get_analysis_dex(db=db, analysis_id=analysis_id)
    if not result:
        raise HTTPException(status_code=404, detail="Analysis record not found.")
    return result


@router.get("/{analysis_id}/sdks")
def read_analysis_sdks(analysis_id: str, db: Session = Depends(get_db)) -> dict:
    result = get_analysis_sdks(db=db, analysis_id=analysis_id)
    if not result:
        raise HTTPException(status_code=404, detail="Analysis record not found.")
    return result


@router.get("/{analysis_id}/identity")
def read_analysis_identity(analysis_id: str, db: Session = Depends(get_db)) -> dict:
    result = get_analysis_identity(db=db, analysis_id=analysis_id)
    if not result:
        raise HTTPException(status_code=404, detail="Analysis record not found.")
    return result


@router.get("/{analysis_id}", response_model=AnalysisDetailResponse)
def get_analysis(analysis_id: str, db: Session = Depends(get_db)) -> AnalysisDetailResponse:
    detail = get_analysis_detail(db=db, analysis_id=analysis_id)
    if not detail:
        raise HTTPException(status_code=404, detail="Analysis record not found.")
    return detail
