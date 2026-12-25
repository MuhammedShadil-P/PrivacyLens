"""Phase 2 static APK analyzer schema extension (non-destructive).

Revision ID: 0002_phase2_static_analyzer
Revises: 0001_initial_schema
Create Date: 2026-12-26
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "0002_phase2_static_analyzer"
down_revision: Union[str, None] = "0001_initial_schema"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Extend analysis_jobs for worker tracking and progress
    op.alter_column("analysis_jobs", "engine_version", type_=sa.String(length=48))
    op.add_column("analysis_jobs", sa.Column("progress_pct", sa.Integer(), nullable=False, server_default="0"))
    op.add_column("analysis_jobs", sa.Column("current_step", sa.String(length=120), nullable=True))
    op.add_column("analysis_jobs", sa.Column("error_code", sa.String(length=64), nullable=True))
    op.add_column("analysis_jobs", sa.Column("error_message", sa.Text(), nullable=True))
    op.add_column("analysis_jobs", sa.Column("worker_id", sa.String(length=80), nullable=True))
    op.add_column("analysis_jobs", sa.Column("duration_ms", sa.Integer(), nullable=True))
    op.add_column("analysis_jobs", sa.Column("retry_count", sa.Integer(), nullable=False, server_default="0"))

    # Extend analysis_results for real metadata evidence, signing, and honest nullability
    op.alter_column("analysis_results", "version_name", existing_type=sa.String(length=64), nullable=True)
    op.alter_column("analysis_results", "sensitive_permissions", existing_type=sa.Integer(), nullable=True)
    op.add_column("analysis_results", sa.Column("package_name", sa.String(length=180), nullable=True))
    op.add_column("analysis_results", sa.Column("app_label", sa.String(length=200), nullable=True))
    op.add_column("analysis_results", sa.Column("max_sdk", sa.Integer(), nullable=True))
    op.add_column("analysis_results", sa.Column("compile_sdk", sa.Integer(), nullable=True))
    op.add_column("analysis_results", sa.Column("platform_build_version", sa.String(length=64), nullable=True))
    op.add_column("analysis_results", sa.Column("sha256_hash", sa.String(length=64), nullable=True))
    op.add_column("analysis_results", sa.Column("file_size_bytes", sa.BigInteger(), nullable=True))
    op.add_column("analysis_results", sa.Column("manifest_present", sa.Boolean(), nullable=True))
    op.add_column("analysis_results", sa.Column("total_components", sa.Integer(), nullable=False, server_default="0"))
    op.add_column("analysis_results", sa.Column("total_certificates", sa.Integer(), nullable=False, server_default="0"))
    op.add_column("analysis_results", sa.Column("metadata_json", sa.Text(), nullable=True))
    op.add_column("analysis_results", sa.Column("signing_summary_json", sa.Text(), nullable=True))
    op.add_column("analysis_results", sa.Column("extraction_status_json", sa.Text(), nullable=True))
    op.add_column("analysis_results", sa.Column("limitations_json", sa.Text(), nullable=True))
    op.add_column("analysis_results", sa.Column("application_flags_json", sa.Text(), nullable=True))
    op.add_column("analysis_results", sa.Column("application_metadata_json", sa.Text(), nullable=True))
    op.create_index("ix_analysis_results_package_name", "analysis_results", ["package_name"])
    op.create_index("ix_analysis_results_sha256_hash", "analysis_results", ["sha256_hash"])

    # Extend declared_permissions so Phase 2 records never fabricate Phase 3 intelligence
    op.alter_column("declared_permissions", "permission_name", type_=sa.String(length=220))
    op.alter_column("declared_permissions", "category", existing_type=sa.String(length=64), nullable=True)
    op.alter_column("declared_permissions", "protection_level", existing_type=sa.String(length=32), nullable=True)
    op.alter_column("declared_permissions", "plain_explanation", existing_type=sa.Text(), nullable=True)
    op.alter_column("declared_permissions", "is_sensitive", existing_type=sa.Boolean(), nullable=True)
    op.add_column(
        "declared_permissions",
        sa.Column("source", sa.String(length=64), nullable=False, server_default="AndroidManifest.xml"),
    )
    op.add_column("declared_permissions", sa.Column("source_element", sa.String(length=64), nullable=True))
    op.add_column(
        "declared_permissions",
        sa.Column("occurrence_count", sa.Integer(), nullable=False, server_default="1"),
    )
    op.add_column("declared_permissions", sa.Column("max_sdk_version", sa.Integer(), nullable=True))
    op.add_column(
        "declared_permissions",
        sa.Column("extraction_status", sa.String(length=24), nullable=False, server_default="extracted"),
    )

    # New table: apk_components
    op.create_table(
        "apk_components",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column(
            "analysis_result_id",
            sa.String(length=36),
            sa.ForeignKey("analysis_results.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("component_type", sa.String(length=24), nullable=False),
        sa.Column("name", sa.String(length=300), nullable=False),
        sa.Column("exported_status", sa.String(length=16), nullable=False, server_default="unknown"),
        sa.Column("permission", sa.String(length=220), nullable=True),
        sa.Column("intent_filters_json", sa.Text(), nullable=True),
        sa.Column("source", sa.String(length=64), nullable=False, server_default="AndroidManifest.xml"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_apk_components_analysis_result_id", "apk_components", ["analysis_result_id"])
    op.create_index("ix_apk_components_component_type", "apk_components", ["component_type"])

    # New table: apk_certificates
    op.create_table(
        "apk_certificates",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column(
            "analysis_result_id",
            sa.String(length=36),
            sa.ForeignKey("analysis_results.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("status", sa.String(length=24), nullable=False, server_default="extracted"),
        sa.Column("subject", sa.Text(), nullable=True),
        sa.Column("issuer", sa.Text(), nullable=True),
        sa.Column("serial_number", sa.String(length=128), nullable=True),
        sa.Column("valid_from", sa.String(length=64), nullable=True),
        sa.Column("valid_until", sa.String(length=64), nullable=True),
        sa.Column("sha256_fingerprint", sa.String(length=64), nullable=True),
        sa.Column("sha1_fingerprint", sa.String(length=40), nullable=True),
        sa.Column("signature_algorithm", sa.String(length=80), nullable=True),
        sa.Column("signature_schemes_json", sa.Text(), nullable=True),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.Column("source", sa.String(length=80), nullable=False, server_default="APK signing metadata"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_apk_certificates_analysis_result_id", "apk_certificates", ["analysis_result_id"])
    op.create_index("ix_apk_certificates_sha256_fingerprint", "apk_certificates", ["sha256_fingerprint"])


def downgrade() -> None:
    op.drop_table("apk_certificates")
    op.drop_table("apk_components")

    op.drop_column("declared_permissions", "extraction_status")
    op.drop_column("declared_permissions", "max_sdk_version")
    op.drop_column("declared_permissions", "occurrence_count")
    op.drop_column("declared_permissions", "source_element")
    op.drop_column("declared_permissions", "source")
    op.alter_column("declared_permissions", "is_sensitive", existing_type=sa.Boolean(), nullable=False)
    op.alter_column("declared_permissions", "plain_explanation", existing_type=sa.Text(), nullable=False)
    op.alter_column("declared_permissions", "protection_level", existing_type=sa.String(length=32), nullable=False)
    op.alter_column("declared_permissions", "category", existing_type=sa.String(length=64), nullable=False)
    op.alter_column("declared_permissions", "permission_name", type_=sa.String(length=180))

    op.drop_index("ix_analysis_results_sha256_hash", table_name="analysis_results")
    op.drop_index("ix_analysis_results_package_name", table_name="analysis_results")
    op.drop_column("analysis_results", "application_metadata_json")
    op.drop_column("analysis_results", "application_flags_json")
    op.drop_column("analysis_results", "limitations_json")
    op.drop_column("analysis_results", "extraction_status_json")
    op.drop_column("analysis_results", "signing_summary_json")
    op.drop_column("analysis_results", "metadata_json")
    op.drop_column("analysis_results", "total_certificates")
    op.drop_column("analysis_results", "total_components")
    op.drop_column("analysis_results", "manifest_present")
    op.drop_column("analysis_results", "file_size_bytes")
    op.drop_column("analysis_results", "sha256_hash")
    op.drop_column("analysis_results", "platform_build_version")
    op.drop_column("analysis_results", "compile_sdk")
    op.drop_column("analysis_results", "max_sdk")
    op.drop_column("analysis_results", "app_label")
    op.drop_column("analysis_results", "package_name")
    op.alter_column("analysis_results", "sensitive_permissions", existing_type=sa.Integer(), nullable=False)
    op.alter_column("analysis_results", "version_name", existing_type=sa.String(length=64), nullable=False)

    op.drop_column("analysis_jobs", "retry_count")
    op.drop_column("analysis_jobs", "duration_ms")
    op.drop_column("analysis_jobs", "worker_id")
    op.drop_column("analysis_jobs", "error_message")
    op.drop_column("analysis_jobs", "error_code")
    op.drop_column("analysis_jobs", "current_step")
    op.drop_column("analysis_jobs", "progress_pct")
    op.alter_column("analysis_jobs", "engine_version", type_=sa.String(length=32))
