"""Analysis queue management, status, metadata, permissions, and detail service."""

import json
from typing import Any

from fastapi import HTTPException
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session, joinedload

from app.analyzer import ANALYZER_ENGINE_VERSION
from app.core.config import Settings, get_settings
from app.core.ownership import PUBLIC_CATALOG_OWNER_KEY, can_read_record, can_write_record
from app.models import APKFile, AnalysisJob, AnalysisResult, Application, Comparison
from app.services.queue_dispatcher import dispatch_analysis_job
from app.schemas.analysis import (
    APKCertificateSchema,
    APKComponentSchema,
    AnalysisDetailResponse,
    AnalysisListResponse,
    AnalysisMetadataResponse,
    AnalysisPermissionsResponse,
    AnalysisStatusResponse,
    AnalysisSummary,
    CodeEvidenceSchema,
    DeclaredPermissionSchema,
    IntentFilterSchema,
    MetadataEvidenceFieldSchema,
    RiskAssessmentSchema,
    SDKDetectionSchema,
    SigningSummarySchema,
    VersionHistorySchema,
)
from app.schemas.app import ApplicationSummary

DEMO_ANALYSES_NOTICE = (
    "Records marked DEMO are illustrative demonstration fixtures. "
    "Real static analyses (is_demo=false) are extracted by the isolated Androguard worker."
)

DECLARED_VS_RUNTIME_NOTE = (
    "Declared permissions reflect entries listed in AndroidManifest.xml only. "
    "They do NOT prove that a permission is granted, exercised at runtime, or indicative of malice."
)


def _safe_json_loads(raw: str | None, default: Any) -> Any:
    if not raw:
        return default
    try:
        return json.loads(raw)
    except (json.JSONDecodeError, TypeError):
        return default


def enqueue_analysis_job(
    db: Session,
    apk_file_id: str,
    settings: Settings | None = None,
    owner_key: str | None = None,
) -> AnalysisStatusResponse:
    """Create and enqueue a new isolated static analysis job for an uploaded APK."""
    active_settings = settings or get_settings()
    apk_file = db.get(APKFile, apk_file_id)
    if not apk_file:
        raise HTTPException(status_code=404, detail="Uploaded APK record not found.")
    if apk_file.is_demo:
        raise HTTPException(status_code=400, detail="Demo records cannot be queued for real APK parsing.")
    if not can_write_record(apk_file.owner_key, owner_key, apk_file.is_demo):
        raise HTTPException(status_code=403, detail="You do not have permission to analyze this upload.")
    if apk_file.binary_deleted:
        raise HTTPException(
            status_code=410,
            detail=(
                "The raw APK binary was automatically removed after analysis for your privacy. "
                "Upload the .apk file again to run a fresh analysis."
            ),
        )

    job = AnalysisJob(
        apk_file_id=apk_file.id,
        status="queued",
        progress_pct=0,
        current_step="Queued for isolated static analyzer worker",
        status_message="Queued for static APK analysis in an isolated subprocess.",
        engine_version=ANALYZER_ENGINE_VERSION,
        owner_key=owner_key or apk_file.owner_key,
        is_demo=False,
    )
    db.add(job)
    db.commit()
    db.refresh(job)
    dispatched = dispatch_analysis_job(job.id, active_settings)
    backend_mode = active_settings.queue_backend.lower()
    if backend_mode == "celery" and not dispatched:
        job.status_message = (
            "Saved in database queue, but Redis/Celery broker dispatch failed. "
            "Retry once the queue broker is reachable."
        )
        db.commit()
        db.refresh(job)
    elif backend_mode == "inline" and not dispatched:
        job.status = "awaiting_start"
        job.current_step = "Queue busy — retry shortly"
        job.status_message = "Inline analyzer queue is full. Please try again shortly."
        db.commit()
        db.refresh(job)
    return _to_status_response(job)


