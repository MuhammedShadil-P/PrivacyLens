"""Tests for /api/v1/settings."""

from fastapi.testclient import TestClient


def test_get_and_update_settings(client: TestClient) -> None:
    initial = client.get("/api/v1/settings")
    assert initial.status_code == 200
    body = initial.json()
    assert body["phase"] == "phase-1"
    assert body["theme_mode"] == "system"
    assert body["analysis_engine_status"] == "planned_phase_2"

    updated = client.patch("/api/v1/settings", json={"theme_mode": "dark"})
    assert updated.status_code == 200
    assert updated.json()["theme_mode"] == "dark"

    invalid = client.patch("/api/v1/settings", json={"theme_mode": "neon"})
    assert invalid.status_code == 422
