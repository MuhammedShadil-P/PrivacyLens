"""Pure dataclass models for static APK analysis (no SQLAlchemy dependency)."""

from dataclasses import asdict, dataclass, field
from typing import Any, Literal, Optional

ExtractionStatus = Literal["extracted", "unavailable", "malformed", "unsupported", "missing", "error"]
SectionStatus = Literal["complete", "partial", "unavailable", "failed"]
ExportedStatus = Literal["true", "false", "unknown"]
ComponentType = Literal["activity", "service", "receiver", "provider"]


@dataclass
class EvidenceField:
    """Single extracted metadata value paired with its provenance and status."""

    key: str
    label: str
    value: Any = None
    status: ExtractionStatus = "unavailable"
    source: str = "unknown"
    note: Optional[str] = None


@dataclass
class FingerprintResult:
    """File size and SHA-256 digest computed from raw archive bytes."""

    file_size_bytes: int
    sha256_hash: str
    source: str = "raw_apk_bytes"


@dataclass
class ValidationResult:
    """Static pre-parse archive integrity check result."""

    valid: bool
    manifest_present: bool = False
    entry_count: int = 0
    total_compressed_bytes: int = 0
    total_uncompressed_bytes: int = 0
    has_encrypted_entries: bool = False
    has_dex_entries: bool = False
    dex_entry_count: int = 0
    has_meta_inf: bool = False
    error_code: Optional[str] = None
    error_message: Optional[str] = None
    warnings: list[str] = field(default_factory=list)


@dataclass
class ManifestResult:
    """Parsed AndroidManifest.xml summary and safe metadata attributes."""

    status: ExtractionStatus = "missing"
    source: str = "AndroidManifest.xml"
    package_name: Optional[str] = None
    version_name: Optional[str] = None
    version_code: Optional[int] = None
    min_sdk: Optional[int] = None
    target_sdk: Optional[int] = None
    max_sdk: Optional[int] = None
    compile_sdk: Optional[int] = None
    platform_build_version: Optional[str] = None
    app_label_raw: Optional[str] = None
    debuggable: Optional[bool] = None
    allow_backup: Optional[bool] = None
    uses_cleartext_traffic: Optional[bool] = None
    application_metadata: list[dict[str, str]] = field(default_factory=list)
    error_message: Optional[str] = None
    xml_byte_size: int = 0


@dataclass
class PermissionEntry:
    """Exact declared permission string from AndroidManifest.xml."""

    permission_name: str
    source_element: str = "uses-permission"
    occurrence_count: int = 1
    max_sdk_version: Optional[int] = None
    source: str = "AndroidManifest.xml"
    extraction_status: ExtractionStatus = "extracted"


@dataclass
class IntentFilterEntry:
    """Summary of an intent-filter attached to an Android component."""

    actions: list[str] = field(default_factory=list)
    categories: list[str] = field(default_factory=list)
    data_schemes: list[str] = field(default_factory=list)


@dataclass
class ComponentEntry:
    """Application component declared inside AndroidManifest.xml."""

    component_type: ComponentType
    name: str
    exported_status: ExportedStatus = "unknown"
    permission: Optional[str] = None
    intent_filters: list[IntentFilterEntry] = field(default_factory=list)
    source: str = "AndroidManifest.xml"


@dataclass
class CertificateEntry:
    """Single X.509 certificate metadata extracted from APK signing block/JAR."""

    status: ExtractionStatus = "missing"
    subject: Optional[str] = None
    issuer: Optional[str] = None
    serial_number: Optional[str] = None
    valid_from: Optional[str] = None
    valid_until: Optional[str] = None
    sha256_fingerprint: Optional[str] = None
    sha1_fingerprint: Optional[str] = None
    signature_algorithm: Optional[str] = None
    signature_schemes: list[str] = field(default_factory=list)
    notes: Optional[str] = None
    source: str = "APK signing metadata"


@dataclass
class SigningInfoResult:
    """Aggregated signing schemes and extracted certificates."""

    status: SectionStatus = "unavailable"
    schemes_present: dict[str, Optional[bool]] = field(
        default_factory=lambda: {"v1": None, "v2": None, "v3": None, "v3_1": None}
    )
    certificates: list[CertificateEntry] = field(default_factory=list)
    notes: list[str] = field(default_factory=list)


@dataclass
class DexFileSummary:
    """Metadata for one classes*.dex entry inside an APK archive."""

    filename: str
    size_bytes: int
    class_count: Optional[int] = None
    parser_mode: str = "androguard_dex"
    status: ExtractionStatus = "extracted"
    note: Optional[str] = None


@dataclass
class CodeEvidenceEntry:
    """Static API or behavior indicator found in DEX bytes (NOT proof of execution)."""

    category: str
    api_signature: str
    indicator_type: str = "api_reference"
    matched_class: Optional[str] = None
    dex_file: Optional[str] = None
    evidence_note: str = ""
    confidence: str = "medium"
    source: str = "androguard_dex"


@dataclass
class DexInspectionResult:
    """Aggregated Phase 4 static DEX inspection summary."""

    status: SectionStatus = "unavailable"
    dex_count: int = 0
    total_dex_bytes: int = 0
    total_classes_seen: int = 0
    dex_files: list[DexFileSummary] = field(default_factory=list)
    package_prefixes: list[str] = field(default_factory=list)
    code_evidence: list[CodeEvidenceEntry] = field(default_factory=list)
    notes: list[str] = field(default_factory=list)


@dataclass
class ApkAnalysisPayload:
    """Top-level JSON-serializable output produced by the isolated analyzer runner."""

    engine_version: str
    overall_status: Literal["completed", "partial", "failed"]
    manifest_present: Optional[bool] = None
    error_code: Optional[str] = None
    error_message: Optional[str] = None
    summary: str = ""
    fingerprint: Optional[FingerprintResult] = None
    validation: Optional[ValidationResult] = None
    metadata_fields: list[EvidenceField] = field(default_factory=list)
    package_name: Optional[str] = None
    app_label: Optional[str] = None
    version_name: Optional[str] = None
    version_code: Optional[int] = None
    min_sdk: Optional[int] = None
    target_sdk: Optional[int] = None
    max_sdk: Optional[int] = None
    compile_sdk: Optional[int] = None
    platform_build_version: Optional[str] = None
    application_flags: dict[str, Optional[bool]] = field(default_factory=dict)
    application_metadata: list[dict[str, str]] = field(default_factory=list)
    permissions: list[PermissionEntry] = field(default_factory=list)
    components: list[ComponentEntry] = field(default_factory=list)
    signing: SigningInfoResult = field(default_factory=SigningInfoResult)
    dex: DexInspectionResult = field(default_factory=DexInspectionResult)
    extraction_status: dict[str, SectionStatus] = field(default_factory=dict)
    limitations: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)
