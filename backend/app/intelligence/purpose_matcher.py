"""Contextual permission-to-purpose matching rule engine (Phase 3)."""

from dataclasses import asdict, dataclass
from typing import Any, Optional

from app.intelligence.permission_catalog import PermissionKnowledge

# Category expectations expressed as transparent, auditable rules.
# Keys match normalized lowercase category words.
CATEGORY_EXPECTED_CATEGORIES: dict[str, set[str]] = {
    "navigation": {"Location", "Network", "Nearby devices", "Notifications", "Sensors"},
    "maps": {"Location", "Network", "Nearby devices", "Notifications", "Sensors"},
    "weather": {"Location", "Network", "Notifications"},
    "photo": {"Camera", "Storage and media", "Network", "Notifications"},
    "photography": {"Camera", "Storage and media", "Network", "Notifications"},
    "camera": {"Camera", "Storage and media", "Microphone"},
    "editor": {"Camera", "Storage and media"},
    "calculator": {"Other special capabilities"},
    "tools": {"Network", "Notifications", "Other special capabilities"},
    "utilities": {"Network", "Notifications", "Other special capabilities"},
    "productivity": {"Network", "Notifications", "Calendar", "Storage and media", "Other special capabilities"},
    "health": {"Sensors", "Location", "Nearby devices", "Network", "Notifications"},
    "fitness": {"Sensors", "Location", "Nearby devices", "Network", "Notifications"},
    "social": {"Camera", "Microphone", "Contacts", "Storage and media", "Network", "Notifications"},
    "communication": {"Camera", "Microphone", "Contacts", "Phone", "SMS", "Network", "Notifications"},
    "messaging": {"Camera", "Microphone", "Contacts", "Storage and media", "Network", "Notifications"},
}

CATEGORY_UNEXPECTED_HIGH_SENSITIVITY: dict[str, set[str]] = {
    "calculator": {"Contacts", "SMS", "Phone", "Calendar", "Location", "Microphone", "Sensors"},
    "weather": {"Contacts", "SMS", "Phone", "Calendar", "Microphone"},
    "photo": {"Contacts", "SMS", "Phone", "Calendar"},
    "photography": {"Contacts", "SMS", "Phone", "Calendar"},
}


