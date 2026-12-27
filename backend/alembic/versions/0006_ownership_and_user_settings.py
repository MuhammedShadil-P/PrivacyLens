"""Add per-user/per-guest owner_key columns for strict data isolation (non-destructive).

Revision ID: 0006_ownership_and_user_settings
Revises: 0005_phase5_comparisons
Create Date: 2026-12-27
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "0006_ownership_and_user_settings"
down_revision: Union[str, None] = "0005_phase5_comparisons"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column("apk_files", sa.Column("owner_key", sa.String(length=80), nullable=True))
    op.create_index("ix_apk_files_owner_key", "apk_files", ["owner_key"])

    op.add_column("analysis_jobs", sa.Column("owner_key", sa.String(length=80), nullable=True))
    op.create_index("ix_analysis_jobs_owner_key", "analysis_jobs", ["owner_key"])

    op.add_column("comparisons", sa.Column("owner_key", sa.String(length=80), nullable=True))
    op.create_index("ix_comparisons_owner_key", "comparisons", ["owner_key"])

    op.add_column("identity_references", sa.Column("owner_key", sa.String(length=80), nullable=True))
    op.create_index("ix_identity_references_owner_key", "identity_references", ["owner_key"])

    op.add_column("user_preferences", sa.Column("owner_key", sa.String(length=80), nullable=True))
    op.create_index("ix_user_preferences_owner_key", "user_preferences", ["owner_key"])


def downgrade() -> None:
    op.drop_index("ix_user_preferences_owner_key", table_name="user_preferences")
    op.drop_column("user_preferences", "owner_key")

    op.drop_index("ix_identity_references_owner_key", table_name="identity_references")
    op.drop_column("identity_references", "owner_key")

    op.drop_index("ix_comparisons_owner_key", table_name="comparisons")
    op.drop_column("comparisons", "owner_key")

    op.drop_index("ix_analysis_jobs_owner_key", table_name="analysis_jobs")
    op.drop_column("analysis_jobs", "owner_key")

    op.drop_index("ix_apk_files_owner_key", table_name="apk_files")
    op.drop_column("apk_files", "owner_key")
