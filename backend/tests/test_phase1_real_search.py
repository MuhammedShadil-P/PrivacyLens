"""Phase 1 tests: real app search (Google Play + F-Droid), caching, mapping, and honesty rules."""

from collections.abc import Generator
from datetime import datetime, timedelta, timezone
import json
from pathlib import Path
from unittest.mock import patch

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.core.config import Settings, get_settings
from app.database.session import get_db
from app.main import create_app
from app.models import Application, SearchCache, VersionHistory
from app.providers.fdroid import parse_trimmed_fdroid_index
from app.providers.google_play import search_google_play
from app.providers.permission_mapper import map_play_permissions_dict
from scripts.import_fdroid_catalog import upsert_fdroid_apps


def _make_client(test_db_session: Session, tmp_path: Path, **overrides) -> TestClient:
    app = create_app()
    params = dict(
        environment="test",
        database_url="sqlite:///:memory:",
        upload_dir=str(tmp_path / "uploads"),
        max_upload_size_mb=1,
        demo_mode_enabled=True,
        queue_backend="db",
        enable_live_play_search=True,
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


def test_permission_mapper_keeps_original_text_and_marks_unmapped() -> None:
    raw = {
        "Location": ["precise location (GPS and network-based)", "custom vendor location hook"],
        "Camera": ["take pictures and videos"],
    }
    mapped = map_play_permissions_dict(raw)
    assert len(mapped) == 3

    fine = next(m for m in mapped if m.permission_name == "android.permission.ACCESS_FINE_LOCATION")
    assert fine.is_mapped is True
    assert fine.extraction_status == "mapped_disclosure"
    assert "precise location" in fine.original_text

    unmapped = next(m for m in mapped if not m.is_mapped)
    assert unmapped.permission_name.startswith("play.disclosure.")
    assert unmapped.extraction_status == "unmapped_disclosure"
    assert unmapped.original_text == "custom vendor location hook"


def test_google_play_search_skips_missing_appid_and_handles_failure() -> None:
    fake_rows = [
        {"title": "Missing ID App", "developer": "NoId"},
        {"appId": "", "title": "Empty ID App"},
        {"appId": "org.thoughtcrime.securesms", "title": "Signal Private Messenger", "developer": "Signal Foundation", "genre": "Communication"},
    ]
    with patch("app.providers.google_play._import_scraper") as mock_imp:
        mock_imp.return_value.search.return_value = fake_rows
        items, warning = search_google_play("signal")
        assert warning is None
        assert len(items) == 1
        assert items[0]["package_name"] == "org.thoughtcrime.securesms"
        assert items[0]["evidence_level"] == "play_store_disclosure"

    with patch("app.providers.google_play._import_scraper") as mock_imp:
        mock_imp.return_value.search.side_effect = RuntimeError("rate limited")
        items, warning = search_google_play("signal")
        assert items == []
        assert warning is not None


def test_search_caches_google_play_for_7_days_and_hides_demo_by_default(
    test_db_session: Session, tmp_path: Path
) -> None:
    fake_play = [
        {
            "package_name": "org.mozilla.firefox",
            "name": "Firefox Browser",
            "developer_name": "Mozilla",
            "category": "Communication",
            "description": "Fast private browser",
            "icon_url": "https://example.com/icon.png",
            "play_store_url": "https://play.google.com/store/apps/details?id=org.mozilla.firefox",
            "source_provider": "google_play",
            "evidence_level": "play_store_disclosure",
        }
    ]
    with (
        _make_client(test_db_session, tmp_path) as client,
        patch("app.services.app_service.search_google_play", return_value=(fake_play, None)) as mock_search,
    ):
        # 1st call fetches live Play and writes 7-day cache
        r1 = client.get("/api/v1/apps", params={"q": "firefox"})
        assert r1.status_code == 200
        body1 = r1.json()
        assert body1["include_demo"] is False
        assert body1["total"] == 1
        assert body1["items"][0]["package_name"] == "org.mozilla.firefox"
        assert mock_search.call_count == 1

        # 2nd call hits PostgreSQL SearchCache — zero external calls
        r2 = client.get("/api/v1/apps", params={"q": "firefox"})
        assert r2.status_code == 200
        assert r2.json()["total"] == 1
        assert mock_search.call_count == 1

        # Verify cache row expires ~7 days out
        cache_row = test_db_session.query(SearchCache).filter_by(provider="google_play").first()
        assert cache_row is not None
        exp = cache_row.expires_at if cache_row.expires_at.tzinfo else cache_row.expires_at.replace(tzinfo=timezone.utc)
        assert exp > datetime.now(timezone.utc) + timedelta(days=6)


def test_open_play_app_saves_public_catalog_and_marks_empty_perms_unavailable(
    test_db_session: Session, tmp_path: Path
) -> None:
    fake_detail = {
        "package_name": "com.example.emptyperms",
        "name": "Example Empty Perms",
        "developer_name": "Example Dev",
        "category": "Tools",
        "description": "Test app returning no permissions",
        "icon_url": None,
        "latest_version_name": "1.0.0",
        "play_store_url": "https://play.google.com/store/apps/details?id=com.example.emptyperms",
        "source_provider": "google_play",
        "evidence_level": "play_store_disclosure",
        "raw_permissions": None,
        "permissions_status": "unavailable",
    }
    with (
        _make_client(test_db_session, tmp_path) as client,
        patch("app.services.app_service.fetch_google_play_app_detail", return_value=(fake_detail, None)),
    ):
        opened = client.post(
            "/api/v1/apps/open",
            json={"package_name": "com.example.emptyperms", "source": "google_play"},
        )
        assert opened.status_code == 200
        data = opened.json()
        assert data["evidence_level"] == "play_store_disclosure"
        assert data["permissions_status"] == "unavailable"
        assert data["permissions_count"] == 0

        # Confirm saved as PUBLIC_CATALOG and report is readable publicly without claiming safe or SDKs
        app_row = test_db_session.query(Application).filter_by(package_name="com.example.emptyperms").first()
        assert app_row is not None and app_row.data_origin == "PUBLIC_CATALOG"

        report = client.get(f"/api/v1/analyses/{data['analysis_job_id']}")
        assert report.status_code == 200
        rep = report.json()
        assert rep["evidence_level"] == "play_store_disclosure"
        assert rep["detected_sdks_count"] == 0
        assert rep["total_certificates"] == 0
        assert "unavailable" in rep["summary"].lower()
        assert "safe" not in rep["summary"].lower() or "does not mean" in rep["summary"].lower()
        assert rep["extraction_status"]["sdk_detection"] == "unavailable"


def test_fdroid_trimmed_import_and_open_metadata_report(
    test_db_session: Session, tmp_path: Path
) -> None:
    sample_index = {
        "packages": {
            "org.fdroid.demoapp": {
                "metadata": {
                    "name": {"en-US": "F-Droid Sample App"},
                    "summary": {"en-US": "Open-source sample tool"},
                    "authorName": "Libre Dev",
                    "categories": ["Security"],
                },
                "versions": {
                    "v2": {
                        "manifest": {
                            "versionName": "2.0.0",
                            "versionCode": 200,
                            "usesPermission": [
                                {"name": "android.permission.CAMERA"},
                                {"name": "android.permission.INTERNET"},
                            ],
                        }
                    },
                    "v1": {
                        "manifest": {
                            "versionName": "1.0.0",
                            "versionCode": 100,
                            "usesPermission": [{"name": "android.permission.INTERNET"}],
                        }
                    },
                },
            }
        }
    }
    parsed = parse_trimmed_fdroid_index(sample_index, limit=10)
    stats = upsert_fdroid_apps(test_db_session, parsed)
    assert stats["created"] == 1
    assert stats["versions_added"] == 2

    versions = (
        test_db_session.query(VersionHistory)
        .filter_by(source_provider="fdroid")
        .order_by(VersionHistory.version_code.asc())
        .all()
    )
    assert len(versions) == 2
    assert json.loads(versions[1].permissions_json) == [
        "android.permission.CAMERA",
        "android.permission.INTERNET",
    ]

    with _make_client(test_db_session, tmp_path, enable_live_play_search=False) as client:
        srch = client.get("/api/v1/apps", params={"q": "F-Droid Sample", "source": "fdroid"})
        assert srch.status_code == 200
        assert srch.json()["total"] == 1
        assert srch.json()["items"][0]["evidence_level"] == "fdroid_metadata"

        opened = client.post(
            "/api/v1/apps/open",
            json={"package_name": "org.fdroid.demoapp", "source": "fdroid"},
        )
        assert opened.status_code == 200
        assert opened.json()["evidence_level"] == "fdroid_metadata"
        assert opened.json()["permissions_count"] == 2
        assert opened.json()["permissions_status"] == "available"
