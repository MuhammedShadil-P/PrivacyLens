"""Add real app catalog metadata columns, F-Droid version permissions, and search_cache table.

Revision ID: 0008_real_app_catalog
Revises: 0007_real_user_controls
Create Date: 2026-12-27
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "0008_real_app_catalog"
down_revision: Union[str, None] = "0007_real_user_controls"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column("applications", sa.Column("source_provider", sa.String(length=32), nullable=True))
    op.create_index("ix_applications_source_provider", "applications", ["source_provider"])
    op.add_column("applications", sa.Column("evidence_level", sa.String(length=32), nullable=True))
    op.add_column("applications", sa.Column("icon_url", sa.String(length=500), nullable=True))
    op.add_column("applications", sa.Column("permissions_status", sa.String(length=24), nullable=True))
    op.add_column("applications", sa.Column("raw_permissions_json", sa.Text(), nullable=True))
    op.add_column(
        "applications",
        sa.Column("last_fetched_at", sa.DateTime(timezone=True), nullable=True),
    )

    op.add_column("analysis_results", sa.Column("evidence_level", sa.String(length=32), nullable=True))

    op.add_column("version_history", sa.Column("permissions_json", sa.Text(), nullable=True))
    op.add_column("version_history", sa.Column("source_provider", sa.String(length=32), nullable=True))

    op.create_table(
        "search_cache",
        sa.Column("id", sa.String(length=36), primary_key=True, nullable=False),
        sa.Column("cache_key", sa.String(length=180), nullable=False),
        sa.Column("provider", sa.String(length=32), nullable=False),
        sa.Column("query", sa.String(length=200), nullable=False),
        sa.Column("results_json", sa.Text(), nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_search_cache_cache_key", "search_cache", ["cache_key"], unique=True)
    op.create_index("ix_search_cache_provider", "search_cache", ["provider"])
    op.create_index("ix_search_cache_expires_at", "search_cache", ["expires_at"])


def downgrade() -> None:
    op.drop_index("ix_search_cache_expires_at", table_name="search_cache")
    op.drop_index("ix_search_cache_provider", table_name="search_cache")
    op.drop_index("ix_search_cache_cache_key", table_name="search_cache")
    op.drop_table("search_cache")

    op.drop_column("version_history", "source_provider")
    op.drop_column("version_history", "permissions_json")

    op.drop_column("analysis_results", "evidence_level")

    op.drop_column("applications", "last_fetched_at")
    op.drop_column("applications", "raw_permissions_json")
    op.drop_column("applications", "permissions_status")
    op.drop_column("applications", "icon_url")
    op.drop_index("ix_applications_source_provider", table_name="applications")
    op.drop_column("applications", "evidence_level")
    op.drop_column("applications", "source_provider")
