"""Isolated background worker polling PostgreSQL for queued APK analysis jobs.

Security design:
- Runs in a dedicated non-root container (`analyzer-worker`, UID/GID 10001).
- Mounts the uploaded APK volume READ-ONLY (:ro).
- Spawns a short-lived subprocess (`app.analyzer.runner`) with minimal env
  (NO DATABASE_URL or credentials) and OS resource limits + hard wall timeout.
- Never installs, launches, or executes uploaded APKs.
"""

import json
import logging
import os
from pathlib import Path
import signal
import socket
import subprocess
import sys
import tempfile
import time
from typing import Any

from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from app.analyzer import ANALYZER_ENGINE_VERSION
from app.core.logging import configure_logging
from app.database.base import utc_now
from app.database.session import SessionLocal
from app.intelligence.explanations import build_dual_mode_explanations
from app.intelligence.identity import evaluate_against_references
from app.intelligence.risk_engine import evaluate_privacy_intelligence
from app.intelligence.sdk_detector import detect_sdks
from app.models import (
    APKCertificate,
    APKComponent,
    APKFile,
    AnalysisJob,
    AnalysisResult,
    CodeEvidence,
    DeclaredPermission,
    IdentityReference,
    Report,
    RiskAssessment,
    SDKDetection,
)

logger = logging.getLogger("privacylens.worker")

PHASE2_REAL_DISCLAIMER = (
    "REAL STATIC ANALYSIS — Extracted directly from the uploaded APK archive without executing, "
    "installing, or launching it. Declared permissions and static DEX code references do not prove "
    "runtime usage or malicious intent, risk weights are configurable prioritization heuristics, and "
    "certificate presence does not prove trustworthiness."
)

_SHUTDOWN = False


def _handle_shutdown(_signum, _frame) -> None:
    global _SHUTDOWN
    _SHUTDOWN = True
    logger.info("Shutdown signal received; finishing current job before exit.")


def _claim_next_job(db: Session, worker_id: str) -> AnalysisJob | None:
    # PostgreSQL rejects FOR UPDATE on the nullable side of LEFT OUTER JOINs,
    # so lock the analysis_jobs row directly without joinedload().
    stmt = (
        select(AnalysisJob)
        .where(AnalysisJob.status == "queued", AnalysisJob.is_demo.is_(False))
        .order_by(AnalysisJob.created_at.asc())
        .limit(1)
        .with_for_update(skip_locked=True)
    )
    job = db.scalars(stmt).first()
    if not job:
        return None

    job.status = "processing"
    job.progress_pct = 15
    job.current_step = "Running isolated static APK analyzer"
    job.error_code = None
    job.error_message = None
    job.worker_id = worker_id
    job.started_at = utc_now()
    job.completed_at = None
    db.commit()
    db.refresh(job)
    return job


def _build_sandbox_env(
    max_upload_mb: int,
    max_mem_mb: int,
    timeout_seconds: int,
    tmp_dir: str = "/tmp",
) -> dict[str, str]:
    """Build a stripped subprocess environment containing zero DB credentials or secrets."""
    app_root = str(Path(__file__).resolve().parents[2])
    return {
        "PATH": os.environ.get("PATH", "/usr/local/bin:/usr/bin:/bin"),
        "PYTHONPATH": os.environ.get("PYTHONPATH", app_root),
        "PYTHONDONTWRITEBYTECODE": "1",
        "PYTHONUNBUFFERED": "1",
        "TMPDIR": tmp_dir,
        "TEMP": tmp_dir,
        "TMP": tmp_dir,
        "MAX_UPLOAD_SIZE_MB": str(max_upload_mb),
        "ANALYZER_MAX_MEMORY_MB": str(max_mem_mb),
        "ANALYZER_TIMEOUT_SECONDS": str(timeout_seconds),
    }


MAX_WORKER_OUTPUT_BYTES = 32 * 1024 * 1024  # 32 MiB ceiling on parser JSON output


