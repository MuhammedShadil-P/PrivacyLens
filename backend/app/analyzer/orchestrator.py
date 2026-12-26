"""Orchestrator coordinating all Phase 2 static APK analyzer modules."""

from pathlib import Path

from app.analyzer import ANALYZER_ENGINE_VERSION
from app.analyzer.certificate_extractor import extract_signing_info
from app.analyzer.component_extractor import extract_components
from app.analyzer.dex_inspector import inspect_dex_files
from app.analyzer.fingerprint import compute_apk_fingerprint
from app.analyzer.manifest_parser import parse_manifest_xml
from app.analyzer.metadata_extractor import extract_metadata_evidence
from app.analyzer.models import ApkAnalysisPayload, DexInspectionResult, SectionStatus, SigningInfoResult
from app.analyzer.permission_extractor import extract_declared_permissions
from app.analyzer.validator import validate_apk_archive


def _silence_androguard_logs() -> None:
    try:
        from loguru import logger as loguru_logger

        loguru_logger.remove()
    except Exception:
        pass


def analyze_apk_file(
    apk_path: Path,
    max_file_bytes: int = 100 * 1024 * 1024,
) -> ApkAnalysisPayload:
    """Execute complete Phase 2 static inspection of an untrusted APK file.

    Never executes, installs, or imports code from the APK archive.
    """
    _silence_androguard_logs()

    limitations: list[str] = [
        "Static analysis only: uploaded APK binaries are never installed, launched, or executed.",
        "Declared permissions do not prove runtime usage or malicious behavior.",
        "Static DEX code references do not prove runtime execution or network transmission.",
        "Certificate presence confirms signing metadata only, not app trustworthiness.",
        "Comparison Studio, Privacy Timeline diffing, PDF reports, multi-tenant auth, and AI explanations are deferred to Phases 5–6.",
    ]

    validation = validate_apk_archive(apk_path, max_file_bytes=max_file_bytes)
    limitations.extend(validation.warnings)

    if not validation.valid:
        return ApkAnalysisPayload(
            engine_version=ANALYZER_ENGINE_VERSION,
            overall_status="failed",
            manifest_present=validation.manifest_present,
            error_code=validation.error_code,
            error_message=validation.error_message,
            summary=validation.error_message or "APK validation failed.",
            validation=validation,
            extraction_status={
                "validation": "failed",
                "metadata": "unavailable",
                "manifest": "unavailable",
                "permissions": "unavailable",
                "components": "unavailable",
                "certificates": "unavailable",
                "dex": "unavailable",
            },
            limitations=limitations,
        )

    fingerprint = compute_apk_fingerprint(apk_path)

    # Attempt to open with Androguard (defensive: falls back cleanly if manifest/signing malformed)
    androguard_apk = None
    try:
        from androguard.core.apk import APK

        androguard_apk = APK(str(apk_path))
    except Exception:
        limitations.append(
            "Androguard could not fully load this APK; attempting safe fallback XML inspection."
        )

    manifest, manifest_root = parse_manifest_xml(str(apk_path), androguard_apk=androguard_apk)
    metadata_fields = extract_metadata_evidence(manifest, fingerprint)

    permissions = extract_declared_permissions(manifest_root, androguard_apk=androguard_apk)
    components = extract_components(
        manifest_root=manifest_root,
        package_name=manifest.package_name,
        target_sdk=manifest.target_sdk,
    )
    signing: SigningInfoResult = extract_signing_info(androguard_apk)
    dex: DexInspectionResult = inspect_dex_files(apk_path)
    limitations.extend(signing.notes)
    limitations.extend(dex.notes)

    if manifest.error_message:
        limitations.append(manifest.error_message)

    manifest_section: SectionStatus
    if manifest.status == "extracted":
        manifest_section = "complete"
    elif manifest.status == "missing":
        manifest_section = "unavailable"
    else:
        manifest_section = "failed"

    metadata_section: SectionStatus = "complete" if manifest.status == "extracted" else "partial"
    permissions_section: SectionStatus = "complete" if manifest.status == "extracted" else "unavailable"
    components_section: SectionStatus = "complete" if manifest.status == "extracted" else "unavailable"

    extraction_status: dict[str, SectionStatus] = {
        "validation": "complete",
        "metadata": metadata_section,
        "manifest": manifest_section,
        "permissions": permissions_section,
        "components": components_section,
        "certificates": signing.status,
        "dex": dex.status,
    }

    if manifest.status != "extracted" or signing.status in ("partial",):
        overall_status = "partial" if manifest.status == "extracted" or signing.certificates else "failed"
    else:
        overall_status = "completed"

    # Keep error_code informative when manifest is missing or malformed
    error_code = None
    error_message = None
    if overall_status == "failed":
        error_code = "manifest_missing" if manifest.status == "missing" else "manifest_malformed"
        error_message = manifest.error_message or "AndroidManifest.xml could not be parsed."
    elif manifest.status != "extracted":
        error_code = "partial_manifest_error"
        error_message = manifest.error_message

    if overall_status == "completed":
        summary = (
            f"Static extraction completed: {len(permissions)} declared permission(s), "
            f"{len(components)} component(s), and {len(signing.certificates)} certificate(s) extracted."
        )
    elif overall_status == "partial":
        summary = (
            f"Partial static extraction: {len(permissions)} declared permission(s), "
            f"{len(components)} component(s), and {len(signing.certificates)} certificate(s). "
            "Review limitations for unavailable or malformed sections."
        )
    else:
        summary = error_message or "Static analysis could not extract AndroidManifest.xml."

    return ApkAnalysisPayload(
        engine_version=ANALYZER_ENGINE_VERSION,
        overall_status=overall_status,
        manifest_present=validation.manifest_present,
        error_code=error_code,
        error_message=error_message,
        summary=summary,
        fingerprint=fingerprint,
        validation=validation,
        metadata_fields=metadata_fields,
        package_name=manifest.package_name,
        app_label=manifest.app_label_raw,
        version_name=manifest.version_name,
        version_code=manifest.version_code,
        min_sdk=manifest.min_sdk,
        target_sdk=manifest.target_sdk,
        max_sdk=manifest.max_sdk,
        compile_sdk=manifest.compile_sdk,
        platform_build_version=manifest.platform_build_version,
        application_flags={
            "debuggable": manifest.debuggable,
            "allow_backup": manifest.allow_backup,
            "uses_cleartext_traffic": manifest.uses_cleartext_traffic,
        },
        application_metadata=manifest.application_metadata,
        permissions=permissions,
        components=components,
        signing=signing,
        dex=dex,
        extraction_status=extraction_status,
        limitations=limitations,
    )