def retry_analysis_job(
    db: Session,
    analysis_id: str,
    settings: Settings | None = None,
    owner_key: str | None = None,
) -> AnalysisStatusResponse:
    """Start or re-queue an existing owned real APK analysis job."""
    active_settings = settings or get_settings()
    job = db.get(AnalysisJob, analysis_id)
    if not job:
        raise HTTPException(status_code=404, detail="Analysis job not found.")
    if job.is_demo:
        raise HTTPException(status_code=400, detail="DEMO fixtures cannot be re-analyzed.")
    if not can_write_record(job.owner_key, owner_key, job.is_demo):
        raise HTTPException(status_code=403, detail="You do not have permission to start or retry this analysis.")
    if not job.apk_file_id:
        raise HTTPException(status_code=400, detail="Associated APK file is unavailable.")
    apk_file = db.get(APKFile, job.apk_file_id)
    if apk_file and apk_file.binary_deleted:
        raise HTTPException(
            status_code=410,
            detail=(
                "The raw APK binary was automatically removed after analysis for your privacy. "
                "Upload the .apk file again to re-analyze."
            ),
        )
    if job.status == "processing":
        raise HTTPException(status_code=409, detail="Analysis job is currently processing.")

    was_awaiting = job.status == "awaiting_start"
    job.status = "queued"
    job.progress_pct = 0
    job.current_step = "Queued for isolated static analyzer worker"
    job.status_message = (
        "Started static APK analysis in an isolated subprocess."
        if was_awaiting
        else "Re-queued for static APK analysis & privacy intelligence."
    )
    job.error_code = None
    job.error_message = None
    job.started_at = None
    job.completed_at = None
    job.duration_ms = None
    if not was_awaiting:
        job.retry_count = (job.retry_count or 0) + 1
    db.commit()
    db.refresh(job)
    dispatched = dispatch_analysis_job(job.id, active_settings)
    backend_mode = active_settings.queue_backend.lower()
    if backend_mode == "celery" and not dispatched:
        job.status_message = (
            "Saved in database queue, but Redis/Celery broker dispatch failed. "
            "Retry once the queue broker is reachable."
        )
        db.commit()
        db.refresh(job)
    elif backend_mode == "inline" and not dispatched:
        job.status = "awaiting_start"
        job.current_step = "Queue busy — retry shortly"
        job.status_message = "Inline analyzer queue is full. Please try again shortly."
        db.commit()
        db.refresh(job)
    return _to_status_response(job)


def delete_analysis_job(
    db: Session,
    analysis_id: str,
    owner_key: str | None = None,
) -> None:
    job = db.get(AnalysisJob, analysis_id)
    if not job:
        raise HTTPException(status_code=404, detail="Analysis job not found.")
    if not can_write_record(job.owner_key, owner_key, job.is_demo):
        raise HTTPException(status_code=403, detail="You do not have permission to delete this analysis.")
    if job.status == "processing":
        raise HTTPException(status_code=409, detail="Cannot delete an analysis while it is processing.")

    linked_comparisons = db.scalars(
        select(Comparison).where(
            or_(Comparison.analysis_a_id == analysis_id, Comparison.analysis_b_id == analysis_id)
        )
    ).all()
    for comp in linked_comparisons:
        db.delete(comp)

    db.delete(job)
    db.commit()


def _to_status_response(job: AnalysisJob) -> AnalysisStatusResponse:
    return AnalysisStatusResponse(
        id=job.id,
        apk_file_id=job.apk_file_id,
        status=job.status,
        progress_pct=job.progress_pct,
        current_step=job.current_step,
        status_message=job.status_message,
        error_code=job.error_code,
        error_message=job.error_message,
        engine_version=job.engine_version,
        worker_id=job.worker_id,
        duration_ms=job.duration_ms,
        retry_count=job.retry_count,
        is_demo=job.is_demo,
        started_at=job.started_at,
        completed_at=job.completed_at,
        created_at=job.created_at,
        updated_at=job.updated_at,
    )


def get_analysis_status(
    db: Session,
    analysis_id: str,
    owner_key: str | None = None,
) -> AnalysisStatusResponse | None:
    job = db.get(AnalysisJob, analysis_id)
    if not job:
        return None
    if not can_read_record(job.owner_key, owner_key, job.is_demo):
        raise HTTPException(status_code=403, detail="You do not have permission to view this analysis.")
    return _to_status_response(job)


