"""Tests for /api/v1/settings."""

from fastapi.testclient import TestClient


def test_get_and_update_settings(client: TestClient) -> None:
    initial = client.get("/api/v1/settings")
    assert initial.status_code == 200
    body = initial.json()
    assert body["phase"] == "phase-4"
    assert body["theme_mode"] == "system"
    assert body["experience_mode"] == "simple"
    assert body["analysis_engine_status"] == "active_phase_4"

    updated = client.patch("/api/v1/settings", json={"theme_mode": "dark", "experience_mode": "advanced"})
    assert updated.status_code == 200
    assert updated.json()["theme_mode"] == "dark"
    assert updated.json()["experience_mode"] == "advanced"

    invalid = client.patch("/api/v1/settings", json={"theme_mode": "neon"})
    assert invalid.status_code == 422
