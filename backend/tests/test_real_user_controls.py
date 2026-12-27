"""End-to-end tests for login -> upload -> auto-delete APK -> report -> isolation & account controls."""

from collections.abc import Generator
from datetime import datetime, timedelta, timezone
import io
from pathlib import Path
import secrets
import zipfile

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.analyzer.worker import process_specific_job
from app.core.auth import hash_session_token
from app.core.config import Settings, get_settings
from app.database.session import get_db
from app.main import create_app
from app.models import (
    APKFile,
    AnalysisJob,
    Comparison,
    IdentityReference,
    PasswordResetToken,
    User,
    UserPreference,
    Watchlist,
)


def _make_client(test_db_session: Session, tmp_path: Path, **overrides) -> TestClient:
    app = create_app()
    params = dict(
        environment="test",
        database_url="sqlite:///:memory:",
        upload_dir=str(tmp_path / "uploads"),
        max_upload_size_mb=1,
        demo_mode_enabled=True,
        queue_backend="db",
        auto_analyze_on_upload=True,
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


def _build_synthetic_apk() -> bytes:
    manifest = (
        '<manifest xmlns:android="http://schemas.android.com/apk/res/android" '
        'package="com.test.autodelete" android:versionCode="1" android:versionName="1.0.0">'
        '<uses-sdk android:minSdkVersion="24" android:targetSdkVersion="34" />'
        '<uses-permission android:name="android.permission.INTERNET" />'
        '<application android:label="AutoDelete Test App" />'
        "</manifest>"
    )
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("AndroidManifest.xml", manifest.encode("utf-8"))
        zf.writestr("META-INF/MANIFEST.MF", b"Manifest-Version: 1.0\r\n")
    return buf.getvalue()


def test_login_upload_to_report_autodeletes_apk_and_blocks_other_user(
    test_db_session: Session,
    tmp_path: Path,
    monkeypatch,
) -> None:
    monkeypatch.setenv("AUTO_DELETE_APK_AFTER_ANALYSIS", "true")
    with (
        _make_client(test_db_session, tmp_path) as user_a,
        _make_client(test_db_session, tmp_path) as user_b,
    ):
        assert (
            user_a.post(
                "/api/v1/auth/register",
                json={"email": "alice@example.com", "display_name": "Alice", "password": "Password123!"},
            ).status_code
            == 201
        )
        assert (
            user_b.post(
                "/api/v1/auth/register",
                json={"email": "bob@example.com", "display_name": "Bob", "password": "Password456!"},
            ).status_code
            == 201
        )

        # Alice uploads synthetic APK
        up = user_a.post(
            "/api/v1/uploads",
            files={"file": ("alice.apk", _build_synthetic_apk(), "application/vnd.android.package-archive")},
        )
        assert up.status_code == 201
        upload_id = up.json()["id"]
        job_id = up.json()["analysis_job_id"]

        apk_rec = test_db_session.get(APKFile, upload_id)
        assert apk_rec is not None
        apk_disk_path = Path(apk_rec.storage_path)
        assert apk_disk_path.exists()

        # Run isolated analysis worker synchronously
        status = process_specific_job(
            db=test_db_session,
            analysis_job_id=job_id,
            worker_id="test-worker",
            timeout_seconds=30,
            max_upload_mb=5,
            max_mem_mb=512,
            upload_dir_override=tmp_path / "uploads",
        )
        assert status in ("completed", "partial")

        # Raw APK binary was automatically deleted, report & SHA-256 preserved
        test_db_session.refresh(apk_rec)
        assert apk_rec.binary_deleted is True
        assert not apk_disk_path.exists()

        detail_a = user_a.get(f"/api/v1/analyses/{job_id}")
        assert detail_a.status_code == 200
        assert detail_a.json()["apk_binary_deleted"] is True
        assert detail_a.json()["sha256_hash"] == apk_rec.sha256_hash

        # Re-run returns 410 Gone because raw APK was removed
        assert user_a.post(f"/api/v1/analyses/{job_id}/retry").status_code == 410

        # Bob is blocked from Alice's upload, report, PDF, and delete
        assert user_b.get("/api/v1/uploads").json()["total"] == 0
        assert user_b.get("/api/v1/analyses?include_demo=false").json()["total"] == 0
        assert user_b.get(f"/api/v1/analyses/{job_id}").status_code == 403
        assert user_b.get(f"/api/v1/reports/{job_id}/pdf").status_code == 403
        assert user_b.delete(f"/api/v1/analyses/{job_id}").status_code == 403
        assert user_b.delete(f"/api/v1/uploads/{upload_id}").status_code == 403

        # Alice can delete her upload and report cleanly even after auto-deletion
        assert user_a.delete(f"/api/v1/uploads/{upload_id}").status_code == 204
        assert user_a.get("/api/v1/uploads").json()["total"] == 0


def test_password_change_revokes_other_sessions(test_db_session: Session, tmp_path: Path) -> None:
    with (
        _make_client(test_db_session, tmp_path) as c1,
        _make_client(test_db_session, tmp_path) as c2,
    ):
        assert (
            c1.post(
                "/api/v1/auth/register",
                json={"email": "owner@example.com", "display_name": "Owner", "password": "OldPassword1!"},
            ).status_code
            == 201
        )
        assert (
            c2.post(
                "/api/v1/auth/login",
                json={"email": "owner@example.com", "password": "OldPassword1!"},
            ).status_code
            == 200
        )

        assert (
            c1.post(
                "/api/v1/auth/password/change",
                json={"current_password": "OldPassword1!", "new_password": "NewPassword2!"},
            ).status_code
            == 200
        )
        assert c1.get("/api/v1/auth/me").json()["authenticated"] is True
        assert c2.get("/api/v1/auth/me").json()["authenticated"] is False


def test_password_reset_request_and_confirm(test_db_session: Session, tmp_path: Path) -> None:
    with _make_client(test_db_session, tmp_path) as client:
        reg = client.post(
            "/api/v1/auth/register",
            json={"email": "reset@example.com", "display_name": "Reset User", "password": "InitialPass1!"},
        )
        assert reg.status_code == 201
        user_id = reg.json()["user"]["id"]

        # Without Resend configured, capabilities report false and reset-request returns 503
        assert client.get("/api/v1/auth/capabilities").json()["password_reset_enabled"] is False
        assert (
            client.post("/api/v1/auth/password/reset-request", json={"email": "reset@example.com"}).status_code
            == 503
        )

        # With Resend configured, generic response does not leak existence and never returns token
        from unittest.mock import patch

        with (
            _make_client(
                test_db_session,
                tmp_path,
                resend_api_key="re_test_key",
                email_from="PrivacyLens <no-reply@example.com>",
            ) as mail_client,
            patch("app.api.v1.endpoints.auth.send_password_reset_email", return_value=True) as mock_send,
        ):
            assert mail_client.get("/api/v1/auth/capabilities").json()["password_reset_enabled"] is True
            r_known = mail_client.post("/api/v1/auth/password/reset-request", json={"email": "reset@example.com"})
            r_unknown = mail_client.post("/api/v1/auth/password/reset-request", json={"email": "missing@example.com"})
            assert r_known.status_code == 200 and r_unknown.status_code == 200
            assert r_known.json()["message"] == r_unknown.json()["message"]
            assert "token" not in r_known.json()
            assert mock_send.call_count == 1

        # Expired token is rejected
        expired_raw = secrets.token_urlsafe(24)
        test_db_session.add(
            PasswordResetToken(
                user_id=user_id,
                token_hash=hash_session_token(expired_raw),
                expires_at=datetime.now(timezone.utc) - timedelta(minutes=5),
                used=False,
            )
        )
        # Valid single-use token
        valid_raw = secrets.token_urlsafe(24)
        test_db_session.add(
            PasswordResetToken(
                user_id=user_id,
                token_hash=hash_session_token(valid_raw),
                expires_at=datetime.now(timezone.utc) + timedelta(minutes=20),
                used=False,
            )
        )
        test_db_session.commit()

        assert (
            client.post(
                "/api/v1/auth/password/reset-confirm",
                json={"token": expired_raw, "new_password": "ResetPassword9!"},
            ).status_code
            == 400
        )

        assert (
            client.post(
                "/api/v1/auth/password/reset-confirm",
                json={"token": valid_raw, "new_password": "ResetPassword9!"},
            ).status_code
            == 200
        )
        # Token cannot be reused
        assert (
            client.post(
                "/api/v1/auth/password/reset-confirm",
                json={"token": valid_raw, "new_password": "AnotherPassword9!"},
            ).status_code
            == 400
        )
        # Old password fails, new password succeeds
        assert client.post("/api/v1/auth/login", json={"email": "reset@example.com", "password": "InitialPass1!"}).status_code == 401
        assert client.post("/api/v1/auth/login", json={"email": "reset@example.com", "password": "ResetPassword9!"}).status_code == 200


def test_account_deletion_removes_all_owned_data_and_apk_files(
    test_db_session: Session, tmp_path: Path
) -> None:
    with _make_client(test_db_session, tmp_path, auto_analyze_on_upload=False) as client:
        reg = client.post(
            "/api/v1/auth/register",
            json={"email": "bye@example.com", "display_name": "Bye", "password": "DeleteMe123!"},
        )
        user_id = reg.json()["user"]["id"]
        owner_key = f"user:{user_id}"

        up = client.post(
            "/api/v1/uploads",
            files={"file": ("bye.apk", _build_synthetic_apk(), "application/vnd.android.package-archive")},
        )
        apk_rec = test_db_session.get(APKFile, up.json()["id"])
        disk_path = Path(apk_rec.storage_path)
        assert disk_path.exists()

        demo_ids = [a["id"] for a in client.get("/api/v1/analyses").json()["items"] if a["is_demo"]]
        client.post("/api/v1/comparisons", json={"analysis_a_id": demo_ids[0], "analysis_b_id": demo_ids[1]})
        client.patch("/api/v1/settings", json={"theme_mode": "dark"})
        client.post(
            "/api/v1/identity/references",
            json={"package_name": "com.bye.app", "display_name": "Bye App"},
        )

        # Wrong password rejected
        assert client.request("DELETE", "/api/v1/auth/account", json={"password": "WrongPassword!"}).status_code == 400

        # Correct password deletes everything
        del_resp = client.request("DELETE", "/api/v1/auth/account", json={"password": "DeleteMe123!"})
        assert del_resp.status_code == 200
        assert not disk_path.exists()

        assert test_db_session.get(User, user_id) is None
        assert test_db_session.query(APKFile).filter_by(owner_key=owner_key).count() == 0
        assert test_db_session.query(AnalysisJob).filter_by(owner_key=owner_key).count() == 0
        assert test_db_session.query(Comparison).filter_by(owner_key=owner_key).count() == 0
        assert test_db_session.query(IdentityReference).filter_by(owner_key=owner_key).count() == 0
        assert test_db_session.query(UserPreference).filter_by(owner_key=owner_key).count() == 0
        assert test_db_session.query(Watchlist).filter_by(user_id=user_id).count() == 0
        assert client.get("/api/v1/auth/me").json()["authenticated"] is False
