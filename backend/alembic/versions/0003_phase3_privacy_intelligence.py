"""Phase 3 privacy intelligence schema extension (non-destructive).

Revision ID: 0003_phase3_privacy_intelligence
Revises: 0002_phase2_static_analyzer
Create Date: 2026-12-26
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "0003_phase3_privacy_intelligence"
down_revision: Union[str, None] = "0002_phase2_static_analyzer"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "user_preferences",
        sa.Column("experience_mode", sa.String(length=16), nullable=False, server_default="simple"),
    )

    op.add_column("analysis_results", sa.Column("intelligence_json", sa.Text(), nullable=True))

    op.add_column("declared_permissions", sa.Column("sensitivity_tier", sa.String(length=24), nullable=True))
    op.add_column("declared_permissions", sa.Column("purpose_match_status", sa.String(length=40), nullable=True))
    op.add_column("declared_permissions", sa.Column("purpose_reasoning", sa.Text(), nullable=True))
    op.add_column("declared_permissions", sa.Column("purpose_confidence", sa.String(length=16), nullable=True))

    op.alter_column("risk_assessments", "score", existing_type=sa.Float(), nullable=True)
    op.alter_column("risk_assessments", "risk_level", type_=sa.String(length=32))
    op.add_column("risk_assessments", sa.Column("confidence_score", sa.Integer(), nullable=True))
    op.add_column("risk_assessments", sa.Column("confidence_level", sa.String(length=16), nullable=True))
    op.add_column("risk_assessments", sa.Column("evidence_coverage_pct", sa.Integer(), nullable=True))
    op.add_column("risk_assessments", sa.Column("breakdown_json", sa.Text(), nullable=True))
    op.add_column("risk_assessments", sa.Column("relationships_json", sa.Text(), nullable=True))
    op.add_column("risk_assessments", sa.Column("missing_evidence_json", sa.Text(), nullable=True))


def downgrade() -> None:
    op.drop_column("risk_assessments", "missing_evidence_json")
    op.drop_column("risk_assessments", "relationships_json")
    op.drop_column("risk_assessments", "breakdown_json")
    op.drop_column("risk_assessments", "evidence_coverage_pct")
    op.drop_column("risk_assessments", "confidence_level")
    op.drop_column("risk_assessments", "confidence_score")
    op.alter_column("risk_assessments", "risk_level", type_=sa.String(length=24))
    op.alter_column("risk_assessments", "score", existing_type=sa.Float(), nullable=False)

    op.drop_column("declared_permissions", "purpose_confidence")
    op.drop_column("declared_permissions", "purpose_reasoning")
    op.drop_column("declared_permissions", "purpose_match_status")
    op.drop_column("declared_permissions", "sensitivity_tier")

    op.drop_column("analysis_results", "intelligence_json")
    op.drop_column("user_preferences", "experience_mode")
