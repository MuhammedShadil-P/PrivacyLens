"""Application, real-store search, open-report, and Google Play URL inspection schemas."""

from datetime import datetime
from typing import Literal, Optional

from pydantic import BaseModel, Field

from app.schemas.common import ORMBaseSchema

EvidenceLevel = Literal["play_store_disclosure", "fdroid_metadata", "apk_analysis", "demo"]


class ApplicationSummary(ORMBaseSchema):
    id: str
    package_name: str
    name: str
    developer_name: str
    category: str
    description: Optional[str] = None
    play_store_url: Optional[str] = None
    icon_accent: str
    icon_url: Optional[str] = None
    latest_version_name: Optional[str] = None
    latest_version_code: Optional[int] = None
    source_provider: Optional[str] = None
    evidence_level: Optional[str] = None
    permissions_status: Optional[str] = None
    last_fetched_at: Optional[datetime] = None
    is_demo: bool
    data_origin: str
    created_at: datetime


class AppSearchItem(BaseModel):
    id: Optional[str] = None
    package_name: str
    name: str
    developer_name: str
    category: str
    description: Optional[str] = None
    play_store_url: Optional[str] = None
    icon_accent: str = "violet"
    icon_url: Optional[str] = None
    latest_version_name: Optional[str] = None
    source_provider: str = "google_play"  # "google_play" | "fdroid" | "demo"
    evidence_level: str = "play_store_disclosure"
    permissions_status: Optional[str] = None
    is_demo: bool = False
    is_cached: bool = False


class ApplicationListResponse(BaseModel):
    items: list[AppSearchItem]
    total: int
    demo_notice: str
    warning: Optional[str] = None
    source_filter: str = "all"
    include_demo: bool = False


class OpenAppRequest(BaseModel):
    package_name: str = Field(..., min_length=3, max_length=180)
    source: Literal["google_play", "fdroid", "auto"] = "auto"


class OpenAppResponse(BaseModel):
    application: ApplicationSummary
    analysis_job_id: str
    evidence_level: str
    permissions_status: str
    permissions_count: int
    cache_status: str  # "cached" | "refreshed" | "fdroid_local"
    message: str


class PlayUrlInspectRequest(BaseModel):
    url: str = Field(..., min_length=10, max_length=500)


class PlayUrlInspectResponse(BaseModel):
    valid_url: bool
    package_name: Optional[str] = None
    matched_application: Optional[ApplicationSummary] = None
    binary_available: bool = False
    evidence_level: Optional[str] = None
    permissions_status: Optional[str] = None
    explanation: str
