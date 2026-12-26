"""Authentication endpoints: register, login, logout, and current session (Phase 6)."""

from fastapi import APIRouter, Depends, HTTPException, Request, Response, status
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session as DBSession

from app.core.auth import (
    SESSION_COOKIE_NAME,
    clear_session_cookie,
    create_user_session,
    get_optional_user,
    hash_password,
    hash_session_token,
    set_session_cookie,
    verify_password,
)
from app.core.config import Settings, get_settings
from app.database.session import get_db
from app.models import Session as UserSession
from app.models import User

router = APIRouter(prefix="/auth", tags=["auth"])


class RegisterRequest(BaseModel):
    email: str = Field(..., min_length=5, max_length=255)
    display_name: str = Field(..., min_length=1, max_length=120)
    password: str = Field(..., min_length=8, max_length=128)


class LoginRequest(BaseModel):
    email: str = Field(..., min_length=5, max_length=255)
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
) -> dict:
    raw_token = request.cookies.get(SESSION_COOKIE_NAME)
    if raw_token:
        sess = db.scalar(
            select(UserSession).where(UserSession.token_hash == hash_session_token(raw_token))
        )
        if sess:
            sess.revoked = True
            db.commit()
    clear_session_cookie(response)
    return {"authenticated": False}


@router.get("/me")
def get_me(user: User | None = Depends(get_optional_user)) -> dict:
    if not user:
        return {"authenticated": False, "user": None}
    return {"authenticated": True, "user": _user_dict(user)}
