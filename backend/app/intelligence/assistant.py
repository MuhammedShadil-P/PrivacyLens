"""Ask PrivacyLens grounded explanation engine (Phase 6).

Core honesty rules:
- Strictly cites extracted facts from the selected structured analysis.
- Never invents permissions, certificates, SDKs, or DEX code references.
- Communicates uncertainty and clearly separates facts from interpretations.
- Never labels an application malicious without definitive evidence.
- Uses a deterministic grounded fallback engine when no AI provider key is configured.
"""

from typing import Any

from app.schemas.analysis import AnalysisDetailResponse

SUGGESTED_QUESTIONS = [
    "Which findings deserve attention?",
    "Explain the risk score and confidence.",
    "Why does this app declare location or sensitive permissions?",
    "Which SDKs or libraries were detected?",
    "What about signing certificates and app identity?",
    "What evidence is missing or uncertain?",
]


def answer_grounded_question(
    detail: AnalysisDetailResponse,
    question: str,
) -> dict[str, Any]:
    """Answer a user question strictly grounded in the retrieved structured analysis."""
    q = question.strip().lower()
    app_name = detail.app_label or detail.original_filename or detail.package_name or "This app"
    ra = detail.risk_assessment
    citations: list[str] = []
    answer_parts: list[str] = []

    if detail.is_demo:
        citations.append("Source: DEMO fixture (illustrative, not a real APK analysis)")

    if any(k in q for k in ("location", "gps", "camera", "mic", "microphone", "contact", "sms", "permission")):
        perms = detail.permissions
        if not perms:
            answer_parts.append(
                f"{app_name} has 0 extracted declared permissions in this analysis record."
            )
            citations.append("AndroidManifest.xml: 0 declared permissions")
        else:
            focus_terms = [t for t in ("location", "gps", "camera", "mic", "audio", "contact", "sms") if t in q]
            matched = perms
            if focus_terms:
                filtered = [
                    p
                    for p in perms
                    if any(
                        t in p.permission_name.lower() or t in (p.category or "").lower()
                        for t in focus_terms
                    )
                ]
                if filtered:
                    matched = filtered
            if focus_terms and matched is perms:
                answer_parts.append(
                    f"No matching {', '.join(focus_terms)} permission was declared in {app_name}'s extracted manifest. "
                    f"Total declared permissions: {len(perms)}."
                )
            else:
                lines = []
                for p in matched[:6]:
                    tier = p.sensitivity_tier or "unknown"
                    match_st = (p.purpose_match_status or "insufficient_context").replace("_", " ")
                    reason = p.purpose_reasoning or p.plain_explanation or "No additional catalog explanation available."
                    lines.append(f"- {p.permission_name} [{tier}, {match_st}]: {reason}")
                    citations.append(f"Permission: {p.permission_name} ({p.source})")
                answer_parts.append(
                    f"Fact: {app_name} declares {len(matched)} relevant permission(s) out of {len(perms)} total:\n"
                    + "\n".join(lines)
                )
            answer_parts.append(
                "Interpretation note: Declared permissions show what the manifest asks Android to allow — "
                "they do NOT prove runtime use, user consent, or malicious intent."
            )

    elif any(k in q for k in ("score", "risk", "confidence", "coverage", "weight")):
        if not ra:
            answer_parts.append(
                f"No risk or prioritization score was persisted for {app_name} (status: {detail.status})."
            )
            citations.append(f"Analysis status: {detail.status}")
        elif ra.score is None:
            answer_parts.append(
                f"The prioritization score for {app_name} was intentionally withheld ({ra.risk_level.replace('_', ' ')}). "
                f"Reason: {ra.rationale}"
            )
            citations.append("RiskAssessment: score withheld")
        else:
            answer_parts.append(
                f"Fact: {app_name} has prioritization score {ra.score}/100 ({ra.risk_level.replace('_', ' ')}), "
                f"confidence {ra.confidence_score if ra.confidence_score is not None else 'n/a'}/100 "
                f"({ra.confidence_level or 'n/a'}), and evidence coverage {ra.evidence_coverage_pct or 0}%."
            )
            if ra.breakdown:
                bd = "; ".join(
                    f"{f.get('label')}: {f.get('points')}/{f.get('max_points')}" for f in ra.breakdown
                )
                answer_parts.append(f"Breakdown: {bd}.")
                citations.append(f"Methodology: {ra.methodology_version}")
            answer_parts.append(
                "Interpretation note: This score uses configurable prioritization heuristics, NOT scientifically "
                "validated malware probabilities."
            )

    elif any(k in q for k in ("sdk", "tracker", "library", "libraries", "analytics", "admob", "ads")):
        if not detail.sdks:
            answer_parts.append(
                f"No known SDK signatures from PrivacyLens's 21-SDK catalog were matched for {app_name}."
            )
            citations.append("SDK scan: 0 matches")
        else:
            lines = [
                f"- {s.sdk_name} ({s.sdk_category}, confidence={s.confidence}): {s.privacy_note}"
                for s in detail.sdks[:8]
            ]
            answer_parts.append(
                f"Fact: {len(detail.sdks)} SDK signature(s) matched:\n" + "\n".join(lines)
            )
            citations.extend(f"SDK: {s.sdk_name} ({s.source or 'signature'})" for s in detail.sdks[:5])
            answer_parts.append(
                "Interpretation note: Analytics, networking, crash-reporting, and advertising SDKs are common "
                "in legitimate apps and do not prove data exfiltration."
            )

    elif any(k in q for k in ("cert", "sign", "identity", "clone", "fake", "developer", "hash", "sha")):
        if detail.certificates:
            c = detail.certificates[0]
            answer_parts.append(
                f"Fact: {len(detail.certificates)} certificate(s) extracted. Primary signer subject: "
                f"{c.subject or 'unavailable'}, SHA-256: {c.sha256_fingerprint or 'unavailable'}."
            )
            citations.append(f"Certificate: {c.source}")
        else:
            answer_parts.append(
                f"Fact: No extractable X.509 signing certificate was found for {app_name}."
            )
            citations.append("Certificates: 0 extracted")
        if detail.identity:
            st = detail.identity.get("status", "reference_unavailable").replace("_", " ")
            best = detail.identity.get("best_match") or {}
            answer_parts.append(f"Identity watch status: {st}.")
            if best.get("findings"):
                for f in best["findings"][:4]:
                    answer_parts.append(f"- {f.get('label')}: {f.get('detail')}")
            citations.append(f"Identity check: {detail.identity.get('status')}")
        answer_parts.append(
            "Uncertainty note: A valid certificate does not prove trustworthiness, and a differing certificate "
            "or similar name does not prove an app is fake."
        )

    elif any(k in q for k in ("missing", "uncertain", "limit", "dex", "code", "unknown")):
        missing = (ra.missing_evidence if ra else []) or []
        dex_st = (detail.dex_summary or {}).get("status", "unavailable")
        answer_parts.append(f"Fact: Static DEX inspection status is '{dex_st}' with {len(detail.code_evidence)} code evidence item(s).")
        citations.append(f"DEX status: {dex_st}")
        if missing:
            answer_parts.append("Missing evidence:\n" + "\n".join(f"- {m}" for m in missing[:6]))
        elif detail.limitations:
            answer_parts.append("Limitations:\n" + "\n".join(f"- {m}" for m in detail.limitations[:5]))
        else:
            answer_parts.append("No additional missing-evidence records were logged.")

    else:
        # General findings overview grounded in retrieved analysis
        simple_sum = (
            ((detail.intelligence or {}).get("explanations") or {})
            .get("simple", {})
            .get("summary")
        )
        answer_parts.append(simple_sum or detail.summary or f"Analysis status for {app_name}: {detail.status}.")
        if ra and ra.relationships:
            rel_titles = ", ".join(r.get("title", "") for r in ra.relationships)
            answer_parts.append(f"Notable declared permission combinations: {rel_titles}.")
            citations.append(f"Relationships: {len(ra.relationships)}")
        if detail.code_evidence:
            answer_parts.append(
                f"Static DEX references extracted: {len(detail.code_evidence)} (code presence ≠ runtime execution)."
            )
            citations.append(f"DEX evidence: {len(detail.code_evidence)} item(s)")
        if detail.sdks:
            answer_parts.append(
                f"Detected SDK signatures: {', '.join(s.sdk_name for s in detail.sdks[:5])}."
            )
            citations.append(f"SDKs: {len(detail.sdks)}")
        if detail.identity and detail.identity.get("status") == "clone_indicator_review":
            answer_parts.append("Identity watch flagged a review indicator against a registered reference.")
            citations.append("Identity: clone_indicator_review")

    if not citations:
        citations.append(f"Analysis ID: {detail.id} ({detail.engine_version})")

    return {
        "analysis_id": detail.id,
        "app_label": app_name,
        "is_demo": detail.is_demo,
        "mode": "grounded_fallback",
        "mode_label": "Grounded local engine (no external AI key required)",
        "question": question.strip(),
        "answer": "\n\n".join(answer_parts),
        "citations": citations,
        "uncertainty_note": (
            "Responses are derived strictly from stored static evidence. PrivacyLens separates facts "
            "from interpretation and never declares an application malicious without sufficient evidence."
        ),
        "suggested_questions": SUGGESTED_QUESTIONS,
    }
