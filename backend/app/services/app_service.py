"""Real app discovery, PostgreSQL caching, F-Droid metadata, and Play Store open-report service."""

from datetime import datetime, timedelta, timezone
import json
import re
from typing import Any

from fastapi import HTTPException
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.core.config import Settings, get_settings
from app.core.ownership import PUBLIC_CATALOG_OWNER_KEY
from app.core.security import extract_play_store_package_id
from app.models import (
    AnalysisJob,
    AnalysisResult,
    Application,
    DeclaredPermission,
    Report,
    SearchCache,
)
from app.providers.google_play import fetch_google_play_app_detail, search_google_play
from app.providers.permission_mapper import map_play_permissions_dict
from app.schemas.app import (
    AppSearchItem,
    ApplicationListResponse,
    ApplicationSummary,
    OpenAppResponse,
    PlayUrlInspectResponse,
)

CATALOG_NOTICE = (
    "Live results come from Google Play disclosures (unofficial scraper, cached 7 days) "
    "or imported F-Droid metadata. Play/F-Droid reports do NOT include APK SDK, tracker, "
    "or DEX code inspection."
)

_PACKAGE_RE = re.compile(r"^[a-zA-Z][a-zA-Z0-9_]*(\.[a-zA-Z0-9_]+)+$")


def _escape_like(term: str) -> str:
    return term.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")


def _utc_now() -> datetime:
    return datetime.now(timezone.utc)


def _is_stale(timestamp: datetime | None, ttl_days: int) -> bool:
    if timestamp is None:
        return True
    ts = timestamp if timestamp.tzinfo else timestamp.replace(tzinfo=timezone.utc)
    return (_utc_now() - ts) > timedelta(days=ttl_days)


def _to_search_item(row: Application) -> AppSearchItem:
    provider = row.source_provider or ("demo" if row.is_demo else "fdroid")
    ev_level = row.evidence_level or ("demo" if row.is_demo else "fdroid_metadata")
    return AppSearchItem(
        id=row.id,
        package_name=row.package_name,
        name=row.name,
        developer_name=row.developer_name,
        category=row.category,
        description=row.description,
        play_store_url=row.play_store_url,
        icon_accent=row.icon_accent,
        icon_url=row.icon_url,
        latest_version_name=row.latest_version_name,
        source_provider=provider,
        evidence_level=ev_level,
        permissions_status=row.permissions_status,
        is_demo=row.is_demo,
        is_cached=True,
    )


def _cached_play_search(
    db: Session,
    query: str,
    settings: Settings,
) -> tuple[list[dict[str, Any]], str | None]:
    norm_q = query.strip().lower()
    cache_key = f"google_play:search:{norm_q}"
    now = _utc_now()

    cached = db.scalar(select(SearchCache).where(SearchCache.cache_key == cache_key))
    if cached:
        exp = cached.expires_at if cached.expires_at.tzinfo else cached.expires_at.replace(tzinfo=timezone.utc)
        if exp > now:
            try:
                return json.loads(cached.results_json), None
            except json.JSONDecodeError:
                pass

    items, warning = search_google_play(
        query,
        n_hits=10,
        timeout_seconds=settings.play_scraper_timeout_seconds,
    )
    if items:
        expires_at = now + timedelta(days=settings.catalog_cache_ttl_days)
        if cached:
            cached.results_json = json.dumps(items)
            cached.expires_at = expires_at
        else:
            db.add(
                SearchCache(
                    cache_key=cache_key,
                    provider="google_play",
                    query=norm_q[:200],
                    results_json=json.dumps(items),
                    expires_at=expires_at,
                )
            )
        db.commit()
    elif cached and warning:
        # Serve stale cached data gracefully when Play is unreachable
        try:
            return json.loads(cached.results_json), f"{warning} (Serving older cached results.)"
        except json.JSONDecodeError:
            pass
    return items, warning


