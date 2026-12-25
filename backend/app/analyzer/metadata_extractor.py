"""Evidence-backed APK metadata extraction (never fabricates missing values)."""

from app.analyzer.models import EvidenceField, FingerprintResult, ManifestResult


def _build_field(
    key: str,
    label: str,
    value: object,
    source: str,
    note_if_missing: str,
) -> EvidenceField:
    if value is None or (isinstance(value, str) and not value.strip()):
        return EvidenceField(
            key=key,
            label=label,
            value=None,
            status="unavailable",
            source=source,
            note=note_if_missing,
        )
    return EvidenceField(
        key=key,
        label=label,
        value=value,
        status="extracted",
        source=source,
    )


def extract_metadata_evidence(
    manifest: ManifestResult,
    fingerprint: FingerprintResult,
) -> list[EvidenceField]:
    """Assemble metadata fields paired with source provenance and availability status."""
    manifest_src = "AndroidManifest.xml"
    label_note = "Application label not declared or requires unresolved resource table."
    if manifest.app_label_raw and manifest.app_label_raw.startswith("@"):
        label_note = "Raw resource reference retained because resource string could not be resolved."

    fields = [
        _build_field(
            "package_name",
            "Package Name",
            manifest.package_name,
            f"{manifest_src} (@package)",
            "Package name was not determinable from AndroidManifest.xml.",
        ),
        _build_field(
            "app_label",
            "Application Label",
            manifest.app_label_raw,
            f"{manifest_src} (application@android:label)",
            label_note,
        ),
        _build_field(
            "version_name",
            "Version Name",
            manifest.version_name,
            f"{manifest_src} (@android:versionName)",
            "Version name attribute is absent.",
        ),
        _build_field(
            "version_code",
            "Version Code",
            manifest.version_code,
            f"{manifest_src} (@android:versionCode)",
            "Version code attribute is absent or non-numeric.",
        ),
        _build_field(
            "min_sdk",
            "Minimum SDK",
            manifest.min_sdk,
            f"{manifest_src} (uses-sdk@android:minSdkVersion)",
            "minSdkVersion is not declared in manifest.",
        ),
        _build_field(
            "target_sdk",
            "Target SDK",
            manifest.target_sdk,
            f"{manifest_src} (uses-sdk@android:targetSdkVersion)",
            "targetSdkVersion is not declared in manifest.",
        ),
        _build_field(
            "max_sdk",
            "Maximum SDK",
            manifest.max_sdk,
            f"{manifest_src} (uses-sdk@android:maxSdkVersion)",
            "maxSdkVersion is optional and not declared.",
        ),
        _build_field(
            "compile_sdk",
            "Compile SDK",
            manifest.compile_sdk,
            f"{manifest_src} (@android:compileSdkVersion)",
            "compileSdkVersion attribute is absent.",
        ),
        _build_field(
            "platform_build_version",
            "Platform Build Version",
            manifest.platform_build_version,
            f"{manifest_src} (@platformBuildVersionName/Code)",
            "Platform build metadata is not declared.",
        ),
        EvidenceField(
            key="file_size_bytes",
            label="APK File Size (bytes)",
            value=fingerprint.file_size_bytes,
            status="extracted",
            source=fingerprint.source,
        ),
        EvidenceField(
            key="sha256_hash",
            label="SHA-256 Digest",
            value=fingerprint.sha256_hash,
            status="extracted",
            source=fingerprint.source,
        ),
    ]

    if manifest.app_label_raw and manifest.app_label_raw.startswith("@"):
        for f in fields:
            if f.key == "app_label":
                f.note = "Unresolved Android resource reference (resources.arsc lookup unavailable)."

    return fields
