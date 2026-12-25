"""Analysis job, permission, SDK, risk, and report schemas."""

from datetime import datetime
from typing import Optional

from pydantic import BaseModel

from app.schemas.app import ApplicationSummary
from app.schemas.common import ORMBaseSchema


class DeclaredPermissionSchema(ORMBaseSchema):
    id: str
    permission_name: str
    category: str
    protection_level: str
    plain_explanation: str
    is_sensitive: bool


class RiskAssessmentSchema(ORMBaseSchema):
    score: float
    risk_level: str
    methodology_version: str
    rationale: str
    is_demo: bool


class SDKDetectionSchema(ORMBaseSchema):
    id: str
    sdk_name: str
    sdk_category: str
    vendor: Optional[str] = None
    privacy_note: str
    confidence: str


class VersionHistorySchema(ORMBaseSchema):
    id: str
    version_name: str
    version_code: Optional[int] = None
    released_note: Optional[str] = None
    permissions_count: int
    risk_score: Optional[float] = None
    is_demo: bool


class AnalysisSummary(BaseModel):
    id: str
    status: str
    status_message: Optional[str] = None
    engine_version: str
    is_demo: bool
    created_at: datetime
    completed_at: Optional[datetime] = None
    application: Optional[ApplicationSummary] = None
    report_title: Optional[str] = None
    total_permissions: int = 0
    sensitive_permissions: int = 0
    detected_sdks_count: int = 0
    risk_score: Optional[float] = None
    risk_level: Optional[str] = None


class AnalysisListResponse(BaseModel):
    items: list[AnalysisSummary]
    total: int
    demo_notice: str


class AnalysisDetailResponse(BaseModel):
    id: str
    status: str
    status_message: Optional[str] = None
    engine_version: str
    is_demo: bool
    created_at: datetime
    completed_at: Optional[datetime] = None
    application: Optional[ApplicationSummary] = None
    report_title: Optional[str] = None
    version_name: Optional[str] = None
    min_sdk: Optional[int] = None
    target_sdk: Optional[int] = None
    summary: Optional[str] = None
    disclaimer: str
    total_permissions: int = 0
    sensitive_permissions: int = 0
    detected_sdks_count: int = 0
    risk_assessment: Optional[RiskAssessmentSchema] = None
    permissions: list[DeclaredPermissionSchema] = []
    sdks: list[SDKDetectionSchema] = []
    version_history: list[VersionHistorySchema] = []
