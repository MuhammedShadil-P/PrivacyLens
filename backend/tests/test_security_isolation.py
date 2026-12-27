"""Security, ownership isolation, per-user settings, rate-limit, and inline health tests."""

from collections.abc import Generator
import io
from pathlib import Path
from types import SimpleNamespace
import zipfile

from fastapi.testclient import TestClient
import pytest
from sqlalchemy.orm import Session

from app.core.config import Settings, get_settings
from app.core.rate_limit import extract_client_ip
from app.database.session import get_db
from app.main import create_app
from app.services.inline_runner import (
    ensure_inline_worker_started,
    is_inline_worker_running,
    stop_inline_worker,
)


def _make_client(test_db_session: Session, tmp_path: Path, **setting_overrides) -> TestClient:
    app = create_app()
    params = dict(
        environment="test",
        database_url="sqlite:///:memory:",
        upload_dir=str(tmp_path / "uploads"),
        max_upload_size_mb=1,
        demo_mode_enabled=True,
        queue_backend="db",
        auto_analyze_on_upload=False,
    )
    params.update(setting_overrides)
    test_settings = Settings(**params)

    def override_get_db() -> Generator[Session, None, None]:
        yield test_db_session

    def override_get_settings() -> Settings:
        return test_settings

    app.dependency_overrides[get_db] = override_get_db
    app.dependency_overrides[get_settings] = override_get_settings
    return TestClient(app)


def _build_minimal_zip_apk() -> bytes:
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("AndroidManifest.xml", b"placeholder")
        zf.writestr("META-INF/MANIFEST.MF", b"Manifest-Version: 1.0\r\n")
    return buf.getvalue()


def test_health_honestly_reports_unavailable_in_db_mode(client: TestClient) -> None:
    resp = client.get("/api/v1/health")
    assert resp.status_code == 200
    data = resp.json()
    assert data["analysis_engine_available"] is False
    assert "phase" not in data["analysis_engine_note"].lower()
    assert data["database"]["status"] == "connected"


def test_settings_isolated_per_guest_and_user(test_db_session: Session, tmp_path: Path) -> None:
    with (
        _make_client(test_db_session, tmp_path) as guest_a,
        _make_client(test_db_session, tmp_path) as guest_b,
        _make_client(test_db_session, tmp_path) as user_a,
    ):
        # Register User A
        reg = user_a.post(
            "/api/v1/auth/register",
            json={
                "email": "usera@example.com",
                "display_name": "User A",
                "password": "StrongPassword123!",
            },
        )
        assert reg.status_code == 201

        # Guest A sets dark theme
        p_a = guest_a.patch("/api/v1/settings", json={"theme_mode": "dark"})
        assert p_a.status_code == 200
        assert p_a.json()["theme_mode"] == "dark"
        assert p_a.json()["analysis_engine_status"] == "unavailable"
        assert "phase" not in p_a.json()["analysis_engine_message"].lower()

        # Guest B still sees system default
        g_b = guest_b.get("/api/v1/settings")
        assert g_b.status_code == 200
        assert g_b.json()["theme_mode"] == "system"

        # User A sets advanced mode; Guest A stays simple
        p_u = user_a.patch("/api/v1/settings", json={"experience_mode": "advanced"})
        assert p_u.status_code == 200
        assert p_u.json()["experience_mode"] == "advanced"

        assert guest_a.get("/api/v1/settings").json()["experience_mode"] == "simple"


