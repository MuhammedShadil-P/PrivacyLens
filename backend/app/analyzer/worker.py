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

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.analyzer import ANALYZER_ENGINE_VERSION
from app.core.logging import configure_logging
from app.database.base import utc_now
from app.database.session import SessionLocal
from app.models import (
    APKCertificate,
    APKComponent,
    APKFile,
    AnalysisJob,
    AnalysisResult,
    DeclaredPermission,
    Report,
)

logger = logging.getLogger("privacylens.worker")

PHASE2_REAL_DISCLAIMER = (
    "REAL STATIC ANALYSIS (Phase 2) — Extracted directly from the uploaded APK archive without "
    "executing, installing, or launching it. Declared permissions do not prove runtime usage or "
    "malicious intent, and certificate presence does not prove trustworthiness. Risk scoring, "
    "permission purpose intelligence, DEX analysis, and SDK detection are not part of Phase 2."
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


def _build_sandbox_env(max_upload_mb: int, max_mem_mb: int, timeout_seconds: int) -> dict[str, str]:
    """Build a stripped subprocess environment containing zero DB credentials or secrets."""
    return {
        "PATH": os.environ.get("PATH", "/usr/local/bin:/usr/bin:/bin"),
        "PYTHONPATH": os.environ.get("PYTHONPATH", "/app"),
        "PYTHONDONTWRITEBYTECODE": "1",
        "PYTHONUNBUFFERED": "1",
        "MAX_UPLOAD_SIZE_MB": str(max_upload_mb),
        "ANALYZER_MAX_MEMORY_MB": str(max_mem_mb),
        "ANALYZER_TIMEOUT_SECONDS": str(timeout_seconds),
    }


def run_isolated_subprocess(
    apk_path: Path,
    timeout_seconds: int = 60,
    max_upload_mb: int = 100,
    max_mem_mb: int = 450,
) -> dict[str, Any]:
    """Execute analyzer runner in a separate subprocess with timeout & minimal env."""
    with tempfile.TemporaryDirectory(prefix="plens_analysis_") as tmp_dir:
        output_file = Path(tmp_dir) / "result.json"
        env = _build_sandbox_env(
            max_upload_mb=max_upload_mb,
            max_mem_mb=max_mem_mb,
            timeout_seconds=timeout_seconds,
        )

        try:
            proc = subprocess.run(
                [sys.executable, "-m", "app.analyzer.runner", str(apk_path), str(output_file)],
                env=env,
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

        if proc.returncode != 0 or not output_file.exists():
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
    fingerprint = payload.get("fingerprint") or {}
    permissions = payload.get("permissions") or []
    components = payload.get("components") or []
    signing = payload.get("signing") or {}
    certificates = signing.get("certificates") or []
    limitations = payload.get("limitations") or []
    extraction_status = payload.get("extraction_status") or {}

    sha256_hash = fingerprint.get("sha256_hash") or (apk_file.sha256_hash if apk_file else None)
    file_size = fingerprint.get("file_size_bytes") or (apk_file.file_size_bytes if apk_file else None)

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
        sensitive_permissions=None,  # Deliberately NULL — Phase 3 computes sensitivity
        detected_sdks_count=0,  # Phase 4 feature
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
        is_demo=False,
    )
    db.add(result)
    db.flush()

    for perm in permissions:
        db.add(
            DeclaredPermission(
                analysis_result_id=result.id,
                permission_name=str(perm.get("permission_name", ""))[:220],
                category=None,  # Phase 3
                protection_level=None,  # Phase 3
                plain_explanation=None,  # Phase 3
                is_sensitive=None,  # Phase 3
                source=str(perm.get("source", "AndroidManifest.xml"))[:64],
                source_element=perm.get("source_element"),
                occurrence_count=int(perm.get("occurrence_count", 1)),
                max_sdk_version=perm.get("max_sdk_version"),
                extraction_status=str(perm.get("extraction_status", "extracted"))[:24],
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

    normalized_status = (
        overall_status if overall_status in ("completed", "partial", "failed") else "failed"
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