def run_isolated_subprocess(
    apk_path: Path,
    timeout_seconds: int = 60,
    max_upload_mb: int = 100,
    max_mem_mb: int = 450,
) -> dict[str, Any]:
    """Execute analyzer runner in a separate subprocess with timeout, cwd isolation & minimal env."""
    if apk_path.is_symlink() or not apk_path.is_file():
        return {
            "engine_version": ANALYZER_ENGINE_VERSION,
            "overall_status": "failed",
            "error_code": "invalid_apk_path",
            "error_message": "Stored APK file reference is invalid or unavailable.",
            "summary": "Analysis rejected an invalid file path safely.",
        }

    with tempfile.TemporaryDirectory(prefix="plens_analysis_") as tmp_dir:
        output_file = Path(tmp_dir) / "result.json"
        env = _build_sandbox_env(
            max_upload_mb=max_upload_mb,
            max_mem_mb=max_mem_mb,
            timeout_seconds=timeout_seconds,
            tmp_dir=tmp_dir,
        )

        try:
            proc = subprocess.run(
                [sys.executable, "-m", "app.analyzer.runner", str(apk_path), str(output_file)],
                env=env,
                cwd=tmp_dir,
                close_fds=True,
                stdin=subprocess.DEVNULL,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                timeout=timeout_seconds,
                check=False,
            )
        except subprocess.TimeoutExpired:
            return {
                "engine_version": ANALYZER_ENGINE_VERSION,
                "overall_status": "failed",
                "error_code": "analysis_timeout",
                "error_message": (
                    f"Static analysis exceeded the {timeout_seconds}s worker timeout and was terminated."
                ),
                "summary": "Analysis timed out safely without affecting the API.",
                "limitations": [
                    f"Worker terminated the isolated parser subprocess after {timeout_seconds} seconds."
                ],
            }

        if proc.returncode != 0 or not output_file.exists() or output_file.is_symlink():
            return {
                "engine_version": ANALYZER_ENGINE_VERSION,
                "overall_status": "failed",
                "error_code": "worker_subprocess_failed",
                "error_message": (
                    "The isolated analyzer subprocess terminated unexpectedly "
                    "(possible resource limit or malformed binary)."
                ),
                "summary": "Analysis failed inside the isolated worker subprocess.",
                "limitations": [
                    "Subprocess stderr/paths were withheld from API responses for security."
                ],
            }

        try:
            if output_file.stat().st_size > MAX_WORKER_OUTPUT_BYTES:
                return {
                    "engine_version": ANALYZER_ENGINE_VERSION,
                    "overall_status": "failed",
                    "error_code": "output_limit_exceeded",
                    "error_message": "Analyzer output exceeded the 32 MiB safety ceiling.",
                    "summary": "Analysis output rejected due to size limit.",
                }
            return json.loads(output_file.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, OSError):
            return {
                "engine_version": ANALYZER_ENGINE_VERSION,
                "overall_status": "failed",
                "error_code": "malformed_worker_output",
                "error_message": "Analyzer output could not be decoded safely.",
                "summary": "Analysis failed due to invalid worker output.",
            }


