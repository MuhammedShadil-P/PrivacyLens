"""Initial PrivacyLens Phase 1 schema (13 foundation tables).

Revision ID: 0001_initial_schema
Revises:
Create Date: 2026-12-25
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "0001_initial_schema"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "users",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column("email", sa.String(length=255), nullable=False),
        sa.Column("display_name", sa.String(length=120), nullable=False),
        sa.Column("hashed_password", sa.String(length=255), nullable=True),
        sa.Column("role", sa.String(length=32), nullable=False, server_default="user"),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_users_email", "users", ["email"], unique=True)

    op.create_table(
        "applications",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column("package_name", sa.String(length=180), nullable=False),
        sa.Column("name", sa.String(length=160), nullable=False),
        sa.Column("developer_name", sa.String(length=160), nullable=False, server_default="Unknown"),
        sa.Column("category", sa.String(length=80), nullable=False, server_default="Utilities"),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("play_store_url", sa.String(length=500), nullable=True),
        sa.Column("icon_accent", sa.String(length=32), nullable=False, server_default="violet"),
        sa.Column("latest_version_name", sa.String(length=64), nullable=True),
        sa.Column("latest_version_code", sa.BigInteger(), nullable=True),
        sa.Column("is_demo", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("data_origin", sa.String(length=24), nullable=False, server_default="USER_UPLOAD"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_applications_package_name", "applications", ["package_name"], unique=True)
    op.create_index("ix_applications_name", "applications", ["name"])
    op.create_index("ix_applications_category", "applications", ["category"])
    op.create_index("ix_applications_is_demo", "applications", ["is_demo"])

    op.create_table(
        "sessions",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column("user_id", sa.String(length=36), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("token_hash", sa.String(length=128), nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("revoked", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_sessions_user_id", "sessions", ["user_id"])
    op.create_index("ix_sessions_token_hash", "sessions", ["token_hash"], unique=True)

    op.create_table(
        "user_preferences",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column("user_id", sa.String(length=36), sa.ForeignKey("users.id", ondelete="CASCADE"), unique=True, nullable=True),
        sa.Column("preference_key", sa.String(length=64), nullable=False, server_default="default"),
        sa.Column("theme_mode", sa.String(length=16), nullable=False, server_default="system"),
        sa.Column("demo_mode_enabled", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("notifications_enabled", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_user_preferences_preference_key", "user_preferences", ["preference_key"], unique=True)

    op.create_table(
        "apk_files",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column("application_id", sa.String(length=36), sa.ForeignKey("applications.id", ondelete="SET NULL"), nullable=True),
        sa.Column("original_filename", sa.String(length=220), nullable=False),
        sa.Column("stored_filename", sa.String(length=120), nullable=False, unique=True),
        sa.Column("storage_path", sa.String(length=500), nullable=False),
        sa.Column("file_size_bytes", sa.BigInteger(), nullable=False),
        sa.Column("sha256_hash", sa.String(length=64), nullable=False),
        sa.Column("content_type", sa.String(length=120), nullable=False),
        sa.Column("validation_status", sa.String(length=32), nullable=False, server_default="validated"),
        sa.Column("validation_notes", sa.Text(), nullable=True),
        sa.Column("is_demo", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_apk_files_application_id", "apk_files", ["application_id"])
    op.create_index("ix_apk_files_sha256_hash", "apk_files", ["sha256_hash"])

    op.create_table(
        "watchlists",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column("user_id", sa.String(length=36), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("application_id", sa.String(length=36), sa.ForeignKey("applications.id", ondelete="CASCADE"), nullable=False),
        sa.Column("notify_on_permission_change", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("user_id", "application_id", name="uq_watchlist_user_app"),
    )
    op.create_index("ix_watchlists_user_id", "watchlists", ["user_id"])
    op.create_index("ix_watchlists_application_id", "watchlists", ["application_id"])

    op.create_table(
        "analysis_jobs",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column("application_id", sa.String(length=36), sa.ForeignKey("applications.id", ondelete="SET NULL"), nullable=True),
        sa.Column("apk_file_id", sa.String(length=36), sa.ForeignKey("apk_files.id", ondelete="SET NULL"), nullable=True),
        sa.Column("status", sa.String(length=32), nullable=False, server_default="queued_phase1"),
        sa.Column("status_message", sa.Text(), nullable=True),
        sa.Column("engine_version", sa.String(length=32), nullable=False, server_default="phase1-intake"),
        sa.Column("is_demo", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("started_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_analysis_jobs_application_id", "analysis_jobs", ["application_id"])
    op.create_index("ix_analysis_jobs_apk_file_id", "analysis_jobs", ["apk_file_id"])
    op.create_index("ix_analysis_jobs_status", "analysis_jobs", ["status"])
    op.create_index("ix_analysis_jobs_is_demo", "analysis_jobs", ["is_demo"])

    op.create_table(
        "analysis_results",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column("analysis_job_id", sa.String(length=36), sa.ForeignKey("analysis_jobs.id", ondelete="CASCADE"), nullable=False, unique=True),
        sa.Column("version_name", sa.String(length=64), nullable=False),
        sa.Column("version_code", sa.BigInteger(), nullable=True),
        sa.Column("min_sdk", sa.Integer(), nullable=True),
        sa.Column("target_sdk", sa.Integer(), nullable=True),
        sa.Column("summary", sa.Text(), nullable=False),
        sa.Column("disclaimer", sa.Text(), nullable=False),
        sa.Column("total_permissions", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("sensitive_permissions", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("detected_sdks_count", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("is_demo", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    )

    op.create_table(
        "declared_permissions",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column("analysis_result_id", sa.String(length=36), sa.ForeignKey("analysis_results.id", ondelete="CASCADE"), nullable=False),
        sa.Column("permission_name", sa.String(length=180), nullable=False),
        sa.Column("category", sa.String(length=64), nullable=False),
        sa.Column("protection_level", sa.String(length=32), nullable=False, server_default="normal"),
        sa.Column("plain_explanation", sa.Text(), nullable=False),
        sa.Column("is_sensitive", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_declared_permissions_analysis_result_id", "declared_permissions", ["analysis_result_id"])
    op.create_index("ix_declared_permissions_permission_name", "declared_permissions", ["permission_name"])
    op.create_index("ix_declared_permissions_category", "declared_permissions", ["category"])

    op.create_table(
        "risk_assessments",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column("analysis_result_id", sa.String(length=36), sa.ForeignKey("analysis_results.id", ondelete="CASCADE"), nullable=False, unique=True),
        sa.Column("score", sa.Float(), nullable=False),
        sa.Column("risk_level", sa.String(length=24), nullable=False),
        sa.Column("methodology_version", sa.String(length=32), nullable=False, server_default="demo-v0"),
        sa.Column("rationale", sa.Text(), nullable=False),
        sa.Column("is_demo", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_risk_assessments_risk_level", "risk_assessments", ["risk_level"])

    op.create_table(
        "sdk_detections",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column("analysis_result_id", sa.String(length=36), sa.ForeignKey("analysis_results.id", ondelete="CASCADE"), nullable=False),
        sa.Column("sdk_name", sa.String(length=120), nullable=False),
        sa.Column("sdk_category", sa.String(length=64), nullable=False),
        sa.Column("vendor", sa.String(length=120), nullable=True),
        sa.Column("privacy_note", sa.Text(), nullable=False),
        sa.Column("confidence", sa.String(length=24), nullable=False, server_default="demo"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_sdk_detections_analysis_result_id", "sdk_detections", ["analysis_result_id"])

    op.create_table(
        "version_history",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column("application_id", sa.String(length=36), sa.ForeignKey("applications.id", ondelete="CASCADE"), nullable=False),
        sa.Column("version_name", sa.String(length=64), nullable=False),
        sa.Column("version_code", sa.BigInteger(), nullable=True),
        sa.Column("released_note", sa.Text(), nullable=True),
        sa.Column("permissions_count", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("risk_score", sa.Float(), nullable=True),
        sa.Column("is_demo", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_version_history_application_id", "version_history", ["application_id"])

    op.create_table(
        "reports",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column("analysis_job_id", sa.String(length=36), sa.ForeignKey("analysis_jobs.id", ondelete="CASCADE"), nullable=False, unique=True),
        sa.Column("title", sa.String(length=200), nullable=False),
        sa.Column("format", sa.String(length=24), nullable=False, server_default="web"),
        sa.Column("is_demo", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("storage_key", sa.String(length=255), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    )


def downgrade() -> None:
    op.drop_table("reports")
    op.drop_table("version_history")
    op.drop_table("sdk_detections")
    op.drop_table("risk_assessments")
    op.drop_table("declared_permissions")
    op.drop_table("analysis_results")
    op.drop_table("analysis_jobs")
    op.drop_table("watchlists")
    op.drop_table("apk_files")
    op.drop_table("user_preferences")
    op.drop_table("sessions")
    op.drop_table("applications")
    op.drop_table("users")
