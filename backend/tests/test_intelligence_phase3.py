"""Phase 3 Privacy Intelligence tests: catalog, purpose matching, risk, confidence, and APIs."""

from fastapi.testclient import TestClient

from app.intelligence.explanations import build_dual_mode_explanations
from app.intelligence.permission_catalog import lookup_permission
from app.intelligence.purpose_matcher import evaluate_permission_purpose
from app.intelligence.risk_engine import RiskWeights, evaluate_privacy_intelligence


def test_permission_catalog_known_and_unknown() -> None:
    known = lookup_permission("android.permission.ACCESS_FINE_LOCATION")
    assert known.is_known is True
    assert known.category == "Location"
    assert known.sensitivity_tier == "high"
    assert known.doc_url is not None

    unknown = lookup_permission("com.vendor.custom.MYSTERY_PERMISSION")
    assert unknown.is_known is False
    assert unknown.protection_level == "unknown"
    assert unknown.sensitivity_tier == "unknown"


def test_purpose_matcher_examples_are_transparent() -> None:
    nav_loc = evaluate_permission_purpose(
        lookup_permission("android.permission.ACCESS_FINE_LOCATION"),
        app_category="Navigation",
        app_description="Turn-by-turn GPS maps and routing.",
    )
    assert nav_loc.status == "potentially_relevant"

    photo_cam = evaluate_permission_purpose(
        lookup_permission("android.permission.CAMERA"),
        app_category="Photography",
        app_description="Take and edit photos with filters.",
    )
    assert photo_cam.status == "potentially_relevant"

    calc_contacts = evaluate_permission_purpose(
        lookup_permission("android.permission.READ_CONTACTS"),
        app_category="Calculator",
        app_description="Simple offline calculator.",
    )
    assert calc_contacts.status == "unexpected_for_category"
    assert "not proof" in calc_contacts.reasoning.lower()

    no_context = evaluate_permission_purpose(
        lookup_permission("android.permission.CAMERA"),
        app_category=None,
    )
    assert no_context.status == "insufficient_context"


def test_risk_engine_withholds_score_when_manifest_missing_or_unknown() -> None:
    for state in (False, None):
        report = evaluate_privacy_intelligence(
            declared_permissions=[],
            manifest_present=state,
        )
        assert report.status == "insufficient_evidence"
        assert report.score is None
        assert report.confidence_score == 0
        assert report.evidence_coverage_pct == 0


def test_failed_analysis_persists_no_risk_assessment(test_db_session) -> None:
    from app.analyzer.worker import persist_analysis_payload
    from app.models import AnalysisJob, RiskAssessment
    from sqlalchemy import select

    job = AnalysisJob(status="processing", progress_pct=15, is_demo=False)
    test_db_session.add(job)
    test_db_session.commit()
    test_db_session.refresh(job)

    persist_analysis_payload(
        db=test_db_session,
        job=job,
        apk_file=None,
        payload={
            "overall_status": "failed",
            "error_code": "analysis_timeout",
            "error_message": "Timed out safely.",
            "summary": "Analysis timed out.",
        },
        duration_ms=60000,
    )
    refreshed = test_db_session.get(AnalysisJob, job.id)
    assert refreshed.status == "failed"
    assert refreshed.result.intelligence_json is None
    assert refreshed.result.sensitive_permissions is None
    assert test_db_session.scalar(select(RiskAssessment).where(RiskAssessment.analysis_result_id == refreshed.result.id)) is None


def test_risk_engine_detects_combinations_and_respects_custom_weights() -> None:
    report = evaluate_privacy_intelligence(
        declared_permissions=[
            "android.permission.ACCESS_BACKGROUND_LOCATION",
            "android.permission.INTERNET",
            "android.permission.READ_CONTACTS",
        ],
        manifest_present=True,
        app_category="Calculator",
        app_description="Basic arithmetic calculator.",
        has_certificate_metadata=True,
        has_version_metadata=True,
    )
    assert report.status == "high_sensitivity"
    assert report.score is not None and report.score > 40
    rel_ids = {r.id for r in report.relationships}
    assert "bg_location_network" in rel_ids
    assert "contacts_network" in rel_ids
    assert 0 <= report.confidence_score <= 100
    assert 0 <= report.evidence_coverage_pct <= 100

    # Configurable weights work deterministically
    zero_combo = evaluate_privacy_intelligence(
        declared_permissions=["android.permission.ACCESS_BACKGROUND_LOCATION", "android.permission.INTERNET"],
        manifest_present=True,
        weights=RiskWeights(permission_sensitivity=20, purpose_relevance=10, permission_relationships=0, transparency_evidence=10),
    )
    combo_factor = next(b for b in zero_combo.breakdown if b.factor == "permission_relationships")
    assert combo_factor.points == 0.0

    explanations = build_dual_mode_explanations(report, app_label="Calc Test")
    assert "simple" in explanations and "advanced" in explanations
    assert "not prove malice" in explanations["simple"]["summary"].lower()


def test_permission_catalog_and_intelligence_endpoints(client: TestClient) -> None:
    catalog = client.get("/api/v1/permissions")
    assert catalog.status_code == 200
    data = catalog.json()
    assert data["total"] >= 30
    assert "Location" in data["categories"]
    assert "SMS" in data["categories"]

    filtered = client.get("/api/v1/permissions", params={"category": "Location", "q": "gps"})
    assert filtered.status_code == 200
    assert filtered.json()["total"] >= 1

    single_unknown = client.get("/api/v1/permissions/com.example.UNKNOWN_PERM")
    assert single_unknown.status_code == 200
    assert single_unknown.json()["is_known"] is False

    # Master Spec demo fixtures exist with computed intelligence
    analyses = client.get("/api/v1/analyses").json()["items"]
    calc = next(a for a in analyses if a["package_name"] == "com.demo.simplecalculator")
    intel = client.get(f"/api/v1/analyses/{calc['id']}/intelligence")
    assert intel.status_code == 200
    body = intel.json()
    assert body["is_demo"] is True
    assert body["risk_assessment"]["methodology_version"] == "privacy-intel-v1"
    assert body["intelligence"]["explanations"]["simple"]["summary"]
