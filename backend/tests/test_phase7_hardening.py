"""Phase 7 hardening tests: sliding-window rate limiter, API CSP headers, and /docs availability."""

from fastapi.testclient import TestClient

from app.core.rate_limit import SlidingWindowRateLimiter


def test_sliding_window_rate_limiter_enforces_limit_and_resets() -> None:
    limiter = SlidingWindowRateLimiter(window_seconds=60)

    allowed1, retry1 = limiter.check("uploads", "127.0.0.1", limit=2)
    allowed2, retry2 = limiter.check("uploads", "127.0.0.1", limit=2)
    allowed3, retry3 = limiter.check("uploads", "127.0.0.1", limit=2)

    assert allowed1 is True and retry1 == 0
    assert allowed2 is True and retry2 == 0
    assert allowed3 is False and retry3 >= 1

    # Different client IP has its own bucket
    other_ok, _ = limiter.check("uploads", "10.0.0.5", limit=2)
    assert other_ok is True

    limiter.reset()
    after_reset, _ = limiter.check("uploads", "127.0.0.1", limit=2)
    assert after_reset is True


def test_api_csp_header_and_docs_remain_accessible(client: TestClient) -> None:
    api_resp = client.get("/api/v1/health")
    assert api_resp.status_code == 200
    assert api_resp.headers.get("content-security-policy") == "default-src 'none'; frame-ancestors 'none'"
    assert api_resp.headers.get("x-content-type-options") == "nosniff"
    assert api_resp.headers.get("x-frame-options") == "DENY"

    # Swagger /docs must NOT be broken by default-src 'none'
    docs_resp = client.get("/docs")
    assert docs_resp.status_code == 200
    assert "content-security-policy" not in docs_resp.headers


def test_database_url_normalization_for_render() -> None:
    from app.core.config import Settings

    assert (
        Settings(database_url="postgres://user:pass@host:5432/db").normalized_database_url
        == "postgresql+psycopg://user:pass@host:5432/db"
    )
    assert (
        Settings(database_url="postgresql://user:pass@host:5432/db").normalized_database_url
        == "postgresql+psycopg://user:pass@host:5432/db"
    )
    assert (
        Settings(database_url="sqlite:///:memory:").normalized_database_url
        == "sqlite:///:memory:"
    )
