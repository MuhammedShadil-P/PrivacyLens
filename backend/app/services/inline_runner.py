"""Single-job-at-a-time inline background runner for single-container deployments (e.g. Render Free).

Security design:
- Runs one daemon worker thread inside the web container consuming from an in-memory FIFO queue.
- Processes strictly ONE APK job at a time (prevents memory spikes inside 512 MB instances).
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

from app.analyzer.worker import process_specific_job
from app.core.config import Settings
from app.database.session import SessionLocal

logger = logging.getLogger("privacylens.inline_worker")

_job_queue: "queue.Queue[str]" = queue.Queue(maxsize=100)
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
    try:
        _job_queue.put_nowait(analysis_job_id)
        logger.info("Queued job %s for inline single-job analyzer", analysis_job_id)
        return True
    except queue.Full:
        logger.warning("Inline analyzer queue full; could not enqueue job %s", analysis_job_id)
        return False
