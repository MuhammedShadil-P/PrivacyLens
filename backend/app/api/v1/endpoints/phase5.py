"""Comparison Studio, Privacy Timeline, and PDF report export endpoints."""

import json
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Response, status
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.ownership import can_read_record, can_write_record, get_or_create_owner_key, get_owner_key
from app.database.session import get_db
from app.intelligence.comparison import build_comparison_diff
from app.models import Comparison
from app.reports.pdf_generator import build_safe_pdf_filename, generate_analysis_pdf
from app.services.analysis_service import get_analysis_detail
from app.services.timeline_service import get_package_timeline, list_timeline_packages

router = APIRouter(tags=["comparisons-timeline-reports"])


class CreateComparisonRequest(BaseModel):
    analysis_a_id: str = Field(..., min_length=8, max_length=64)
    analysis_b_id: str = Field(..., min_length=8, max_length=64)
    label: Optional[str] = Field(default=None, max_length=200)


@router.post("/comparisons", status_code=status.HTTP_201_CREATED)
def create_comparison(
    payload: CreateComparisonRequest,
    db: Session = Depends(get_db),
    owner_key: str = Depends(get_or_create_owner_key),
) -> dict:
    """Compute and persist a side-by-side comparison between two accessible analyses."""
    if payload.analysis_a_id == payload.analysis_b_id:
        raise HTTPException(status_code=400, detail="Choose two different analyses to compare.")

    detail_a = get_analysis_detail(db=db, analysis_id=payload.analysis_a_id, owner_key=owner_key)
    detail_b = get_analysis_detail(db=db, analysis_id=payload.analysis_b_id, owner_key=owner_key)
    if not detail_a or not detail_b:
        raise HTTPException(status_code=404, detail="One or both selected analyses were not found.")

    diff = build_comparison_diff(detail_a, detail_b)
    label = (
        payload.label.strip()
        if payload.label and payload.label.strip()
        else f"{diff['analysis_a']['label']} vs {diff['analysis_b']['label']}"
    )[:200]

    record = Comparison(
        analysis_a_id=detail_a.id,
        analysis_b_id=detail_b.id,
        label=label,
        summary_json=json.dumps(diff),
        owner_key=owner_key,
        is_demo=bool(detail_a.is_demo or detail_b.is_demo),
    )
    db.add(record)
    db.commit()
    db.refresh(record)
    return {
        "id": record.id,
        "label": record.label,
        "is_demo": record.is_demo,
        "created_at": record.created_at,
        "diff": diff,
    }


@router.get("/comparisons")
def list_comparisons(
    db: Session = Depends(get_db),
    owner_key: str | None = Depends(get_owner_key),
) -> dict:
    if not owner_key:
        return {"total": 0, "items": []}

    rows = db.scalars(
        select(Comparison)
        .where(Comparison.owner_key == owner_key)
        .order_by(Comparison.created_at.desc())
        .limit(30)
    ).all()
    items = []
    for r in rows:
        diff = json.loads(r.summary_json)
        items.append(
            {
                "id": r.id,
                "label": r.label,
                "analysis_a_id": r.analysis_a_id,
                "analysis_b_id": r.analysis_b_id,
                "is_demo": r.is_demo,
                "created_at": r.created_at,
                "score_delta": diff.get("score_delta"),
                "added_permissions_count": len((diff.get("permissions") or {}).get("added") or []),
                "removed_permissions_count": len((diff.get("permissions") or {}).get("removed") or []),
            }
        )
    return {"total": len(items), "items": items}


@router.get("/comparisons/{comparison_id}")
def get_comparison(
    comparison_id: str,
    db: Session = Depends(get_db),
    owner_key: str | None = Depends(get_owner_key),
) -> dict:
    row = db.get(Comparison, comparison_id)
    if not row:
        raise HTTPException(status_code=404, detail="Saved comparison not found.")
    if not can_read_record(row.owner_key, owner_key, False):
        raise HTTPException(status_code=403, detail="You do not have permission to view this comparison.")
    return {
        "id": row.id,
        "label": row.label,
        "is_demo": row.is_demo,
        "created_at": row.created_at,
        "diff": json.loads(row.summary_json),
    }


@router.delete("/comparisons/{comparison_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_comparison(
    comparison_id: str,
    db: Session = Depends(get_db),
    owner_key: str | None = Depends(get_owner_key),
) -> None:
    row = db.get(Comparison, comparison_id)
    if not row:
        raise HTTPException(status_code=404, detail="Saved comparison not found.")
    if not can_write_record(row.owner_key, owner_key, False):
        raise HTTPException(status_code=403, detail="You do not have permission to delete this comparison.")
    db.delete(row)
    db.commit()


@router.get("/timeline")
def get_timeline_index(
    db: Session = Depends(get_db),
    owner_key: str | None = Depends(get_owner_key),
) -> dict:
    return list_timeline_packages(db=db, owner_key=owner_key)


@router.get("/timeline/{package_name}")
def read_package_timeline(
    package_name: str,
    db: Session = Depends(get_db),
    owner_key: str | None = Depends(get_owner_key),
) -> dict:
    if not package_name or len(package_name) > 180:
        raise HTTPException(status_code=400, detail="Invalid package name.")
    result = get_package_timeline(db=db, package_name=package_name, owner_key=owner_key)
    if not result:
        raise HTTPException(status_code=404, detail="No analyzed builds found for this package.")
    return result


@router.get("/reports/{analysis_id}/pdf")
def download_report_pdf(
    analysis_id: str,
    db: Session = Depends(get_db),
    owner_key: str | None = Depends(get_owner_key),
) -> Response:
    detail = get_analysis_detail(db=db, analysis_id=analysis_id, owner_key=owner_key)
    if not detail:
        raise HTTPException(status_code=404, detail="Analysis report not found.")

    pdf_bytes = generate_analysis_pdf(detail)
    filename = build_safe_pdf_filename(detail)
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={
            "Content-Disposition": f'attachment; filename="{filename}"',
            "X-Content-Type-Options": "nosniff",
        },
    )