def persist_analysis_payload(
    db: Session,
    job: AnalysisJob,
    apk_file: APKFile | None,
    payload: dict[str, Any],
    duration_ms: int,
) -> None:
    """Persist structured Phase 2 analysis results atomically (replacing prior run on retry)."""
    existing_result = db.scalar(
        select(AnalysisResult).where(AnalysisResult.analysis_job_id == job.id)
    )
    if existing_result:
        db.delete(existing_result)
        db.flush()

    existing_report = db.scalar(select(Report).where(Report.analysis_job_id == job.id))
    if existing_report:
        db.delete(existing_report)
        db.flush()

    overall_status = payload.get("overall_status", "failed")
    normalized_status = (
        overall_status if overall_status in ("completed", "partial", "failed") else "failed"
    )
    fingerprint = payload.get("fingerprint") or {}
    permissions = payload.get("permissions") or []
    components = payload.get("components") or []
    signing = payload.get("signing") or {}
    certificates = signing.get("certificates") or []
    limitations = payload.get("limitations") or []
    extraction_status = payload.get("extraction_status") or {}
    dex_payload = payload.get("dex") or {}
    dex_status = dex_payload.get("status", "unavailable")
    dex_prefixes = dex_payload.get("package_prefixes") or []
    dex_evidence = dex_payload.get("code_evidence") or []

    sha256_hash = fingerprint.get("sha256_hash") or (apk_file.sha256_hash if apk_file else None)
    file_size = fingerprint.get("file_size_bytes") or (apk_file.file_size_bytes if apk_file else None)

    # Compute deterministic Phase 3/4 Privacy & Security Intelligence from real extracted evidence
    # Only evaluate/persist intelligence when the analysis did not fail outright.
    intel = None
    intel_dict: dict[str, Any] | None = None
    enriched_map: dict[str, Any] = {}
    sensitive_count: int | None = None
    detected_sdks: list[Any] = []
    identity_dict: dict[str, Any] | None = None
    dex_summary_dict: dict[str, Any] | None = None

    if normalized_status in ("completed", "partial"):
        perm_names = [
            str(p.get("permission_name", "")).strip() for p in permissions if p.get("permission_name")
        ]
        comp_names = [str(c.get("name", "")) for c in components if c.get("name")]
        meta_keys = [str(m.get("name", "")) for m in (payload.get("application_metadata") or []) if m.get("name")]
        detected_sdks = detect_sdks(
            package_prefixes=dex_prefixes,
            manifest_components=comp_names,
            manifest_metadata_keys=meta_keys,
        )
        has_dex_evidence = dex_status in ("complete", "partial")
        has_sdk_scan = bool(has_dex_evidence or comp_names or meta_keys)

        dex_summary_dict = {
            "status": dex_status,
            "dex_count": int(dex_payload.get("dex_count", 0)),
            "total_dex_bytes": int(dex_payload.get("total_dex_bytes", 0)),
            "total_classes_seen": int(dex_payload.get("total_classes_seen", 0)),
            "dex_files": dex_payload.get("dex_files") or [],
            "package_prefixes_count": len(dex_prefixes),
            "code_evidence_count": len(dex_evidence),
            "notes": dex_payload.get("notes") or [],
        }

        has_cert = any(c.get("status") == "extracted" for c in certificates)
        first_cert_sha256 = next(
            (c.get("sha256_fingerprint") for c in certificates if c.get("status") == "extracted" and c.get("sha256_fingerprint")),
            None,
        )
        has_version = bool(payload.get("version_name") or payload.get("version_code") is not None)
        linked_app = job.application

        # STRICT TENANT ISOLATION: only compare against shared DEMO references or references
        # owned by this job's owner_key — never leak another user's private references.
        ref_stmt = select(IdentityReference)
        if job.owner_key:
            ref_stmt = ref_stmt.where(
                or_(IdentityReference.is_demo.is_(True), IdentityReference.owner_key == job.owner_key)
            )
        else:
            ref_stmt = ref_stmt.where(IdentityReference.is_demo.is_(True))
        ref_rows = db.scalars(ref_stmt).all()
        ref_dicts = [
            {
                "id": r.id,
                "package_name": r.package_name,
                "display_name": r.display_name,
                "expected_cert_sha256": r.expected_cert_sha256,
                "verification_status": r.verification_status,
                "is_demo": r.is_demo,
            }
            for r in ref_rows
        ]
        identity_dict = evaluate_against_references(
            target_name=payload.get("app_label") or (apk_file.original_filename if apk_file else None),
            target_package=payload.get("package_name"),
            target_cert_sha256=first_cert_sha256,
            references=ref_dicts,
        )

        intel = evaluate_privacy_intelligence(
            declared_permissions=perm_names,
            manifest_present=payload.get("manifest_present"),
            app_category=linked_app.category if linked_app else None,
            app_description=linked_app.description if linked_app else None,
            has_certificate_metadata=has_cert,
            has_version_metadata=has_version,
            has_dex_evidence=has_dex_evidence,
            has_sdk_scan=has_sdk_scan,
        )
        dual_explanations = build_dual_mode_explanations(
            intel,
            app_label=payload.get("app_label") or (apk_file.original_filename if apk_file else None),
        )
        intel_dict = intel.to_dict()
        intel_dict["explanations"] = dual_explanations
        enriched_map = {item.permission_name: item for item in intel.enriched_permissions}
        sensitive_count = (
            sum(
                1
                for item in intel.enriched_permissions
                if item.knowledge.sensitivity_tier in ("high", "critical")
            )
            if payload.get("manifest_present") is True
            else None
        )

    result = AnalysisResult(
        analysis_job_id=job.id,
        package_name=payload.get("package_name"),
        app_label=payload.get("app_label"),
        version_name=payload.get("version_name"),
        version_code=payload.get("version_code"),
        min_sdk=payload.get("min_sdk"),
        target_sdk=payload.get("target_sdk"),
        max_sdk=payload.get("max_sdk"),
        compile_sdk=payload.get("compile_sdk"),
        platform_build_version=payload.get("platform_build_version"),
        sha256_hash=sha256_hash,
        file_size_bytes=file_size,
        manifest_present=payload.get("manifest_present"),
        summary=payload.get("summary") or "Static analysis finished.",
        disclaimer=PHASE2_REAL_DISCLAIMER,
        total_permissions=len(permissions),
        sensitive_permissions=sensitive_count,
        detected_sdks_count=len(detected_sdks),
        total_components=len(components),
        total_certificates=len(certificates),
        metadata_json=json.dumps(payload.get("metadata_fields") or []),
        signing_summary_json=json.dumps(
            {
                "status": signing.get("status", "unavailable"),
                "schemes_present": signing.get("schemes_present") or {},
                "notes": signing.get("notes") or [],
            }
        ),
        extraction_status_json=json.dumps(extraction_status),
        limitations_json=json.dumps(limitations),
        application_flags_json=json.dumps(payload.get("application_flags") or {}),
        application_metadata_json=json.dumps(payload.get("application_metadata") or []),
        intelligence_json=json.dumps(intel_dict) if intel_dict is not None else None,
        dex_summary_json=json.dumps(dex_summary_dict) if dex_summary_dict is not None else None,
        identity_json=json.dumps(identity_dict) if identity_dict is not None else None,
        is_demo=False,
    )
    db.add(result)
    db.flush()

    for ev in dex_evidence:
        db.add(
            CodeEvidence(
                analysis_result_id=result.id,
                category=str(ev.get("category", "Other"))[:64],
                api_signature=str(ev.get("api_signature", ""))[:220],
                indicator_type=str(ev.get("indicator_type", "api_reference"))[:40],
                matched_class=str(ev["matched_class"])[:300] if ev.get("matched_class") else None,
                dex_file=str(ev["dex_file"])[:64] if ev.get("dex_file") else None,
                evidence_note=str(ev.get("evidence_note", "")),
                confidence=str(ev.get("confidence", "medium"))[:24],
                source=str(ev.get("source", "androguard_dex"))[:48],
            )
        )

    for sdk in detected_sdks:
        db.add(
            SDKDetection(
                analysis_result_id=result.id,
                sdk_name=sdk.sdk_name[:120],
                sdk_category=sdk.category[:64],
                vendor=sdk.vendor[:120],
                privacy_note=sdk.privacy_note,
                confidence=sdk.confidence[:24],
                matched_evidence=sdk.matched_evidence,
                doc_url=sdk.doc_url[:255],
                source=sdk.source[:64],
            )
        )

    for perm in permissions:
        pname = str(perm.get("permission_name", "")).strip()[:220]
        enriched = enriched_map.get(pname)
        knowledge = enriched.knowledge if enriched else None
        pmatch = enriched.purpose_match if enriched else None
        db.add(
            DeclaredPermission(
                analysis_result_id=result.id,
                permission_name=pname,
                category=knowledge.category if knowledge else None,
                protection_level=knowledge.protection_level if knowledge else None,
                plain_explanation=knowledge.simple_description if knowledge else None,
                is_sensitive=(
                    knowledge.sensitivity_tier in ("high", "critical")
                    if knowledge and knowledge.is_known
                    else None
                ),
                sensitivity_tier=knowledge.sensitivity_tier if knowledge else "unknown",
                purpose_match_status=pmatch.status if pmatch else "insufficient_context",
                purpose_reasoning=pmatch.reasoning if pmatch else None,
                purpose_confidence=pmatch.confidence if pmatch else "low",
                source=str(perm.get("source", "AndroidManifest.xml"))[:64],
                source_element=perm.get("source_element"),
                occurrence_count=int(perm.get("occurrence_count", 1)),
                max_sdk_version=perm.get("max_sdk_version"),
                extraction_status=str(perm.get("extraction_status", "extracted"))[:24],
            )
        )

    if intel is not None:
        db.add(
            RiskAssessment(
                analysis_result_id=result.id,
                score=intel.score,
                risk_level=intel.status,
                methodology_version=intel.methodology_version,
                rationale=intel.scoring_note,
                confidence_score=intel.confidence_score,
                confidence_level=intel.confidence_level,
                evidence_coverage_pct=intel.evidence_coverage_pct,
                breakdown_json=json.dumps([b.to_dict() for b in intel.breakdown]),
                relationships_json=json.dumps([r.to_dict() for r in intel.relationships]),
                missing_evidence_json=json.dumps(intel.missing_evidence),
                is_demo=False,
            )
        )

    for comp in components:
        db.add(
            APKComponent(
                analysis_result_id=result.id,
                component_type=str(comp.get("component_type", "activity"))[:24],
                name=str(comp.get("name", ""))[:300],
                exported_status=str(comp.get("exported_status", "unknown"))[:16],
                permission=str(comp["permission"])[:220] if comp.get("permission") else None,
                intent_filters_json=json.dumps(comp.get("intent_filters") or []),
                source=str(comp.get("source", "AndroidManifest.xml"))[:64],
            )
        )

    for cert in certificates:
        db.add(
            APKCertificate(
                analysis_result_id=result.id,
                status=str(cert.get("status", "extracted"))[:24],
                subject=cert.get("subject"),
                issuer=cert.get("issuer"),
                serial_number=str(cert["serial_number"])[:128] if cert.get("serial_number") else None,
                valid_from=cert.get("valid_from"),
                valid_until=cert.get("valid_until"),
                sha256_fingerprint=cert.get("sha256_fingerprint"),
                sha1_fingerprint=cert.get("sha1_fingerprint"),
                signature_algorithm=cert.get("signature_algorithm"),
                signature_schemes_json=json.dumps(cert.get("signature_schemes") or []),
                notes=cert.get("notes"),
                source=str(cert.get("source", "APK signing metadata"))[:80],
            )
        )

    # Only create a Report row for completed or partial extractions so failed jobs
    # never leave a misleading completed report entry.
    if normalized_status in ("completed", "partial"):
        title_subject = (
            payload.get("app_label")
            or payload.get("package_name")
            or (apk_file.original_filename if apk_file else "Uploaded APK")
        )
        suffix = (
            "Static APK Analysis Report"
            if normalized_status == "completed"
            else "Partial Static APK Analysis Report"
        )
        db.add(
            Report(
                analysis_job_id=job.id,
                title=f"{title_subject} — {suffix}",
                format="web",
                is_demo=False,
            )
        )

    job.status = normalized_status
    job.engine_version = payload.get("engine_version") or ANALYZER_ENGINE_VERSION
    job.status_message = payload.get("summary")
    job.error_code = payload.get("error_code")
    job.error_message = payload.get("error_message")
    job.progress_pct = 100
    job.current_step = "Finished" if job.status in ("completed", "partial") else "Failed"
    job.duration_ms = duration_ms
    job.completed_at = utc_now()
    db.commit()

    # Automatically remove the raw APK binary from disk after completed/partial analysis
    # (retaining SHA-256 fingerprint and extracted report findings for privacy).
    auto_delete = os.environ.get("AUTO_DELETE_APK_AFTER_ANALYSIS", "true").lower() in (
        "1",
        "true",
        "yes",
    )
    if (
        auto_delete
        and normalized_status in ("completed", "partial")
        and apk_file is not None
        and not apk_file.is_demo
        and not apk_file.binary_deleted
        and apk_file.storage_path
    ):
        removed = False
        try:
            candidate = Path(apk_file.storage_path)
            if candidate.exists() and candidate.is_file():
                candidate.unlink()
            removed = True
        except OSError as exc:
            logger.warning("Could not auto-delete APK binary for %s: %s", apk_file.id, type(exc).__name__)
        if removed:
            apk_file.binary_deleted = True
            apk_file.binary_deleted_at = utc_now()
            db.commit()


