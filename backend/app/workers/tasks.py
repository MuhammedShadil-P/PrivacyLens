"""Celery tasks executing isolated APK static analysis + Phase 3 intelligence."""

import logging
import os
from pathlib import Path
import socket

from app.analyzer.worker import process_specific_job
from app.database.session import SessionLocal
from app.workers.celery_app import celery_app

logger = logging.getLogger("privacylens.celery")


@celery_app.task(name="privacylens.analyze_apk_job", bind=True, max_retries=0)
def analyze_apk_job_task(self, analysis_job_id: str) -> dict[str, str]:
    """Run one queued AnalysisJob inside the non-root isolated worker subprocess."""
    timeout_seconds = int(os.environ.get("ANALYZER_TIMEOUT_SECONDS", "60"))
    max_upload_mb = int(os.environ.get("MAX_UPLOAD_SIZE_MB", "100"))
    max_mem_mb = int(os.environ.get("ANALYZER_MAX_MEMORY_MB", "450"))
    worker_id = f"celery-{socket.gethostname()}"
    upload_dir = Path(os.environ.get("UPLOAD_DIR", "/app/uploads")).resolve()

    logger.info("Celery task picked up job %s on %s", analysis_job_id, worker_id)
    with SessionLocal() as db:
        status = process_specific_job(
            db=db,
            analysis_job_id=analysis_job_id,
            worker_id=worker_id,
            timeout_seconds=timeout_seconds,
            max_upload_mb=max_upload_mb,
            max_mem_mb=max_mem_mb,
            upload_dir_override=upload_dir,
        )
    return {"analysis_job_id": analysis_job_id, "status": status}
