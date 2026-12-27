"""Google Play provider wrapping unofficial `google-play-scraper` with strict safety controls.

Safety & reliability:
- Enforces wall-clock timeout via a bounded ThreadPoolExecutor.
- Handles search results with missing/empty `appId`.
- Fails gracefully (never crashes API endpoints when Play throttles or blocks requests).
- Never scrapes protected/authenticated endpoints or downloads APKs.
"""

from concurrent.futures import ThreadPoolExecutor, TimeoutError as FuturesTimeoutError
import logging
from typing import Any

logger = logging.getLogger("privacylens.providers.play")

_EXECUTOR = ThreadPoolExecutor(max_workers=4, thread_name_prefix="play-scraper")


def _run_with_timeout(fn, timeout_seconds: float):
    future = _EXECUTOR.submit(fn)
    try:
        return future.result(timeout=timeout_seconds)
    except FuturesTimeoutError:
        future.cancel()
        raise TimeoutError(f"Google Play request exceeded {timeout_seconds}s timeout.")


def _import_scraper():
    import google_play_scraper as gps  # type: ignore[import-untyped]

    return gps


def search_google_play(
    query: str,
    n_hits: int = 10,
    lang: str = "en",
    country: str = "us",
    timeout_seconds: float = 8.0,
) -> tuple[list[dict[str, Any]], str | None]:
    """Search Google Play apps safely. Returns (normalized_items, error_message_or_none)."""
    clean_query = query.strip()
    if len(clean_query) < 2:
        return [], None

    try:
        gps = _import_scraper()
        raw_results = _run_with_timeout(
            lambda: gps.search(clean_query, lang=lang, country=country, n_hits=min(max(n_hits, 1), 20)),
            timeout_seconds=timeout_seconds,
        )
    except Exception as exc:
        logger.warning("Google Play search failed for query '%s': %s", clean_query[:40], type(exc).__name__)
        return [], "Google Play search is temporarily unavailable. Showing cached and F-Droid results."

    if not isinstance(raw_results, list):
        return [], "Google Play returned an unexpected search response."

    items: list[dict[str, Any]] = []
    seen_ids: set[str] = set()
    for row in raw_results:
        if not isinstance(row, dict):
            continue
        app_id = str(row.get("appId") or "").strip()
        # Handle unofficial scraper search results with missing appId cleanly
        if not app_id or app_id in seen_ids:
            continue
        seen_ids.add(app_id)
        items.append(
            {
                "package_name": app_id,
                "name": str(row.get("title") or app_id).strip()[:160],
                "developer_name": str(row.get("developer") or "Unknown").strip()[:160],
                "category": str(row.get("genre") or "Utilities").strip()[:80],
                "description": str(row.get("summary") or row.get("description") or "").strip()[:500] or None,
                "icon_url": str(row.get("icon") or "").strip()[:500] or None,
                "play_store_url": f"https://play.google.com/store/apps/details?id={app_id}",
                "source_provider": "google_play",
                "evidence_level": "play_store_disclosure",
            }
        )
    return items, None


def fetch_google_play_app_detail(
    package_name: str,
    lang: str = "en",
    country: str = "us",
    timeout_seconds: float = 8.0,
) -> tuple[dict[str, Any] | None, str | None]:
    """Fetch app metadata + disclosed permissions from Google Play safely."""
    pkg = package_name.strip()
    if not pkg:
        return None, "Invalid package identifier."

    try:
        gps = _import_scraper()
        detail = _run_with_timeout(
            lambda: gps.app(pkg, lang=lang, country=country),
            timeout_seconds=timeout_seconds,
        )
    except Exception as exc:
        logger.warning("Google Play app fetch failed for '%s': %s", pkg[:80], type(exc).__name__)
        return None, "Could not fetch app details from Google Play right now."

    if not isinstance(detail, dict) or not detail.get("appId"):
        return None, "Google Play did not return metadata for this package."

    raw_perms: dict[str, list[str]] | None = None
    try:
        fetched_perms = _run_with_timeout(
            lambda: gps.permissions(pkg, lang=lang, country=country),
            timeout_seconds=timeout_seconds,
        )
        if isinstance(fetched_perms, dict) and fetched_perms:
            raw_perms = fetched_perms
    except Exception as exc:
        logger.warning("Google Play permissions fetch failed for '%s': %s", pkg[:80], type(exc).__name__)

    return (
        {
            "package_name": str(detail.get("appId") or pkg).strip()[:180],
            "name": str(detail.get("title") or pkg).strip()[:160],
            "developer_name": str(detail.get("developer") or "Unknown").strip()[:160],
            "category": str(detail.get("genre") or "Utilities").strip()[:80],
            "description": str(detail.get("summary") or detail.get("description") or "").strip()[:1000] or None,
            "icon_url": str(detail.get("icon") or "").strip()[:500] or None,
            "latest_version_name": str(detail.get("version") or "").strip()[:64] or None,
            "play_store_url": str(detail.get("url") or f"https://play.google.com/store/apps/details?id={pkg}").strip()[:500],
            "source_provider": "google_play",
            "evidence_level": "play_store_disclosure",
            "raw_permissions": raw_perms,
            "permissions_status": "available" if raw_perms else "unavailable",
        },
        None,
    )
