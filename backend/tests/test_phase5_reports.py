"""Phase 5 tests: Comparison Studio, Privacy Timeline, and PDF report export."""

from fastapi.testclient import TestClient


def test_comparison_crud_and_diff(client: TestClient) -> None:
    items = client.get("/api/v1/analyses").json()["items"]
    calc = next(a for a in items if a["package_name"] == "com.demo.simplecalculator")
    nav = next(a for a in items if a["package_name"] == "com.demo.navigationapp")

    # Self-comparison rejected cleanly
    same = client.post(
        "/api/v1/comparisons",
        json={"analysis_a_id": calc["id"], "analysis_b_id": calc["id"]},
    )
    assert same.status_code == 400

    created = client.post(
        "/api/v1/comparisons",
        json={"analysis_a_id": calc["id"], "analysis_b_id": nav["id"], "label": "Calc vs Nav"},
    )
    assert created.status_code == 201
    body = created.json()
    assert body["label"] == "Calc vs Nav"
    assert body["is_demo"] is True
    diff = body["diff"]
    assert diff["comparison_type"] == "different_apps_or_builds"
    assert len(diff["permissions"]["added"]) >= 1
    assert "do NOT automatically imply higher risk" in diff["note"]

    cmp_id = body["id"]
    listed = client.get("/api/v1/comparisons")
    assert listed.status_code == 200
    assert listed.json()["total"] == 1

    fetched = client.get(f"/api/v1/comparisons/{cmp_id}")
    assert fetched.status_code == 200
    assert fetched.json()["id"] == cmp_id

    deleted = client.delete(f"/api/v1/comparisons/{cmp_id}")
    assert deleted.status_code == 204
    assert client.get(f"/api/v1/comparisons/{cmp_id}").status_code == 404


def test_timeline_index_and_sequential_diffs(client: TestClient, test_db_session) -> None:
    from app.core.ownership import GUEST_COOKIE_NAME, _hash_guest_token
    from app.models import AnalysisJob, AnalysisResult, DeclaredPermission, RiskAssessment

    # Establish guest cookie owner key so the two synthetic real builds belong to this caller
    client.patch("/api/v1/settings", json={"theme_mode": "system"})
    owner_key = f"guest:{_hash_guest_token(client.cookies[GUEST_COOKIE_NAME])}"

    # Insert two real builds of the same package to verify real sequential diffing
    j1 = AnalysisJob(status="completed", progress_pct=100, is_demo=False, owner_key=owner_key)
    j2 = AnalysisJob(status="completed", progress_pct=100, is_demo=False, owner_key=owner_key)
    test_db_session.add_all([j1, j2])
    test_db_session.flush()

    r1 = AnalysisResult(
        analysis_job_id=j1.id,
        package_name="org.privacylens.timeline.test",
        app_label="Timeline App",
        version_name="1.0.0",
        version_code=1,
        sha256_hash="1" * 64,
        summary="Build 1",
        disclaimer="Test",
        total_permissions=1,
        is_demo=False,
    )
    r2 = AnalysisResult(
        analysis_job_id=j2.id,
        package_name="org.privacylens.timeline.test",
        app_label="Timeline App",
        version_name="2.0.0",
        version_code=2,
        sha256_hash="2" * 64,
        summary="Build 2",
        disclaimer="Test",
        total_permissions=2,
        is_demo=False,
    )
    test_db_session.add_all([r1, r2])
    test_db_session.flush()

    test_db_session.add_all([
        DeclaredPermission(analysis_result_id=r1.id, permission_name="android.permission.INTERNET"),
        DeclaredPermission(analysis_result_id=r2.id, permission_name="android.permission.INTERNET"),
        DeclaredPermission(analysis_result_id=r2.id, permission_name="android.permission.CAMERA"),
        RiskAssessment(analysis_result_id=r1.id, score=10.0, risk_level="informational", methodology_version="v1", rationale="r1", is_demo=False),
        RiskAssessment(analysis_result_id=r2.id, score=22.0, risk_level="informational", methodology_version="v1", rationale="r2", is_demo=False),
    ])
    test_db_session.commit()

    idx = client.get("/api/v1/timeline")
    assert idx.status_code == 200
    assert idx.json()["total"] >= 8

    detail = client.get("/api/v1/timeline/org.privacylens.timeline.test")
    assert detail.status_code == 200
    builds = detail.json()["builds"]
    assert len(builds) == 2
    assert builds[0]["diff_from_previous"] is None
    assert builds[1]["diff_from_previous"]["added_permissions"] == ["android.permission.CAMERA"]
    assert builds[1]["diff_from_previous"]["sha256_changed"] is True

    assert client.get("/api/v1/timeline/org.missing.pkg").status_code == 404


def test_pdf_report_generation_and_headers(client: TestClient) -> None:
    items = client.get("/api/v1/analyses").json()["items"]
    photo = next(a for a in items if a["package_name"] == "com.demo.photoeditor")

    resp = client.get(f"/api/v1/reports/{photo['id']}/pdf")
    assert resp.status_code == 200
    assert resp.headers["content-type"] == "application/pdf"
    assert "privacylens-demo-com.demo.photoeditor.pdf" in resp.headers["content-disposition"]
    assert resp.headers["x-content-type-options"] == "nosniff"
    assert resp.content.startswith(b"%PDF-1.")
    assert len(resp.content) > 1500

    assert client.get("/api/v1/reports/nonexistent-id-123/pdf").status_code == 404
