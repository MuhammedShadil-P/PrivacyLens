"""Analysis pipeline, manifest components, certificates, SDK, risk, version, and report models."""

from datetime import datetime
from typing import Optional

from sqlalchemy import BigInteger, Boolean, DateTime, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base, TimestampMixin, UUIDPrimaryKeyMixin


class AnalysisJob(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    """Tracks an APK intake or isolated static analysis job."""

    __tablename__ = "analysis_jobs"

    application_id: Mapped[Optional[str]] = mapped_column(
        String(36), ForeignKey("applications.id", ondelete="SET NULL"), index=True, nullable=True
    )
    apk_file_id: Mapped[Optional[str]] = mapped_column(
        String(36), ForeignKey("apk_files.id", ondelete="SET NULL"), index=True, nullable=True
    )
    status: Mapped[str] = mapped_column(String(32), index=True, default="queued", nullable=False)
    status_message: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    engine_version: Mapped[str] = mapped_column(String(48), default="androguard-phase2", nullable=False)
    progress_pct: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    current_step: Mapped[Optional[str]] = mapped_column(String(120), nullable=True)
    error_code: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    error_message: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    worker_id: Mapped[Optional[str]] = mapped_column(String(80), nullable=True)
    duration_ms: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    retry_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    owner_key: Mapped[Optional[str]] = mapped_column(String(80), index=True, nullable=True)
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
    """Structured static analysis result produced by the worker (or Phase 1 DEMO seed)."""

    __tablename__ = "analysis_results"

    analysis_job_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("analysis_jobs.id", ondelete="CASCADE"), unique=True, nullable=False
    )
    package_name: Mapped[Optional[str]] = mapped_column(String(180), index=True, nullable=True)
    app_label: Mapped[Optional[str]] = mapped_column(String(200), nullable=True)
    version_name: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    version_code: Mapped[Optional[int]] = mapped_column(BigInteger, nullable=True)
    min_sdk: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    target_sdk: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    max_sdk: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    compile_sdk: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    platform_build_version: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    sha256_hash: Mapped[Optional[str]] = mapped_column(String(64), index=True, nullable=True)
    file_size_bytes: Mapped[Optional[int]] = mapped_column(BigInteger, nullable=True)
    manifest_present: Mapped[Optional[bool]] = mapped_column(Boolean, nullable=True)
    summary: Mapped[str] = mapped_column(Text, nullable=False)
    disclaimer: Mapped[str] = mapped_column(Text, nullable=False)
    total_permissions: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    sensitive_permissions: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    detected_sdks_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    total_components: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    total_certificates: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    metadata_json: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    signing_summary_json: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    extraction_status_json: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    limitations_json: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    application_flags_json: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    application_metadata_json: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    intelligence_json: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    dex_summary_json: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    identity_json: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    evidence_level: Mapped[Optional[str]] = mapped_column(String(32), nullable=True)
    is_demo: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    analysis_job: Mapped["AnalysisJob"] = relationship(back_populates="result")
    permissions: Mapped[list["DeclaredPermission"]] = relationship(
        back_populates="analysis_result", cascade="all, delete-orphan"
    )
    components: Mapped[list["APKComponent"]] = relationship(
        back_populates="analysis_result", cascade="all, delete-orphan"
    )
    certificates: Mapped[list["APKCertificate"]] = relationship(
        back_populates="analysis_result", cascade="all, delete-orphan"
    )
    code_evidence: Mapped[list["CodeEvidence"]] = relationship(
        back_populates="analysis_result", cascade="all, delete-orphan"
    )
    risk_assessment: Mapped[Optional["RiskAssessment"]] = relationship(
        back_populates="analysis_result", uselist=False, cascade="all, delete-orphan"
    )
    sdk_detections: Mapped[list["SDKDetection"]] = relationship(
        back_populates="analysis_result", cascade="all, delete-orphan"
    )