def test_upload_and_analysis_ownership_isolation(test_db_session: Session, tmp_path: Path) -> None:
    apk_bytes = _build_minimal_zip_apk()
    with (
        _make_client(test_db_session, tmp_path) as guest_a,
        _make_client(test_db_session, tmp_path) as guest_b,
    ):
        up = guest_a.post(
            "/api/v1/uploads",
            files={"file": ("sample.apk", apk_bytes, "application/vnd.android.package-archive")},
        )
        assert up.status_code == 201
        upload_data = up.json()
        upload_id = upload_data["id"]
        job_id = upload_data["analysis_job_id"]
        assert upload_data["analysis_status"] == "awaiting_start"

        # Guest A sees own upload & analysis
        assert guest_a.get("/api/v1/uploads").json()["total"] == 1
        assert guest_a.get("/api/v1/analyses?include_demo=false").json()["total"] == 1

        # Guest B cannot list Guest A's upload or analysis
        assert guest_b.get("/api/v1/uploads").json()["total"] == 0
        assert guest_b.get("/api/v1/analyses?include_demo=false").json()["total"] == 0

        # Guest B is denied on every read/write route for Guest A's job/upload
        for path in (
            f"/api/v1/analyses/{job_id}",
            f"/api/v1/analyses/{job_id}/status",
            f"/api/v1/analyses/{job_id}/permissions",
            f"/api/v1/analyses/{job_id}/metadata",
            f"/api/v1/analyses/{job_id}/intelligence",
            f"/api/v1/analyses/{job_id}/dex",
            f"/api/v1/analyses/{job_id}/sdks",
            f"/api/v1/analyses/{job_id}/identity",
            f"/api/v1/reports/{job_id}/pdf",
        ):
            assert guest_b.get(path).status_code == 403, f"Expected 403 on {path}"

        assert guest_b.post("/api/v1/analyses", json={"apk_file_id": upload_id}).status_code == 403
        assert guest_b.post(f"/api/v1/analyses/{job_id}/retry").status_code == 403
        assert (
            guest_b.post(
                "/api/v1/assistant/ask",
                json={"analysis_id": job_id, "question": "What permissions?"},
            ).status_code
            == 403
        )
        assert guest_b.delete(f"/api/v1/analyses/{job_id}").status_code == 403
        assert guest_b.delete(f"/api/v1/uploads/{upload_id}").status_code == 403

        # Guest A can start/retry own awaiting_start job, then delete analysis & upload
        start_resp = guest_a.post(f"/api/v1/analyses/{job_id}/retry")
        assert start_resp.status_code == 202
        assert start_resp.json()["status"] == "queued"

        assert guest_a.delete(f"/api/v1/analyses/{job_id}").status_code == 204
        assert guest_a.delete(f"/api/v1/uploads/{upload_id}").status_code == 204
        assert guest_a.get("/api/v1/uploads").json()["total"] == 0


def test_comparison_ownership_isolation(test_db_session: Session, tmp_path: Path) -> None:
    apk_bytes = _build_minimal_zip_apk()
    with (
        _make_client(test_db_session, tmp_path) as guest_a,
        _make_client(test_db_session, tmp_path) as guest_b,
    ):
        demo_ids = [a["id"] for a in guest_a.get("/api/v1/analyses?include_demo=true").json()["items"] if a["is_demo"]]
        assert len(demo_ids) >= 2

        created = guest_a.post(
            "/api/v1/comparisons",
            json={"analysis_a_id": demo_ids[0], "analysis_b_id": demo_ids[1], "label": "Private Diff"},
        )
        assert created.status_code == 201
        comp_id = created.json()["id"]

        assert guest_a.get("/api/v1/comparisons").json()["total"] == 1
        assert guest_b.get("/api/v1/comparisons").json()["total"] == 0
        assert guest_b.get(f"/api/v1/comparisons/{comp_id}").status_code == 403
        assert guest_b.delete(f"/api/v1/comparisons/{comp_id}").status_code == 403

        # Private analysis cannot be compared by Guest B
        up = guest_a.post(
            "/api/v1/uploads",
            files={"file": ("private.apk", apk_bytes, "application/vnd.android.package-archive")},
        )
        priv_job_id = up.json()["analysis_job_id"]
        assert (
            guest_b.post(
                "/api/v1/comparisons",
                json={"analysis_a_id": priv_job_id, "analysis_b_id": demo_ids[0]},
            ).status_code
            == 403
        )

        # Guest A can delete own comparison
        assert guest_a.delete(f"/api/v1/comparisons/{comp_id}").status_code == 204


def test_identity_reference_isolation(test_db_session: Session, tmp_path: Path) -> None:
    with (
        _make_client(test_db_session, tmp_path) as guest_a,
        _make_client(test_db_session, tmp_path) as guest_b,
    ):
        demo_refs = [r for r in guest_a.get("/api/v1/identity/references").json()["items"] if r["is_demo"]]
        assert len(demo_refs) >= 1

        # DEMO refs cannot be deleted
        assert guest_a.delete(f"/api/v1/identity/references/{demo_refs[0]['id']}").status_code == 403

        # Guest A creates a private reference
        create_resp = guest_a.post(
            "/api/v1/identity/references",
            json={
                "package_name": "com.secret.wallet",
                "display_name": "Secret Wallet",
                "expected_cert_sha256": "a" * 64,
            },
        )
        assert create_resp.status_code == 201
        ref_id = create_resp.json()["id"]

        # Guest B does not see it, cannot target it, and cannot auto-match it
        b_refs = [r["id"] for r in guest_b.get("/api/v1/identity/references").json()["items"]]
        assert ref_id not in b_refs
        assert (
            guest_b.post(
                "/api/v1/identity/compare",
                json={"reference_id": ref_id, "target_name": "Secret Wallet", "target_package": "com.secret.wallet"},
            ).status_code
            == 403
        )
        auto_b = guest_b.post(
            "/api/v1/identity/compare",
            json={"target_name": "Secret Wallet", "target_package": "com.secret.wallet"},
        )
        assert auto_b.status_code == 200
        matched_ids = [m.get("reference_id") for m in auto_b.json()["result"]["comparisons"]]
        assert ref_id not in matched_ids
        assert guest_b.delete(f"/api/v1/identity/references/{ref_id}").status_code == 403

        # Guest A can delete their own ref
        assert guest_a.delete(f"/api/v1/identity/references/{ref_id}").status_code == 204