def list_analyses(
    db: Session,
    include_demo: bool = True,
    limit: int = 25,
    offset: int = 0,
    owner_key: str | None = None,
) -> AnalysisListResponse:
    base_stmt = select(AnalysisJob)
    if include_demo:
        if owner_key:
            base_stmt = base_stmt.where(
                or_(AnalysisJob.is_demo.is_(True), AnalysisJob.owner_key == owner_key)
            )
        else:
            base_stmt = base_stmt.where(AnalysisJob.is_demo.is_(True))
    else:
        if owner_key:
            base_stmt = base_stmt.where(
                AnalysisJob.is_demo.is_(False),
                AnalysisJob.owner_key == owner_key,
            )
        else:
            return AnalysisListResponse(items=[], total=0, demo_notice=DEMO_ANALYSES_NOTICE)

    total = db.scalar(select(func.count()).select_from(base_stmt.subquery())) or 0

    jobs = db.scalars(
        base_stmt.options(
            joinedload(AnalysisJob.application),
            joinedload(AnalysisJob.apk_file),
            joinedload(AnalysisJob.report),
            joinedload(AnalysisJob.result).joinedload(AnalysisResult.risk_assessment),
        )
        .order_by(AnalysisJob.created_at.desc())
        .offset(offset)
        .limit(limit)
    ).unique().all()

    items: list[AnalysisSummary] = []
    for job in jobs:
        result = job.result
        risk = result.risk_assessment if result else None
        items.append(
            AnalysisSummary(
                id=job.id,
                apk_file_id=job.apk_file_id,
                original_filename=job.apk_file.original_filename if job.apk_file else None,
                package_name=(
                    result.package_name
                    if result and result.package_name
                    else (job.application.package_name if job.application else None)
                ),
                app_label=(
                    result.app_label
                    if result and result.app_label
                    else (job.application.name if job.application else None)
                ),
                status=job.status,
                progress_pct=job.progress_pct,
                current_step=job.current_step,
                status_message=job.status_message,
                error_code=job.error_code,
                engine_version=job.engine_version,
                is_demo=job.is_demo,
                created_at=job.created_at,
                started_at=job.started_at,
                completed_at=job.completed_at,
                duration_ms=job.duration_ms,
                application=(
                    ApplicationSummary.model_validate(job.application)
                    if job.application
                    else None
                ),
                report_title=job.report.title if job.report else None,
                total_permissions=result.total_permissions if result else 0,
                sensitive_permissions=result.sensitive_permissions if result else None,
                total_components=result.total_components if result else 0,
                total_certificates=result.total_certificates if result else 0,
                detected_sdks_count=result.detected_sdks_count if result else 0,
                evidence_level=(
                    result.evidence_level
                    if result and result.evidence_level
                    else ("demo" if job.is_demo else "apk_analysis")
                ),
                risk_score=risk.score if risk else None,
                risk_level=risk.risk_level if risk else None,
            )
        )

    return AnalysisListResponse(items=items, total=total, demo_notice=DEMO_ANALYSES_NOTICE)


