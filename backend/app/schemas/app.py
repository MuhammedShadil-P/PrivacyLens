"""Application and Google Play URL inspection schemas."""

from datetime import datetime
from typing import Optional

from pydantic import BaseModel, Field

from app.schemas.common import ORMBaseSchema


class ApplicationSummary(ORMBaseSchema):
    id: str
    package_name: str
    name: str
    developer_name: str
    category: str
    description: Optional[str] = None
    play_store_url: Optional[str] = None
    icon_accent: str
    latest_version_name: Optional[str] = None
    latest_version_code: Optional[int] = None
    is_demo: bool
    data_origin: str
    created_at: datetime


class ApplicationListResponse(BaseModel):
    items: list[ApplicationSummary]
    total: int
    demo_notice: str


class PlayUrlInspectRequest(BaseModel):
    url: str = Field(..., min_length=10, max_length=500)


class PlayUrlInspectResponse(BaseModel):
    valid_url: bool
    package_name: Optional[str] = None
    matched_application: Optional[ApplicationSummary] = None
    binary_available: bool = False
    explanation: str
