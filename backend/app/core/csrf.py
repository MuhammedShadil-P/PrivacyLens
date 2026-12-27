"""CSRF Origin / Referer / Sec-Fetch-Site validation for mutating browser requests.

Works cleanly with same-origin proxies (e.g. Vercel `/api` -> Render), strict `CORS_ORIGINS`,
and `HttpOnly; SameSite=Lax` cookies while allowing non-browser CLI/test clients that send
no browser origin headers.
"""

from urllib.parse import urlparse

from fastapi import Request

SAFE_METHODS = frozenset({"GET", "HEAD", "OPTIONS", "TRACE"})


def _extract_origin(raw_url: str) -> str | None:
    try:
        parsed = urlparse(raw_url.strip())
    except ValueError:
        return None
    if parsed.scheme not in ("http", "https") or not parsed.netloc:
        return None
    return f"{parsed.scheme}://{parsed.netloc}".lower()


def _is_origin_trusted(origin: str, request: Request, allowed_origins: list[str]) -> bool:
    normalized = origin.lower().rstrip("/")
    allowed_set = {item.lower().rstrip("/") for item in allowed_origins if item}
    if normalized in allowed_set:
        return True

    # Allow exact same-host origin (handles local reverse proxies cleanly)
    host_header = (request.headers.get("host") or "").strip().lower()
    forwarded_host = (request.headers.get("x-forwarded-host") or "").split(",")[0].strip().lower()
    parsed = urlparse(normalized)
    if host_header and parsed.netloc.lower() == host_header:
        return True
    if forwarded_host and parsed.netloc.lower() == forwarded_host:
        return True
    return False


def is_csrf_request_allowed(request: Request, allowed_origins: list[str]) -> tuple[bool, str | None]:
    """Return (allowed, rejection_reason) for incoming HTTP requests."""
    if request.method.upper() in SAFE_METHODS:
        return True, None

    origin_header = request.headers.get("origin")
    if origin_header:
        extracted = _extract_origin(origin_header)
        if not extracted or not _is_origin_trusted(extracted, request, allowed_origins):
            return False, "Untrusted request Origin header."
        return True, None

    referer_header = request.headers.get("referer")
    if referer_header:
        extracted = _extract_origin(referer_header)
        if not extracted or not _is_origin_trusted(extracted, request, allowed_origins):
            return False, "Untrusted request Referer header."
        return True, None

    sec_fetch_site = (request.headers.get("sec-fetch-site") or "").strip().lower()
    if sec_fetch_site == "cross-site":
        return False, "Cross-site state-changing request rejected."

    return True, None