def get_analysis_detail(
    db: Session,
    analysis_id: str,
    owner_key: str | None = None,
) -> AnalysisDetailResponse | None:
    job = db.scalars(
        select(AnalysisJob)
        .where(AnalysisJob.id == analysis_id)
        .options(
            joinedload(AnalysisJob.application).joinedload(Application.version_history),
            joinedload(AnalysisJob.apk_file),
            joinedload(AnalysisJob.report),
            joinedload(AnalysisJob.result).joinedload(AnalysisResult.permissions),
            joinedload(AnalysisJob.result).joinedload(AnalysisResult.components),
            joinedload(AnalysisJob.result).joinedload(AnalysisResult.certificates),
            joinedload(AnalysisJob.result).joinedload(AnalysisResult.code_evidence),
            joinedload(AnalysisJob.result).joinedload(AnalysisResult.risk_assessment),
            joinedload(AnalysisJob.result).joinedload(AnalysisResult.sdk_detections),
        )
    ).unique().first()

    if not job:
        return None
    if not can_read_record(job.owner_key, owner_key, job.is_demo):
        raise HTTPException(status_code=403, detail="You do not have permission to view this analysis.")

    result = job.result
    apk_file = job.apk_file
    disclaimer = (
        result.disclaimer
        if result
        else (
            "Analysis job has not finished yet. Uploaded APKs are inspected statically inside an "
            "isolated non-root worker and are never executed."
        )
    )

    version_history: list[VersionHistorySchema] = []
    if job.application:
        sorted_versions = sorted(
            job.application.version_history,
            key=lambda v: v.version_code or 0,
        )
        version_history = [VersionHistorySchema.model_validate(v) for v in sorted_versions]

    metadata_fields = [
        MetadataEvidenceFieldSchema.model_validate(item)
        for item in _safe_json_loads(result.metadata_json if result else None, [])
    ]
    signing_raw = _safe_json_loads(result.signing_summary_json if result else None, None)
    signing_summary = SigningSummarySchema.model_validate(signing_raw) if signing_raw else None
    extraction_status = _safe_json_loads(result.extraction_status_json if result else None, {})
    limitations = _safe_json_loads(result.limitations_json if result else None, [])
    app_flags = _safe_json_loads(result.application_flags_json if result else None, {})
    app_metadata = _safe_json_loads(result.application_metadata_json if result else None, [])
    intelligence = _safe_json_loads(result.intelligence_json if result else None, None)
    dex_summary = _safe_json_loads(result.dex_summary_json if result else None, None)
    identity = _safe_json_loads(result.identity_json if result else None, None)

    risk_schema: RiskAssessmentSchema | None = None
    if result and result.risk_assessment:
        ra = result.risk_assessment
        risk_schema = RiskAssessmentSchema(
            score=ra.score,
            risk_level=ra.risk_level,
            methodology_version=ra.methodology_version,
            rationale=ra.rationale,
            confidence_score=ra.confidence_score,
            confidence_level=ra.confidence_level,
            evidence_coverage_pct=ra.evidence_coverage_pct,
            breakdown=_safe_json_loads(ra.breakdown_json, []),
            relationships=_safe_json_loads(ra.relationships_json, []),
            missing_evidence=_safe_json_loads(ra.missing_evidence_json, []),
            is_demo=ra.is_demo,
        )

    components: list[APKComponentSchema] = []
    if result:
        for comp in result.components:
            filters_raw = _safe_json_loads(comp.intent_filters_json, [])
            components.append(
                APKComponentSchema(
                    id=comp.id,
                    component_type=comp.component_type,
                    name=comp.name,
                    exported_status=comp.exported_status,
                    permission=comp.permission,
                    intent_filters=[IntentFilterSchema.model_validate(f) for f in filters_raw],
                    source=comp.source,
                )
            )

    certificates: list[APKCertificateSchema] = []
    if result:
        for cert in result.certificates:
            certificates.append(
                APKCertificateSchema(
                    id=cert.id,
                    status=cert.status,
                    subject=cert.subject,
                    issuer=cert.issuer,
                    serial_number=cert.serial_number,
                    valid_from=cert.valid_from,
                    valid_until=cert.valid_until,
                    sha256_fingerprint=cert.sha256_fingerprint,
                    sha1_fingerprint=cert.sha1_fingerprint,
                    signature_algorithm=cert.signature_algorithm,
                    signature_schemes=_safe_json_loads(cert.signature_schemes_json, []),
                    notes=cert.notes,
                    source=cert.source,
                )
            )

    return AnalysisDetailResponse(
        id=job.id,
        apk_file_id=job.apk_file_id,
        apk_binary_deleted=bool(apk_file.binary_deleted) if apk_file else False,
        apk_binary_deleted_at=apk_file.binary_deleted_at if apk_file else None,
        original_filename=apk_file.original_filename if apk_file else None,
        status=job.status,
        progress_pct=job.progress_pct,
        current_step=job.current_step,
        status_message=job.status_message,
        error_code=job.error_code,
        error_message=job.error_message,
        engine_version=job.engine_version,
        worker_id=job.worker_id,
        duration_ms=job.duration_ms,
        retry_count=job.retry_count,
        is_demo=job.is_demo,
        created_at=job.created_at,
        started_at=job.started_at,
        completed_at=job.completed_at,
        application=(
            ApplicationSummary.model_validate(job.application) if job.application else None
        ),
        report_title=job.report.title if job.report else None,
        package_name=(
            result.package_name
            if result and result.package_name
            else (job.application.package_name if job.application else None)
        ),
        app_label=(
            result.app_label
            if result and result.app_label
            else (job.application.name if job.application else None)
        ),
        version_name=result.version_name if result else None,
        version_code=result.version_code if result else None,
        min_sdk=result.min_sdk if result else None,
        target_sdk=result.target_sdk if result else None,
        max_sdk=result.max_sdk if result else None,
        compile_sdk=result.compile_sdk if result else None,
        platform_build_version=result.platform_build_version if result else None,
        sha256_hash=(
            result.sha256_hash
            if result and result.sha256_hash
            else (apk_file.sha256_hash if apk_file else None)
        ),
        file_size_bytes=(
            result.file_size_bytes
            if result and result.file_size_bytes is not None
            else (apk_file.file_size_bytes if apk_file else None)
        ),
        manifest_present=result.manifest_present if result else None,
        summary=result.summary if result else job.status_message,
        disclaimer=disclaimer,
        total_permissions=result.total_permissions if result else 0,
        sensitive_permissions=result.sensitive_permissions if result else None,
        total_components=result.total_components if result else 0,
        total_certificates=result.total_certificates if result else 0,
        detected_sdks_count=result.detected_sdks_count if result else 0,
        evidence_level=(
            result.evidence_level
            if result and result.evidence_level
            else ("demo" if job.is_demo else "apk_analysis")
        ),
        metadata_fields=metadata_fields,
        application_flags=app_flags,
        application_metadata=app_metadata,
        signing_summary=signing_summary,
        extraction_status=extraction_status,
        limitations=limitations,
        intelligence=intelligence,
        dex_summary=dex_summary,
        identity=identity,
        risk_assessment=risk_schema,
        permissions=(
            [DeclaredPermissionSchema.model_validate(p) for p in result.permissions]
            if result
            else []
        ),
        components=components,
        certificates=certificates,
        code_evidence=(
            [CodeEvidenceSchema.model_validate(ev) for ev in result.code_evidence]
            if result
            else []
        ),
        sdks=(
            [SDKDetectionSchema.model_validate(s) for s in result.sdk_detections]
            if result
            else []
        ),
        version_history=version_history,
    )


