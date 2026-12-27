"""Application settings loaded from environment variables."""

from functools import lru_cache
from pathlib import Path
from typing import List

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Strongly typed configuration for the PrivacyLens backend."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    app_name: str = "PrivacyLens"
    app_version: str = "1.0.0"
    app_phase: str = "production"
    environment: str = "development"
    log_level: str = "INFO"
    demo_mode_enabled: bool = True
    auto_analyze_on_upload: bool = True
    auto_delete_apk_after_analysis: bool = True
    analyzer_worker_gid: int = 10001
    queue_backend: str = "db"  # "celery" (Redis + Celery in Docker) or "db" (tests/local)
    redis_url: str = "redis://redis:6379/0"
    cookie_secure: bool = False  # Set True in HTTPS production deployments
    session_ttl_days: int = Field(default=7, ge=1, le=90)
    password_reset_ttl_minutes: int = Field(default=30, ge=5, le=120)
    ai_api_key: str = ""  # Optional server-side AI provider key; never exposed to browser
    ai_api_base_url: str = "https://api.openai.com/v1"
    ai_model: str = "gpt-4o-mini"
    resend_api_key: str = ""  # Optional Resend API key for password reset emails
    email_from: str = ""  # Verified sender address, e.g. PrivacyLens <no-reply@yourdomain.com>
    app_public_url: str = "https://privacy-lens-pi.vercel.app"
    trusted_proxy_header: str = ""  # Empty = ignore spoofed headers in dev, rightmost XFF in prod
    error_webhook_url: str = ""  # Optional server-side webhook for error monitoring alerts
    rate_limit_uploads_per_min: int = Field(default=15, ge=1, le=300)
    rate_limit_auth_per_min: int = Field(default=20, ge=1, le=300)
    rate_limit_login_per_email_per_min: int = Field(default=10, ge=1, le=120)
    rate_limit_password_reset_per_min: int = Field(default=5, ge=1, le=60)
    rate_limit_assistant_per_min: int = Field(default=30, ge=1, le=300)
    rate_limit_analyses_per_min: int = Field(default=20, ge=1, le=300)
    rate_limit_comparisons_per_min: int = Field(default=30, ge=1, le=300)
    rate_limit_pdf_per_min: int = Field(default=20, ge=1, le=300)
    rate_limit_identity_per_min: int = Field(default=30, ge=1, le=300)
    rate_limit_search_per_min: int = Field(default=20, ge=1, le=300)
    enable_live_play_search: bool = True
    play_scraper_timeout_seconds: float = Field(default=8.0, ge=1.0, le=30.0)
    catalog_cache_ttl_days: int = Field(default=7, ge=1, le=90)

    database_url: str = Field(
        default="postgresql+psycopg://privacylens:change-me-local-dev-only@localhost:5432/privacylens"
    )
    cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173"

    max_upload_size_mb: int = Field(default=100, ge=1, le=500)
    upload_dir: str = "./uploads"

    @property
    def normalized_database_url(self) -> str:
        """Normalize postgres:// or postgresql:// URLs (e.g., Render) to psycopg v3."""
        url = self.database_url.strip()
        if url.startswith("postgres://"):
            return "postgresql+psycopg://" + url[len("postgres://") :]
        if url.startswith("postgresql://"):
            return "postgresql+psycopg://" + url[len("postgresql://") :]
        return url

    @property
    def cors_origin_list(self) -> List[str]:
        # Never allow wildcard '*' when allow_credentials=True
        origins = [
            origin.strip()
            for origin in self.cors_origins.split(",")
            if origin.strip() and origin.strip() != "*"
        ]
        return origins or ["http://localhost:5173"]

    @property
    def max_upload_size_bytes(self) -> int:
        return self.max_upload_size_mb * 1024 * 1024

    @property
    def upload_path(self) -> Path:
        return Path(self.upload_dir).resolve()


@lru_cache
def get_settings() -> Settings:
    """Return cached application settings instance."""
    return Settings()
