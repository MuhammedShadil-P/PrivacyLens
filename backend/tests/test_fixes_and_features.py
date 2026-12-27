"""Tests for rate-limit spoof defense, per-email limits, startup recovery, guest migration, AI, and sample APK."""

from collections.abc import Generator
import io
import json
from pathlib import Path
from unittest.mock import MagicMock, patch
import zipfile

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.analyzer.worker import process_specific_job
from app.core.config import Settings, get_settings
from app.core.ownership import GUEST_COOKIE_NAME
from app.core.rate_limit import rate_limiter
from app.database.session import get_db
from app.intelligence.assistant import answer_grounded_question
from app.main import create_app
from app.models import APKFile, AnalysisJob
from app.services.analysis_service import get_analysis_detail
from app.services.inline_runner import recover_unfinished_jobs_on_startup


def _make_client(test_db_session: Session, tmp_path: Path, **overrides) -> TestClient:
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
    params.update(overrides)
    test_settings = Settings(**params)

    def override_get_db() -> Generator[Session, None, None]:
        yield test_db_session

    def override_get_settings() -> Settings:
        return test_settings

    app.dependency_overrides[get_db] = override_get_db
    app.dependency_overrides[get_settings] = override_get_settings
    return TestClient(app)


def _dummy_apk() -> bytes:
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("AndroidManifest.xml", b"placeholder")
    return buf.getvalue()


def test_spoofed_x_real_ip_cannot_bypass_login_rate_limit(
    test_db_session: Session, tmp_path: Path
) -> None:
    rate_limiter.reset()
    with _make_client(
        test_db_session,
        tmp_path,
        environment="development",
        trusted_proxy_header="",
        rate_limit_auth_per_min=2,
        rate_limit_login_per_email_per_min=50,
    ) as client:
        for i in range(2):
            resp = client.post(
                "/api/v1/auth/login",
                json={"email": f"u{i}@example.com", "password": "wrong"},
                headers={"X-Real-IP": f"203.0.113.{i + 1}"},
            )
            assert resp.status_code == 401
        blocked = client.post(
            "/api/v1/auth/login",
            json={"email": "u9@example.com", "password": "wrong"},
            headers={"X-Real-IP": "203.0.113.250"},
        )
        assert blocked.status_code == 429


def test_per_email_login_limit_blocks_distributed_attempts(
    test_db_session: Session, tmp_path: Path
) -> None:
    rate_limiter.reset()
    with _make_client(
        test_db_session,
        tmp_path,
        environment="production",
        trusted_proxy_header="x-real-ip",
        rate_limit_auth_per_min=50,
        rate_limit_login_per_email_per_min=2,
    ) as client:
        assert client.post(
            "/api/v1/auth/login",
            json={"email": "victim@example.com", "password": "bad1"},
            headers={"X-Real-IP": "198.51.100.1"},
        ).status_code == 401
        assert client.post(
            "/api/v1/auth/login",
            json={"email": "victim@example.com", "password": "bad2"},
            headers={"X-Real-IP": "198.51.100.2"},
        ).status_code == 401
        assert client.post(
            "/api/v1/auth/login",
            json={"email": "victim@example.com", "password": "bad3"},
            headers={"X-Real-IP": "198.51.100.3"},
        ).status_code == 429


def test_startup_recovery_resets_stuck_processing_jobs(test_db_session: Session) -> None:
    stuck = AnalysisJob(
        status="processing",
        progress_pct=45,
        worker_id="dead-container",
        is_demo=False,
        owner_key="user:abc",
    )
    pending = AnalysisJob(
        status="queued",
        progress_pct=0,
        is_demo=False,
        owner_key="user:def",
    )
    test_db_session.add_all([stuck, pending])
    test_db_session.commit()

    stats = recover_unfinished_jobs_on_startup(test_db_session, enqueue=False)
    assert stats["reset_processing"] == 1

    test_db_session.refresh(stuck)
    assert stuck.status == "queued"
    assert stuck.progress_pct == 0
    assert stuck.worker_id is None


def test_guest_uploads_and_settings_migrate_to_user_on_register(
    test_db_session: Session, tmp_path: Path
) -> None:
    with _make_client(test_db_session, tmp_path, auto_analyze_on_upload=True) as client:
        up = client.post(
            "/api/v1/uploads",
            files={"file": ("guest.apk", _dummy_apk(), "application/vnd.android.package-archive")},
        )
        assert up.status_code == 201
        assert GUEST_COOKIE_NAME in client.cookies
        client.patch("/api/v1/settings", json={"theme_mode": "dark"})

        reg = client.post(
            "/api/v1/auth/register",
            json={"email": "migrated@example.com", "display_name": "Migrated", "password": "Password123!"},
        )
        assert reg.status_code == 201
        assert reg.json()["migrated_guest_records"] >= 2

        # Reports remain visible after registration!
        assert client.get("/api/v1/uploads").json()["total"] == 1
        assert client.get("/api/v1/analyses?include_demo=false").json()["total"] == 1
        assert client.get("/api/v1/settings").json()["theme_mode"] == "dark"


def test_real_ai_answer_sends_only_report_data_and_falls_back(test_db_session: Session) -> None:
    demo = test_db_session.query(AnalysisJob).filter_by(is_demo=True).first()
    detail = get_analysis_detail(test_db_session, demo.id)
    settings_with_key = Settings(ai_api_key="sk-test-key", ai_model="gpt-4o-mini")

    fake_resp = MagicMock()
    fake_resp.read.return_value = json.dumps(
        {"choices": [{"message": {"content": "Grounded AI explanation."}}]}
    ).encode("utf-8")
    fake_resp.__enter__.return_value = fake_resp

    with patch("app.intelligence.assistant.urllib.request.urlopen", return_value=fake_resp) as mock_open:
        live = answer_grounded_question(detail, "Why these permissions?", settings=settings_with_key)
        assert live["mode"] == "ai_live"
        assert live["answer"] == "Grounded AI explanation."
        sent_req = mock_open.call_args.args[0]
        sent_body = sent_req.data.decode("utf-8")
        assert "password" not in sent_body.lower()
        assert "cookie" not in sent_body.lower()

    with patch("app.intelligence.assistant.urllib.request.urlopen", side_effect=OSError("down")):
        fb = answer_grounded_question(detail, "Why these permissions?", settings=settings_with_key)
        assert fb["mode"] == "grounded_fallback"


def test_sample_apk_endpoint_runs_real_pipeline(
    test_db_session: Session, tmp_path: Path, monkeypatch
) -> None:
    monkeypatch.setenv("AUTO_DELETE_APK_AFTER_ANALYSIS", "true")
    with _make_client(test_db_session, tmp_path, auto_analyze_on_upload=True) as client:
        sample = client.post("/api/v1/uploads/sample")
        assert sample.status_code == 201
        data = sample.json()
        assert data["original_filename"] == "PrivacyLensSampleDemo.apk"
        job_id = data["analysis_job_id"]

        status = process_specific_job(
            db=test_db_session,
            analysis_job_id=job_id,
            worker_id="sample-test",
            timeout_seconds=30,
            max_upload_mb=5,
            max_mem_mb=512,
            upload_dir_override=tmp_path / "uploads",
        )
        assert status in ("completed", "partial")
        detail = client.get(f"/api/v1/analyses/{job_id}").json()
        assert detail["apk_binary_deleted"] is True
        assert detail["total_permissions"] == 3
        apk = test_db_session.get(APKFile, data["id"])
        assert apk.binary_deleted is True
