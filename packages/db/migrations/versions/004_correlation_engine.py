"""correlation engine mvp 2.1

Revision ID: 004
Revises: 003
Create Date: 2026-06-11
"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "004"
down_revision: Union[str, None] = "003"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "correlation_rules",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("name", sa.String(64), nullable=False, unique=True),
        sa.Column("description", sa.Text()),
        sa.Column("enabled", sa.Boolean(), nullable=False, server_default="true"),
        sa.Column("priority", sa.Integer(), server_default="100"),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
    )
    op.create_index("ix_correlation_rules_name", "correlation_rules", ["name"])

    op.create_table(
        "correlation_results",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("rule_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("correlation_rules.id"), nullable=False),
        sa.Column("correlation_type", sa.String(64), nullable=False),
        sa.Column("confidence", sa.Float(), nullable=False),
        sa.Column("site_code", sa.String(16)),
        sa.Column("affected_sites", postgresql.JSONB(), nullable=False, server_default="[]"),
        sa.Column("incident_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("incidents.id", ondelete="SET NULL")),
        sa.Column("evidence_json", postgresql.JSONB(), nullable=False, server_default="{}"),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
    )
    op.create_index("ix_correlation_results_rule_id", "correlation_results", ["rule_id"])
    op.create_index("ix_correlation_results_site_code", "correlation_results", ["site_code"])
    op.create_index("ix_correlation_results_created_at", "correlation_results", ["created_at"])
    op.create_index("ix_correlation_results_correlation_type", "correlation_results", ["correlation_type"])

    op.create_table(
        "event_groups",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("group_type", sa.String(64), nullable=False),
        sa.Column("site_code", sa.String(16)),
        sa.Column("status", sa.String(32), nullable=False, server_default="open"),
        sa.Column("opened_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
        sa.Column("closed_at", sa.DateTime(timezone=True)),
    )
    op.create_index("ix_event_groups_site_code", "event_groups", ["site_code"])
    op.create_index("ix_event_groups_status", "event_groups", ["status"])
    op.create_index("ix_event_groups_group_type", "event_groups", ["group_type"])

    op.create_table(
        "event_group_members",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("group_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("event_groups.id", ondelete="CASCADE"), nullable=False),
        sa.Column("alarm_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("alarm_state.id", ondelete="CASCADE"), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
        sa.UniqueConstraint("group_id", "alarm_id", name="uq_event_group_member"),
    )
    op.create_index("ix_event_group_members_group_id", "event_group_members", ["group_id"])
    op.create_index("ix_event_group_members_alarm_id", "event_group_members", ["alarm_id"])


def downgrade() -> None:
    op.drop_table("event_group_members")
    op.drop_table("event_groups")
    op.drop_table("correlation_results")
    op.drop_table("correlation_rules")
