"""Single-job-at-a-time inline background runner with startup crash recovery.

Security & reliability design:
- Runs one daemon worker thread inside the web container consuming from an in-memory FIFO queue.
- Processes strictly ONE APK job at a time (prevents memory spikes inside 512 MB instances).
- On startup, resets any non-demo jobs left stuck in `processing` back to `queued` and
  re-enqueues all `queued` jobs so container restarts never strand uploads or block account deletion.
- Delegates every job to `process_specific_job()`, which spawns the existing stripped-env
  isolated subprocess (`python -m app.analyzer.runner`) with ZERO database/secret env vars,
  OS `setrlimit` caps, and a hard wall timeout.
- Never executes, installs, or imports uploaded APK code.
"""

import logging
import os
from pathlib import Path
import queue
import socket
import threading

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.analyzer.worker import process_specific_job
from app.core.config import Settings
from app.database.session import SessionLocal
from app.models import AnalysisJob

logger = logging.getLogger("privacylens.inline_worker")

_job_queue: "queue.Queue[str]" = queue.Queue(maxsize=100)
_enqueued_ids: set[str] = set()
_queue_lock = threading.Lock()
_worker_lock = threading.Lock()
_worker_thread: threading.Thread | None = None
_shutdown_event = threading.Event()


def _worker_loop() -> None:
    worker_id = f"inline-{socket.gethostname()}"
    logger.info("Inline single-job APK analyzer thread started (%s)", worker_id)

    while not _shutdown_event.is_set():
        try:
            job_id = _job_queue.get(timeout=1.0)
        except queue.Empty:
            continue

        with _queue_lock:
            _enqueued_ids.discard(job_id)

        try:
            timeout_seconds = int(os.environ.get("ANALYZER_TIMEOUT_SECONDS", "60"))
            max_upload_mb = int(os.environ.get("MAX_UPLOAD_SIZE_MB", "50"))
            max_mem_mb = int(os.environ.get("ANALYZER_MAX_MEMORY_MB", "380"))
            upload_dir = Path(os.environ.get("UPLOAD_DIR", "/app/uploads")).resolve()

            with SessionLocal() as db:
                process_specific_job(
                    db=db,
                    analysis_job_id=job_id,
                    worker_id=worker_id,
                    timeout_seconds=timeout_seconds,
                    max_upload_mb=max_upload_mb,
                    max_mem_mb=max_mem_mb,
                    upload_dir_override=upload_dir,
                )
        except Exception as exc:
            logger.error("Inline analyzer error for job %s: %s", job_id, type(exc).__name__)
        finally:
            _job_queue.task_done()


def recover_unfinished_jobs_on_startup(db: Session, enqueue: bool = True) -> dict[str, int]:
    """Reset stuck `processing` jobs to `queued` and re-enqueue all pending `queued` jobs."""
    reset_count = 0
    requeued_count = 0

    stuck_jobs = db.scalars(
        select(AnalysisJob).where(
            AnalysisJob.is_demo.is_(False),
            AnalysisJob.status == "processing",
        )
    ).all()
    for job in stuck_jobs:
        job.status = "queued"
        job.progress_pct = 0
        job.current_step = "Recovered after server restart — waiting in queue"
        job.status_message = (
            "Server restarted while this analysis was running; automatically re-queued."
        )
        job.worker_id = None
        job.started_at = None
        reset_count += 1

    if reset_count:
        db.commit()

    queued_jobs = db.scalars(
        select(AnalysisJob)
        .where(
            AnalysisJob.is_demo.is_(False),
            AnalysisJob.status == "queued",
        )
        .order_by(AnalysisJob.created_at.asc())
    ).all()

    if enqueue:
        for job in queued_jobs:
            with _queue_lock:
                if job.id in _enqueued_ids:
                    continue
                try:
                    _job_queue.put_nowait(job.id)
                    _enqueued_ids.add(job.id)
                    requeued_count += 1
                except queue.Full:
                    logger.warning("Inline queue full during recovery; stopped at %s jobs", requeued_count)
                    break

    if reset_count or requeued_count:
        logger.info(
            "Startup recovery completed: reset=%d stuck processing job(s), requeued=%d job(s)",
            reset_count,
            requeued_count,
        )
    return {"reset_processing": reset_count, "requeued": requeued_count}


def ensure_inline_worker_started() -> None:
    """Start the single daemon worker thread once per web process."""
    global _worker_thread
    with _worker_lock:
        if _worker_thread is None or not _worker_thread.is_alive():
            _shutdown_event.clear()
            _worker_thread = threading.Thread(
                target=_worker_loop,
                name="privacylens-inline-analyzer",
                daemon=True,
            )
            _worker_thread.start()


def stop_inline_worker() -> None:
    _shutdown_event.set()


def is_inline_worker_running() -> bool:
    return _worker_thread is not None and _worker_thread.is_alive()


def enqueue_inline_job(analysis_job_id: str, settings: Settings) -> bool:
    """Enqueue an analysis job for serialized single-job inline execution."""
    if settings.queue_backend.lower() != "inline":
        return False
    ensure_inline_worker_started()
    with _queue_lock:
        if analysis_job_id in _enqueued_ids:
            return True
        try:
            _job_queue.put_nowait(analysis_job_id)
            _enqueued_ids.add(analysis_job_id)
            logger.info("Queued job %s for inline single-job analyzer", analysis_job_id)
            return True
        except queue.Full:
            logger.warning("Inline analyzer queue full; could not enqueue job %s", analysis_job_id)
            return False
