"""Deterministic side-by-side APK/analysis comparison engine (Phase 5).

Important principle:
More permissions or a higher count of SDKs does NOT automatically mean higher risk.
All diffs are reported neutrally with evidence and explicit comparison notes.
"""

from typing import Any

from app.schemas.analysis import AnalysisDetailResponse


def _diff_lists(items_a: set[str], items_b: set[str]) -> dict[str, list[str]]:
    return {
        "added": sorted(items_b - items_a),
        "removed": sorted(items_a - items_b),
        "unchanged": sorted(items_a & items_b),
    }


def _extract_cert_fingerprints(detail: AnalysisDetailResponse) -> set[str]:
    return {
        c.sha256_fingerprint.strip().lower()
        for c in detail.certificates
        if c.sha256_fingerprint
    }


def build_comparison_diff(
    analysis_a: AnalysisDetailResponse,
    analysis_b: AnalysisDetailResponse,
) -> dict[str, Any]:
    """Compute a complete structured diff from Analysis A (baseline) -> Analysis B (target)."""
    perms_a = {p.permission_name for p in analysis_a.permissions}
    perms_b = {p.permission_name for p in analysis_b.permissions}
    perm_diff = _diff_lists(perms_a, perms_b)

    sdks_a = {s.sdk_name for s in analysis_a.sdks}
    sdks_b = {s.sdk_name for s in analysis_b.sdks}
    sdk_diff = _diff_lists(sdks_a, sdks_b)

    dex_a = {e.api_signature for e in analysis_a.code_evidence}
    dex_b = {e.api_signature for e in analysis_b.code_evidence}
    dex_diff = _diff_lists(dex_a, dex_b)

    certs_a = _extract_cert_fingerprints(analysis_a)
    certs_b = _extract_cert_fingerprints(analysis_b)
    if not certs_a or not certs_b:
        cert_status = "unavailable"
        cert_note = "One or both builds lack extractable signing certificate fingerprints."
    elif certs_a == certs_b:
        cert_status = "same_certificate"
        cert_note = "Signing certificate SHA-256 fingerprint(s) match exactly."
    else:
        cert_status = "different_certificate"
        cert_note = (
            "Signing certificate fingerprint(s) differ. This can indicate a different developer, "
            "a debug/re-signed build, or key rotation — not automatically malicious."
        )

    score_a = analysis_a.risk_assessment.score if analysis_a.risk_assessment else None
    score_b = analysis_b.risk_assessment.score if analysis_b.risk_assessment else None
    score_delta = (
        round(score_b - score_a, 1) if score_a is not None and score_b is not None else None
    )

    conf_a = analysis_a.risk_assessment.confidence_score if analysis_a.risk_assessment else None
    conf_b = analysis_b.risk_assessment.confidence_score if analysis_b.risk_assessment else None
    conf_delta = conf_b - conf_a if conf_a is not None and conf_b is not None else None

    metadata_fields = [
        ("package_name", "Package Name", analysis_a.package_name, analysis_b.package_name),
        ("app_label", "App Label", analysis_a.app_label, analysis_b.app_label),
        ("version_name", "Version Name", analysis_a.version_name, analysis_b.version_name),
        ("version_code", "Version Code", analysis_a.version_code, analysis_b.version_code),
        ("min_sdk", "Min SDK", analysis_a.min_sdk, analysis_b.min_sdk),
        ("target_sdk", "Target SDK", analysis_a.target_sdk, analysis_b.target_sdk),
        ("sha256_hash", "APK SHA-256", analysis_a.sha256_hash, analysis_b.sha256_hash),
        ("file_size_bytes", "File Size (bytes)", analysis_a.file_size_bytes, analysis_b.file_size_bytes),
    ]
    metadata_changes = [
        {"key": k, "label": lbl, "a": va, "b": vb, "changed": va != vb}
        for k, lbl, va, vb in metadata_fields
    ]

    same_package = bool(
        analysis_a.package_name
        and analysis_b.package_name
        and analysis_a.package_name == analysis_b.package_name
    )

    return {
        "comparison_type": "same_package_versions" if same_package else "different_apps_or_builds",
        "involves_demo": bool(analysis_a.is_demo or analysis_b.is_demo),
        "analysis_a": {
            "id": analysis_a.id,
            "label": analysis_a.app_label or analysis_a.original_filename or "Analysis A",
            "package_name": analysis_a.package_name,
            "version_name": analysis_a.version_name,
            "is_demo": analysis_a.is_demo,
            "status": analysis_a.status,
            "permissions_count": len(perms_a),
            "sdks_count": len(sdks_a),
            "dex_evidence_count": len(dex_a),
            "score": score_a,
            "risk_level": analysis_a.risk_assessment.risk_level if analysis_a.risk_assessment else None,
            "confidence_score": conf_a,
        },
        "analysis_b": {
            "id": analysis_b.id,
            "label": analysis_b.app_label or analysis_b.original_filename or "Analysis B",
            "package_name": analysis_b.package_name,
            "version_name": analysis_b.version_name,
            "is_demo": analysis_b.is_demo,
            "status": analysis_b.status,
            "permissions_count": len(perms_b),
            "sdks_count": len(sdks_b),
            "dex_evidence_count": len(dex_b),
            "score": score_b,
            "risk_level": analysis_b.risk_assessment.risk_level if analysis_b.risk_assessment else None,
            "confidence_score": conf_b,
        },
        "score_delta": score_delta,
        "confidence_delta": conf_delta,
        "metadata_changes": metadata_changes,
        "permissions": perm_diff,
        "sdks": sdk_diff,
        "code_evidence": dex_diff,
        "certificates": {
            "status": cert_status,
            "fingerprints_a": sorted(certs_a),
            "fingerprints_b": sorted(certs_b),
            "note": cert_note,
        },
        "note": (
            "Added permissions or SDKs highlight changes to review — more permissions do NOT "
            "automatically imply higher risk or malicious intent."
        ),
    }
