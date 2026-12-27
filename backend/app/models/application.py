"""Application, APKFile, and Watchlist foundation models."""

from datetime import datetime
from typing import Optional

from sqlalchemy import BigInteger, Boolean, DateTime, ForeignKey, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base, TimestampMixin, UUIDPrimaryKeyMixin


class Application(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    """Tracked Android application metadata (demo seed records carry is_demo=True)."""

    __tablename__ = "applications"

    package_name: Mapped[str] = mapped_column(String(180), unique=True, index=True, nullable=False)
    name: Mapped[str] = mapped_column(String(160), index=True, nullable=False)
    developer_name: Mapped[str] = mapped_column(String(160), nullable=False, default="Unknown")
    category: Mapped[str] = mapped_column(String(80), index=True, nullable=False, default="Utilities")
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    play_store_url: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    icon_accent: Mapped[str] = mapped_column(String(32), nullable=False, default="violet")
    latest_version_name: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    latest_version_code: Mapped[Optional[int]] = mapped_column(BigInteger, nullable=True)
    is_demo: Mapped[bool] = mapped_column(Boolean, default=False, index=True, nullable=False)
    data_origin: Mapped[str] = mapped_column(String(24), default="USER_UPLOAD", nullable=False)
    source_provider: Mapped[Optional[str]] = mapped_column(String(32), index=True, nullable=True)
    evidence_level: Mapped[Optional[str]] = mapped_column(String(32), nullable=True)
    icon_url: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    permissions_status: Mapped[Optional[str]] = mapped_column(String(24), nullable=True)
    raw_permissions_json: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    last_fetched_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)

    apk_files: Mapped[list["APKFile"]] = relationship(
        back_populates="application", cascade="all, delete-orphan"
    )
    analysis_jobs: Mapped[list["AnalysisJob"]] = relationship(
        back_populates="application", cascade="all, delete-orphan"
    )
    version_history: Mapped[list["VersionHistory"]] = relationship(
        back_populates="application", cascade="all, delete-orphan"
    )


class APKFile(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    """Metadata for an uploaded APK binary. Stored files are NEVER executed."""

    __tablename__ = "apk_files"

    application_id: Mapped[Optional[str]] = mapped_column(
        String(36), ForeignKey("applications.id", ondelete="SET NULL"), index=True, nullable=True
    )
    original_filename: Mapped[str] = mapped_column(String(220), nullable=False)
    stored_filename: Mapped[str] = mapped_column(String(120), unique=True, nullable=False)
    storage_path: Mapped[str] = mapped_column(String(500), nullable=False)
    file_size_bytes: Mapped[int] = mapped_column(BigInteger, nullable=False)
    sha256_hash: Mapped[str] = mapped_column(String(64), index=True, nullable=False)
    content_type: Mapped[str] = mapped_column(
        String(120), default="application/vnd.android.package-archive", nullable=False
    )
    validation_status: Mapped[str] = mapped_column(String(32), default="validated", nullable=False)
    validation_notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    binary_deleted: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    binary_deleted_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    owner_key: Mapped[Optional[str]] = mapped_column(String(80), index=True, nullable=True)
    is_demo: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    application: Mapped[Optional["Application"]] = relationship(back_populates="apk_files")
    analysis_jobs: Mapped[list["AnalysisJob"]] = relationship(back_populates="apk_file")


class Watchlist(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    """User-curated watchlist entries (UI/workflow scheduled for a future phase)."""

    __tablename__ = "watchlists"
    __table_args__ = (
        UniqueConstraint("user_id", "application_id", name="uq_watchlist_user_app"),
    )

    user_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False
    )
    application_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("applications.id", ondelete="CASCADE"), index=True, nullable=False
    )
    notify_on_permission_change: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)


class SearchCache(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    """7-day PostgreSQL cache for external app-store search queries (e.g. Google Play)."""

    __tablename__ = "search_cache"

    cache_key: Mapped[str] = mapped_column(String(180), unique=True, index=True, nullable=False)
    provider: Mapped[str] = mapped_column(String(32), index=True, nullable=False)
    query: Mapped[str] = mapped_column(String(200), nullable=False)
    results_json: Mapped[str] = mapped_column(Text, nullable=False)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), index=True, nullable=False)
