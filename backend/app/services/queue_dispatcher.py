"""Queue dispatcher supporting Celery + Redis in Docker and DB fallback for tests."""

import logging

from app.core.config import Settings

logger = logging.getLogger("privacylens.dispatch")


def dispatch_analysis_job(analysis_job_id: str, settings: Settings) -> bool:
    """Enqueue analysis job via Celery when QUEUE_BACKEND=celery.

    Returns True when dispatched to Celery, False when left in DB queue (db mode or tests).
    """
    if settings.queue_backend.lower() != "celery":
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
