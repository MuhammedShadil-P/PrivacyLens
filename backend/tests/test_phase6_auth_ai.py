"""Phase 6 tests: HttpOnly session auth, watchlist ownership boundaries, and grounded assistant."""

from fastapi.testclient import TestClient


def test_auth_register_login_me_logout_flow(client: TestClient) -> None:
    # Guest starts unauthenticated
    me0 = client.get("/api/v1/auth/me")
    assert me0.status_code == 200
    assert me0.json() == {"authenticated": False, "user": None}

    # Register user A
    reg = client.post(
        "/api/v1/auth/register",
        json={"email": "Alice@Example.com", "display_name": "Alice", "password": "StrongPassword1!"},
    )
    assert reg.status_code == 201
    assert reg.json()["authenticated"] is True
    assert reg.json()["user"]["email"] == "alice@example.com"
    assert "plens_session" in reg.cookies

    # Duplicate email rejected
    dup = client.post(
        "/api/v1/auth/register",
        json={"email": "alice@example.com", "display_name": "Alice2", "password": "AnotherPassword1!"},
    )
    assert dup.status_code == 409

    # /me returns Alice
    me1 = client.get("/api/v1/auth/me")
    assert me1.json()["authenticated"] is True
    assert me1.json()["user"]["display_name"] == "Alice"

    # Logout revokes session
    lo = client.post("/api/v1/auth/logout")
    assert lo.status_code == 200
    assert lo.json()["authenticated"] is False
    assert client.get("/api/v1/auth/me").json()["authenticated"] is False

    # Wrong password rejected with generic 401
    bad = client.post("/api/v1/auth/login", json={"email": "alice@example.com", "password": "wrong"})
    assert bad.status_code == 401

    # Valid login succeeds
    ok = client.post("/api/v1/auth/login", json={"email": "alice@example.com", "password": "StrongPassword1!"})
    assert ok.status_code == 200
    assert ok.json()["user"]["email"] == "alice@example.com"


def test_watchlist_auth_and_ownership_boundaries(client: TestClient) -> None:
    apps = client.get("/api/v1/apps", params={"include_demo": "true"}).json()["items"]
    app_id = apps[0]["id"]

    # Guest blocked from watchlists
    assert client.get("/api/v1/watchlists").status_code == 401
    assert client.post("/api/v1/watchlists", json={"application_id": app_id}).status_code == 401

    # Register Alice and add watchlist entry
    client.post(
        "/api/v1/auth/register",
        json={"email": "owner@example.com", "display_name": "Owner", "password": "OwnerPassword1!"},
    )
    added = client.post("/api/v1/watchlists", json={"application_id": app_id})
    assert added.status_code == 201
    wl_id = added.json()["id"]
    assert client.get("/api/v1/watchlists").json()["total"] == 1

    # Register Bob (switches cookie) — Bob must NOT be able to delete Alice's watchlist item
    client.post(
        "/api/v1/auth/register",
        json={"email": "other@example.com", "display_name": "Other", "password": "OtherPassword1!"},
    )
    assert client.get("/api/v1/watchlists").json()["total"] == 0
    assert client.delete(f"/api/v1/watchlists/{wl_id}").status_code == 403

    # Alice logs back in and deletes her own item cleanly
    client.post("/api/v1/auth/login", json={"email": "owner@example.com", "password": "OwnerPassword1!"})
    assert client.delete(f"/api/v1/watchlists/{wl_id}").status_code == 204
    assert client.get("/api/v1/watchlists").json()["total"] == 0


def test_ask_privacylens_grounded_fallback(client: TestClient) -> None:
    analyses = client.get("/api/v1/analyses").json()["items"]
    nav = next(a for a in analyses if a["package_name"] == "com.demo.navigationapp")

    sugg = client.get("/api/v1/assistant/suggestions")
    assert sugg.status_code == 200
    assert len(sugg.json()["questions"]) >= 4

    # Location question cites real extracted permission
    loc = client.post(
        "/api/v1/assistant/ask",
        json={"analysis_id": nav["id"], "question": "Why does this app request location?"},
    )
    assert loc.status_code == 200
    body = loc.json()
    assert body["mode"] == "grounded_fallback"
    assert "LOCATION" in body["answer"]
    assert "do NOT prove runtime" in body["answer"]
    assert len(body["citations"]) >= 1

    # Risk score question
    score = client.post(
        "/api/v1/assistant/ask",
        json={"analysis_id": nav["id"], "question": "Explain the risk score and confidence."},
    )
    assert score.status_code == 200
    assert "prioritization score" in score.json()["answer"].lower()

    # Unknown analysis returns 404
    assert client.post(
        "/api/v1/assistant/ask",
        json={"analysis_id": "missing-id-000", "question": "Explain findings"},
    ).status_code == 404
