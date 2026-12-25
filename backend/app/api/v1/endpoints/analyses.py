"""Analyses and sample demonstration reports endpoints."""

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.schemas.analysis import AnalysisDetailResponse, AnalysisListResponse
from app.services.analysis_service import get_analysis_detail, list_analyses

router = APIRouter(prefix="/analyses", tags=["analyses"])


@router.get("", response_model=AnalysisListResponse)
def get_analyses(
    include_demo: bool = Query(default=True),
    limit: int = Query(default=25, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
) -> AnalysisListResponse:
    return list_analyses(db=db, include_demo=include_demo, limit=limit, offset=offset)


@router.get("/{analysis_id}", response_model=AnalysisDetailResponse)
def get_analysis(analysis_id: str, db: Session = Depends(get_db)) -> AnalysisDetailResponse:
    detail = get_analysis_detail(db=db, analysis_id=analysis_id)
    if not detail:
        raise HTTPException(status_code=404, detail="Analysis record not found.")
    return detail