def process_specific_job(
    db: Session,
    analysis_job_id: str,
    worker_id: str,
    timeout_seconds: int = 60,
    max_upload_mb: int = 100,
    max_mem_mb: int = 450,
    upload_dir_override: Path | None = None,
) -> str:
    """Claim and process a specific job ID (called by Celery task)."""
    stmt = (
        select(AnalysisJob)
        .where(
            AnalysisJob.id == analysis_job_id,
            AnalysisJob.status == "queued",
            AnalysisJob.is_demo.is_(False),
        )
        .with_for_update(skip_locked=True)
    )
    job = db.scalars(stmt).first()
    if not job:
        existing = db.get(AnalysisJob, analysis_job_id)
        return existing.status if existing else "missing"

    job.status = "processing"
    job.progress_pct = 15
    job.current_step = "Running isolated static APK analyzer & privacy intelligence"
    job.error_code = None
    job.error_message = None
    job.worker_id = worker_id
    job.started_at = utc_now()
    job.completed_at = None
    db.commit()
    db.refresh(job)

    apk_file = db.get(APKFile, job.apk_file_id) if job.apk_file_id else None
    if not apk_file:
        persist_analysis_payload(
            db=db,
            job=job,
            apk_file=None,
            payload={
                "engine_version": ANALYZER_ENGINE_VERSION,
                "overall_status": "failed",
                "error_code": "apk_record_missing",
                "error_message": "Associated APK file record is missing.",
                "summary": "Analysis failed because the APK file reference was missing.",
            },
            duration_ms=0,
        )
        return "failed"

    apk_path = (
        (upload_dir_override / apk_file.stored_filename).resolve()
        if upload_dir_override is not None
        else Path(apk_file.storage_path).resolve()
    )

    start_ns = time.monotonic_ns()
    payload = run_isolated_subprocess(
        apk_path=apk_path,
        timeout_seconds=timeout_seconds,
        max_upload_mb=max_upload_mb,
        max_mem_mb=max_mem_mb,
    )
    duration_ms = int((time.monotonic_ns() - start_ns) / 1_000_000)

    try:
        persist_analysis_payload(
            db=db,
            job=job,
            apk_file=apk_file,
            payload=payload,
            duration_ms=duration_ms,
        )
    except Exception as exc:
        logger.error("Failed to persist analysis payload: %s", type(exc).__name__)
        db.rollback()
        try:
            refreshed = db.get(AnalysisJob, job.id)
            if refreshed is not None:
                refreshed.status = "failed"
                refreshed.progress_pct = 100
                refreshed.current_step = "Failed"
                refreshed.error_code = "persistence_failed"
                refreshed.error_message = (
                    "Analysis finished, but saving the results to PostgreSQL failed. Please retry."
                )
                refreshed.completed_at = utc_now()
                db.commit()
        except Exception:
            db.rollback()
        raise

    return job.status


