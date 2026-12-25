"""Export all SQLAlchemy models so Alembic discovers the complete schema."""

from app.models.analysis import (
    APKCertificate,
    APKComponent,
    AnalysisJob,
    AnalysisResult,
    DeclaredPermission,
    Report,
    RiskAssessment,
    SDKDetection,
    VersionHistory,
)
from app.models.application import APKFile, Application, Watchlist
from app.models.user import Session, User, UserPreference

__all__ = [
    "User",
    "Session",
    "UserPreference",
    "Application",
    "APKFile",
    "Watchlist",
    "AnalysisJob",
    "AnalysisResult",
    "DeclaredPermission",
    "APKComponent",
    "APKCertificate",
    "RiskAssessment",
    "SDKDetection",
    "VersionHistory",
    "Report",
]
