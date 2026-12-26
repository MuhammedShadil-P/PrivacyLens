"""Phase 4 advanced security intelligence schema extension (non-destructive).

Revision ID: 0004_phase4_security_intel
Revises: 0003_phase3_privacy_intelligence
Create Date: 2026-12-26
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "0004_phase4_security_intel"
down_revision: Union[str, None] = "0003_phase3_privacy_intelligence"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column("analysis_results", sa.Column("dex_summary_json", sa.Text(), nullable=True))
    op.add_column("analysis_results", sa.Column("identity_json", sa.Text(), nullable=True))

    op.add_column("sdk_detections", sa.Column("matched_evidence", sa.Text(), nullable=True))
    op.add_column("sdk_detections", sa.Column("doc_url", sa.String(length=255), nullable=True))
    op.add_column("sdk_detections", sa.Column("source", sa.String(length=64), nullable=True))

    op.create_table(
        "code_evidence",
        sa.Column("id", sa.String(length=36), primary_key=True, nullable=False),
        sa.Column(
            "analysis_result_id",
            sa.String(length=36),
            sa.ForeignKey("analysis_results.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("category", sa.String(length=64), nullable=False),
        sa.Column("api_signature", sa.String(length=220), nullable=False),
        sa.Column("indicator_type", sa.String(length=40), nullable=False, server_default="api_reference"),
        sa.Column("matched_class", sa.String(length=300), nullable=True),
        sa.Column("dex_file", sa.String(length=64), nullable=True),
        sa.Column("evidence_note", sa.Text(), nullable=False),
        sa.Column("confidence", sa.String(length=24), nullable=False, server_default="medium"),
        sa.Column("source", sa.String(length=48), nullable=False, server_default="androguard_dex"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_code_evidence_analysis_result_id", "code_evidence", ["analysis_result_id"])
    op.create_index("ix_code_evidence_category", "code_evidence", ["category"])

    op.create_table(
        "identity_references",
        sa.Column("id", sa.String(length=36), primary_key=True, nullable=False),
        sa.Column("package_name", sa.String(length=180), nullable=False),
        sa.Column("display_name", sa.String(length=200), nullable=False),
        sa.Column("developer_name", sa.String(length=160), nullable=True),
        sa.Column("expected_cert_sha256", sa.String(length=64), nullable=True),
        sa.Column("distribution_source", sa.String(length=80), nullable=False, server_default="user_submitted"),
        sa.Column("verification_status", sa.String(length=32), nullable=False, server_default="unverified"),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.Column("is_demo", sa.Boolean(), nullable=False, server_default=sa.text("false")),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_identity_references_package_name", "identity_references", ["package_name"])
    op.create_index("ix_identity_references_is_demo", "identity_references", ["is_demo"])


def downgrade() -> None:
    op.drop_index("ix_identity_references_is_demo", table_name="identity_references")
    op.drop_index("ix_identity_references_package_name", table_name="identity_references")
    op.drop_table("identity_references")

    op.drop_index("ix_code_evidence_category", table_name="code_evidence")
    op.drop_index("ix_code_evidence_analysis_result_id", table_name="code_evidence")
    op.drop_table("code_evidence")

    op.drop_column("sdk_detections", "source")
    op.drop_column("sdk_detections", "doc_url")
    op.drop_column("sdk_detections", "matched_evidence")

    op.drop_column("analysis_results", "identity_json")
    op.drop_column("analysis_results", "dex_summary_json")
