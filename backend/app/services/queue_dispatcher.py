"""Queue dispatcher supporting Celery + Redis, inline single-job worker, and DB mode."""

import logging

from app.core.config import Settings

logger = logging.getLogger("privacylens.dispatch")


def dispatch_analysis_job(analysis_job_id: str, settings: Settings) -> bool:
    """Enqueue analysis job via configured backend.

    - `celery`: dispatches to isolated Celery/Redis worker container (local Docker Compose).
    - `inline`: dispatches to single-job-at-a-time daemon thread spawning stripped-env subprocess
      (single-container free hosting like Render Free).
    - `db`: leaves job queued in PostgreSQL (unit tests / manual mode).
    """
    backend = settings.queue_backend.lower()
    if backend == "inline":
        from app.services.inline_runner import enqueue_inline_job

        return enqueue_inline_job(analysis_job_id, settings)

    if backend != "celery":
        return False

    try:
        from app.workers.celery_app import celery_app

        celery_app.send_task(
            "privacylens.analyze_apk_job",
            args=[analysis_job_id],
            retry=False,
        )
        logger.info("Dispatched job %s to Celery/Redis queue", analysis_job_id)
        return True
    except Exception as exc:
        logger.warning("Celery dispatch failed for %s: %s", analysis_job_id, type(exc).__name__)
        return False
