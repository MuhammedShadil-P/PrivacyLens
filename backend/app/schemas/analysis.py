"""Analysis job, metadata evidence, permission, component, certificate, and report schemas."""

from datetime import datetime
from typing import Any, Optional

from pydantic import BaseModel, Field

from app.schemas.app import ApplicationSummary
from app.schemas.common import ORMBaseSchema


class MetadataEvidenceFieldSchema(BaseModel):
    key: str
    label: str
    value: Any = None
    status: str
    source: str
    note: Optional[str] = None


class IntentFilterSchema(BaseModel):
    actions: list[str] = []
    categories: list[str] = []
    data_schemes: list[str] = []


class APKComponentSchema(BaseModel):
    id: str
    component_type: str
    name: str
    exported_status: str
    permission: Optional[str] = None
    intent_filters: list[IntentFilterSchema] = []
    source: str


class APKCertificateSchema(BaseModel):
    id: str
    status: str
    subject: Optional[str] = None
    issuer: Optional[str] = None
    serial_number: Optional[str] = None
    valid_from: Optional[str] = None
    valid_until: Optional[str] = None
    sha256_fingerprint: Optional[str] = None
    sha1_fingerprint: Optional[str] = None
    signature_algorithm: Optional[str] = None
    signature_schemes: list[str] = []
    notes: Optional[str] = None
    source: str


class SigningSummarySchema(BaseModel):
    status: str = "unavailable"
    schemes_present: dict[str, Optional[bool]] = {}
    notes: list[str] = []


class DeclaredPermissionSchema(ORMBaseSchema):
    id: str
    permission_name: str
    category: Optional[str] = None
    protection_level: Optional[str] = None
    plain_explanation: Optional[str] = None
    is_sensitive: Optional[bool] = None
    sensitivity_tier: Optional[str] = None
    purpose_match_status: Optional[str] = None
    purpose_reasoning: Optional[str] = None
    purpose_confidence: Optional[str] = None
    source: str = "AndroidManifest.xml"
    source_element: Optional[str] = None
    occurrence_count: int = 1
    max_sdk_version: Optional[int] = None
    extraction_status: str = "extracted"


class RiskAssessmentSchema(ORMBaseSchema):
    score: Optional[float] = None
    risk_level: str
    methodology_version: str
    rationale: str
    confidence_score: Optional[int] = None
    confidence_level: Optional[str] = None
    evidence_coverage_pct: Optional[int] = None
    breakdown: list[dict[str, Any]] = []
    relationships: list[dict[str, Any]] = []
    missing_evidence: list[str] = []
    is_demo: bool


class SDKDetectionSchema(ORMBaseSchema):
    id: str
    sdk_name: str
    sdk_category: str
    vendor: Optional[str] = None
    privacy_note: str
    confidence: str
    matched_evidence: Optional[str] = None
    doc_url: Optional[str] = None
    source: Optional[str] = None


class CodeEvidenceSchema(ORMBaseSchema):
    id: str
    category: str
    api_signature: str
    indicator_type: str
    matched_class: Optional[str] = None
    dex_file: Optional[str] = None
    evidence_note: str
    confidence: str
    source: str


class VersionHistorySchema(ORMBaseSchema):
    id: str
    version_name: str
    version_code: Optional[int] = None
    released_note: Optional[str] = None
    permissions_count: int
    risk_score: Optional[float] = None
    is_demo: bool


class StartAnalysisRequest(BaseModel):
    apk_file_id: str = Field(..., min_length=8, max_length=64)


class AnalysisStatusResponse(BaseModel):
    id: str
    apk_file_id: Optional[str] = None
    status: str
    progress_pct: int
    current_step: Optional[str] = None
    status_message: Optional[str] = None
    error_code: Optional[str] = None
    error_message: Optional[str] = None
    engine_version: str
    worker_id: Optional[str] = None
    duration_ms: Optional[int] = None
    retry_count: int = 0
    is_demo: bool
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    created_at: datetime
    updated_at: datetime


