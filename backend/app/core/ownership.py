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
from app.models import User

GUEST_COOKIE_NAME = "plens_guest"
GUEST_COOKIE_TTL_DAYS = 30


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
    if is_demo:
        return True
    if not record_owner_key or not caller_key:
        return False
    return record_owner_key == caller_key


def can_write_record(record_owner_key: Optional[str], caller_key: Optional[str], is_demo: bool) -> bool:
    """Return True if caller may start, retry, or delete the record."""
    if is_demo:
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
