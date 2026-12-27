"""Authentication & account control endpoints: register, login, logout, password reset, delete."""

from datetime import datetime, timedelta, timezone
import logging
from pathlib import Path
import secrets

from fastapi import APIRouter, Depends, HTTPException, Request, Response, status
from pydantic import BaseModel, Field
from sqlalchemy import or_, select
from sqlalchemy.orm import Session as DBSession

from app.core.auth import (
    SESSION_COOKIE_NAME,
    clear_session_cookie,
    create_user_session,
    get_optional_user,
    hash_password,
    hash_session_token,
    require_user,
    set_session_cookie,
    verify_password,
)
from app.core.config import Settings, get_settings
from app.core.ownership import GUEST_COOKIE_NAME
from app.database.session import get_db
from app.models import (
    APKFile,
    AnalysisJob,
    Comparison,
    IdentityReference,
    PasswordResetToken,
    Session as UserSession,
    User,
    UserPreference,
    Watchlist,
)

logger = logging.getLogger("privacylens.auth")

router = APIRouter(prefix="/auth", tags=["auth"])


class RegisterRequest(BaseModel):
    email: str = Field(..., min_length=5, max_length=255)
    display_name: str = Field(..., min_length=1, max_length=120)
    password: str = Field(..., min_length=8, max_length=128)


class LoginRequest(BaseModel):
    email: str = Field(..., min_length=5, max_length=255)
    password: str = Field(..., min_length=1, max_length=128)


class ChangePasswordRequest(BaseModel):
    current_password: str = Field(..., min_length=1, max_length=128)
    new_password: str = Field(..., min_length=8, max_length=128)


class PasswordResetRequest(BaseModel):
    email: str = Field(..., min_length=5, max_length=255)


class PasswordResetConfirmRequest(BaseModel):
    token: str = Field(..., min_length=16, max_length=256)
    new_password: str = Field(..., min_length=8, max_length=128)


class DeleteAccountRequest(BaseModel):
    password: str = Field(..., min_length=1, max_length=128)


def _normalize_email(raw: str) -> str:
    email = raw.strip().lower()
    if "@" not in email or "." not in email.split("@")[-1] or " " in email:
        raise HTTPException(status_code=400, detail="Enter a valid email address.")
    return email


def _user_dict(user: User) -> dict:
    return {
        "id": user.id,
        "email": user.email,
        "display_name": user.display_name,
        "role": user.role,
    }


def _revoke_all_sessions(db: DBSession, user_id: str, keep_token_hash: str | None = None) -> None:
    sessions = db.scalars(
        select(UserSession).where(UserSession.user_id == user_id, UserSession.revoked.is_(False))
    ).all()
    for sess in sessions:
        if keep_token_hash and sess.token_hash == keep_token_hash:
            continue
        sess.revoked = True


@router.post("/register", status_code=status.HTTP_201_CREATED)
def register(
    payload: RegisterRequest,
    response: Response,
    db: DBSession = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> dict:
    email = _normalize_email(payload.email)
    existing = db.scalar(select(User).where(User.email == email))
    if existing:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with this email already exists.",
        )

    user = User(
        email=email,
        display_name=payload.display_name.strip(),
        hashed_password=hash_password(payload.password),
        role="user",
        is_active=True,
    )
    db.add(user)
    db.commit()
    db.refresh(user)

    raw_token, _ = create_user_session(db, user, settings)
    set_session_cookie(response, raw_token, settings)
    return {"authenticated": True, "user": _user_dict(user)}


@router.post("/login")
def login(
    payload: LoginRequest,
    response: Response,
    db: DBSession = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> dict:
    email = _normalize_email(payload.email)
    user = db.scalar(select(User).where(User.email == email))
    if not user or not verify_password(payload.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password.",
        )
    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="This account is currently disabled.",
        )

    raw_token, _ = create_user_session(db, user, settings)
    set_session_cookie(response, raw_token, settings)
    return {"authenticated": True, "user": _user_dict(user)}


@router.post("/logout")
def logout(
    request: Request,
    response: Response,
    db: DBSession = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> dict:
    raw_token = request.cookies.get(SESSION_COOKIE_NAME)
    if raw_token:
        sess = db.scalar(
            select(UserSession).where(UserSession.token_hash == hash_session_token(raw_token))
        )
        if sess:
            sess.revoked = True
            db.commit()
    clear_session_cookie(response, settings)
    response.delete_cookie(
        key=GUEST_COOKIE_NAME,
        path="/",
        samesite="lax",
        httponly=True,
        secure=settings.cookie_secure,
    )
    return {"authenticated": False}


@router.get("/me")
def get_me(user: User | None = Depends(get_optional_user)) -> dict:
    if not user:
        return {"authenticated": False, "user": None}
    return {"authenticated": True, "user": _user_dict(user)}


@router.post("/password/change")
def change_password(
    payload: ChangePasswordRequest,
    request: Request,
    user: User = Depends(require_user),
    db: DBSession = Depends(get_db),
) -> dict:
    if not verify_password(payload.current_password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Current password is incorrect.",
        )
    if payload.new_password == payload.current_password:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="New password must be different from your current password.",
        )

    user.hashed_password = hash_password(payload.new_password)
    raw_token = request.cookies.get(SESSION_COOKIE_NAME)
    keep_hash = hash_session_token(raw_token) if raw_token else None
    _revoke_all_sessions(db, user.id, keep_token_hash=keep_hash)
    db.commit()
    return {
        "updated": True,
        "message": "Password updated and all other active sessions were signed out.",
    }


