"""rca workflow engine mvp 3.1

Revision ID: 009
Revises: 008
Create Date: 2026-06-11
"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "009"
down_revision: Union[str, None] = "008"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "rca_reports",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("incident_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("incidents.id", ondelete="CASCADE"), nullable=False),
        sa.Column("ai_report_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("ai_reports.id", ondelete="SET NULL")),
        sa.Column("status", sa.String(32), nullable=False, server_default="draft"),
        sa.Column("title", sa.String(256), nullable=False),
        sa.Column("summary", sa.Text()),
        sa.Column("root_cause", sa.Text()),
        sa.Column("impact", sa.Text()),
        sa.Column("timeline", postgresql.JSONB(), nullable=False, server_default="[]"),
        sa.Column("corrective_actions", sa.Text()),
        sa.Column("preventive_actions", sa.Text()),
        sa.Column("confidence", sa.Float()),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("approved_at", sa.DateTime(timezone=True)),
        sa.Column("approved_by", sa.String(128)),
    )
    op.create_index("ix_rca_reports_incident_id", "rca_reports", ["incident_id"])
    op.create_index("ix_rca_reports_ai_report_id", "rca_reports", ["ai_report_id"])
    op.create_index("ix_rca_reports_status", "rca_reports", ["status"])
    op.create_index("ix_rca_reports_created_at", "rca_reports", ["created_at"])

    op.create_table(
        "rca_comments",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("rca_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("rca_reports.id", ondelete="CASCADE"), nullable=False),
        sa.Column("comment", sa.Text(), nullable=False),
        sa.Column("author", sa.String(128), nullable=False, server_default="noc"),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
    )
    op.create_index("ix_rca_comments_rca_id", "rca_comments", ["rca_id"])

    op.create_table(
        "rca_links",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("rca_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("rca_reports.id", ondelete="CASCADE"), nullable=False),
        sa.Column("knowledge_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("knowledge_records.id", ondelete="SET NULL")),
        sa.Column("runbook_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("runbook_templates.id", ondelete="SET NULL")),
        sa.Column("correlation_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("correlation_results.id", ondelete="SET NULL")),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
    )
    op.create_index("ix_rca_links_rca_id", "rca_links", ["rca_id"])
    op.create_index("ix_rca_links_knowledge_id", "rca_links", ["knowledge_id"])
    op.create_index("ix_rca_links_runbook_id", "rca_links", ["runbook_id"])
    op.create_index("ix_rca_links_correlation_id", "rca_links", ["correlation_id"])


def downgrade() -> None:
    op.drop_table("rca_links")
    op.drop_table("rca_comments")
    op.drop_table("rca_reports")
