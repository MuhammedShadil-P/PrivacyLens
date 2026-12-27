"""Tests for applications, Google Play URL inspection, and analyses endpoints."""

from fastapi.testclient import TestClient


def test_list_apps_hides_demo_by_default_and_supports_include_demo(client: TestClient) -> None:
    default_resp = client.get("/api/v1/apps")
    assert default_resp.status_code == 200
    assert default_resp.json()["total"] == 0
    assert default_resp.json()["include_demo"] is False

    response = client.get("/api/v1/apps", params={"include_demo": "true"})
    assert response.status_code == 200
    body = response.json()
    assert body["total"] == 7
    assert all(item["is_demo"] is True for item in body["items"])


def test_search_apps_by_name_and_package(client: TestClient) -> None:
    response = client.get("/api/v1/apps", params={"q": "weatherflow", "include_demo": "true"})
    assert response.status_code == 200
    body = response.json()
    assert body["total"] == 1
    assert body["items"][0]["package_name"] == "com.demo.weatherflow"

    by_category = client.get("/api/v1/apps", params={"category": "Productivity", "include_demo": "true"})
    assert by_category.status_code == 200
    assert by_category.json()["total"] == 1

    # Wildcard characters must be treated literally (not match all records)
    wildcard = client.get("/api/v1/apps", params={"q": "%", "include_demo": "true"})
    assert wildcard.status_code == 200
    assert wildcard.json()["total"] == 0


def test_play_url_inspect_valid_and_invalid(client: TestClient) -> None:
    valid = client.post(
        "/api/v1/apps/play-url-inspect",
        json={"url": "https://play.google.com/store/apps/details?id=com.demo.notespark&hl=en"},
    )
    assert valid.status_code == 200
    data = valid.json()
    assert data["valid_url"] is True
    assert data["package_name"] == "com.demo.notespark"
    assert data["binary_available"] is False
    assert data["matched_application"]["is_demo"] is True
    assert "does not automatically provide the APK binary" in data["explanation"]

    invalid = client.post(
        "/api/v1/apps/play-url-inspect",
        json={"url": "https://example.com/not-play-store"},
    )
    assert invalid.status_code == 200
    assert invalid.json()["valid_url"] is False


def test_list_and_get_analysis_detail(client: TestClient) -> None:
    response = client.get("/api/v1/analyses")
    assert response.status_code == 200
    body = response.json()
    assert body["total"] == 7
    assert all(item["is_demo"] is True for item in body["items"])

    first_id = body["items"][0]["id"]
    detail = client.get(f"/api/v1/analyses/{first_id}")
    assert detail.status_code == 200
    detail_body = detail.json()
    assert detail_body["is_demo"] is True
    assert len(detail_body["permissions"]) > 0
    assert "DEMONSTRATION DATA ONLY" in detail_body["disclaimer"]

    missing = client.get("/api/v1/analyses/does-not-exist")
    assert missing.status_code == 404
