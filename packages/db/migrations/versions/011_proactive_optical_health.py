"""proactive optical health mvp 3.3

Revision ID: 011
Revises: 010
Create Date: 2026-06-11
"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "011"
down_revision: Union[str, None] = "010"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "optical_health_checks",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("site_code", sa.String(16), nullable=False),
        sa.Column("board_id", sa.String(128)),
        sa.Column("port", sa.String(128)),
        sa.Column("metric_type", sa.String(64), nullable=False),
        sa.Column("current_value", sa.Float()),
        sa.Column("baseline_value", sa.Float()),
        sa.Column("deviation_percent", sa.Float()),
        sa.Column("status", sa.String(32), nullable=False, server_default="unknown"),
        sa.Column("reason", sa.Text()),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
    )
    op.create_index("ix_optical_health_checks_site_code", "optical_health_checks", ["site_code"])
    op.create_index("ix_optical_health_checks_status", "optical_health_checks", ["status"])
    op.create_index("ix_optical_health_checks_created_at", "optical_health_checks", ["created_at"])

    op.create_table(
        "optical_health_trends",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("site_code", sa.String(16), nullable=False),
        sa.Column("board_id", sa.String(128)),
        sa.Column("port", sa.String(128)),
        sa.Column("metric_type", sa.String(64), nullable=False),
        sa.Column("window_minutes", sa.Integer(), nullable=False, server_default="30"),
        sa.Column("min_value", sa.Float()),
        sa.Column("max_value", sa.Float()),
        sa.Column("avg_value", sa.Float()),
        sa.Column("slope", sa.Float()),
        sa.Column("status", sa.String(32), nullable=False, server_default="unknown"),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
    )
    op.create_index("ix_optical_health_trends_site_code", "optical_health_trends", ["site_code"])
    op.create_index("ix_optical_health_trends_created_at", "optical_health_trends", ["created_at"])

    op.create_table(
        "proactive_alerts",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("site_code", sa.String(16), nullable=False),
        sa.Column("board_id", sa.String(128)),
        sa.Column("port", sa.String(128)),
        sa.Column("alert_type", sa.String(64), nullable=False),
        sa.Column("severity", sa.String(32), nullable=False),
        sa.Column("status", sa.String(32), nullable=False, server_default="open"),
        sa.Column("reason", sa.Text()),
        sa.Column("evidence_json", postgresql.JSONB(), nullable=False, server_default="{}"),
        sa.Column("related_incident_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("incidents.id", ondelete="SET NULL")),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("resolved_at", sa.DateTime(timezone=True)),
    )
    op.create_index("ix_proactive_alerts_site_code", "proactive_alerts", ["site_code"])
    op.create_index("ix_proactive_alerts_status", "proactive_alerts", ["status"])
    op.create_index("ix_proactive_alerts_severity", "proactive_alerts", ["severity"])
    op.create_index("ix_proactive_alerts_created_at", "proactive_alerts", ["created_at"])


def downgrade() -> None:
    op.drop_table("proactive_alerts")
    op.drop_table("optical_health_trends")
    op.drop_table("optical_health_checks")
