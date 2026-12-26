"""Plain-language (Simple Mode) and technical (Advanced Mode) grounded explanations."""

from typing import Optional

from app.intelligence.risk_engine import PrivacyIntelligenceReport


def build_dual_mode_explanations(
    report: PrivacyIntelligenceReport,
    app_label: Optional[str] = None,
) -> dict[str, dict[str, object]]:
    """Generate grounded Simple & Advanced summaries strictly from computed report facts."""
    subject = app_label or "This app"
    total = len(report.enriched_permissions)
    high_or_crit = [
        p.knowledge.human_name
        for p in report.enriched_permissions
        if p.knowledge.sensitivity_tier in ("high", "critical")
    ]
    unexpected = [
        p.knowledge.human_name
        for p in report.enriched_permissions
        if p.purpose_match.status == "unexpected_for_category"
    ]

    if report.status == "insufficient_evidence":
        simple_summary = (
            f"{subject} could not be fully assessed because AndroidManifest.xml is missing or unreadable."
        )
        simple_tips = ["Upload a complete, uncorrupted APK binary so PrivacyLens can read its manifest."]
    elif unexpected:
        simple_summary = (
            f"{subject} declares {total} permission(s), including {len(unexpected)} that look unusual "
            f"for its category ({', '.join(unexpected[:3])}). That does not prove malice, but it is worth checking."
        )
        simple_tips = [
            "Review why the app asks for unexpected permissions before granting them.",
            "On modern Android, deny optional permissions or choose 'Only while using the app'.",
        ]
    elif high_or_crit:
        simple_summary = (
            f"{subject} declares {total} permission(s), including higher-sensitivity capabilities "
            f"({', '.join(high_or_crit[:3])}). Check that they match features you actually use."
        )
        simple_tips = [
            "Grant sensitive permissions only when the matching feature needs them.",
            "Review your app permissions in Android Settings periodically.",
        ]
    else:
        simple_summary = (
            f"{subject} declares {total} permission(s) with no high-sensitivity declarations flagged "
            "by Phase 3 manifest rules."
        )
        simple_tips = [
            "Continue monitoring future updates — permissions can change across app versions."
        ]

    advanced_summary = (
        f"Methodology {report.methodology_version}: status={report.status}, "
        f"score={report.score if report.score is not None else 'withheld'}, "
        f"confidence={report.confidence_score}/100 ({report.confidence_level}), "
        f"evidence_coverage={report.evidence_coverage_pct}%, "
        f"permissions={total}, combinations={len(report.relationships)}."
    )

    return {
        "simple": {
            "summary": simple_summary,
            "recommendations": simple_tips,
            "status_label": report.status.replace("_", " ").title(),
        },
        "advanced": {
            "summary": advanced_summary,
            "methodology_version": report.methodology_version,
            "missing_evidence": report.missing_evidence,
            "limitations": report.limitations,
        },
    }