@router.post("/password/reset-request")
def request_password_reset(
    payload: PasswordResetRequest,
    db: DBSession = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> dict:
    """Create a single-use hashed reset token without leaking whether the email exists.

    Note: outbound email delivery requires configuring an email provider (SMTP/Resend).
    Raw reset tokens are NEVER returned in API responses or written to logs.
    """
    email = _normalize_email(payload.email)
    user = db.scalar(select(User).where(User.email == email, User.is_active.is_(True)))
    if user:
        # Invalidate any older unused reset tokens for this user
        prior_tokens = db.scalars(
            select(PasswordResetToken).where(
                PasswordResetToken.user_id == user.id,
                PasswordResetToken.used.is_(False),
            )
        ).all()
        for tok in prior_tokens:
            tok.used = True

        raw_token = secrets.token_urlsafe(32)
        reset_row = PasswordResetToken(
            user_id=user.id,
            token_hash=hash_session_token(raw_token),
            expires_at=datetime.now(timezone.utc)
            + timedelta(minutes=settings.password_reset_ttl_minutes),
            used=False,
        )
        db.add(reset_row)
        db.commit()
        logger.info("Password reset token issued (email delivery not configured on free tier).")

    return {
        "requested": True,
        "email_delivery_configured": False,
        "message": (
            "If an account exists for that email, a reset token was generated. "
            "Outbound email delivery is not configured on this deployment yet — "
            "an administrator must configure an SMTP/email provider to send reset links."
        ),
    }


@router.post("/password/reset-confirm")
def confirm_password_reset(
    payload: PasswordResetConfirmRequest,
    db: DBSession = Depends(get_db),
) -> dict:
    token_hash = hash_session_token(payload.token.strip())
    reset_row = db.scalar(
        select(PasswordResetToken).where(PasswordResetToken.token_hash == token_hash)
    )
    if not reset_row or reset_row.used:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid or already-used password reset token.",
        )

    expires_at = reset_row.expires_at
    if expires_at.tzinfo is None:
        expires_at = expires_at.replace(tzinfo=timezone.utc)
    if expires_at <= datetime.now(timezone.utc):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="This password reset token has expired. Request a new one.",
        )

    user = db.get(User, reset_row.user_id)
    if not user or not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Unable to reset password for this account.",
        )

    user.hashed_password = hash_password(payload.new_password)
    reset_row.used = True
    _revoke_all_sessions(db, user.id)
    db.commit()
    return {
        "reset": True,
        "message": "Your password has been reset. Please sign in with your new password.",
    }


@router.delete("/account")
def delete_account(
    payload: DeleteAccountRequest,
    response: Response,
    user: User = Depends(require_user),
    db: DBSession = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> dict:
    """Permanently delete the authenticated user's account, sessions, and all owned data."""
    if not verify_password(payload.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Password confirmation failed. Account was not deleted.",
        )

    owner_key = f"user:{user.id}"

    # Reject if any owned analysis is actively processing
    active_job = db.scalar(
        select(AnalysisJob).where(
            AnalysisJob.owner_key == owner_key,
            AnalysisJob.status == "processing",
        )
    )
    if active_job:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Wait for your active analysis job to finish before deleting your account.",
        )

    # Collect disk paths before deleting DB records
    apk_rows = db.scalars(select(APKFile).where(APKFile.owner_key == owner_key)).all()
    paths_to_unlink = [row.storage_path for row in apk_rows if row.storage_path and not row.binary_deleted]

    owned_job_ids = [
        job.id for job in db.scalars(select(AnalysisJob).where(AnalysisJob.owner_key == owner_key)).all()
    ]
    if owned_job_ids:
        linked_comps = db.scalars(
            select(Comparison).where(
                or_(
                    Comparison.owner_key == owner_key,
                    Comparison.analysis_a_id.in_(owned_job_ids),
                    Comparison.analysis_b_id.in_(owned_job_ids),
                )
            )
        ).all()
    else:
        linked_comps = db.scalars(select(Comparison).where(Comparison.owner_key == owner_key)).all()

    for comp in linked_comps:
        db.delete(comp)

    for job in db.scalars(select(AnalysisJob).where(AnalysisJob.owner_key == owner_key)).all():
        db.delete(job)

    for apk in apk_rows:
        db.delete(apk)

    for ref in db.scalars(
        select(IdentityReference).where(IdentityReference.owner_key == owner_key)
    ).all():
        db.delete(ref)

    for pref in db.scalars(
        select(UserPreference).where(
            or_(UserPreference.owner_key == owner_key, UserPreference.user_id == user.id)
        )
    ).all():
        db.delete(pref)

    for wl in db.scalars(select(Watchlist).where(Watchlist.user_id == user.id)).all():
        db.delete(wl)

    db.delete(user)
    db.commit()

    # Best-effort disk cleanup of raw APK binaries
    for path_str in paths_to_unlink:
        try:
            candidate = Path(path_str)
            if candidate.exists() and candidate.is_file():
                candidate.unlink()
        except OSError:
            pass

    clear_session_cookie(response, settings)
    response.delete_cookie(
        key=GUEST_COOKIE_NAME,
        path="/",
        samesite="lax",
        httponly=True,
        secure=settings.cookie_secure,
    )
    return {
        "deleted": True,
        "message": "Your account and all associated uploads, reports, comparisons, and settings have been deleted.",
    }
