"""Tests for root and /api/v1/health endpoints."""

from fastapi.testclient import TestClient


def test_root_endpoint(client: TestClient) -> None:
    response = client.get("/")
    assert response.status_code == 200
    body = response.json()
    assert body["service"] == "PrivacyLens"
    assert body["tagline"] == "Know what's inside your apps."
    assert body["phase"] == "production"


def test_health_endpoint(client: TestClient) -> None:
    response = client.get("/api/v1/health")
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "ok"
    assert body["analysis_engine_available"] is False
    assert body["database"]["status"] == "connected"
    assert "X-Request-ID" in response.headers
    assert response.headers["X-Content-Type-Options"] == "nosniff"
    assert response.headers["X-Frame-Options"] == "DENY"
    assert response.headers["Referrer-Policy"] == "strict-origin-when-cross-origin"
    assert "camera=()" in response.headers["Permissions-Policy"]


def test_cors_wildcard_is_stripped_when_credentials_enabled() -> None:
    from app.core.config import Settings

    cfg = Settings(cors_origins="*, https://app.example.com")
    assert "*" not in cfg.cors_origin_list
    assert cfg.cors_origin_list == ["https://app.example.com"]