@dataclass(frozen=True)
class PurposeMatchResult:
    """Transparent contextual assessment for one declared permission."""

    permission_name: str
    status: str  # potentially_relevant | contextual_review | unexpected_for_category | insufficient_context
    reasoning: str
    evidence: list[str]
    confidence: str  # high | medium | low
    missing_information: list[str]
    limitations: str

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def evaluate_permission_purpose(
    knowledge: PermissionKnowledge,
    app_category: Optional[str],
    app_description: Optional[str] = None,
    has_manifest_context: bool = True,
) -> PurposeMatchResult:
    """Evaluate how a declared permission aligns with known app category/description context."""
    missing: list[str] = []
    evidence: list[str] = [f"Declared in AndroidManifest.xml: {knowledge.permission_name}"]

    if not knowledge.is_known:
        missing.append("Permission is not yet present in the reference catalog.")
        return PurposeMatchResult(
            permission_name=knowledge.permission_name,
            status="insufficient_context",
            reasoning="Custom or uncataloged permission cannot be matched against category expectations automatically.",
            evidence=evidence,
            confidence="low",
            missing_information=missing,
            limitations="Automated rule matching cannot determine intent for uncataloged permissions.",
        )

    if not app_category or not app_category.strip():
        missing.append("Application category is unavailable.")
        if not app_description:
            missing.append("Application description is unavailable.")
        return PurposeMatchResult(
            permission_name=knowledge.permission_name,
            status="insufficient_context",
            reasoning=(
                "No application category or description is available to compare this permission "
                "against expected functionality."
            ),
            evidence=evidence,
            confidence="low",
            missing_information=missing,
            limitations=(
                "Without store or user-provided context, PrivacyLens avoids guessing whether a "
                "permission matches the app's purpose."
            ),
        )

    cat_lower = app_category.strip().lower()
    desc_lower = (app_description or "").strip().lower()
    evidence.append(f"App category context: {app_category}")
    if app_description:
        evidence.append("App description provided for keyword context.")
    else:
        missing.append("Application description not provided.")

    if not has_manifest_context:
        missing.append("Complete manifest component context unavailable.")

    # Routine low-sensitivity permissions are generally expected across categories
    if knowledge.sensitivity_tier == "low":
        return PurposeMatchResult(
            permission_name=knowledge.permission_name,
            status="potentially_relevant",
            reasoning=f"{knowledge.human_name} is commonly used across standard Android apps in '{app_category}'.",
            evidence=evidence,
            confidence="medium" if app_description else "low",
            missing_information=missing,
            limitations="Declared permission does not confirm runtime usage.",
        )

    # Check matched expected category rules
    matched_tokens = [token for token in CATEGORY_EXPECTED_CATEGORIES if token in cat_lower]
    expected_groups: set[str] = set()
    for token in matched_tokens:
        expected_groups.update(CATEGORY_EXPECTED_CATEGORIES[token])

    unexpected_groups: set[str] = set()
    for token, groups in CATEGORY_UNEXPECTED_HIGH_SENSITIVITY.items():
        if token in cat_lower:
            unexpected_groups.update(groups)

    # Keyword relevance hint from description (transparent, never a verdict)
    keyword_hit = False
    for kw_group, keywords in {
        "Location": ("map", "gps", "route", "navigation", "weather", "forecast", "nearby", "run", "workout"),
        "Camera": ("photo", "camera", "scan", "qr", "image", "edit", "filter", "video"),
        "Microphone": ("voice", "audio", "record", "call", "mic", "sound"),
        "Contacts": ("contact", "friend", "address book", "caller", "chat", "message"),
        "Storage and media": ("photo", "gallery", "image", "video", "file", "save", "export", "edit"),
        "Sensors": ("heart", "step", "fitness", "health", "sensor", "workout", "watch"),
    }.items():
        if knowledge.category == kw_group and any(kw in desc_lower for kw in keywords):
            keyword_hit = True
            evidence.append(f"Description keywords align with '{kw_group}' functionality.")
            break

    if knowledge.category in unexpected_groups and not keyword_hit:
        return PurposeMatchResult(
            permission_name=knowledge.permission_name,
            status="unexpected_for_category",
            reasoning=(
                f"{knowledge.human_name} ({knowledge.category}) is uncommon for a typical "
                f"'{app_category}' app. Further investigation is recommended — this is not proof "
                "of malicious behavior."
            ),
            evidence=evidence,
            confidence="medium" if app_description else "low",
            missing_information=missing + ["Runtime usage evidence (not included in Phase 3 static checks)."],
            limitations="Category rules highlight unusual declarations for human review, not definitive verdicts.",
        )

    if knowledge.category in expected_groups or keyword_hit:
        return PurposeMatchResult(
            permission_name=knowledge.permission_name,
            status="potentially_relevant",
            reasoning=(
                f"{knowledge.human_name} ({knowledge.category}) is potentially relevant for "
                f"'{app_category}' functionality."
            ),
            evidence=evidence,
            confidence="medium" if (app_description or matched_tokens) else "low",
            missing_information=missing,
            limitations="Relevance does not prove the permission is exercised minimally or only when expected.",
        )

    return PurposeMatchResult(
        permission_name=knowledge.permission_name,
        status="contextual_review",
        reasoning=(
            f"{knowledge.human_name} ({knowledge.category}) merits a quick user check relative "
            f"to '{app_category}'."
        ),
        evidence=evidence,
        confidence="low",
        missing_information=missing,
        limitations="Insufficient category-specific rule coverage to classify stronger alignment.",
    )
