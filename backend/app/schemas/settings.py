"""Settings and preference schemas."""

from typing import Literal

from pydantic import BaseModel

ThemeMode = Literal["light", "dark", "system"]


class SettingsResponse(BaseModel):
    app_name: str
    version: str
    phase: str
    environment: str
    theme_mode: ThemeMode
    demo_mode_enabled: bool
    notifications_enabled: bool
    max_upload_size_mb: int
    allowed_extensions: list[str]
    analysis_engine_status: str
    analysis_engine_message: str


class SettingsUpdateRequest(BaseModel):
    theme_mode: ThemeMode | None = None
    notifications_enabled: bool | None = None