def get_analysis_permissions(
    db: Session,
    analysis_id: str,
    owner_key: str | None = None,
) -> AnalysisPermissionsResponse | None:
    detail = get_analysis_detail(db=db, analysis_id=analysis_id, owner_key=owner_key)
    if not detail:
        return None
    return AnalysisPermissionsResponse(
        analysis_id=detail.id,
        is_demo=detail.is_demo,
        status=detail.status,
        total_permissions=len(detail.permissions),
        declared_vs_runtime_note=DECLARED_VS_RUNTIME_NOTE,
        items=detail.permissions,
    )


def get_analysis_metadata(
    db: Session,
    analysis_id: str,
    owner_key: str | None = None,
) -> AnalysisMetadataResponse | None:
    detail = get_analysis_detail(db=db, analysis_id=analysis_id, owner_key=owner_key)
    if not detail:
        return None
    return AnalysisMetadataResponse(
        analysis_id=detail.id,
        is_demo=detail.is_demo,
        status=detail.status,
        package_name=detail.package_name,
        app_label=detail.app_label,
        version_name=detail.version_name,
        version_code=detail.version_code,
        min_sdk=detail.min_sdk,
        target_sdk=detail.target_sdk,
        max_sdk=detail.max_sdk,
        compile_sdk=detail.compile_sdk,
        platform_build_version=detail.platform_build_version,
        sha256_hash=detail.sha256_hash,
        file_size_bytes=detail.file_size_bytes,
        manifest_present=detail.manifest_present,
        metadata_fields=detail.metadata_fields,
        application_flags=detail.application_flags,
        application_metadata=detail.application_metadata,
        signing_summary=detail.signing_summary,
        extraction_status=detail.extraction_status,
        limitations=detail.limitations,
    )


def get_analysis_intelligence(
    db: Session,
    analysis_id: str,
    owner_key: str | None = None,
) -> dict[str, Any] | None:
    detail = get_analysis_detail(db=db, analysis_id=analysis_id, owner_key=owner_key)
    if not detail:
        return None
    return {
        "analysis_id": detail.id,
        "is_demo": detail.is_demo,
        "status": detail.status,
        "intelligence": detail.intelligence,
        "risk_assessment": detail.risk_assessment.model_dump() if detail.risk_assessment else None,
    }


def get_analysis_dex(
    db: Session,
    analysis_id: str,
    owner_key: str | None = None,
) -> dict[str, Any] | None:
    detail = get_analysis_detail(db=db, analysis_id=analysis_id, owner_key=owner_key)
    if not detail:
        return None
    return {
        "analysis_id": detail.id,
        "is_demo": detail.is_demo,
        "status": detail.status,
        "dex_summary": detail.dex_summary,
        "code_evidence": [ev.model_dump() for ev in detail.code_evidence],
        "note": (
            "Static DEX bytecode references indicate code presence only — they do NOT prove "
            "runtime invocation or actual data transmission."
        ),
    }


def get_analysis_sdks(
    db: Session,
    analysis_id: str,
    owner_key: str | None = None,
) -> dict[str, Any] | None:
    detail = get_analysis_detail(db=db, analysis_id=analysis_id, owner_key=owner_key)
    if not detail:
        return None
    return {
        "analysis_id": detail.id,
        "is_demo": detail.is_demo,
        "status": detail.status,
        "total": len(detail.sdks),
        "items": [s.model_dump() for s in detail.sdks],
        "note": (
            "SDK detections identify known library signatures neutrally. Presence of an analytics "
            "or advertising SDK is not proof of malicious behavior."
        ),
    }


def get_analysis_identity(
    db: Session,
    analysis_id: str,
    owner_key: str | None = None,
) -> dict[str, Any] | None:
    detail = get_analysis_detail(db=db, analysis_id=analysis_id, owner_key=owner_key)
    if not detail:
        return None
    return {
        "analysis_id": detail.id,
        "is_demo": detail.is_demo,
        "status": detail.status,
        "package_name": detail.package_name,
        "app_label": detail.app_label,
        "identity": detail.identity,
    }
