"""Deterministic, configurable explainable risk & confidence engine (Phase 3).

Initial weights are prioritization heuristics — NOT scientifically validated
predictors of maliciousness. A risk score is never proof an app is malicious.
"""

from dataclasses import asdict, dataclass, field
from typing import Any, Optional

from app.intelligence import INTELLIGENCE_METHODOLOGY_VERSION
from app.intelligence.permission_catalog import PermissionKnowledge, lookup_permission
from app.intelligence.purpose_matcher import PurposeMatchResult, evaluate_permission_purpose


@dataclass(frozen=True)
class RiskWeights:
    """Configurable weights summing to 100 max contribution points."""

    permission_sensitivity: float = 40.0
    purpose_relevance: float = 30.0
    permission_relationships: float = 15.0
    transparency_evidence: float = 15.0


DEFAULT_RISK_WEIGHTS = RiskWeights()

SENSITIVITY_POINTS = {
    "low": 0.5,
    "moderate": 4.0,
    "high": 8.0,
    "critical": 14.0,
    "unknown": 2.0,
}

# Meaningful combinations worth noting neutrally (NOT proof of exfiltration)
PERMISSION_RELATIONSHIPS: tuple[tuple[str, str, set[str], str, str], ...] = (
    (
        "bg_location_network",
        "Background location + network access",
        {"android.permission.ACCESS_BACKGROUND_LOCATION", "android.permission.INTERNET"},
        "high",
        "Combined declarations allow transmitting location data even when the app is not actively open.",
    ),
    (
        "precise_location_ad_id",
        "Precise location + advertising ID",
        {"android.permission.ACCESS_FINE_LOCATION", "com.google.android.gms.permission.AD_ID"},
        "moderate",
        "Together these can support location-aware advertising or attribution if implemented.",
    ),
    (
        "contacts_network",
        "Contacts read + network access",
        {"android.permission.READ_CONTACTS", "android.permission.INTERNET"},
        "high",
        "Combination permits uploading address book information to remote servers (check disclosures).",
    ),
    (
        "sms_network",
        "SMS read/receive + network access",
        {"android.permission.READ_SMS", "android.permission.INTERNET"},
        "critical",
        "Combination can access SMS messages (including OTP codes) while network access is declared.",
    ),
    (
        "mic_network",
        "Microphone + network access",
        {"android.permission.RECORD_AUDIO", "android.permission.INTERNET"},
        "moderate",
        "Expected for voice calls or speech features; verify active-use cues for other apps.",
    ),
    (
        "query_all_ad_id",
        "App inventory + advertising ID",
        {"android.permission.QUERY_ALL_PACKAGES", "com.google.android.gms.permission.AD_ID"},
        "high",
        "Combination can support cross-app profiling based on installed applications.",
    ),
)


@dataclass
class EnrichedPermissionItem:
    permission_name: str
    knowledge: PermissionKnowledge
    purpose_match: PurposeMatchResult

    def to_dict(self) -> dict[str, Any]:
        return {
            "permission_name": self.permission_name,
            "knowledge": self.knowledge.to_dict(),
            "purpose_match": self.purpose_match.to_dict(),
        }


@dataclass
class RelationshipFinding:
    id: str
    title: str
    permissions: list[str]
    severity: str
    explanation: str

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class RiskBreakdownFactor:
    factor: str
    label: str
    points: float
    max_points: float
    explanation: str

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class PrivacyIntelligenceReport:
    """Complete Phase 3 intelligence assessment (no Phase 4 DEX/SDK/clone verdicts)."""

    methodology_version: str
    status: str  # informational | review_recommended | high_sensitivity | insufficient_evidence
    score: Optional[float]  # 0..100 or None when critical evidence is missing
    confidence_score: int  # 0..100
    confidence_level: str  # high | medium | low
    evidence_coverage_pct: int  # 0..100
    scoring_note: str
    breakdown: list[RiskBreakdownFactor] = field(default_factory=list)
    relationships: list[RelationshipFinding] = field(default_factory=list)
    enriched_permissions: list[EnrichedPermissionItem] = field(default_factory=list)
    missing_evidence: list[str] = field(default_factory=list)
    limitations: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {
            "methodology_version": self.methodology_version,
            "status": self.status,
            "score": self.score,
            "confidence_score": self.confidence_score,
            "confidence_level": self.confidence_level,
            "evidence_coverage_pct": self.evidence_coverage_pct,
            "scoring_note": self.scoring_note,
            "breakdown": [b.to_dict() for b in self.breakdown],
            "relationships": [r.to_dict() for r in self.relationships],
            "enriched_permissions": [p.to_dict() for p in self.enriched_permissions],
            "missing_evidence": self.missing_evidence,
            "limitations": self.limitations,
        }


