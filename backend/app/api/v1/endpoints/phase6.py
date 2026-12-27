"""Watchlists (auth-protected) and Ask PrivacyLens grounded assistant endpoints."""

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session as DBSession

from app.core.auth import require_user
from app.core.config import Settings, get_settings
from app.core.ownership import get_owner_key
from app.database.session import get_db
from app.intelligence.assistant import SUGGESTED_QUESTIONS, answer_grounded_question
from app.models import Application, User, Watchlist
from app.services.analysis_service import get_analysis_detail

router = APIRouter(tags=["watchlists-and-assistant"])


class WatchlistAddRequest(BaseModel):
    application_id: str = Field(..., min_length=8, max_length=64)
    notify_on_permission_change: bool = True


class AssistantAskRequest(BaseModel):
    analysis_id: str = Field(..., min_length=8, max_length=64)
    question: str = Field(..., min_length=2, max_length=500)


@router.get("/watchlists")
def list_watchlists(
    user: User = Depends(require_user),
    db: DBSession = Depends(get_db),
) -> dict:
    rows = db.scalars(
        select(Watchlist).where(Watchlist.user_id == user.id).order_by(Watchlist.created_at.desc())
    ).all()
    items = []
    for row in rows:
        app = db.get(Application, row.application_id)
        items.append(
            {
                "id": row.id,
                "application_id": row.application_id,
                "app_name": app.name if app else "Unknown App",
                "package_name": app.package_name if app else "unknown",
                "is_demo": app.is_demo if app else False,
                "notify_on_permission_change": row.notify_on_permission_change,
                "created_at": row.created_at,
            }
        )
    return {"total": len(items), "items": items}


@router.post("/watchlists", status_code=status.HTTP_201_CREATED)
def add_watchlist(
    payload: WatchlistAddRequest,
    user: User = Depends(require_user),
    db: DBSession = Depends(get_db),
) -> dict:
    app = db.get(Application, payload.application_id)
    if not app:
        raise HTTPException(status_code=404, detail="Application not found.")

    existing = db.scalar(
        select(Watchlist).where(
            Watchlist.user_id == user.id,
            Watchlist.application_id == payload.application_id,
        )
    )
    if existing:
        existing.notify_on_permission_change = payload.notify_on_permission_change
        db.commit()
        db.refresh(existing)
        return {"id": existing.id, "application_id": existing.application_id, "duplicate": True}

    row = Watchlist(
        user_id=user.id,
        application_id=payload.application_id,
        notify_on_permission_change=payload.notify_on_permission_change,
    )
    db.add(row)
    db.commit()
    db.refresh(row)
    return {"id": row.id, "application_id": row.application_id, "duplicate": False}


@router.delete("/watchlists/{watchlist_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_watchlist(
    watchlist_id: str,
    user: User = Depends(require_user),
    db: DBSession = Depends(get_db),
) -> None:
    row = db.get(Watchlist, watchlist_id)
    if not row:
        raise HTTPException(status_code=404, detail="Watchlist entry not found.")
    if row.user_id != user.id:
        raise HTTPException(status_code=403, detail="You cannot delete another user's watchlist item.")
    db.delete(row)
    db.commit()


@router.get("/assistant/suggestions")
def assistant_suggestions() -> dict:
    return {"questions": SUGGESTED_QUESTIONS}


@router.post("/assistant/ask")
def ask_privacylens(
    payload: AssistantAskRequest,
    db: DBSession = Depends(get_db),
    owner_key: str | None = Depends(get_owner_key),
    settings: Settings = Depends(get_settings),
) -> dict:
    detail = get_analysis_detail(db=db, analysis_id=payload.analysis_id, owner_key=owner_key)
    if not detail:
        raise HTTPException(status_code=404, detail="Analysis record not found.")
    return answer_grounded_question(detail=detail, question=payload.question, settings=settings)
