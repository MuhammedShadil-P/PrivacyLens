"""APK upload intake endpoints (Phase 1: validate and store only, never execute)."""

from fastapi import APIRouter, Depends, File, Query, UploadFile, status
from sqlalchemy.orm import Session

from app.core.config import Settings, get_settings
from app.database.session import get_db
from app.schemas.upload import APKUploadItem, APKUploadListResponse
from app.services.upload_service import handle_apk_upload, list_uploads

router = APIRouter(prefix="/uploads", tags=["uploads"])


@router.get("", response_model=APKUploadListResponse)
def get_uploads(
    limit: int = Query(default=20, ge=1, le=100),
    db: Session = Depends(get_db),
) -> APKUploadListResponse:
    return list_uploads(db=db, limit=limit)


@router.post("", response_model=APKUploadItem, status_code=status.HTTP_201_CREATED)
async def upload_apk(
    file: UploadFile = File(..., description="Android .apk binary to validate and queue."),
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> APKUploadItem:
    return await handle_apk_upload(db=db, upload=file, settings=settings)
