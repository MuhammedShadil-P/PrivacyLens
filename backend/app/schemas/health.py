"""Health endpoint schema."""

from datetime import datetime
from typing import Optional

from pydantic import BaseModel


class DatabaseStatus(BaseModel):
    status: str
    error_type: Optional[str] = None


class HealthResponse(BaseModel):
    status: str
    service: str
    version: str
    phase: str
    environment: str
    analysis_engine_available: bool
    analysis_engine_note: str
    database: DatabaseStatus
    uptime_seconds: float
    timestamp: datetime
