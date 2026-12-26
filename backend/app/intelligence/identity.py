"""Deterministic App Identity & Clone Watch comparison engine (Phase 4).

Important principles:
- Never identify applications solely by display name.
- Never claim an app is fake/malicious solely because it has a similar name or
  a different signing certificate (legitimate re-signing, forks, and updates exist).
- Always attach evidence, uncertainty, and explicit comparison status.
"""

from dataclasses import asdict, dataclass, field
from difflib import SequenceMatcher
import re
from typing import Any, Optional


def _normalize_text(value: Optional[str]) -> str:
    if not value:
        return ""
    cleaned = re.sub(r"\(demo\)|\bdemo\b", "", value, flags=re.IGNORECASE)
    cleaned = re.sub(r"[^a-z0-9]+", " ", cleaned.lower()).strip()
    return cleaned


def _similarity(a: str, b: str) -> float:
    if not a or not b:
        return 0.0
    return round(SequenceMatcher(None, a, b).ratio(), 3)


@dataclass
class IdentityFinding:
    code: str
    label: str
    severity: str  # informational | review | attention
    detail: str

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class IdentityComparisonResult:
    status: str  # matches_reference | clone_indicator_review | identity_unverified | reference_unavailable
    reference_name: Optional[str]
    reference_package: Optional[str]
    name_similarity: float
    package_similarity: float
    package_matches: Optional[bool]
    certificate_matches: Optional[bool]
    findings: list[IdentityFinding] = field(default_factory=list)
    uncertainty_note: str = (
        "Similar names or differing certificates are indicators for human review, NOT proof "
        "that an app is fake, pirated, or malicious."
    )
    confidence: str = "low"

    def to_dict(self) -> dict[str, Any]:
        return {
            "status": self.status,
            "reference_name": self.reference_name,
            "reference_package": self.reference_package,
            "name_similarity": self.name_similarity,
            "package_similarity": self.package_similarity,
            "package_matches": self.package_matches,
            "certificate_matches": self.certificate_matches,
            "findings": [f.to_dict() for f in self.findings],
            "uncertainty_note": self.uncertainty_note,
            "confidence": self.confidence,
        }


