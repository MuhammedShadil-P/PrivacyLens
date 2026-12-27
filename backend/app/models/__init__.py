"""Export all SQLAlchemy models so Alembic discovers the complete schema."""

from app.models.analysis import (
    APKCertificate,
    APKComponent,
    AnalysisJob,
    AnalysisResult,
    CodeEvidence,
    Comparison,
    DeclaredPermission,
    IdentityReference,
    Report,
    RiskAssessment,
    SDKDetection,
    VersionHistory,
)
from app.models.application import APKFile, Application, SearchCache, Watchlist
from app.models.user import PasswordResetToken, Session, User, UserPreference

__all__ = [
    "User",
    "Session",
    "PasswordResetToken",
    "UserPreference",
    "Application",
    "APKFile",
    "SearchCache",
    "Watchlist",
    "AnalysisJob",
    "AnalysisResult",
    "DeclaredPermission",
    "APKComponent",
    "APKCertificate",
    "CodeEvidence",
    "Comparison",
    "IdentityReference",
    "RiskAssessment",
    "SDKDetection",
    "VersionHistory",
    "Report",
]