def list_applications(
    db: Session,
    q: str | None = None,
    category: str | None = None,
    source: str = "all",
    include_demo: bool = False,
    limit: int = 25,
    offset: int = 0,
    settings: Settings | None = None,
) -> ApplicationListResponse:
    """Search local PUBLIC_CATALOG (F-Droid + cached Play) and live Google Play results.

    Demo apps are HIDDEN by default (`include_demo=False`).
    """
    active_settings = settings or get_settings()
    source_norm = (source or "all").strip().lower()

    allowed_clauses = [Application.data_origin == "PUBLIC_CATALOG"]
    if include_demo:
        allowed_clauses.append(Application.is_demo.is_(True))

    stmt = select(Application).where(or_(*allowed_clauses))

    if source_norm in ("google_play", "fdroid"):
        stmt = stmt.where(Application.source_provider == source_norm)

    if category and category.lower() != "all":
        stmt = stmt.where(func.lower(Application.category) == category.strip().lower())

    if q and q.strip():
        escaped = _escape_like(q.strip().lower())
        pattern = f"%{escaped}%"
        stmt = stmt.where(
            or_(
                func.lower(Application.name).like(pattern, escape="\\"),
                func.lower(Application.package_name).like(pattern, escape="\\"),
                func.lower(Application.developer_name).like(pattern, escape="\\"),
            )
        )

    local_rows = db.scalars(
        stmt.order_by(Application.is_demo.asc(), Application.last_fetched_at.desc(), Application.created_at.desc())
        .limit(limit + offset)
    ).all()

    items: list[AppSearchItem] = [_to_search_item(row) for row in local_rows]
    seen_packages = {item.package_name.lower() for item in items}
    warning: str | None = None

    should_query_play = (
        bool(q and len(q.strip()) >= 2)
        and source_norm in ("all", "google_play")
        and active_settings.enable_live_play_search
    )
    if should_query_play:
        play_items, warning = _cached_play_search(db, q.strip(), active_settings)
        for p in play_items:
            pkg = str(p.get("package_name") or "").strip()
            if not pkg or pkg.lower() in seen_packages:
                continue
            if category and category.lower() != "all":
                if str(p.get("category") or "").lower() != category.strip().lower():
                    continue
            seen_packages.add(pkg.lower())
            items.append(
                AppSearchItem(
                    package_name=pkg,
                    name=str(p.get("name") or pkg),
                    developer_name=str(p.get("developer_name") or "Unknown"),
                    category=str(p.get("category") or "Utilities"),
                    description=p.get("description"),
                    play_store_url=p.get("play_store_url"),
                    icon_accent="violet",
                    icon_url=p.get("icon_url"),
                    source_provider="google_play",
                    evidence_level="play_store_disclosure",
                    permissions_status=None,
                    is_demo=False,
                    is_cached=False,
                )
            )

    total = len(items)
    paged = items[offset : offset + limit]
    return ApplicationListResponse(
        items=paged,
        total=total,
        demo_notice=CATALOG_NOTICE,
        warning=warning,
        source_filter=source_norm,
        include_demo=include_demo,
    )


def get_application_by_id(db: Session, app_id: str) -> ApplicationSummary | None:
    row = db.scalar(
        select(Application).where(
            Application.id == app_id,
            or_(Application.is_demo.is_(True), Application.data_origin == "PUBLIC_CATALOG"),
        )
    )
    if not row:
        return None
    return ApplicationSummary.model_validate(row)


