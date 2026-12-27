"""F-Droid repository index parser (supports trimmed offline/CLI catalog imports).

Never loads the full F-Droid index into memory inside the Render web service.
Use `backend/scripts/import_fdroid_catalog.py` to import a trimmed catalog into PostgreSQL.
"""

from typing import Any

# F-Droid category fallback names
DEFAULT_FDROID_CATEGORIES = {
    "Connectivity": "Tools",
    "Development": "Tools",
    "Games": "Tools",
    "Graphics": "Photography",
    "Internet": "Communication",
    "Money": "Finance",
    "Multimedia": "Photography",
    "Navigation": "Navigation",
    "Phone & SMS": "Communication",
    "Reading": "Productivity",
    "Science & Education": "Productivity",
    "Security": "Tools",
    "Sports & Health": "Health & Fitness",
    "System": "Tools",
    "Time": "Productivity",
    "Writing": "Productivity",
}


def _pick_localized_text(value: Any, fallback: str = "") -> str:
    if isinstance(value, str):
        return value.strip()
    if isinstance(value, dict):
        for key in ("en-US", "en", "en-GB"):
            if isinstance(value.get(key), str) and value[key].strip():
                return value[key].strip()
        for v in value.values():
            if isinstance(v, str) and v.strip():
                return v.strip()
    return fallback


def normalize_fdroid_v2_entry(package_name: str, entry: dict[str, Any], max_versions: int = 5) -> dict[str, Any] | None:
    """Normalize a single F-Droid index-v2.json package record with exact per-version permissions."""
    if not package_name or not isinstance(entry, dict):
        return None

    meta = entry.get("metadata") or {}
    if not isinstance(meta, dict):
        return None

    name = _pick_localized_text(meta.get("name"), fallback=package_name)[:160]
    summary = _pick_localized_text(meta.get("summary") or meta.get("description"), fallback="")[:1000] or None
    author = meta.get("authorName") or meta.get("author") or "Open-source developer (F-Droid)"
    categories = meta.get("categories") or []
    raw_cat = str(categories[0]) if isinstance(categories, list) and categories else "Tools"
    category = DEFAULT_FDROID_CATEGORIES.get(raw_cat, raw_cat)[:80]

    versions_raw = entry.get("versions") or {}
    parsed_versions: list[dict[str, Any]] = []
    if isinstance(versions_raw, dict):
        for ver_data in versions_raw.values():
            if not isinstance(ver_data, dict):
                continue
            manifest = ver_data.get("manifest") or {}
            ver_name = str(manifest.get("versionName") or "").strip()[:64]
            ver_code = manifest.get("versionCode")
            try:
                ver_code_int = int(ver_code) if ver_code is not None else None
            except (ValueError, TypeError):
                ver_code_int = None

            uses_perms = manifest.get("usesPermission") or []
            perms: list[str] = []
            if isinstance(uses_perms, list):
                for item in uses_perms:
                    if isinstance(item, dict) and item.get("name"):
                        perms.append(str(item["name"]).strip())
                    elif isinstance(item, str) and item.strip():
                        perms.append(item.strip())

            # Deduplicate while preserving order
            unique_perms = list(dict.fromkeys(perms))
            parsed_versions.append(
                {
                    "version_name": ver_name or (str(ver_code_int) if ver_code_int is not None else "unknown"),
                    "version_code": ver_code_int,
                    "permissions": unique_perms,
                }
            )

    parsed_versions.sort(key=lambda v: v["version_code"] or 0, reverse=True)
    trimmed_versions = parsed_versions[:max_versions]
    latest = trimmed_versions[0] if trimmed_versions else None
    latest_perms = latest["permissions"] if latest else []

    return {
        "package_name": package_name.strip()[:180],
        "name": name,
        "developer_name": str(author).strip()[:160],
        "category": category,
        "description": summary,
        "play_store_url": None,
        "icon_url": None,
        "latest_version_name": latest["version_name"] if latest else None,
        "latest_version_code": latest["version_code"] if latest else None,
        "source_provider": "fdroid",
        "evidence_level": "fdroid_metadata",
        "permissions": latest_perms,
        "permissions_status": "available" if latest and latest_perms else "unavailable",
        "versions": trimmed_versions,
    }


def parse_trimmed_fdroid_index(index_data: dict[str, Any], limit: int = 250, max_versions: int = 5) -> list[dict[str, Any]]:
    """Extract up to `limit` normalized F-Droid apps from an index-v2 JSON object."""
    packages = index_data.get("packages") or {}
    if not isinstance(packages, dict):
        return []

    out: list[dict[str, Any]] = []
    for pkg_name, entry in packages.items():
        if len(out) >= limit:
            break
        normalized = normalize_fdroid_v2_entry(str(pkg_name), entry, max_versions=max_versions)
        if normalized is not None:
            out.append(normalized)
    return out