def process_one_job(
    db: Session,
    worker_id: str,
    timeout_seconds: int = 60,
    max_upload_mb: int = 100,
    max_mem_mb: int = 450,
    upload_dir_override: Path | None = None,
) -> bool:
    """Claim and process a single queued analysis job. Returns True if a job was processed."""
    job = _claim_next_job(db, worker_id=worker_id)
    if not job:
        return False

    apk_file = db.get(APKFile, job.apk_file_id) if job.apk_file_id else None
    if not apk_file:
        persist_analysis_payload(
            db=db,
            job=job,
            apk_file=None,
            payload={
                "engine_version": ANALYZER_ENGINE_VERSION,
                "overall_status": "failed",
                "error_code": "apk_record_missing",
                "error_message": "Associated APK file record is missing.",
                "summary": "Analysis failed because the APK file reference was missing.",
            },
            duration_ms=0,
        )
        return True

    if upload_dir_override is not None:
        apk_path = (upload_dir_override / apk_file.stored_filename).resolve()
    else:
        apk_path = Path(apk_file.storage_path).resolve()

    start_ns = time.monotonic_ns()
    payload = run_isolated_subprocess(
        apk_path=apk_path,
        timeout_seconds=timeout_seconds,
        max_upload_mb=max_upload_mb,
        max_mem_mb=max_mem_mb,
    )
    duration_ms = int((time.monotonic_ns() - start_ns) / 1_000_000)

    try:
        persist_analysis_payload(
            db=db,
            job=job,
            apk_file=apk_file,
            payload=payload,
            duration_ms=duration_ms,
        )
    except Exception as exc:
        logger.error("Failed to persist analysis payload: %s", type(exc).__name__)
        db.rollback()
        try:
            refreshed = db.get(AnalysisJob, job.id)
            if refreshed is not None:
                refreshed.status = "failed"
                refreshed.progress_pct = 100
                refreshed.current_step = "Failed"
                refreshed.error_code = "persistence_failed"
                refreshed.error_message = (
                    "Analysis finished, but saving the results to PostgreSQL failed. Please retry."
                )
                refreshed.completed_at = utc_now()
                db.commit()
        except Exception:
            db.rollback()
        raise
    logger.info(
        "Processed APK analysis job",
        extra={"upload_id": apk_file.id, "duration_ms": duration_ms},
    )
    return True


