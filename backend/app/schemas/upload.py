"""APK upload intake schemas."""

from datetime import datetime
from typing import Optional

from pydantic import BaseModel

from app.schemas.common import ORMBaseSchema


class APKUploadItem(ORMBaseSchema):
    id: str
    original_filename: str
    file_size_bytes: int
    sha256_hash: str
    validation_status: str
    validation_notes: Optional[str] = None
    binary_deleted: bool = False
    binary_deleted_at: Optional[datetime] = None
    analysis_job_id: Optional[str] = None
    analysis_status: str
    analysis_note: str
    created_at: datetime


class APKUploadListResponse(BaseModel):
    items: list[APKUploadItem]
    total: int
