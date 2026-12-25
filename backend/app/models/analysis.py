"""Analysis pipeline, permission intelligence, SDK, risk, version, and report models."""

from datetime import datetime
from typing import Optional

from sqlalchemy import BigInteger, Boolean, DateTime, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base, TimestampMixin, UUIDPrimaryKeyMixin


class AnalysisJob(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    """Tracks an APK intake or analysis job (Phase 1 real uploads stay queued_phase1)."""

    __tablename__ = "analysis_jobs"

    application_id: Mapped[Optional[str]] = mapped_column(
        String(36), ForeignKey("applications.id", ondelete="SET NULL"), index=True, nullable=True
    )
    apk_file_id: Mapped[Optional[str]] = mapped_column(
        String(36), ForeignKey("apk_files.id", ondelete="SET NULL"), index=True, nullable=True
    )
    status: Mapped[str] = mapped_column(String(32), index=True, default="queued_phase1", nullable=False)
    status_message: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    engine_version: Mapped[str] = mapped_column(String(32), default="phase1-intake", nullable=False)
    is_demo: Mapped[bool] = mapped_column(Boolean, default=False, index=True, nullable=False)
    started_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    completed_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)

    application: Mapped[Optional["Application"]] = relationship(back_populates="analysis_jobs")
    apk_file: Mapped[Optional["APKFile"]] = relationship(back_populates="analysis_jobs")
    result: Mapped[Optional["AnalysisResult"]] = relationship(
        back_populates="analysis_job", uselist=False, cascade="all, delete-orphan"
    )
    report: Mapped[Optional["Report"]] = relationship(
        back_populates="analysis_job", uselist=False, cascade="all, delete-orphan"
    )


class AnalysisResult(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    """High-level summary produced by an analysis job (Phase 1: DEMO records only)."""

    __tablename__ = "analysis_results"

    analysis_job_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("analysis_jobs.id", ondelete="CASCADE"), unique=True, nullable=False
    )
    version_name: Mapped[str] = mapped_column(String(64), nullable=False)
    version_code: Mapped[Optional[int]] = mapped_column(BigInteger, nullable=True)
    min_sdk: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    target_sdk: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    summary: Mapped[str] = mapped_column(Text, nullable=False)
    disclaimer: Mapped[str] = mapped_column(Text, nullable=False)
    total_permissions: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    sensitive_permissions: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    detected_sdks_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    is_demo: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    analysis_job: Mapped["AnalysisJob"] = relationship(back_populates="result")
    permissions: Mapped[list["DeclaredPermission"]] = relationship(
        back_populates="analysis_result", cascade="all, delete-orphan"
    )
    risk_assessment: Mapped[Optional["RiskAssessment"]] = relationship(
        back_populates="analysis_result", uselist=False, cascade="all, delete-orphan"
    )
    sdk_detections: Mapped[list["SDKDetection"]] = relationship(
        back_populates="analysis_result", cascade="all, delete-orphan"
    )


class DeclaredPermission(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    """Android permission declared in a manifest (never sole proof of malice)."""

    __tablename__ = "declared_permissions"

    analysis_result_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("analysis_results.id", ondelete="CASCADE"), index=True, nullable=False
    )
    permission_name: Mapped[str] = mapped_column(String(180), index=True, nullable=False)
    category: Mapped[str] = mapped_column(String(64), index=True, nullable=False)
    protection_level: Mapped[str] = mapped_column(String(32), default="normal", nullable=False)
    plain_explanation: Mapped[str] = mapped_column(Text, nullable=False)
    is_sensitive: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    analysis_result: Mapped["AnalysisResult"] = relationship(back_populates="permissions")


class RiskAssessment(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    """Explainable privacy risk summary (real scoring engine scheduled for Phase 2+)."""

    __tablename__ = "risk_assessments"

    analysis_result_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("analysis_results.id", ondelete="CASCADE"), unique=True, nullable=False
    )
    score: Mapped[float] = mapped_column(Float, nullable=False)
    risk_level: Mapped[str] = mapped_column(String(24), index=True, nullable=False)
    methodology_version: Mapped[str] = mapped_column(String(32), default="demo-v0", nullable=False)
    rationale: Mapped[str] = mapped_column(Text, nullable=False)
    is_demo: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    analysis_result: Mapped["AnalysisResult"] = relationship(back_populates="risk_assessment")


class SDKDetection(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    """Third-party SDK signature entry (real detection engine scheduled for Phase 2+)."""

    __tablename__ = "sdk_detections"

    analysis_result_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("analysis_results.id", ondelete="CASCADE"), index=True, nullable=False
    )
    sdk_name: Mapped[str] = mapped_column(String(120), nullable=False)
    sdk_category: Mapped[str] = mapped_column(String(64), nullable=False)
    vendor: Mapped[Optional[str]] = mapped_column(String(120), nullable=True)
    privacy_note: Mapped[str] = mapped_column(Text, nullable=False)
    confidence: Mapped[str] = mapped_column(String(24), default="demo", nullable=False)

    analysis_result: Mapped["AnalysisResult"] = relationship(back_populates="sdk_detections")


class VersionHistory(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    """Historical snapshot records for future version privacy timelines."""

    __tablename__ = "version_history"

    application_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("applications.id", ondelete="CASCADE"), index=True, nullable=False
    )
    version_name: Mapped[str] = mapped_column(String(64), nullable=False)
    version_code: Mapped[Optional[int]] = mapped_column(BigInteger, nullable=True)
    released_note: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    permissions_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    risk_score: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    is_demo: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    application: Mapped["Application"] = relationship(back_populates="version_history")


class Report(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    """Shareable / exportable report metadata (PDF export scheduled for a future phase)."""

    __tablename__ = "reports"

    analysis_job_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("analysis_jobs.id", ondelete="CASCADE"), unique=True, nullable=False
    )
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    format: Mapped[str] = mapped_column(String(24), default="web", nullable=False)
    is_demo: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    storage_key: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)

    analysis_job: Mapped["AnalysisJob"] = relationship(back_populates="report")
