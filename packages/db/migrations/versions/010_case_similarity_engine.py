"""case similarity engine mvp 3.2

Revision ID: 010
Revises: 009
Create Date: 2026-06-11
"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "010"
down_revision: Union[str, None] = "009"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "case_similarity_index",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("source_type", sa.String(32), nullable=False),
        sa.Column("source_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("site_code", sa.String(16)),
        sa.Column("alarm_types", postgresql.JSONB(), nullable=False, server_default="[]"),
        sa.Column("correlation_types", postgresql.JSONB(), nullable=False, server_default="[]"),
        sa.Column("board_ids", postgresql.JSONB(), nullable=False, server_default="[]"),
        sa.Column("topology_span", sa.String(256)),
        sa.Column("tags", postgresql.JSONB(), nullable=False, server_default="[]"),
        sa.Column("recommended_runbook_code", sa.String(64)),
        sa.Column("adjacent_sites", postgresql.JSONB(), nullable=False, server_default="[]"),
        sa.Column("summary", sa.Text()),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.UniqueConstraint("source_type", "source_id", name="uq_case_similarity_source"),
    )
    op.create_index("ix_case_similarity_source_type", "case_similarity_index", ["source_type"])
    op.create_index("ix_case_similarity_site_code", "case_similarity_index", ["site_code"])
    op.create_index("ix_case_similarity_created_at", "case_similarity_index", ["created_at"])

    op.create_table(
        "case_similarity_matches",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("query_type", sa.String(32), nullable=False),
        sa.Column("query_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("matched_type", sa.String(32), nullable=False),
        sa.Column("matched_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("score", sa.Float(), nullable=False),
        sa.Column("reasons_json", postgresql.JSONB(), nullable=False, server_default="[]"),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
    )
    op.create_index(
        "ix_case_similarity_matches_query",
        "case_similarity_matches",
        ["query_type", "query_id"],
    )
    op.create_index("ix_case_similarity_matches_created_at", "case_similarity_matches", ["created_at"])


def downgrade() -> None:
    op.drop_table("case_similarity_matches")
    op.drop_table("case_similarity_index")
