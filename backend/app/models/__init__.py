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
from app.models.application import APKFile, Application, Watchlist
from app.models.user import PasswordResetToken, Session, User, UserPreference

__all__ = [
    "User",
    "Session",
    "PasswordResetToken",
    "UserPreference",
    "Application",
    "APKFile",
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