class DeclaredPermission(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    """Android permission declared in a manifest (never sole proof of malice).

    Phase 2 real extractions leave category/protection_level/plain_explanation/is_sensitive
    as NULL until Phase 3 permission intelligence is implemented.
    """

    __tablename__ = "declared_permissions"

    analysis_result_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("analysis_results.id", ondelete="CASCADE"), index=True, nullable=False
    )
    permission_name: Mapped[str] = mapped_column(String(220), index=True, nullable=False)
    category: Mapped[Optional[str]] = mapped_column(String(64), index=True, nullable=True)
    protection_level: Mapped[Optional[str]] = mapped_column(String(32), nullable=True)
    plain_explanation: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    is_sensitive: Mapped[Optional[bool]] = mapped_column(Boolean, nullable=True)
    source: Mapped[str] = mapped_column(String(64), default="AndroidManifest.xml", nullable=False)
    source_element: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    occurrence_count: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    max_sdk_version: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    extraction_status: Mapped[str] = mapped_column(String(24), default="extracted", nullable=False)
    sensitivity_tier: Mapped[Optional[str]] = mapped_column(String(24), nullable=True)
    purpose_match_status: Mapped[Optional[str]] = mapped_column(String(40), nullable=True)
    purpose_reasoning: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    purpose_confidence: Mapped[Optional[str]] = mapped_column(String(16), nullable=True)

    analysis_result: Mapped["AnalysisResult"] = relationship(back_populates="permissions")


class APKComponent(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    """Application component declared in AndroidManifest.xml."""

    __tablename__ = "apk_components"

    analysis_result_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("analysis_results.id", ondelete="CASCADE"), index=True, nullable=False
    )
    component_type: Mapped[str] = mapped_column(String(24), index=True, nullable=False)
    name: Mapped[str] = mapped_column(String(300), nullable=False)
    exported_status: Mapped[str] = mapped_column(String(16), default="unknown", nullable=False)
    permission: Mapped[Optional[str]] = mapped_column(String(220), nullable=True)
    intent_filters_json: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    source: Mapped[str] = mapped_column(String(64), default="AndroidManifest.xml", nullable=False)

    analysis_result: Mapped["AnalysisResult"] = relationship(back_populates="components")


class APKCertificate(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    """APK signing certificate metadata (presence does NOT prove trustworthiness)."""

    __tablename__ = "apk_certificates"

    analysis_result_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("analysis_results.id", ondelete="CASCADE"), index=True, nullable=False
    )
    status: Mapped[str] = mapped_column(String(24), default="extracted", nullable=False)
    subject: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    issuer: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    serial_number: Mapped[Optional[str]] = mapped_column(String(128), nullable=True)
    valid_from: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    valid_until: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    sha256_fingerprint: Mapped[Optional[str]] = mapped_column(String(64), index=True, nullable=True)
    sha1_fingerprint: Mapped[Optional[str]] = mapped_column(String(40), nullable=True)
    signature_algorithm: Mapped[Optional[str]] = mapped_column(String(80), nullable=True)
    signature_schemes_json: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    source: Mapped[str] = mapped_column(String(80), default="APK signing metadata", nullable=False)

    analysis_result: Mapped["AnalysisResult"] = relationship(back_populates="certificates")


class RiskAssessment(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    """Explainable privacy risk summary (deterministic Phase 3 engine or DEMO fixture)."""

    __tablename__ = "risk_assessments"

    analysis_result_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("analysis_results.id", ondelete="CASCADE"), unique=True, nullable=False
    )
    score: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    risk_level: Mapped[str] = mapped_column(String(32), index=True, nullable=False)
    methodology_version: Mapped[str] = mapped_column(String(32), default="privacy-intel-v1", nullable=False)
    rationale: Mapped[str] = mapped_column(Text, nullable=False)
    confidence_score: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    confidence_level: Mapped[Optional[str]] = mapped_column(String(16), nullable=True)
    evidence_coverage_pct: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    breakdown_json: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    relationships_json: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    missing_evidence_json: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    is_demo: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    analysis_result: Mapped["AnalysisResult"] = relationship(back_populates="risk_assessment")


