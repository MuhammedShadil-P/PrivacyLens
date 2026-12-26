"""PrivacyLens branded PDF report generator using ReportLab (Phase 5).

Security & honesty guarantees:
- Escapes all dynamic text safely via XML escaping before passing to ReportLab Paragraph.
- Generates safe attachment filenames (alphanumeric/dash/underscore only; prevents header injection).
- Clearly distinguishes DEMO reports from REAL static analysis reports.
- Never exposes filesystem paths, secrets, or raw stack traces.
"""

from datetime import datetime, timezone
import io
import re
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from app.schemas.analysis import AnalysisDetailResponse

ACCENT_HEX = colors.HexColor("#6D4AFF")
ACCENT_SOFT = colors.HexColor("#F2EEFF")
BORDER_GRAY = colors.HexColor("#E2E0EA")
MUTED_TEXT = colors.HexColor("#5C5A68")


def build_safe_pdf_filename(detail: AnalysisDetailResponse) -> str:
    """Return a safe Content-Disposition PDF filename with no traversal or special chars."""
    raw = detail.package_name or detail.app_label or detail.id
    slug = re.sub(r"[^a-zA-Z0-9._-]+", "-", str(raw)).strip("-._")[:60] or "report"
    prefix = "demo-" if detail.is_demo else ""
    return f"privacylens-{prefix}{slug}.pdf"


def _p(text: object, style: ParagraphStyle) -> Paragraph:
    return Paragraph(escape(str(text if text is not None else "unavailable")), style)


