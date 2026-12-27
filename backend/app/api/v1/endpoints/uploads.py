"""APK upload intake endpoints (validate and store only, never execute)."""

from fastapi import APIRouter, Depends, File, HTTPException, Query, UploadFile, status
from sqlalchemy.orm import Session

from app.core.config import Settings, get_settings
from app.core.ownership import get_or_create_owner_key, get_owner_key
from app.database.session import get_db
from app.schemas.upload import APKUploadItem, APKUploadListResponse
from app.services.upload_service import delete_upload, handle_apk_upload, list_uploads

router = APIRouter(prefix="/uploads", tags=["uploads"])


@router.get("", response_model=APKUploadListResponse)
def get_uploads(
    limit: int = Query(default=20, ge=1, le=100),
    db: Session = Depends(get_db),
    owner_key: str | None = Depends(get_owner_key),
) -> APKUploadListResponse:
    return list_uploads(db=db, limit=limit, owner_key=owner_key)


@router.post("", response_model=APKUploadItem, status_code=status.HTTP_201_CREATED)
async def upload_apk(
    file: UploadFile = File(..., description="Android .apk binary to validate and queue."),
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
    owner_key: str = Depends(get_or_create_owner_key),
) -> APKUploadItem:
    return await handle_apk_upload(db=db, upload=file, settings=settings, owner_key=owner_key)


@router.delete("/{upload_id}", status_code=status.HTTP_204_NO_CONTENT)
def remove_upload(
    upload_id: str,
    db: Session = Depends(get_db),
    owner_key: str | None = Depends(get_owner_key),
) -> None:
    if not owner_key:
        raise HTTPException(status_code=403, detail="You do not have permission to delete this upload.")
    delete_upload(db=db, upload_id=upload_id, owner_key=owner_key)
