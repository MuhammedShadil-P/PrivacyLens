"""Phase 5 saved comparisons table (non-destructive).

Revision ID: 0005_phase5_comparisons
Revises: 0004_phase4_security_intel
Create Date: 2026-12-26
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "0005_phase5_comparisons"
down_revision: Union[str, None] = "0004_phase4_security_intel"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "comparisons",
        sa.Column("id", sa.String(length=36), primary_key=True, nullable=False),
        sa.Column(
            "analysis_a_id",
            sa.String(length=36),
            sa.ForeignKey("analysis_jobs.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "analysis_b_id",
            sa.String(length=36),
            sa.ForeignKey("analysis_jobs.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("label", sa.String(length=200), nullable=True),
        sa.Column("summary_json", sa.Text(), nullable=False),
        sa.Column("is_demo", sa.Boolean(), nullable=False, server_default=sa.text("false")),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_comparisons_analysis_a_id", "comparisons", ["analysis_a_id"])
    op.create_index("ix_comparisons_analysis_b_id", "comparisons", ["analysis_b_id"])


def downgrade() -> None:
    op.drop_index("ix_comparisons_analysis_b_id", table_name="comparisons")
    op.drop_index("ix_comparisons_analysis_a_id", table_name="comparisons")
    op.drop_table("comparisons")
