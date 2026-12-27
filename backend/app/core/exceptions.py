"""Global exception handlers with safe JSON errors and optional error webhook alerts."""

import json
import logging
import threading
import urllib.request

from fastapi import FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from sqlalchemy.exc import SQLAlchemyError

from app.core.config import get_settings
from app.core.security import FileValidationError

logger = logging.getLogger("privacylens.errors")


def notify_error_webhook(event_type: str, method: str, path: str, error_class: str) -> None:
    """Best-effort, non-blocking alert to an optional server-side webhook (no secrets/PII)."""
    webhook_url = get_settings().error_webhook_url.strip()
    if not webhook_url or not webhook_url.startswith("https://"):
        return

    payload = json.dumps(
        {
            "text": f"[PrivacyLens] {event_type} on {method} {path} ({error_class})",
            "service": "privacylens-backend",
            "event_type": event_type,
            "method": method,
            "path": path,
            "error_class": error_class,
        }
    ).encode("utf-8")

    def _send() -> None:
        try:
            req = urllib.request.Request(
                webhook_url,
                data=payload,
                headers={"Content-Type": "application/json"},
                method="POST",
            )
            with urllib.request.urlopen(req, timeout=3):
                pass
        except Exception:
            pass

    threading.Thread(target=_send, daemon=True).start()


def register_exception_handlers(app: FastAPI) -> None:
    """Attach safe, structured JSON error handlers to the FastAPI app."""

    @app.exception_handler(FileValidationError)
    async def file_validation_handler(_request: Request, exc: FileValidationError) -> JSONResponse:
        return JSONResponse(
            status_code=exc.status_code,
            content={"error": "file_validation_error", "detail": exc.message},
        )

    @app.exception_handler(HTTPException)
    async def http_exception_handler(_request: Request, exc: HTTPException) -> JSONResponse:
        return JSONResponse(
            status_code=exc.status_code,
            content={"error": "http_error", "detail": exc.detail},
        )

    @app.exception_handler(RequestValidationError)
    async def validation_exception_handler(
        _request: Request, exc: RequestValidationError
    ) -> JSONResponse:
        sanitized_errors = [
            {
                "field": ".".join(str(part) for part in err.get("loc", [])),
                "message": err.get("msg", "Invalid value"),
            }
            for err in exc.errors()
        ]
        return JSONResponse(
            status_code=422,
            content={
                "error": "validation_error",
                "detail": "Request validation failed.",
                "fields": sanitized_errors,
            },
        )

    @app.exception_handler(SQLAlchemyError)
    async def sqlalchemy_exception_handler(request: Request, exc: SQLAlchemyError) -> JSONResponse:
        logger.error(
            "Database error encountered",
            extra={"path": request.url.path, "method": request.method},
            exc_info=exc,
        )
        notify_error_webhook("database_error", request.method, request.url.path, type(exc).__name__)
        return JSONResponse(
            status_code=503,
            content={
                "error": "database_unavailable",
                "detail": "The database is temporarily unavailable. Please verify PostgreSQL is running.",
            },
        )

    @app.exception_handler(Exception)
    async def unhandled_exception_handler(request: Request, exc: Exception) -> JSONResponse:
        logger.error(
            "Unhandled server error",
            extra={"path": request.url.path, "method": request.method},
            exc_info=exc,
        )
        notify_error_webhook("unhandled_error", request.method, request.url.path, type(exc).__name__)
        return JSONResponse(
            status_code=500,
            content={
                "error": "internal_server_error",
                "detail": "An unexpected error occurred. Please try again later.",
            },
        )