class AnalysisMetadataResponse(BaseModel):
    analysis_id: str
    is_demo: bool
    status: str
    package_name: Optional[str] = None
    app_label: Optional[str] = None
    version_name: Optional[str] = None
    version_code: Optional[int] = None
    min_sdk: Optional[int] = None
    target_sdk: Optional[int] = None
    max_sdk: Optional[int] = None
    compile_sdk: Optional[int] = None
    platform_build_version: Optional[str] = None
    sha256_hash: Optional[str] = None
    file_size_bytes: Optional[int] = None
    manifest_present: Optional[bool] = None
    metadata_fields: list[MetadataEvidenceFieldSchema] = []
    application_flags: dict[str, Optional[bool]] = {}
    application_metadata: list[dict[str, str]] = []
    signing_summary: Optional[SigningSummarySchema] = None
    extraction_status: dict[str, str] = {}
    limitations: list[str] = []


class AnalysisPermissionsResponse(BaseModel):
    analysis_id: str
    is_demo: bool
    status: str
    total_permissions: int
    declared_vs_runtime_note: str
    items: list[DeclaredPermissionSchema] = []


class AnalysisSummary(BaseModel):
    id: str
    apk_file_id: Optional[str] = None
    original_filename: Optional[str] = None
    package_name: Optional[str] = None
    app_label: Optional[str] = None
    status: str
    progress_pct: int = 0
    current_step: Optional[str] = None
    status_message: Optional[str] = None
    error_code: Optional[str] = None
    engine_version: str
    is_demo: bool
    created_at: datetime
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    duration_ms: Optional[int] = None
    application: Optional[ApplicationSummary] = None
    report_title: Optional[str] = None
    total_permissions: int = 0
    sensitive_permissions: Optional[int] = None
    total_components: int = 0
    total_certificates: int = 0
    detected_sdks_count: int = 0
    evidence_level: Optional[str] = None
    risk_score: Optional[float] = None
    risk_level: Optional[str] = None


class AnalysisListResponse(BaseModel):
    items: list[AnalysisSummary]
    total: int
    demo_notice: str


class AnalysisDetailResponse(BaseModel):
    id: str
    apk_file_id: Optional[str] = None
    apk_binary_deleted: bool = False
    apk_binary_deleted_at: Optional[datetime] = None
    original_filename: Optional[str] = None
    status: str
    progress_pct: int = 0
    current_step: Optional[str] = None
    status_message: Optional[str] = None
    error_code: Optional[str] = None
    error_message: Optional[str] = None
    engine_version: str
    worker_id: Optional[str] = None
    duration_ms: Optional[int] = None
    retry_count: int = 0
    is_demo: bool
    created_at: datetime
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    application: Optional[ApplicationSummary] = None
    report_title: Optional[str] = None
    package_name: Optional[str] = None
    app_label: Optional[str] = None
    version_name: Optional[str] = None
    version_code: Optional[int] = None
    min_sdk: Optional[int] = None
    target_sdk: Optional[int] = None
    max_sdk: Optional[int] = None
    compile_sdk: Optional[int] = None
    platform_build_version: Optional[str] = None
    sha256_hash: Optional[str] = None
    file_size_bytes: Optional[int] = None
    manifest_present: Optional[bool] = None
    summary: Optional[str] = None
    disclaimer: str
    total_permissions: int = 0
    sensitive_permissions: Optional[int] = None
    total_components: int = 0
    total_certificates: int = 0
    detected_sdks_count: int = 0
    evidence_level: Optional[str] = None
    metadata_fields: list[MetadataEvidenceFieldSchema] = []
    application_flags: dict[str, Optional[bool]] = {}
    application_metadata: list[dict[str, str]] = []
    signing_summary: Optional[SigningSummarySchema] = None
    extraction_status: dict[str, str] = {}
    limitations: list[str] = []
    intelligence: Optional[dict[str, Any]] = None
    dex_summary: Optional[dict[str, Any]] = None
    identity: Optional[dict[str, Any]] = None
    risk_assessment: Optional[RiskAssessmentSchema] = None
    permissions: list[DeclaredPermissionSchema] = []
    components: list[APKComponentSchema] = []
    certificates: list[APKCertificateSchema] = []
    code_evidence: list[CodeEvidenceSchema] = []
    sdks: list[SDKDetectionSchema] = []
    version_history: list[VersionHistorySchema] = []
