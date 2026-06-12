"""daily noc briefing mvp 5.1

Revision ID: 019
Revises: 018
"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "019"
down_revision: Union[str, None] = "018"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "daily_briefings",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column(
            "tenant_id",
            sa.String(128),
            sa.ForeignKey("tenants.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("briefing_date", sa.Date(), nullable=False),
        sa.Column("summary", sa.Text(), nullable=False, server_default=""),
        sa.Column("incidents_opened", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("incidents_closed", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("sla_breaches", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("proactive_alerts", postgresql.JSONB(), nullable=False, server_default="{}"),
        sa.Column("rca_approved", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("top_sites", postgresql.JSONB(), nullable=False, server_default="[]"),
        sa.Column("metrics_json", postgresql.JSONB(), nullable=False, server_default="{}"),
        sa.Column("executive_summary", sa.Text()),
        sa.Column("generated_by", sa.String(128), nullable=False, server_default="system"),
        sa.Column("sent_at", sa.DateTime(timezone=True)),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.UniqueConstraint("tenant_id", "briefing_date", name="uq_daily_briefings_tenant_date"),
    )
    op.create_index("ix_daily_briefings_tenant_id", "daily_briefings", ["tenant_id"])
    op.create_index("ix_daily_briefings_briefing_date", "daily_briefings", ["briefing_date"])


def downgrade() -> None:
    op.drop_table("daily_briefings")