def evaluate_privacy_intelligence(
    declared_permissions: list[str],
    manifest_present: Optional[bool],
    app_category: Optional[str] = None,
    app_description: Optional[str] = None,
    has_certificate_metadata: bool = False,
    has_version_metadata: bool = False,
    has_dex_evidence: bool = False,
    has_sdk_scan: bool = False,
    weights: RiskWeights = DEFAULT_RISK_WEIGHTS,
) -> PrivacyIntelligenceReport:
    """Compute transparent, deterministic Phase 3/4 privacy intelligence & confidence."""
    limitations = [
        "Risk weights are configurable prioritization heuristics, not scientifically validated predictors of malice.",
        "Declared permissions and static DEX references do not prove runtime execution or actual data transmission.",
    ]

    missing_evidence: list[str] = []
    if manifest_present is not True:
        reason = (
            "AndroidManifest.xml is missing — cannot evaluate permissions."
            if manifest_present is False
            else "Manifest parsing status unavailable — analysis did not extract a manifest."
        )
        missing_evidence.append(reason)
        return PrivacyIntelligenceReport(
            methodology_version=INTELLIGENCE_METHODOLOGY_VERSION,
            status="insufficient_evidence",
            score=None,
            confidence_score=0,
            confidence_level="low",
            evidence_coverage_pct=0,
            scoring_note="Score withheld because critical manifest evidence is missing or unavailable.",
            missing_evidence=missing_evidence,
            limitations=limitations,
        )

    if not app_category:
        missing_evidence.append("Application category unavailable (limits purpose matching).")
    if not app_description:
        missing_evidence.append("Application description unavailable (limits purpose context).")
    if not has_certificate_metadata:
        missing_evidence.append("Signing certificate metadata absent or unextractable.")
    if not has_version_metadata:
        missing_evidence.append("Version metadata missing.")

    if not has_dex_evidence:
        missing_evidence.append("DEX bytecode evidence unavailable (no parseable classes*.dex found).")
    if not has_sdk_scan:
        missing_evidence.append("SDK signature scan unavailable for this artifact.")

    unique_perms = list(dict.fromkeys(p.strip() for p in declared_permissions if p and p.strip()))
    enriched: list[EnrichedPermissionItem] = []
    raw_sens = 0.0
    unexpected_count = 0
    contextual_review_count = 0
    known_count = 0

    for perm in unique_perms:
        knowledge = lookup_permission(perm)
        if knowledge.is_known:
            known_count += 1
        match = evaluate_permission_purpose(
            knowledge=knowledge,
            app_category=app_category,
            app_description=app_description,
            has_manifest_context=bool(manifest_present),
        )
        enriched.append(EnrichedPermissionItem(perm, knowledge, match))
        raw_sens += SENSITIVITY_POINTS.get(knowledge.sensitivity_tier, 2.0)
        if match.status == "unexpected_for_category":
            unexpected_count += 1
        elif match.status == "contextual_review":
            contextual_review_count += 1

    # Factor 1: Permission Sensitivity (capped at weights.permission_sensitivity)
    sens_points = round(min(raw_sens, weights.permission_sensitivity), 1)

    # Factor 2: Purpose Relevance mismatches
    raw_rel = (unexpected_count * 10.0) + (contextual_review_count * 3.0)
    rel_points = round(min(raw_rel, weights.purpose_relevance), 1)

    # Factor 3: Permission relationships
    perm_set = set(unique_perms)
    relationships: list[RelationshipFinding] = []
    raw_combo = 0.0
    for rel_id, title, required, severity, explanation in PERMISSION_RELATIONSHIPS:
        if required.issubset(perm_set):
            relationships.append(
                RelationshipFinding(
                    id=rel_id,
                    title=title,
                    permissions=sorted(required),
                    severity=severity,
                    explanation=explanation,
                )
            )
            raw_combo += 6.0 if severity in ("high", "critical") else 3.0
    combo_points = round(min(raw_combo, weights.permission_relationships), 1)

    # Factor 4: Transparency / metadata completeness
    trans_points = 0.0
    if not has_certificate_metadata:
        trans_points += weights.transparency_evidence * 0.5
    if not has_version_metadata:
        trans_points += weights.transparency_evidence * 0.25
    if not app_category:
        trans_points += weights.transparency_evidence * 0.25
    trans_points = round(min(trans_points, weights.transparency_evidence), 1)

    total_score = round(min(100.0, sens_points + rel_points + combo_points + trans_points), 1)

    # Confidence & evidence coverage (honestly reflects Phase 3 inputs without DEX/SDKs)
    coverage_signals = [
        bool(manifest_present),
        len(unique_perms) == 0 or (known_count / max(len(unique_perms), 1)) >= 0.7,
        bool(app_category),
        bool(app_description),
        bool(has_certificate_metadata),
        bool(has_version_metadata),
        bool(has_dex_evidence),
        bool(has_sdk_scan),
    ]
    evidence_coverage_pct = round((sum(1 for s in coverage_signals if s) / len(coverage_signals)) * 100)
    confidence_score = min(90, max(20, evidence_coverage_pct + (10 if manifest_present else 0)))
    confidence_level = "high" if confidence_score >= 75 else "medium" if confidence_score >= 50 else "low"

    high_rel_count = sum(1 for r in relationships if r.severity in ("high", "critical"))
    if total_score >= 50 or any(r.severity == "critical" for r in relationships) or high_rel_count >= 2:
        status = "high_sensitivity"
    elif total_score >= 25 or unexpected_count > 0 or len(relationships) > 0:
        status = "review_recommended"
    else:
        status = "informational"

    breakdown = [
        RiskBreakdownFactor(
            factor="permission_sensitivity",
            label="Permission Sensitivity",
            points=sens_points,
            max_points=weights.permission_sensitivity,
            explanation=f"Based on {len(unique_perms)} unique declared permission(s) ({known_count} cataloged).",
        ),
        RiskBreakdownFactor(
            factor="purpose_relevance",
            label="Purpose Relevance",
            points=rel_points,
            max_points=weights.purpose_relevance,
            explanation=(
                f"{unexpected_count} unexpected-for-category and {contextual_review_count} contextual-review "
                "permission(s) detected against available app context."
            ),
        ),
        RiskBreakdownFactor(
            factor="permission_relationships",
            label="Permission Relationships",
            points=combo_points,
            max_points=weights.permission_relationships,
            explanation=f"{len(relationships)} notable declared permission combination(s) matched.",
        ),
        RiskBreakdownFactor(
            factor="transparency_evidence",
            label="Transparency & Metadata",
            points=trans_points,
            max_points=weights.transparency_evidence,
            explanation="Reflects missing signing, version, or category metadata (not proof of malice).",
        ),
    ]

    return PrivacyIntelligenceReport(
        methodology_version=INTELLIGENCE_METHODOLOGY_VERSION,
        status=status,
        score=total_score,
        confidence_score=confidence_score,
        confidence_level=confidence_level,
        evidence_coverage_pct=evidence_coverage_pct,
        scoring_note=(
            "This score is a transparent prioritization indicator based solely on declared "
            "manifest permissions, metadata completeness, and optional category context. "
            "It is NOT proof that an application is malicious."
        ),
        breakdown=breakdown,
        relationships=relationships,
        enriched_permissions=enriched,
        missing_evidence=missing_evidence,
        limitations=limitations,
    )
