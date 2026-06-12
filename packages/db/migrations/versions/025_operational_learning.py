"""operational learning engine — phase 5.1.x

Revision ID: 025
Revises: 024
"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "025"
down_revision: Union[str, None] = "024"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "learning_records",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column(
            "tenant_id",
            sa.String(128),
            sa.ForeignKey("tenants.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "incident_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("incidents.id", ondelete="SET NULL"),
        ),
        sa.Column("action_type", sa.String(64), nullable=False),
        sa.Column("action_description", sa.Text(), nullable=False),
        sa.Column("result", sa.String(32), nullable=False),
        sa.Column("duration_minutes", sa.Integer()),
        sa.Column("runbook_id", postgresql.UUID(as_uuid=True)),
        sa.Column("analyst_id", sa.String(128)),
        sa.Column("root_cause", sa.String(256)),
        sa.Column("evidence_json", postgresql.JSONB(), nullable=False, server_default="{}"),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
    )
    op.create_index("ix_learning_records_tenant_id", "learning_records", ["tenant_id"])
    op.create_index("ix_learning_records_incident_id", "learning_records", ["incident_id"])

    op.create_table(
        "resolution_patterns",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column(
            "tenant_id",
            sa.String(128),
            sa.ForeignKey("tenants.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("pattern_code", sa.String(64), nullable=False),
        sa.Column("title", sa.String(256), nullable=False),
        sa.Column("root_cause", sa.String(256)),
        sa.Column("occurrence_count", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("avg_duration_minutes", sa.Integer()),
        sa.Column("success_rate", sa.Numeric(5, 2)),
        sa.Column("metadata_json", postgresql.JSONB(), nullable=False, server_default="{}"),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.UniqueConstraint("tenant_id", "pattern_code", name="uq_resolution_patterns_tenant_code"),
    )
    op.create_index("ix_resolution_patterns_tenant_id", "resolution_patterns", ["tenant_id"])

    op.create_table(
        "successful_actions",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column(
            "tenant_id",
            sa.String(128),
            sa.ForeignKey("tenants.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "learning_record_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("learning_records.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("action_type", sa.String(64), nullable=False),
        sa.Column("action_label", sa.String(256), nullable=False),
        sa.Column("success_count", sa.Integer(), nullable=False, server_default="1"),
        sa.Column("avg_duration_minutes", sa.Integer()),
        sa.Column("last_used_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
    )
    op.create_index("ix_successful_actions_tenant_id", "successful_actions", ["tenant_id"])


def downgrade() -> None:
    op.drop_table("successful_actions")
    op.drop_table("resolution_patterns")
    op.drop_table("learning_records")