def _upsert_catalog_report(
    db: Session,
    app_row: Application,
    evidence_level: str,
    perm_entries: list[dict[str, Any]],
    permissions_status: str,
) -> AnalysisJob:
    """Create or refresh a PUBLIC_CATALOG report without ever claiming SDK/DEX/cert evidence."""
    existing_job = db.scalar(
        select(AnalysisJob).where(
            AnalysisJob.application_id == app_row.id,
            AnalysisJob.owner_key == PUBLIC_CATALOG_OWNER_KEY,
            AnalysisJob.is_demo.is_(False),
        )
    )
    if existing_job:
        db.delete(existing_job)
        db.flush()

    now = _utc_now()
    if evidence_level == "play_store_disclosure":
        engine_version = "google-play-disclosure-v1"
        source_label = "Play Store disclosure"
        disclaimer = (
            "PLAY STORE DISCLOSURE ONLY — Metadata and permission groups come from Google Play's "
            "public listing (via unofficial scraper). No APK binary was scanned; SDKs, trackers, "
            "certificates, and code references are NOT available."
        )
        limitations = [
            "Google Play returns human-readable permission groups/descriptions, not exact AndroidManifest.xml strings.",
            "Unmapped descriptions are preserved verbatim and marked as unmapped_disclosure.",
            "No APK binary was analyzed — SDKs, trackers, DEX code, and certificates are NOT checked.",
        ]
    else:
        engine_version = "fdroid-metadata-v1"
        source_label = "F-Droid metadata"
        disclaimer = (
            "F-DROID METADATA ONLY — Exact declared permission names come from the official "
            "F-Droid repository index. No APK binary was executed or scanned for SDKs, trackers, "
            "certificates, or DEX code references."
        )
        limitations = [
            "Permissions reflect F-Droid repository index metadata for the listed version.",
            "No APK binary was analyzed — SDKs, trackers, DEX code, and certificates are NOT checked.",
        ]

    if permissions_status != "available" or not perm_entries:
        summary = (
            f"{source_label} for {app_row.name}: permissions are UNAVAILABLE from the provider "
            "(this does NOT mean the app requires no permissions or is safe)."
        )
        limitations.insert(
            0,
            "Provider returned no permissions — displayed as unavailable, never as safe or zero-permission.",
        )
    else:
        summary = (
            f"{source_label} for {app_row.name}: {len(perm_entries)} permission "
            f"{'disclosure(s)' if evidence_level == 'play_store_disclosure' else 'declaration(s)'} recorded."
        )

    job = AnalysisJob(
        application_id=app_row.id,
        status="completed" if permissions_status == "available" else "partial",
        progress_pct=100,
        current_step=f"Loaded from {source_label}",
        status_message=summary,
        engine_version=engine_version,
        owner_key=PUBLIC_CATALOG_OWNER_KEY,
        is_demo=False,
        started_at=now,
        completed_at=now,
    )
    db.add(job)
    db.flush()

    result = AnalysisResult(
        analysis_job_id=job.id,
        package_name=app_row.package_name,
        app_label=app_row.name,
        version_name=app_row.latest_version_name,
        version_code=app_row.latest_version_code,
        manifest_present=True if (evidence_level == "fdroid_metadata" and permissions_status == "available") else None,
        summary=summary,
        disclaimer=disclaimer,
        total_permissions=len(perm_entries),
        sensitive_permissions=None,
        detected_sdks_count=0,
        total_components=0,
        total_certificates=0,
        evidence_level=evidence_level,
        extraction_status_json=json.dumps(
            {
                "metadata": "complete",
                "permissions": "complete" if permissions_status == "available" else "unavailable",
                "sdk_detection": "unavailable",
                "dex_inspection": "unavailable",
                "certificates": "unavailable",
            }
        ),
        limitations_json=json.dumps(limitations),
        is_demo=False,
    )
    db.add(result)
    db.flush()

    for entry in perm_entries:
        db.add(
            DeclaredPermission(
                analysis_result_id=result.id,
                permission_name=entry["permission_name"][:220],
                category=entry.get("group"),
                plain_explanation=entry.get("original_text"),
                source=source_label,
                source_element="google_play_disclosure" if evidence_level == "play_store_disclosure" else "fdroid_uses_permission",
                extraction_status=entry.get("extraction_status", "extracted"),
                occurrence_count=1,
            )
        )

    db.add(
        Report(
            analysis_job_id=job.id,
            title=f"{app_row.name} — {source_label}",
            format="web",
            is_demo=False,
        )
    )
    db.commit()
    db.refresh(job)
    return job