def generate_analysis_pdf(detail: AnalysisDetailResponse) -> bytes:
    """Render a structured PrivacyLens PDF report into bytes."""
    buf = io.BytesIO()
    doc = SimpleDocTemplate(
        buf,
        pagesize=letter,
        leftMargin=0.6 * inch,
        rightMargin=0.6 * inch,
        topMargin=0.55 * inch,
        bottomMargin=0.55 * inch,
        title=f"PrivacyLens Report — {detail.app_label or detail.package_name or detail.id}",
        author="PrivacyLens — Android Privacy Intelligence",
    )

    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        "PLTitle",
        parent=styles["Heading1"],
        fontSize=20,
        textColor=colors.HexColor("#181625"),
        spaceAfter=4,
    )
    subtitle_style = ParagraphStyle(
        "PLSubtitle", parent=styles["Normal"], fontSize=10, textColor=MUTED_TEXT, spaceAfter=10
    )
    h2_style = ParagraphStyle(
        "PLH2",
        parent=styles["Heading2"],
        fontSize=12,
        textColor=ACCENT_HEX,
        spaceBefore=12,
        spaceAfter=6,
    )
    body_style = ParagraphStyle(
        "PLBody", parent=styles["Normal"], fontSize=9, leading=13, textColor=colors.HexColor("#222030")
    )
    small_style = ParagraphStyle(
        "PLSmall", parent=styles["Normal"], fontSize=8, leading=11, textColor=MUTED_TEXT
    )
    banner_style = ParagraphStyle(
        "PLBanner", parent=styles["Normal"], fontSize=9, leading=12, textColor=colors.HexColor("#35247A")
    )

    story = []

    # Header Branding
    story.append(_p("PrivacyLens — Android Privacy Intelligence", title_style))
    story.append(
        _p(
            f"Know what's inside your apps  |  Generated {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M UTC')}",
            subtitle_style,
        )
    )

    # Honesty Banner
    badge_text = (
        "DEMO ILLUSTRATION — Sample demonstration report. NOT extracted from a real APK binary."
        if detail.is_demo
        else f"REAL STATIC ANALYSIS ({detail.status.upper()}) — Extracted statically without executing, installing, or launching the APK."
    )
    banner_tbl = Table([[_p(badge_text, banner_style)]], colWidths=[7.3 * inch])
    banner_tbl.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, -1), ACCENT_SOFT),
                ("BOX", (0, 0), (-1, -1), 0.75, ACCENT_HEX),
                ("LEFTPADDING", (0, 0), (-1, -1), 10),
                ("RIGHTPADDING", (0, 0), (-1, -1), 10),
                ("TOPPADDING", (0, 0), (-1, -1), 7),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 7),
            ]
        )
    )
    story.append(banner_tbl)
    story.append(Spacer(1, 10))

    # Application Identity Summary Table
    story.append(_p("1. Application Identity & Metadata", h2_style))
    id_rows = [
        ["Application Name", detail.app_label or detail.original_filename or "unavailable"],
        ["Package Identifier", detail.package_name or "unavailable"],
        [
            "Version",
            f"{detail.version_name or 'unavailable'}"
            + (f" (code {detail.version_code})" if detail.version_code is not None else ""),
        ],
        [
            "SDK Levels",
            f"min={detail.min_sdk if detail.min_sdk is not None else 'n/a'}, "
            f"target={detail.target_sdk if detail.target_sdk is not None else 'n/a'}",
        ],
        ["APK SHA-256", detail.sha256_hash or "unavailable"],
        ["Engine Version", detail.engine_version],
    ]
    id_table = Table(
        [[_p(k, small_style), _p(v, body_style)] for k, v in id_rows],
        colWidths=[1.8 * inch, 5.5 * inch],
    )
    id_table.setStyle(
        TableStyle(
            [
                ("GRID", (0, 0), (-1, -1), 0.5, BORDER_GRAY),
                ("BACKGROUND", (0, 0), (0, -1), colors.HexColor("#F8F7FB")),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("TOPPADDING", (0, 0), (-1, -1), 4),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
            ]
        )
    )
    story.append(id_table)

    # Risk & Confidence Assessment
    story.append(_p("2. Privacy Assessment & Confidence", h2_style))
    ra = detail.risk_assessment
    if ra:
        score_str = f"{ra.score} / 100" if ra.score is not None else "Withheld (insufficient evidence)"
        conf_str = (
            f"{ra.confidence_score}/100 ({ra.confidence_level or 'n/a'}) · Coverage {ra.evidence_coverage_pct or 0}%"
            if ra.confidence_score is not None
            else "unavailable"
        )
        story.append(
            _p(
                f"Status: {ra.risk_level.replace('_', ' ').title()}  |  Score: {score_str}  |  Confidence: {conf_str}",
                body_style,
            )
        )
        story.append(Spacer(1, 4))
        story.append(_p(ra.rationale, small_style))
        if ra.breakdown:
            story.append(Spacer(1, 5))
            bd_rows = [[_p("Factor", small_style), _p("Points", small_style), _p("Explanation", small_style)]]
            for f in ra.breakdown:
                bd_rows.append(
                    [
                        _p(f.get("label", ""), body_style),
                        _p(f"{f.get('points', 0)} / {f.get('max_points', 0)}", body_style),
                        _p(f.get("explanation", ""), small_style),
                    ]
                )
            bd_tbl = Table(bd_rows, colWidths=[1.8 * inch, 1.0 * inch, 4.5 * inch])
            bd_tbl.setStyle(
                TableStyle(
                    [
                        ("GRID", (0, 0), (-1, -1), 0.5, BORDER_GRAY),
                        ("BACKGROUND", (0, 0), (-1, 0), ACCENT_SOFT),
                        ("VALIGN", (0, 0), (-1, -1), "TOP"),
                        ("TOPPADDING", (0, 0), (-1, -1), 3),
                        ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
                    ]
                )
            )
            story.append(bd_tbl)
    else:
        story.append(_p("No risk assessment generated for this analysis job.", small_style))

    # Declared Permissions
    story.append(_p(f"3. Declared Permissions ({len(detail.permissions)})", h2_style))
    story.append(
        _p(
            "Declared manifest permissions do NOT prove runtime usage, user grant, or malicious intent.",
            small_style,
        )
    )
    story.append(Spacer(1, 4))
    if detail.permissions:
        perm_rows = [[_p("Permission", small_style), _p("Sensitivity", small_style), _p("Purpose Match", small_style)]]
        for perm in detail.permissions[:60]:
            perm_rows.append(
                [
                    _p(perm.permission_name, body_style),
                    _p(perm.sensitivity_tier or "unknown", small_style),
                    _p((perm.purpose_match_status or "n/a").replace("_", " "), small_style),
                ]
            )
        perm_tbl = Table(perm_rows, colWidths=[4.2 * inch, 1.2 * inch, 1.9 * inch])
        perm_tbl.setStyle(
            TableStyle(
                [
                    ("GRID", (0, 0), (-1, -1), 0.5, BORDER_GRAY),
                    ("BACKGROUND", (0, 0), (-1, 0), ACCENT_SOFT),
                    ("VALIGN", (0, 0), (-1, -1), "TOP"),
                    ("TOPPADDING", (0, 0), (-1, -1), 3),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
                ]
            )
        )
        story.append(perm_tbl)
    else:
        story.append(_p("No declared permissions extracted.", small_style))

    # Static DEX Code Evidence & SDKs
    story.append(_p(f"4. SDKs ({len(detail.sdks)}) & Static DEX Evidence ({len(detail.code_evidence)})", h2_style))
    if detail.sdks:
        sdk_rows = [[_p("SDK", small_style), _p("Category", small_style), _p("Confidence", small_style)]]
        for s in detail.sdks[:40]:
            sdk_rows.append([_p(s.sdk_name, body_style), _p(s.sdk_category, small_style), _p(s.confidence, small_style)])
        sdk_tbl = Table(sdk_rows, colWidths=[3.4 * inch, 2.3 * inch, 1.6 * inch])
        sdk_tbl.setStyle(
            TableStyle(
                [
                    ("GRID", (0, 0), (-1, -1), 0.5, BORDER_GRAY),
                    ("BACKGROUND", (0, 0), (-1, 0), ACCENT_SOFT),
                    ("TOPPADDING", (0, 0), (-1, -1), 3),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
                ]
            )
        )
        story.append(sdk_tbl)
        story.append(Spacer(1, 5))
    else:
        story.append(_p("No known SDK signatures detected.", small_style))

    if detail.code_evidence:
        for ev in detail.code_evidence[:25]:
            story.append(_p(f"• [{ev.category}] {ev.api_signature} ({ev.source})", small_style))
    else:
        story.append(_p("No static DEX code references extracted.", small_style))

    # Identity & Certificates
    story.append(_p(f"5. Certificates ({len(detail.certificates)}) & App Identity", h2_style))
    if detail.certificates:
        for c in detail.certificates[:5]:
            story.append(
                _p(
                    f"• Subject: {c.subject or 'unavailable'} | SHA-256: {c.sha256_fingerprint or 'unavailable'}",
                    small_style,
                )
            )
    else:
        story.append(_p("No extractable signing certificates present.", small_style))

    if detail.identity:
        story.append(
            _p(
                f"Identity watch status: {detail.identity.get('status', 'unavailable').replace('_', ' ')}",
                body_style,
            )
        )
        best = detail.identity.get("best_match") or {}
        if best.get("uncertainty_note"):
            story.append(_p(best["uncertainty_note"], small_style))

    # Limitations & Recommendations
    story.append(_p("6. Limitations & Disclaimer", h2_style))
    story.append(_p(detail.disclaimer, small_style))
    story.append(Spacer(1, 4))
    for lim in detail.limitations[:10]:
        story.append(_p(f"• {lim}", small_style))

    doc.build(story)
    return buf.getvalue()