def test_extract_client_ip_prefers_proxy_headers() -> None:
    # Without trust_proxy / trusted_proxy_header, spoofed headers are IGNORED
    req_spoof = SimpleNamespace(
        headers={"x-real-ip": "203.0.113.99", "x-forwarded-for": "198.51.100.1"},
        client=SimpleNamespace(host="10.0.0.2"),
    )
    assert extract_client_ip(req_spoof) == "10.0.0.2"

    # Explicit trusted_proxy_header trusts ONLY that header
    req_cf = SimpleNamespace(
        headers={"cf-connecting-ip": "203.0.113.10", "x-real-ip": "198.51.100.1"},
        client=SimpleNamespace(host="10.0.0.2"),
    )
    assert extract_client_ip(req_cf, trusted_proxy_header="cf-connecting-ip") == "203.0.113.10"

    # X-Forwarded-For uses RIGHTMOST valid IP (edge-appended, not client-prepended spoof)
    req_xff = SimpleNamespace(
        headers={"x-forwarded-for": "203.0.113.55, not-an-ip, 198.51.100.7"},
        client=SimpleNamespace(host="10.0.0.2"),
    )
    assert extract_client_ip(req_xff, trust_proxy=True) == "198.51.100.7"

    req_direct = SimpleNamespace(headers={}, client=SimpleNamespace(host="192.0.2.5"))
    assert extract_client_ip(req_direct) == "192.0.2.5"


def test_rate_limits_enforced_on_new_endpoints(test_db_session: Session, tmp_path: Path) -> None:
    headers = {"X-Real-IP": "198.51.100.250"}
    with _make_client(
        test_db_session,
        tmp_path,
        environment="production",
        trusted_proxy_header="x-real-ip",
        rate_limit_comparisons_per_min=1,
        rate_limit_pdf_per_min=1,
        rate_limit_identity_per_min=1,
        rate_limit_analyses_per_min=1,
    ) as limited:
        demo_ids = [a["id"] for a in limited.get("/api/v1/analyses", headers=headers).json()["items"] if a["is_demo"]]
        # Comparison limit
        assert limited.post("/api/v1/comparisons", json={"analysis_a_id": demo_ids[0], "analysis_b_id": demo_ids[1]}, headers=headers).status_code == 201
        assert limited.post("/api/v1/comparisons", json={"analysis_a_id": demo_ids[0], "analysis_b_id": demo_ids[1]}, headers=headers).status_code == 429

        # PDF limit
        assert limited.get(f"/api/v1/reports/{demo_ids[0]}/pdf", headers=headers).status_code == 200
        assert limited.get(f"/api/v1/reports/{demo_ids[0]}/pdf", headers=headers).status_code == 429

        # Identity limit
        assert limited.post("/api/v1/identity/compare", json={"target_name": "Test App"}, headers=headers).status_code == 200
        assert limited.post("/api/v1/identity/compare", json={"target_name": "Test App"}, headers=headers).status_code == 429

        # Analysis start limit (returns 400/404 on nonexistent first, then 429 on 2nd call)
        assert limited.post("/api/v1/analyses", json={"apk_file_id": "nonexistent-id-1234"}, headers=headers).status_code in (400, 404)
        assert limited.post("/api/v1/analyses", json={"apk_file_id": "nonexistent-id-1234"}, headers=headers).status_code == 429


def test_inline_runner_health_check(test_db_session: Session, tmp_path: Path) -> None:
    ensure_inline_worker_started()
    try:
        assert is_inline_worker_running() is True
        with _make_client(test_db_session, tmp_path, queue_backend="inline") as inline_client:
            resp = inline_client.get("/api/v1/health")
            assert resp.status_code == 200
            assert resp.json()["analysis_engine_available"] is True
    finally:
        stop_inline_worker()
