"""PrivacyLens FastAPI modular monolith entrypoint."""

from contextlib import asynccontextmanager
import logging
import time
import uuid

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.api.v1.router import api_router
from app.core.config import get_settings
from app.core.exceptions import register_exception_handlers
from app.core.logging import configure_logging

logger = logging.getLogger("privacylens.http")


@asynccontextmanager
async def lifespan(_app: FastAPI):
    settings = get_settings()
    settings.upload_path.mkdir(parents=True, exist_ok=True)
    logger.info(
        "PrivacyLens backend starting (phase=%s, env=%s)",
        settings.app_phase,
        settings.environment,
    )
    yield
    logger.info("PrivacyLens backend shutting down")


def create_app() -> FastAPI:
    settings = get_settings()
    configure_logging(settings.log_level)

    app = FastAPI(
        title=f"{settings.app_name} API",
        version=settings.app_version,
        description=(
            "Android Privacy Intelligence — Phase 1 modular monolith API. "
            "Know what's inside your apps."
        ),
        docs_url="/docs",
        redoc_url="/redoc",
        lifespan=lifespan,
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origin_list,
        allow_credentials=True,
        allow_methods=["GET", "POST", "PATCH", "PUT", "DELETE", "OPTIONS"],
        allow_headers=["Content-Type", "Authorization", "X-Request-ID"],
    )

    @app.middleware("http")
    async def request_logging_middleware(request: Request, call_next):
        request_id = request.headers.get("X-Request-ID") or uuid.uuid4().hex[:12]
        start = time.perf_counter()

        # Early Content-Length guard on upload endpoint to avoid unnecessary buffering
        if request.method == "POST" and request.url.path == "/api/v1/uploads":
            content_length = request.headers.get("content-length")
            if content_length and content_length.isdigit():
                max_with_overhead = settings.max_upload_size_bytes + (1024 * 1024)
                if int(content_length) > max_with_overhead:
                    response = JSONResponse(
                        status_code=413,
                        content={
                            "error": "file_validation_error",
                            "detail": (
                                f"File exceeds the maximum allowed size of "
                                f"{settings.max_upload_size_mb} MB."
                            ),
                        },
                    )
                    response.headers["X-Request-ID"] = request_id
                    response.headers["X-Content-Type-Options"] = "nosniff"
                    response.headers["X-Frame-Options"] = "DENY"
                    response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
                    response.headers["Permissions-Policy"] = "camera=(), microphone=(), geolocation=()"
                    return response

        response = await call_next(request)
        duration_ms = round((time.perf_counter() - start) * 1000, 2)
        response.headers["X-Request-ID"] = request_id
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
        response.headers["Permissions-Policy"] = "camera=(), microphone=(), geolocation=()"
        logger.info(
            "HTTP request processed",
            extra={
                "request_id": request_id,
                "method": request.method,
                "path": request.url.path,
                "status_code": response.status_code,
                "duration_ms": duration_ms,
            },
        )
        return response

    register_exception_handlers(app)
    app.include_router(api_router, prefix="/api/v1")

    @app.get("/", tags=["root"])
    def root() -> dict[str, str]:
        return {
            "service": settings.app_name,
            "tagline": "Know what's inside your apps.",
            "phase": settings.app_phase,
            "docs": "/docs",
            "health": "/api/v1/health",
        }

    return app


app = create_app()