def main() -> None:
    configure_logging(os.environ.get("LOG_LEVEL", "INFO"))
    signal.signal(signal.SIGTERM, _handle_shutdown)
    signal.signal(signal.SIGINT, _handle_shutdown)

    poll_interval = float(os.environ.get("ANALYZER_POLL_INTERVAL_SECONDS", "1.5"))
    timeout_seconds = int(os.environ.get("ANALYZER_TIMEOUT_SECONDS", "60"))
    max_upload_mb = int(os.environ.get("MAX_UPLOAD_SIZE_MB", "100"))
    max_mem_mb = int(os.environ.get("ANALYZER_MAX_MEMORY_MB", "450"))
    worker_id = f"worker-{socket.gethostname()}"
    upload_dir = Path(os.environ.get("UPLOAD_DIR", "/app/uploads")).resolve()

    logger.info(
        "PrivacyLens isolated analyzer worker started (id=%s, timeout=%ss, mem=%sMB)",
        worker_id,
        timeout_seconds,
        max_mem_mb,
    )

    while not _SHUTDOWN:
        try:
            with SessionLocal() as db:
                handled = process_one_job(
                    db=db,
                    worker_id=worker_id,
                    timeout_seconds=timeout_seconds,
                    max_upload_mb=max_upload_mb,
                    max_mem_mb=max_mem_mb,
                    upload_dir_override=upload_dir,
                )
            if not handled:
                time.sleep(poll_interval)
        except Exception as exc:
            logger.error("Worker loop error: %s", type(exc).__name__)
            time.sleep(max(poll_interval, 2.0))

    logger.info("PrivacyLens analyzer worker exited cleanly.")


if __name__ == "__main__":
    main()
