"""Lightweight in-memory sliding-window rate limiter with spoof-resistant client IP extraction.

Security notes:
- In local/direct dev (`trust_proxy=False` and no `trusted_proxy_header`), arbitrary
  client-supplied headers (`X-Real-IP`, `X-Forwarded-For`, etc.) are IGNORED to prevent
  rate-limit bypass via header spoofing.
- Behind a trusted reverse proxy (e.g. Render/Vercel), either configure `TRUSTED_PROXY_HEADER`
  to the exact header your proxy overwrites, or rely on the rightmost valid IP in
  `X-Forwarded-For` (appended by the edge proxy, never controlled by client prepending).
- For multi-replica horizontal scaling, back rate limits with Redis.
"""

from collections import deque
import ipaddress
import threading
import time

from fastapi import Request


def _is_valid_ip(value: str) -> bool:
    try:
        ipaddress.ip_address(value)
        return True
    except ValueError:
        return False


def _rightmost_valid_ip(header_value: str) -> str | None:
    parts = [part.strip() for part in header_value.split(",") if part.strip()]
    for candidate in reversed(parts):
        if _is_valid_ip(candidate):
            return candidate
    return None


def extract_client_ip(
    request: Request,
    trusted_proxy_header: str = "",
    trust_proxy: bool = False,
) -> str:
    """Resolve client IP trusting ONLY the configured proxy header (never arbitrary headers)."""
    header_name = trusted_proxy_header.strip().lower()
    if header_name and header_name != "none":
        raw = request.headers.get(header_name, "").strip()
        if raw:
            if header_name == "x-forwarded-for":
                picked = _rightmost_valid_ip(raw)
                if picked:
                    return picked
            elif _is_valid_ip(raw):
                return raw
    elif trust_proxy and header_name != "none":
        xff = request.headers.get("x-forwarded-for", "")
        if xff:
            picked = _rightmost_valid_ip(xff)
            if picked:
                return picked

    return request.client.host if request.client else "unknown"


class SlidingWindowRateLimiter:
    """Thread-safe per-(bucket, client_key) sliding-window limiter."""

    def __init__(self, window_seconds: int = 60) -> None:
        self.window_seconds = window_seconds
        self._hits: dict[tuple[str, str], deque[float]] = {}
        self._lock = threading.Lock()

    def check(self, bucket: str, client_key: str, limit: int) -> tuple[bool, int]:
        """Record a request if under limit. Returns (allowed, retry_after_seconds)."""
        now = time.monotonic()
        cutoff = now - self.window_seconds
        key = (bucket, client_key)

        with self._lock:
            dq = self._hits.setdefault(key, deque())
            while dq and dq[0] <= cutoff:
                dq.popleft()
            if len(dq) >= limit:
                retry_after = max(1, int(self.window_seconds - (now - dq[0])) + 1)
                return False, retry_after
            dq.append(now)
            if len(self._hits) > 5000:
                empty_keys = [k for k, v in self._hits.items() if not v or v[-1] <= cutoff]
                for ek in empty_keys:
                    self._hits.pop(ek, None)
            return True, 0

    def reset(self) -> None:
        with self._lock:
            self._hits.clear()


rate_limiter = SlidingWindowRateLimiter(window_seconds=60)