def compare_app_identity(
    target_name: Optional[str],
    target_package: Optional[str],
    target_cert_sha256: Optional[str],
    ref_name: Optional[str],
    ref_package: Optional[str],
    ref_cert_sha256: Optional[str],
    ref_verification_status: str = "unverified",
) -> IdentityComparisonResult:
    """Compare a submitted APK's identity attributes against a reference record."""
    if not ref_name and not ref_package:
        return IdentityComparisonResult(
            status="reference_unavailable",
            reference_name=None,
            reference_package=None,
            name_similarity=0.0,
            package_similarity=0.0,
            package_matches=None,
            certificate_matches=None,
            findings=[
                IdentityFinding(
                    code="reference_unavailable",
                    label="Reference identity unavailable",
                    severity="informational",
                    detail="No reference record was supplied or matched for identity comparison.",
                )
            ],
            confidence="low",
        )

    findings: list[IdentityFinding] = []
    norm_t_name = _normalize_text(target_name)
    norm_r_name = _normalize_text(ref_name)
    name_sim = _similarity(norm_t_name, norm_r_name)

    t_pkg = (target_package or "").strip().lower()
    r_pkg = (ref_package or "").strip().lower()
    pkg_sim = _similarity(t_pkg, r_pkg)
    package_matches: Optional[bool] = None
    if t_pkg and r_pkg:
        package_matches = t_pkg == r_pkg
        if package_matches:
            findings.append(
                IdentityFinding(
                    code="package_id_matches",
                    label="Package identifier matches reference",
                    severity="informational",
                    detail=f"Both use exact package identifier '{target_package}'.",
                )
            )
        else:
            findings.append(
                IdentityFinding(
                    code="package_id_differs",
                    label="Package identifier differs",
                    severity="review",
                    detail=(
                        f"Submitted '{target_package}' differs from reference '{ref_package}' "
                        f"(string similarity {int(pkg_sim * 100)}%)."
                    ),
                )
            )

    if name_sim >= 0.72 and package_matches is False:
        findings.append(
            IdentityFinding(
                code="name_similarity_detected",
                label="Name similarity detected",
                severity="attention",
                detail=(
                    f"Display name '{target_name}' closely resembles '{ref_name}' "
                    f"({int(name_sim * 100)}% similarity) under a different package identifier."
                ),
            )
        )
    elif name_sim >= 0.72 and package_matches is None:
        findings.append(
            IdentityFinding(
                code="name_similarity_detected",
                label="Name similarity detected",
                severity="review",
                detail=(
                    f"Display name '{target_name}' resembles '{ref_name}' "
                    f"({int(name_sim * 100)}% similarity); package identifier unavailable."
                ),
            )
        )

    t_cert = (target_cert_sha256 or "").strip().lower()
    r_cert = (ref_cert_sha256 or "").strip().lower()
    cert_matches: Optional[bool] = None
    if t_cert and r_cert:
        cert_matches = t_cert == r_cert
        if cert_matches:
            findings.append(
                IdentityFinding(
                    code="certificate_matches_reference",
                    label="Signing certificate matches reference",
                    severity="informational",
                    detail="SHA-256 certificate fingerprint matches the reference record exactly.",
                )
            )
        else:
            findings.append(
                IdentityFinding(
                    code="certificate_differs_from_reference",
                    label="Certificate differs from reference",
                    severity="attention",
                    detail=(
                        "Signing certificate SHA-256 differs from the reference record. "
                        "This can indicate a clone/repackaging, a debug build, or legitimate key rotation."
                    ),
                )
            )
    else:
        findings.append(
            IdentityFinding(
                code="identity_unverified",
                label="Certificate comparison unavailable",
                severity="informational",
                detail="One or both signing certificate SHA-256 fingerprints are missing.",
            )
        )

    if ref_verification_status != "verified":
        findings.append(
            IdentityFinding(
                code="unverified_reference",
                label="Reference source is unverified/demo",
                severity="informational",
                detail=f"Reference verification status is '{ref_verification_status}'.",
            )
        )

    # Determine overall neutral comparison status
    if package_matches is True and cert_matches is True:
        status = "matches_reference"
        confidence = "high" if ref_verification_status == "verified" else "medium"
    elif (package_matches is False and name_sim >= 0.72) or (cert_matches is False):
        status = "clone_indicator_review"
        confidence = "medium" if (t_cert and r_cert) else "low"
    else:
        status = "identity_unverified"
        confidence = "low"

    return IdentityComparisonResult(
        status=status,
        reference_name=ref_name,
        reference_package=ref_package,
        name_similarity=name_sim,
        package_similarity=pkg_sim,
        package_matches=package_matches,
        certificate_matches=cert_matches,
        findings=findings,
        confidence=confidence,
    )


def evaluate_against_references(
    target_name: Optional[str],
    target_package: Optional[str],
    target_cert_sha256: Optional[str],
    references: list[dict[str, Any]],
) -> dict[str, Any]:
    """Compare an analyzed app against all known reference identities and highlight top matches."""
    if not references:
        return {
            "status": "reference_unavailable",
            "best_match": compare_app_identity(
                target_name, target_package, target_cert_sha256, None, None, None
            ).to_dict(),
            "comparisons": [],
            "note": "No reference identities are registered yet.",
        }

    scored: list[tuple[float, dict[str, Any]]] = []
    for ref in references:
        res = compare_app_identity(
            target_name=target_name,
            target_package=target_package,
            target_cert_sha256=target_cert_sha256,
            ref_name=ref.get("display_name"),
            ref_package=ref.get("package_name"),
            ref_cert_sha256=ref.get("expected_cert_sha256"),
            ref_verification_status=ref.get("verification_status", "unverified"),
        )
        payload = res.to_dict()
        payload["reference_id"] = ref.get("id")
        payload["is_demo"] = bool(ref.get("is_demo", False))
        # Rank exact package match highest, then strong name/package similarity
        rank = (
            (1.5 if res.package_matches else 0.0)
            + res.name_similarity
            + res.package_similarity
        )
        scored.append((rank, payload))

    scored.sort(key=lambda item: item[0], reverse=True)
    top_rank, top_match = scored[0]

    # Only flag comparisons that have meaningful overlap or exact match
    relevant = [item[1] for item in scored if item[0] >= 0.72][:5]
    if not relevant:
        return {
            "status": "reference_unavailable",
            "best_match": compare_app_identity(
                target_name, target_package, target_cert_sha256, None, None, None
            ).to_dict(),
            "comparisons": [],
            "note": "No registered reference identity closely matched this package or display name.",
        }

    return {
        "status": top_match["status"],
        "best_match": top_match,
        "comparisons": relevant,
        "note": (
            "Matches reflect comparisons against registered local/DEMO reference records only. "
            "Never treat a similar name alone as proof an application is a clone."
        ),
    }
