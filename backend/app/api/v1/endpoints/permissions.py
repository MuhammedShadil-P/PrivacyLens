"""Permission knowledge catalog endpoints (Phase 3)."""

from fastapi import APIRouter, HTTPException, Query

from app.intelligence.permission_catalog import PERMISSION_CATALOG, lookup_permission

router = APIRouter(prefix="/permissions", tags=["permissions"])


@router.get("")
def list_permission_catalog(
    category: str | None = Query(default=None, max_length=64),
    q: str | None = Query(default=None, max_length=120),
) -> dict:
    """List Android permission reference entries from PrivacyLens's neutral catalog."""
    items = list(PERMISSION_CATALOG.values())

    if category and category.lower() != "all":
        cat_lower = category.strip().lower()
        items = [item for item in items if item.category.lower() == cat_lower]

    if q and q.strip():
        needle = q.strip().lower()
        items = [
            item
            for item in items
            if needle in item.permission_name.lower()
            or needle in item.human_name.lower()
            or needle in item.category.lower()
            or needle in item.simple_description.lower()
        ]

    categories = sorted({item.category for item in PERMISSION_CATALOG.values()})
    return {
        "total": len(items),
        "categories": categories,
        "items": [item.to_dict() for item in items],
        "note": (
            "Catalog entries explain what Android permissions can enable neutrally. "
            "Presence in a manifest never proves runtime usage or malicious behavior."
        ),
    }


@router.get("/{permission_name:path}")
def get_permission_entry(permission_name: str) -> dict:
    """Look up one Android permission identifier (honestly returns unknown metadata if uncataloged)."""
    if not permission_name or len(permission_name) > 220:
        raise HTTPException(status_code=400, detail="Invalid permission identifier.")
    entry = lookup_permission(permission_name)
    return entry.to_dict()
