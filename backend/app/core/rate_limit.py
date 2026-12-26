"""Lightweight in-memory sliding-window rate limiter (Phase 7 hardening).

Note: This protects single-instance deployments against burst abuse without adding
extra infrastructure. For multi-replica horizontal scaling, back rate limits with Redis.
"""

from collections import deque
import threading
import time


class SlidingWindowRateLimiter:
    """Thread-safe per-(bucket, client_ip) sliding-window limiter."""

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
            # Opportunistic cleanup so idle keys cannot grow unbounded
            if len(self._hits) > 5000:
                empty_keys = [k for k, v in self._hits.items() if not v or v[-1] <= cutoff]
                for ek in empty_keys:
                    self._hits.pop(ek, None)
            return True, 0

    def reset(self) -> None:
        with self._lock:
            self._hits.clear()


rate_limiter = SlidingWindowRateLimiter(window_seconds=60)
