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
from app.core.csrf import is_csrf_request_allowed
from app.core.exceptions import register_exception_handlers
from app.core.logging import configure_logging
from app.core.rate_limit import extract_client_ip, rate_limiter
from app.database.session import SessionLocal
from app.services.inline_runner import (
    ensure_inline_worker_started,
    recover_unfinished_jobs_on_startup,
    stop_inline_worker,
)

logger = logging.getLogger("privacylens.http")


@asynccontextmanager
async def lifespan(_app: FastAPI):
    settings = get_settings()
    settings.upload_path.mkdir(parents=True, exist_ok=True)
    if settings.queue_backend.lower() == "inline":
        ensure_inline_worker_started()
        try:
            with SessionLocal() as db:
                recover_unfinished_jobs_on_startup(db, enqueue=True)
        except Exception as exc:
            logger.warning("Startup job recovery skipped: %s", type(exc).__name__)
    logger.info(
        "PrivacyLens backend starting (env=%s, queue=%s)",
        settings.environment,
        settings.queue_backend,
    )
    yield
    stop_inline_worker()
    logger.info("PrivacyLens backend shutting down")


def create_app() -> FastAPI:
    settings = get_settings()
    configure_logging(settings.log_level)

    app = FastAPI(
        title=f"{settings.app_name} API",
        version=settings.app_version,
        description=(
            "Android Privacy Intelligence — modular monolith API with isolated static APK analysis, "
            "privacy intelligence, DEX/SDK/identity watch, comparisons, timeline, PDF export, "
            "hybrid accounts, watchlists, and grounded Ask PrivacyLens Q&A."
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

        def _apply_security_headers(resp, req_id: str, path: str) -> None:
            resp.headers["X-Request-ID"] = req_id
            resp.headers["X-Content-Type-Options"] = "nosniff"
            resp.headers["X-Frame-Options"] = "DENY"
            resp.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
            resp.headers["Permissions-Policy"] = "camera=(), microphone=(), geolocation=()"
            if path.startswith("/api/"):
                resp.headers["Content-Security-Policy"] = "default-src 'none'; frame-ancestors 'none'"

        # Defense-in-depth CSRF Origin / Referer / Sec-Fetch-Site check on state-changing requests
        active_settings = app.dependency_overrides.get(get_settings, get_settings)()
        if request.url.path.startswith("/api/"):
            csrf_ok, csrf_reason = is_csrf_request_allowed(
                request, active_settings.cors_origin_list
            )
            if not csrf_ok:
                response = JSONResponse(
                    status_code=403,
                    content={
                        "error": "csrf_origin_rejected",
                        "detail": csrf_reason or "Cross-site request blocked for security.",
                    },
                )
                _apply_security_headers(response, request_id, request.url.path)
                return response

        # Sliding-window rate limiting using real client IP across sensitive/expensive endpoints
        if active_settings.environment != "test":
            client_ip = extract_client_ip(
                request,
                trusted_proxy_header=active_settings.trusted_proxy_header,
                trust_proxy=(active_settings.environment == "production"),
            )
            path = request.url.path
            method = request.method
            limit_rule: tuple[str, int] | None = None
            if method == "POST" and path in ("/api/v1/uploads", "/api/v1/uploads/sample"):
                limit_rule = ("uploads", active_settings.rate_limit_uploads_per_min)
            elif method == "POST" and path in (
                "/api/v1/auth/password/reset-request",
                "/api/v1/auth/password/reset-confirm",
            ):
                limit_rule = ("password_reset", active_settings.rate_limit_password_reset_per_min)
            elif method == "POST" and path in ("/api/v1/auth/login", "/api/v1/auth/register"):
                limit_rule = ("auth", active_settings.rate_limit_auth_per_min)
            elif method == "POST" and path == "/api/v1/assistant/ask":
                limit_rule = ("assistant", active_settings.rate_limit_assistant_per_min)
            elif method == "POST" and (path == "/api/v1/analyses" or (path.startswith("/api/v1/analyses/") and path.endswith("/retry"))):
                limit_rule = ("analyses", active_settings.rate_limit_analyses_per_min)
            elif method == "POST" and path == "/api/v1/comparisons":
                limit_rule = ("comparisons", active_settings.rate_limit_comparisons_per_min)
            elif method == "GET" and path.startswith("/api/v1/reports/") and path.endswith("/pdf"):
                limit_rule = ("pdf", active_settings.rate_limit_pdf_per_min)
            elif method == "POST" and path.startswith("/api/v1/identity/"):
                limit_rule = ("identity", active_settings.rate_limit_identity_per_min)
            elif (method == "GET" and path == "/api/v1/apps" and request.query_params.get("q")) or (
                method == "POST" and path == "/api/v1/apps/open"
            ):
                limit_rule = ("search", active_settings.rate_limit_search_per_min)
            if limit_rule is not None:
                bucket, max_per_min = limit_rule
                allowed, retry_after = rate_limiter.check(bucket, client_ip, max_per_min)
                if not allowed:
                    response = JSONResponse(
                        status_code=429,
                        content={
                            "error": "rate_limit_exceeded",
                            "detail": "Too many requests. Please wait a moment and try again.",
                        },
                        headers={"Retry-After": str(retry_after)},
                    )
                    _apply_security_headers(response, request_id, request.url.path)
                    return response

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
                    _apply_security_headers(response, request_id, request.url.path)
                    return response

        response = await call_next(request)
        duration_ms = round((time.perf_counter() - start) * 1000, 2)
        _apply_security_headers(response, request_id, request.url.path)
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
