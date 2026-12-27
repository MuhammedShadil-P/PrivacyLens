"""Per-user and per-guest ownership isolation helpers.

- Authenticated users are identified as `user:<user.id>`.
- Guests receive an opaque random HttpOnly cookie (`plens_guest`), hashed with SHA-256
  and stored as `guest:<sha256>`.
- Shared `is_demo=True` fixtures remain visible to everyone for reading, never mutating.
- Pre-migration rows with `owner_key=None` and `is_demo=False` are NOT exposed to
  ordinary visitors, preventing accidental cross-user leakage.
"""

import hashlib
import secrets
from typing import Optional

from fastapi import Depends, Request, Response
from sqlalchemy.orm import Session as DBSession

from app.core.auth import get_optional_user
from app.core.config import Settings, get_settings
from app.models import (
    APKFile,
    AnalysisJob,
    Comparison,
    IdentityReference,
    User,
    UserPreference,
)
from sqlalchemy import select

GUEST_COOKIE_NAME = "plens_guest"
GUEST_COOKIE_TTL_DAYS = 30
PUBLIC_CATALOG_OWNER_KEY = "catalog:public"


def _hash_guest_token(raw_token: str) -> str:
    return hashlib.sha256(raw_token.encode("utf-8")).hexdigest()[:48]


def _set_guest_cookie(response: Response, raw_token: str, settings: Settings) -> None:
    response.set_cookie(
        key=GUEST_COOKIE_NAME,
        value=raw_token,
        httponly=True,
        samesite="lax",
        secure=settings.cookie_secure,
        max_age=GUEST_COOKIE_TTL_DAYS * 86400,
        path="/",
    )


def get_owner_key(
    request: Request,
    user: Optional[User] = Depends(get_optional_user),
) -> Optional[str]:
    """Read-only caller owner key (None if guest has not been assigned a cookie yet)."""
    if user:
        return f"user:{user.id}"
    raw_guest = request.cookies.get(GUEST_COOKIE_NAME)
    if raw_guest and len(raw_guest) >= 16:
        return f"guest:{_hash_guest_token(raw_guest)}"
    return None


def get_or_create_owner_key(
    request: Request,
    response: Response,
    user: Optional[User] = Depends(get_optional_user),
    settings: Settings = Depends(get_settings),
) -> str:
    """Return caller owner key, issuing an opaque HttpOnly guest cookie if needed."""
    if user:
        return f"user:{user.id}"
    raw_guest = request.cookies.get(GUEST_COOKIE_NAME)
    if raw_guest and len(raw_guest) >= 16:
        return f"guest:{_hash_guest_token(raw_guest)}"

    new_token = secrets.token_urlsafe(24)
    _set_guest_cookie(response, new_token, settings)
    return f"guest:{_hash_guest_token(new_token)}"


def can_read_record(record_owner_key: Optional[str], caller_key: Optional[str], is_demo: bool) -> bool:
    """Return True if caller may read the record."""
    if is_demo or record_owner_key == PUBLIC_CATALOG_OWNER_KEY:
        return True
    if not record_owner_key or not caller_key:
        return False
    return record_owner_key == caller_key


def can_write_record(record_owner_key: Optional[str], caller_key: Optional[str], is_demo: bool) -> bool:
    """Return True if caller may start, retry, or delete the record."""
    if is_demo or record_owner_key == PUBLIC_CATALOG_OWNER_KEY:
        return False
    if not record_owner_key or not caller_key:
        return False
    return record_owner_key == caller_key


def build_preference_key(owner_key: Optional[str]) -> str:
    """Map an owner key to a unique user_preferences.preference_key (max 64 chars)."""
    if not owner_key:
        return "default"
    digest = hashlib.sha256(owner_key.encode("utf-8")).hexdigest()[:40]
    prefix = "u" if owner_key.startswith("user:") else "g"
    return f"{prefix}_{digest}"


def migrate_guest_records_to_user(
    db: DBSession,
    request: Request,
    response: Response,
    user: User,
    settings: Settings,
) -> int:
    """Transfer any guest-owned uploads, analyses, comparisons, refs & prefs to a signed-in user.

    Prevents visitors from losing reports created as a guest when they register or sign in.
    """
    raw_guest = request.cookies.get(GUEST_COOKIE_NAME)
    if not raw_guest or len(raw_guest) < 16:
        return 0

    guest_key = f"guest:{_hash_guest_token(raw_guest)}"
    user_key = f"user:{user.id}"
    moved = 0

    for model in (APKFile, AnalysisJob, Comparison, IdentityReference):
        rows = db.scalars(select(model).where(model.owner_key == guest_key)).all()
        for row in rows:
            row.owner_key = user_key
            moved += 1

    guest_pref = db.scalar(select(UserPreference).where(UserPreference.owner_key == guest_key))
    if guest_pref:
        existing_user_pref = db.scalar(
            select(UserPreference).where(UserPreference.owner_key == user_key)
        )
        if existing_user_pref:
            db.delete(guest_pref)
        else:
            guest_pref.owner_key = user_key
            guest_pref.user_id = user.id
            guest_pref.preference_key = build_preference_key(user_key)
            moved += 1

    if moved:
        db.commit()

    response.delete_cookie(
        key=GUEST_COOKIE_NAME,
        path="/",
        samesite="lax",
        httponly=True,
        secure=settings.cookie_secure,
    )
    return moved
