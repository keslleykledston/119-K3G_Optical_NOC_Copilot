"""knowledge engine mvp 2.2

Revision ID: 005
Revises: 004
Create Date: 2026-06-11
"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "005"
down_revision: Union[str, None] = "004"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "knowledge_records",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("source_type", sa.String(32), nullable=False, server_default="manual"),
        sa.Column("title", sa.String(256), nullable=False),
        sa.Column("summary", sa.Text()),
        sa.Column("root_cause", sa.Text()),
        sa.Column("resolution", sa.Text()),
        sa.Column("site_code", sa.String(16)),
        sa.Column("severity", sa.String(32)),
        sa.Column("tags", postgresql.JSONB(), nullable=False, server_default="[]"),
        sa.Column("confidence", sa.Float()),
        sa.Column("status", sa.String(32), nullable=False, server_default="draft"),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
    )
    op.create_index("ix_knowledge_records_source_type", "knowledge_records", ["source_type"])
    op.create_index("ix_knowledge_records_site_code", "knowledge_records", ["site_code"])
    op.create_index("ix_knowledge_records_status", "knowledge_records", ["status"])
    op.create_index("ix_knowledge_records_severity", "knowledge_records", ["severity"])

    op.create_table(
        "knowledge_links",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("knowledge_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("knowledge_records.id", ondelete="CASCADE"), nullable=False),
        sa.Column("incident_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("incidents.id", ondelete="SET NULL")),
        sa.Column("correlation_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("correlation_results.id", ondelete="SET NULL")),
        sa.Column("alarm_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("alarm_state.id", ondelete="SET NULL")),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
    )
    op.create_index("ix_knowledge_links_knowledge_id", "knowledge_links", ["knowledge_id"])
    op.create_index("ix_knowledge_links_incident_id", "knowledge_links", ["incident_id"])
    op.create_index("ix_knowledge_links_correlation_id", "knowledge_links", ["correlation_id"])
    op.create_index("ix_knowledge_links_alarm_id", "knowledge_links", ["alarm_id"])

    op.create_table(
        "knowledge_tags",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("name", sa.String(64), nullable=False, unique=True),
        sa.Column("category", sa.String(64)),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
    )
    op.create_index("ix_knowledge_tags_name", "knowledge_tags", ["name"])

    op.create_table(
        "runbooks",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("title", sa.String(256), nullable=False),
        sa.Column("category", sa.String(64)),
        sa.Column("description", sa.Text()),
        sa.Column("steps_markdown", sa.Text()),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
    )
    op.create_index("ix_runbooks_category", "runbooks", ["category"])
    op.create_index("ix_runbooks_title", "runbooks", ["title"])


def downgrade() -> None:
    op.drop_table("runbooks")
    op.drop_table("knowledge_tags")
    op.drop_table("knowledge_links")
    op.drop_table("knowledge_records")
