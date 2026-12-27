"""SDK catalog and App Identity & Clone Watch endpoints."""

from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel, Field
from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from app.core.ownership import can_read_record, can_write_record, get_or_create_owner_key, get_owner_key
from app.database.session import get_db
from app.intelligence.identity import compare_app_identity, evaluate_against_references
from app.intelligence.sdk_detector import SDK_CATALOG
from app.models import IdentityReference
from app.services.analysis_service import get_analysis_detail

router = APIRouter(tags=["security-intelligence"])


class CreateIdentityReferenceRequest(BaseModel):
    package_name: str = Field(..., min_length=3, max_length=180)
    display_name: str = Field(..., min_length=1, max_length=200)
    developer_name: Optional[str] = Field(default=None, max_length=160)
    expected_cert_sha256: Optional[str] = Field(default=None, max_length=64)
    distribution_source: str = Field(default="user_submitted", max_length=80)
    notes: Optional[str] = Field(default=None, max_length=500)


class IdentityCompareRequest(BaseModel):
    analysis_id: Optional[str] = Field(default=None, max_length=64)
    reference_id: Optional[str] = Field(default=None, max_length=64)
    target_name: Optional[str] = Field(default=None, max_length=200)
    target_package: Optional[str] = Field(default=None, max_length=180)
    target_cert_sha256: Optional[str] = Field(default=None, max_length=64)


@router.get("/sdks/catalog")
def list_sdk_catalog(
    category: str | None = Query(default=None, max_length=64),
    q: str | None = Query(default=None, max_length=120),
) -> dict:
    """Browse neutral Android SDK/library signatures recognized by PrivacyLens."""
    items = list(SDK_CATALOG)
    if category and category.lower() != "all":
        cat_lower = category.strip().lower()
        items = [s for s in items if s.category.lower() == cat_lower]
    if q and q.strip():
        needle = q.strip().lower()
        items = [
            s
            for s in items
            if needle in s.sdk_name.lower()
            or needle in s.vendor.lower()
            or needle in s.category.lower()
            or any(needle in p.lower() for p in s.prefixes)
        ]

    categories = sorted({s.category for s in SDK_CATALOG})
    return {
        "total": len(items),
        "categories": categories,
        "items": [s.to_dict() for s in items],
        "note": (
            "SDK signatures describe common Android libraries neutrally. Presence of analytics, "
            "networking, or ad SDKs never proves malicious behavior or actual data transmission."
        ),
    }


@router.get("/identity/references")
def list_identity_references(
    db: Session = Depends(get_db),
    owner_key: str | None = Depends(get_owner_key),
) -> dict:
    """List DEMO references plus references owned by the current visitor."""
    stmt = select(IdentityReference)
    if owner_key:
        stmt = stmt.where(
            or_(IdentityReference.is_demo.is_(True), IdentityReference.owner_key == owner_key)
        )
    else:
        stmt = stmt.where(IdentityReference.is_demo.is_(True))

    rows = db.scalars(
        stmt.order_by(IdentityReference.is_demo.asc(), IdentityReference.display_name.asc())
    ).all()
    return {
        "total": len(rows),
        "items": [
            {
                "id": r.id,
                "package_name": r.package_name,
                "display_name": r.display_name,
                "developer_name": r.developer_name,
                "expected_cert_sha256": r.expected_cert_sha256,
                "distribution_source": r.distribution_source,
                "verification_status": r.verification_status,
                "notes": r.notes,
                "is_demo": r.is_demo,
            }
            for r in rows
        ],
    }


