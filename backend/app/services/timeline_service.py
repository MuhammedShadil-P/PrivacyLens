"""Privacy Timeline service grouping owned analyzed builds and DEMO version history.

Never invents unreleased versions or claims an update occurred without stored evidence.
"""

from typing import Any

from sqlalchemy import or_, select
from sqlalchemy.orm import Session, joinedload

from app.models import AnalysisJob, AnalysisResult, Application


def _build_package_index(db: Session, owner_key: str | None = None) -> dict[str, dict[str, Any]]:
    stmt = select(AnalysisJob)
    if owner_key:
        stmt = stmt.where(or_(AnalysisJob.is_demo.is_(True), AnalysisJob.owner_key == owner_key))
    else:
        stmt = stmt.where(AnalysisJob.is_demo.is_(True))

    jobs = db.scalars(
        stmt.options(
            joinedload(AnalysisJob.application).joinedload(Application.version_history),
            joinedload(AnalysisJob.apk_file),
            joinedload(AnalysisJob.result).joinedload(AnalysisResult.permissions),
            joinedload(AnalysisJob.result).joinedload(AnalysisResult.certificates),
            joinedload(AnalysisJob.result).joinedload(AnalysisResult.risk_assessment),
        )
        .order_by(AnalysisJob.created_at.asc())
    ).unique().all()

    grouped: dict[str, dict[str, Any]] = {}
    for job in jobs:
        if job.status not in ("completed", "partial", "demo_completed"):
            continue
        res = job.result
        pkg = (
            res.package_name
            if res and res.package_name
            else (job.application.package_name if job.application else None)
        )
        if not pkg:
            continue

        entry = grouped.setdefault(
            pkg,
            {
                "package_name": pkg,
                "app_label": (
                    res.app_label
                    if res and res.app_label
                    else (job.application.name if job.application else pkg)
                ),
                "is_demo": job.is_demo,
                "builds": [],
                "demo_version_history": [],
            },
        )
        # Prefer real builds flag if any real analysis exists for this package
        if not job.is_demo:
            entry["is_demo"] = False

        perms = sorted({p.permission_name for p in res.permissions}) if res else []
        certs = (
            sorted({c.sha256_fingerprint.lower() for c in res.certificates if c.sha256_fingerprint})
            if res
            else []
        )
        score = res.risk_assessment.score if (res and res.risk_assessment) else None
        risk_level = res.risk_assessment.risk_level if (res and res.risk_assessment) else None

        entry["builds"].append(
            {
                "analysis_id": job.id,
                "analyzed_at": (job.completed_at or job.created_at).isoformat(),
                "version_name": res.version_name if res else None,
                "version_code": res.version_code if res else None,
                "sha256_hash": res.sha256_hash if res else None,
                "permissions_count": len(perms),
                "permissions": perms,
                "cert_fingerprints": certs,
                "risk_score": score,
                "risk_level": risk_level,
                "is_demo": job.is_demo,
            }
        )

        if job.application and job.application.version_history and not entry["demo_version_history"]:
            sorted_vh = sorted(job.application.version_history, key=lambda v: v.version_code or 0)
            entry["demo_version_history"] = [
                {
                    "id": v.id,
                    "version_name": v.version_name,
                    "version_code": v.version_code,
                    "released_note": v.released_note,
                    "permissions_count": v.permissions_count,
                    "risk_score": v.risk_score,
                    "is_demo": v.is_demo,
                }
                for v in sorted_vh
            ]

    return grouped


def list_timeline_packages(db: Session, owner_key: str | None = None) -> dict[str, Any]:
    grouped = _build_package_index(db, owner_key=owner_key)
    items = []
    for pkg, data in sorted(grouped.items(), key=lambda kv: (kv[1]["is_demo"], kv[0])):
        builds = data["builds"]
        items.append(
            {
                "package_name": pkg,
                "app_label": data["app_label"],
                "is_demo": data["is_demo"],
                "builds_count": len(builds),
                "demo_versions_count": len(data["demo_version_history"]),
                "latest_analyzed_at": builds[-1]["analyzed_at"] if builds else None,
                "latest_score": builds[-1]["risk_score"] if builds else None,
            }
        )
    return {
        "total": len(items),
        "items": items,
        "note": (
            "Timelines display only actually analyzed builds stored in PostgreSQL and clearly "
            "labeled DEMO snapshots. PrivacyLens never invents unreleased app versions."
        ),
    }


def get_package_timeline(
    db: Session,
    package_name: str,
    owner_key: str | None = None,
) -> dict[str, Any] | None:
    grouped = _build_package_index(db, owner_key=owner_key)
    data = grouped.get(package_name)
    if not data:
        return None

    builds_out = []
    prev_perms: set[str] | None = None
    prev_certs: set[str] | None = None
    prev_sha: str | None = None

    for b in data["builds"]:
        curr_perms = set(b["permissions"])
        curr_certs = set(b["cert_fingerprints"])
        diff: dict[str, Any] | None = None
        if prev_perms is not None:
            diff = {
                "added_permissions": sorted(curr_perms - prev_perms),
                "removed_permissions": sorted(prev_perms - curr_perms),
                "sha256_changed": bool(prev_sha and b["sha256_hash"] and prev_sha != b["sha256_hash"]),
                "certificate_changed": bool(prev_certs and curr_certs and prev_certs != curr_certs),
            }
        builds_out.append(
            {
                "analysis_id": b["analysis_id"],
                "analyzed_at": b["analyzed_at"],
                "version_name": b["version_name"],
                "version_code": b["version_code"],
                "sha256_hash": b["sha256_hash"],
                "permissions_count": b["permissions_count"],
                "risk_score": b["risk_score"],
                "risk_level": b["risk_level"],
                "is_demo": b["is_demo"],
                "diff_from_previous": diff,
            }
        )
        prev_perms = curr_perms
        prev_certs = curr_certs
        prev_sha = b["sha256_hash"]

    return {
        "package_name": data["package_name"],
        "app_label": data["app_label"],
        "is_demo": data["is_demo"],
        "builds": builds_out,
        "demo_version_history": data["demo_version_history"],
        "note": (
            "Chronological diffs compare stored builds sequentially. Single-build timelines show "
            "no diff until another build of the same package is analyzed."
        ),
    }