def open_catalog_app_report(
    db: Session,
    package_name: str,
    source: str = "auto",
    settings: Settings | None = None,
) -> OpenAppResponse:
    """Save/refresh a real app as PUBLIC_CATALOG and create/return its honest evidence-level report."""
    active_settings = settings or get_settings()
    pkg = package_name.strip()
    if not _PACKAGE_RE.match(pkg):
        raise HTTPException(status_code=400, detail="Enter a valid Android package identifier (e.g. org.mozilla.firefox).")

    existing = db.scalar(select(Application).where(Application.package_name == pkg))
    cache_status = "cached"

    # Case 1: F-Droid local record (exact metadata, no Play scraping required)
    if existing and existing.source_provider == "fdroid" and source in ("auto", "fdroid"):
        raw_perms: list[str] = []
        if existing.raw_permissions_json:
            try:
                parsed = json.loads(existing.raw_permissions_json)
                if isinstance(parsed, list):
                    raw_perms = [str(p) for p in parsed]
            except json.JSONDecodeError:
                raw_perms = []
        perm_entries = [
            {
                "permission_name": p,
                "group": None,
                "original_text": f"Exact permission listed in F-Droid metadata: {p}",
                "extraction_status": "extracted",
            }
            for p in raw_perms
        ]
        p_status = "available" if perm_entries else "unavailable"
        job = _upsert_catalog_report(db, existing, "fdroid_metadata", perm_entries, p_status)
        return OpenAppResponse(
            application=ApplicationSummary.model_validate(existing),
            analysis_job_id=job.id,
            evidence_level="fdroid_metadata",
            permissions_status=p_status,
            permissions_count=len(perm_entries),
            cache_status="fdroid_local",
            message="Opened official F-Droid metadata report (no APK binary scanned).",
        )

    # Case 2: Google Play cached record fresh within 7 days
    if (
        existing
        and existing.data_origin == "PUBLIC_CATALOG"
        and existing.source_provider == "google_play"
        and not _is_stale(existing.last_fetched_at, active_settings.catalog_cache_ttl_days)
        and source in ("auto", "google_play")
    ):
        existing_job = db.scalar(
            select(AnalysisJob).where(
                AnalysisJob.application_id == existing.id,
                AnalysisJob.owner_key == PUBLIC_CATALOG_OWNER_KEY,
            )
        )
        if existing_job:
            p_status = existing.permissions_status or "unavailable"
            raw_dict = json.loads(existing.raw_permissions_json) if existing.raw_permissions_json else None
            mapped = map_play_permissions_dict(raw_dict)
            return OpenAppResponse(
                application=ApplicationSummary.model_validate(existing),
                analysis_job_id=existing_job.id,
                evidence_level="play_store_disclosure",
                permissions_status=p_status,
                permissions_count=len(mapped),
                cache_status="cached",
                message="Loaded cached Play Store disclosure report (refreshes after 7 days).",
            )

    # Case 3: Fetch fresh Google Play metadata + permissions disclosure
    if source == "fdroid":
        raise HTTPException(status_code=404, detail="This package is not in the imported F-Droid catalog.")

    detail, err = fetch_google_play_app_detail(
        pkg,
        timeout_seconds=active_settings.play_scraper_timeout_seconds,
    )
    if not detail:
        raise HTTPException(status_code=503, detail=err or "Could not load app from Google Play.")

    now = _utc_now()
    raw_perms_dict = detail.get("raw_permissions")
    mapped = map_play_permissions_dict(raw_perms_dict)
    p_status = "available" if mapped else "unavailable"
    perm_entries = [
        {
            "permission_name": m.permission_name,
            "group": m.group,
            "original_text": m.original_text,
            "extraction_status": m.extraction_status,
        }
        for m in mapped
    ]

    if existing and not existing.is_demo:
        existing.name = detail["name"]
        existing.developer_name = detail["developer_name"]
        existing.category = detail["category"]
        existing.description = detail["description"]
        existing.play_store_url = detail["play_store_url"]
        existing.icon_url = detail["icon_url"]
        existing.latest_version_name = detail["latest_version_name"]
        existing.data_origin = "PUBLIC_CATALOG"
        existing.source_provider = "google_play"
        existing.evidence_level = "play_store_disclosure"
        existing.permissions_status = p_status
        existing.raw_permissions_json = json.dumps(raw_perms_dict) if raw_perms_dict else None
        existing.last_fetched_at = now
        app_row = existing
    else:
        app_row = Application(
            package_name=detail["package_name"],
            name=detail["name"],
            developer_name=detail["developer_name"],
            category=detail["category"],
            description=detail["description"],
            play_store_url=detail["play_store_url"],
            icon_accent="violet",
            icon_url=detail["icon_url"],
            latest_version_name=detail["latest_version_name"],
            is_demo=False,
            data_origin="PUBLIC_CATALOG",
            source_provider="google_play",
            evidence_level="play_store_disclosure",
            permissions_status=p_status,
            raw_permissions_json=json.dumps(raw_perms_dict) if raw_perms_dict else None,
            last_fetched_at=now,
        )
        db.add(app_row)
        db.flush()

    cache_status = "refreshed"
    job = _upsert_catalog_report(db, app_row, "play_store_disclosure", perm_entries, p_status)
    return OpenAppResponse(
        application=ApplicationSummary.model_validate(app_row),
        analysis_job_id=job.id,
        evidence_level="play_store_disclosure",
        permissions_status=p_status,
        permissions_count=len(perm_entries),
        cache_status=cache_status,
        message=(
            "Saved Play Store disclosure report (no APK binary scanned)."
            if p_status == "available"
            else "Saved Play Store metadata. Permissions were unavailable from Google Play — this does NOT mean the app is safe."
        ),
    )


