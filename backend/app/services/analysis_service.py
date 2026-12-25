"""Analysis listing and detail service."""

from sqlalchemy import func, select
from sqlalchemy.orm import Session, joinedload

from app.models import AnalysisJob, AnalysisResult, Application
from app.schemas.analysis import (
    AnalysisDetailResponse,
    AnalysisListResponse,
    AnalysisSummary,
    DeclaredPermissionSchema,
    RiskAssessmentSchema,
    SDKDetectionSchema,
    VersionHistorySchema,
)
from app.schemas.app import ApplicationSummary

DEMO_ANALYSES_NOTICE = (
    "Records marked DEMO are illustrative Phase 1 demonstration reports. "
    "Uploaded APKs remain queued_phase1 until the static analysis engine is built in Phase 2."
)


def list_analyses(
    db: Session,
    include_demo: bool = True,
    limit: int = 25,
    offset: int = 0,
) -> AnalysisListResponse:
    base_stmt = select(AnalysisJob)
    if not include_demo:
        base_stmt = base_stmt.where(AnalysisJob.is_demo.is_(False))

    total = db.scalar(select(func.count()).select_from(base_stmt.subquery())) or 0

    jobs = db.scalars(
        base_stmt.options(
            joinedload(AnalysisJob.application),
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
                status=job.status,
                status_message=job.status_message,
                engine_version=job.engine_version,
                is_demo=job.is_demo,
                created_at=job.created_at,
                completed_at=job.completed_at,
                application=(
                    ApplicationSummary.model_validate(job.application)
                    if job.application
                    else None
                ),
                report_title=job.report.title if job.report else None,
                total_permissions=result.total_permissions if result else 0,
                sensitive_permissions=result.sensitive_permissions if result else 0,
                detected_sdks_count=result.detected_sdks_count if result else 0,
                risk_score=risk.score if risk else None,
                risk_level=risk.risk_level if risk else None,
            )
        )

    return AnalysisListResponse(items=items, total=total, demo_notice=DEMO_ANALYSES_NOTICE)


def get_analysis_detail(db: Session, analysis_id: str) -> AnalysisDetailResponse | None:
    job = db.scalars(
        select(AnalysisJob)
        .where(AnalysisJob.id == analysis_id)
        .options(
            joinedload(AnalysisJob.application).joinedload(Application.version_history),
            joinedload(AnalysisJob.report),
            joinedload(AnalysisJob.result).joinedload(AnalysisResult.permissions),
            joinedload(AnalysisJob.result).joinedload(AnalysisResult.risk_assessment),
            joinedload(AnalysisJob.result).joinedload(AnalysisResult.sdk_detections),
        )
    ).unique().first()

    if not job:
        return None

    result = job.result
    disclaimer = (
        result.disclaimer
        if result
        else (
            "Phase 1 intake record: this APK was validated and stored safely without execution. "
            "Real static APK analysis is scheduled for Phase 2."
        )
    )

    version_history: list[VersionHistorySchema] = []
    if job.application:
        sorted_versions = sorted(
            job.application.version_history,
            key=lambda v: v.version_code or 0,
        )
        version_history = [VersionHistorySchema.model_validate(v) for v in sorted_versions]

    return AnalysisDetailResponse(
        id=job.id,
        status=job.status,
        status_message=job.status_message,
        engine_version=job.engine_version,
        is_demo=job.is_demo,
        created_at=job.created_at,
        completed_at=job.completed_at,
        application=(
            ApplicationSummary.model_validate(job.application) if job.application else None
        ),
        report_title=job.report.title if job.report else None,
        version_name=result.version_name if result else None,
        min_sdk=result.min_sdk if result else None,
        target_sdk=result.target_sdk if result else None,
        summary=result.summary if result else job.status_message,
        disclaimer=disclaimer,
        total_permissions=result.total_permissions if result else 0,
        sensitive_permissions=result.sensitive_permissions if result else 0,
        detected_sdks_count=result.detected_sdks_count if result else 0,
        risk_assessment=(
            RiskAssessmentSchema.model_validate(result.risk_assessment)
            if result and result.risk_assessment
            else None
        ),
        permissions=(
            [DeclaredPermissionSchema.model_validate(p) for p in result.permissions]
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