class SDKDetection(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    """Third-party SDK signature entry (Phase 4 DEX/manifest detection or DEMO fixture)."""

    __tablename__ = "sdk_detections"

    analysis_result_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("analysis_results.id", ondelete="CASCADE"), index=True, nullable=False
    )
    sdk_name: Mapped[str] = mapped_column(String(120), nullable=False)
    sdk_category: Mapped[str] = mapped_column(String(64), nullable=False)
    vendor: Mapped[Optional[str]] = mapped_column(String(120), nullable=True)
    privacy_note: Mapped[str] = mapped_column(Text, nullable=False)
    confidence: Mapped[str] = mapped_column(String(24), default="medium", nullable=False)
    matched_evidence: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    doc_url: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    source: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)

    analysis_result: Mapped["AnalysisResult"] = relationship(back_populates="sdk_detections")


class CodeEvidence(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    """Static DEX bytecode/API reference evidence (Phase 4; NOT proof of execution)."""

    __tablename__ = "code_evidence"

    analysis_result_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("analysis_results.id", ondelete="CASCADE"), index=True, nullable=False
    )
    category: Mapped[str] = mapped_column(String(64), index=True, nullable=False)
    api_signature: Mapped[str] = mapped_column(String(220), nullable=False)
    indicator_type: Mapped[str] = mapped_column(String(40), default="api_reference", nullable=False)
    matched_class: Mapped[Optional[str]] = mapped_column(String(300), nullable=True)
    dex_file: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    evidence_note: Mapped[str] = mapped_column(Text, nullable=False)
    confidence: Mapped[str] = mapped_column(String(24), default="medium", nullable=False)
    source: Mapped[str] = mapped_column(String(48), default="androguard_dex", nullable=False)

    analysis_result: Mapped["AnalysisResult"] = relationship(back_populates="code_evidence")


class IdentityReference(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    """Reference app identity records for Phase 4 App Identity & Clone Watch comparisons."""

    __tablename__ = "identity_references"

    package_name: Mapped[str] = mapped_column(String(180), index=True, nullable=False)
    display_name: Mapped[str] = mapped_column(String(200), nullable=False)
    developer_name: Mapped[Optional[str]] = mapped_column(String(160), nullable=True)
    expected_cert_sha256: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    distribution_source: Mapped[str] = mapped_column(String(80), default="user_submitted", nullable=False)
    verification_status: Mapped[str] = mapped_column(String(32), default="unverified", nullable=False)
    notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    owner_key: Mapped[Optional[str]] = mapped_column(String(80), index=True, nullable=True)
    is_demo: Mapped[bool] = mapped_column(Boolean, default=False, index=True, nullable=False)


class VersionHistory(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    """Historical snapshot records for future version privacy timelines (Phase 5)."""

    __tablename__ = "version_history"

    application_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("applications.id", ondelete="CASCADE"), index=True, nullable=False
    )
    version_name: Mapped[str] = mapped_column(String(64), nullable=False)
    version_code: Mapped[Optional[int]] = mapped_column(BigInteger, nullable=True)
    released_note: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    permissions_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    risk_score: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    permissions_json: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    source_provider: Mapped[Optional[str]] = mapped_column(String(32), nullable=True)
    is_demo: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    application: Mapped["Application"] = relationship(back_populates="version_history")


class Report(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    """Shareable / exportable report metadata (PDF export scheduled for Phase 5)."""

    __tablename__ = "reports"

    analysis_job_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("analysis_jobs.id", ondelete="CASCADE"), unique=True, nullable=False
    )
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    format: Mapped[str] = mapped_column(String(24), default="web", nullable=False)
    is_demo: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    storage_key: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)

    analysis_job: Mapped["AnalysisJob"] = relationship(back_populates="report")


class Comparison(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    """Saved side-by-side comparison between two analyses (Phase 5)."""

    __tablename__ = "comparisons"

    analysis_a_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("analysis_jobs.id", ondelete="CASCADE"), index=True, nullable=False
    )
    analysis_b_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("analysis_jobs.id", ondelete="CASCADE"), index=True, nullable=False
    )
    label: Mapped[Optional[str]] = mapped_column(String(200), nullable=True)
    summary_json: Mapped[str] = mapped_column(Text, nullable=False)
    owner_key: Mapped[Optional[str]] = mapped_column(String(80), index=True, nullable=True)
    is_demo: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
