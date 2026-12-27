"""Focused security audit tests: CSRF, cookie flags, worker isolation, and catalog/identity isolation."""

from collections.abc import Generator
import io
from pathlib import Path
import zipfile

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.analyzer.worker import (
    _build_sandbox_env,
    persist_analysis_payload,
    run_isolated_subprocess,
)
from app.core.config import Settings, get_settings
from app.core.ownership import GUEST_COOKIE_NAME, _hash_guest_token
from app.database.session import get_db
from app.main import create_app
from app.models import APKFile, AnalysisJob, Application, IdentityReference


def _make_client(test_db_session: Session, tmp_path: Path, **overrides) -> TestClient:
    app = create_app()
    params = dict(
        environment="test",
        database_url="sqlite:///:memory:",
        upload_dir=str(tmp_path / "uploads"),
        max_upload_size_mb=1,
        demo_mode_enabled=True,
        queue_backend="db",
        cookie_secure=True,
        cors_origins="https://privacy-lens-pi.vercel.app",
        enable_live_play_search=False,
    )
    params.update(overrides)
    test_settings = Settings(**params)

    def override_get_db() -> Generator[Session, None, None]:
        yield test_db_session

    def override_get_settings() -> Settings:
        return test_settings

    app.dependency_overrides[get_db] = override_get_db
    app.dependency_overrides[get_settings] = override_get_settings
    return TestClient(app)


def test_csrf_blocks_untrusted_origin_referer_and_cross_site(
    test_db_session: Session, tmp_path: Path
) -> None:
    with _make_client(test_db_session, tmp_path) as client:
        # Cross-origin Origin rejected on mutating API routes
        bad_origin = client.post(
            "/api/v1/auth/logout",
            headers={"Origin": "https://evil.example"},
        )
        assert bad_origin.status_code == 403
        assert bad_origin.json()["error"] == "csrf_origin_rejected"

        # Untrusted Referer rejected when Origin absent
        bad_ref = client.post(
            "/api/v1/auth/logout",
            headers={"Referer": "https://evil.example/attack"},
        )
        assert bad_ref.status_code == 403

        # Sec-Fetch-Site: cross-site rejected
        bad_fetch = client.post(
            "/api/v1/auth/logout",
            headers={"Sec-Fetch-Site": "cross-site"},
        )
        assert bad_fetch.status_code == 403

        # Allowed Vercel origin passes CSRF guard
        good_origin = client.post(
            "/api/v1/auth/logout",
            headers={"Origin": "https://privacy-lens-pi.vercel.app"},
        )
        assert good_origin.status_code == 200

        # Safe GET requests are never blocked by CSRF guard
        assert (
            client.get(
                "/api/v1/health",
                headers={"Origin": "https://evil.example"},
            ).status_code
            == 200
        )


def test_session_and_guest_cookies_cleared_with_secure_flag_on_logout(
    test_db_session: Session, tmp_path: Path
) -> None:
    with _make_client(test_db_session, tmp_path, cookie_secure=True) as client:
        reg = client.post(
            "/api/v1/auth/register",
            json={"email": "sec@example.com", "display_name": "Sec", "password": "StrongPassword1!"},
            headers={"Origin": "https://privacy-lens-pi.vercel.app"},
        )
        assert reg.status_code == 201
        set_cookie_hdr = reg.headers.get("set-cookie", "").lower()
        assert "httponly" in set_cookie_hdr
        assert "samesite=lax" in set_cookie_hdr
        assert "secure" in set_cookie_hdr

        out = client.post(
            "/api/v1/auth/logout",
            headers={"Origin": "https://privacy-lens-pi.vercel.app"},
        )
        assert out.status_code == 200
        del_cookies = " ; ".join(out.headers.get_list("set-cookie")).lower()
        assert "plens_session=" in del_cookies
        assert "plens_guest=" in del_cookies
        assert "secure" in del_cookies


def test_worker_identity_matching_never_leaks_other_users_private_refs(
    test_db_session: Session, tmp_path: Path
) -> None:
    # Add a private identity reference owned by User A
    test_db_session.add(
        IdentityReference(
            package_name="com.alice.secretbank",
            display_name="Alice Secret Bank",
            expected_cert_sha256="a" * 64,
            distribution_source="user_submitted",
            verification_status="unverified",
            owner_key="user:alice-id",
            is_demo=False,
        )
    )
    apk = APKFile(
        original_filename="bob.apk",
        stored_filename="bob.apk",
        storage_path=str(tmp_path / "bob.apk"),
        file_size_bytes=123,
        sha256_hash="b" * 64,
        owner_key="user:bob-id",
        is_demo=False,
    )
    test_db_session.add(apk)
    test_db_session.flush()
    job = AnalysisJob(
        apk_file_id=apk.id,
        status="processing",
        owner_key="user:bob-id",
        is_demo=False,
    )
    test_db_session.add(job)
    test_db_session.commit()

    payload = {
        "engine_version": "test",
        "overall_status": "completed",
        "manifest_present": True,
        "package_name": "com.alice.secretbank",
        "app_label": "Alice Secret Bank",
        "permissions": [],
        "components": [],
        "signing": {"status": "unavailable", "certificates": []},
        "fingerprint": {"sha256_hash": "b" * 64, "file_size_bytes": 123},
        "dex": {"status": "unavailable", "dex_count": 0, "package_prefixes": [], "code_evidence": []},
    }
    persist_analysis_payload(test_db_session, job, apk, payload, duration_ms=10)

    assert job.result is not None
    assert "com.alice.secretbank" not in (job.result.identity_json or "") or "Alice Secret Bank" not in str(
        [c.get("reference_name") for c in __import__("json").loads(job.result.identity_json)["comparisons"]]
    )


def test_public_apps_catalog_never_exposes_private_user_upload_apps(
    test_db_session: Session, tmp_path: Path
) -> None:
    priv_app = Application(
        package_name="com.private.internaltool",
        name="Private Internal Tool",
        developer_name="Internal",
        category="Tools",
        is_demo=False,
        data_origin="USER_UPLOAD",
    )
    test_db_session.add(priv_app)
    test_db_session.commit()

    with _make_client(test_db_session, tmp_path) as client:
        listed = client.get("/api/v1/apps?include_demo=true&q=internaltool")
        assert listed.status_code == 200
        assert listed.json()["total"] == 0
        assert client.get(f"/api/v1/apps/{priv_app.id}").status_code == 404
        play = client.post(
            "/api/v1/apps/play-url-inspect",
            json={"url": "https://play.google.com/store/apps/details?id=com.private.internaltool"},
        )
        assert play.status_code == 200
        assert play.json()["matched_application"] is None


def test_worker_sandbox_env_and_invalid_path_rejection(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.setenv("DATABASE_URL", "postgresql://secret:pw@db/prod")
    monkeypatch.setenv("AI_API_KEY", "sk-super-secret")
    env = _build_sandbox_env(max_upload_mb=25, max_mem_mb=380, timeout_seconds=60, tmp_dir=str(tmp_path))
    assert "DATABASE_URL" not in env
    assert "AI_API_KEY" not in env
    assert env["TMPDIR"] == str(tmp_path)

    missing_out = run_isolated_subprocess(tmp_path / "does_not_exist.apk", timeout_seconds=5)
    assert missing_out["overall_status"] == "failed"
    assert missing_out["error_code"] == "invalid_apk_path"