@router.post("/identity/references", status_code=status.HTTP_201_CREATED)
def create_identity_reference(
    payload: CreateIdentityReferenceRequest,
    db: Session = Depends(get_db),
    owner_key: str = Depends(get_or_create_owner_key),
) -> dict:
    """Register a private reference identity scoped to the current user or guest."""
    cert = payload.expected_cert_sha256.strip().lower() if payload.expected_cert_sha256 else None
    if cert and (len(cert) != 64 or any(c not in "0123456789abcdef" for c in cert)):
        raise HTTPException(
            status_code=400,
            detail="expected_cert_sha256 must be a 64-character hexadecimal SHA-256 fingerprint.",
        )

    row = IdentityReference(
        package_name=payload.package_name.strip(),
        display_name=payload.display_name.strip(),
        developer_name=payload.developer_name.strip() if payload.developer_name else None,
        expected_cert_sha256=cert,
        distribution_source=payload.distribution_source.strip() or "user_submitted",
        verification_status="unverified",
        notes=payload.notes.strip() if payload.notes else None,
        owner_key=owner_key,
        is_demo=False,
    )
    db.add(row)
    db.commit()
    db.refresh(row)
    return {
        "id": row.id,
        "package_name": row.package_name,
        "display_name": row.display_name,
        "developer_name": row.developer_name,
        "expected_cert_sha256": row.expected_cert_sha256,
        "distribution_source": row.distribution_source,
        "verification_status": row.verification_status,
        "notes": row.notes,
        "is_demo": row.is_demo,
    }


@router.delete("/identity/references/{ref_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_identity_reference(
    ref_id: str,
    db: Session = Depends(get_db),
    owner_key: str | None = Depends(get_owner_key),
) -> None:
    """Delete a user-owned identity reference (DEMO and other visitors' refs are protected)."""
    row = db.get(IdentityReference, ref_id)
    if not row:
        raise HTTPException(status_code=404, detail="Reference identity not found.")
    if not can_write_record(row.owner_key, owner_key, row.is_demo):
        raise HTTPException(
            status_code=403,
            detail="You do not have permission to delete this reference identity.",
        )
    db.delete(row)
    db.commit()


@router.post("/identity/compare")
def run_identity_compare(
    payload: IdentityCompareRequest,
    db: Session = Depends(get_db),
    owner_key: str | None = Depends(get_owner_key),
) -> dict:
    """Compare an accessible app or ad-hoc identity attributes against DEMO or owned refs."""
    t_name = payload.target_name
    t_pkg = payload.target_package
    t_cert = payload.target_cert_sha256

    if payload.analysis_id:
        detail = get_analysis_detail(db=db, analysis_id=payload.analysis_id, owner_key=owner_key)
        if not detail:
            raise HTTPException(status_code=404, detail="Analysis record not found.")
        t_name = t_name or detail.app_label or detail.original_filename
        t_pkg = t_pkg or detail.package_name
        if not t_cert:
            extracted = next(
                (c.sha256_fingerprint for c in detail.certificates if c.sha256_fingerprint),
                None,
            )
            t_cert = extracted

    if payload.reference_id:
        ref = db.get(IdentityReference, payload.reference_id)
        if not ref:
            raise HTTPException(status_code=404, detail="Reference identity not found.")
        if not can_read_record(ref.owner_key, owner_key, ref.is_demo):
            raise HTTPException(
                status_code=403,
                detail="You do not have permission to use this reference identity.",
            )
        comparison = compare_app_identity(
            target_name=t_name,
            target_package=t_pkg,
            target_cert_sha256=t_cert,
            ref_name=ref.display_name,
            ref_package=ref.package_name,
            ref_cert_sha256=ref.expected_cert_sha256,
            ref_verification_status=ref.verification_status,
        ).to_dict()
        comparison["reference_id"] = ref.id
        comparison["is_demo"] = ref.is_demo
        return {
            "target": {"app_label": t_name, "package_name": t_pkg, "cert_sha256": t_cert},
            "result": comparison,
        }

    stmt = select(IdentityReference)
    if owner_key:
        stmt = stmt.where(
            or_(IdentityReference.is_demo.is_(True), IdentityReference.owner_key == owner_key)
        )
    else:
        stmt = stmt.where(IdentityReference.is_demo.is_(True))

    refs = db.scalars(stmt).all()
    ref_dicts = [
        {
            "id": r.id,
            "package_name": r.package_name,
            "display_name": r.display_name,
            "expected_cert_sha256": r.expected_cert_sha256,
            "verification_status": r.verification_status,
            "is_demo": r.is_demo,
        }
        for r in refs
    ]
    return {
        "target": {"app_label": t_name, "package_name": t_pkg, "cert_sha256": t_cert},
        "result": evaluate_against_references(t_name, t_pkg, t_cert, ref_dicts),
    }