def inspect_play_store_url(db: Session, url: str) -> PlayUrlInspectResponse:
    package_name = extract_play_store_package_id(url)
    if not package_name:
        return PlayUrlInspectResponse(
            valid_url=False,
            package_name=None,
            matched_application=None,
            binary_available=False,
            explanation=(
                "Please enter a valid Google Play app URL such as "
                "https://play.google.com/store/apps/details?id=org.mozilla.firefox."
            ),
        )

    matched = db.scalar(
        select(Application).where(
            Application.package_name == package_name,
            or_(Application.is_demo.is_(True), Application.data_origin == "PUBLIC_CATALOG"),
        )
    )
    matched_schema = ApplicationSummary.model_validate(matched) if matched else None

    if matched_schema and matched_schema.is_demo:
        explanation = (
            f"Extracted package ID '{package_name}' and matched an illustrative DEMO record. "
            "Important: a Google Play URL does not automatically provide the APK binary."
        )
    elif matched_schema:
        explanation = (
            f"Extracted package ID '{package_name}' and matched a cached {matched_schema.source_provider or 'catalog'} record. "
            "Click 'Open Report' to view its disclosure/metadata report. No APK binary is provided by a Play URL."
        )
    else:
        explanation = (
            f"Extracted package ID '{package_name}'. Click 'Fetch & Open Play Report' to retrieve "
            "public Play Store disclosures (cached 7 days). A Play URL does NOT provide the APK binary."
        )

    return PlayUrlInspectResponse(
        valid_url=True,
        package_name=package_name,
        matched_application=matched_schema,
        binary_available=False,
        evidence_level=matched_schema.evidence_level if matched_schema else "play_store_disclosure",
        permissions_status=matched_schema.permissions_status if matched_schema else None,
        explanation=explanation,
    )
