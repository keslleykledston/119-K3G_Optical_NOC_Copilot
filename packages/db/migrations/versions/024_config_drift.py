"""config drift engine — phase 5.1.x

Revision ID: 024
Revises: 023
"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "024"
down_revision: Union[str, None] = "023"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "config_snapshots",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column(
            "tenant_id",
            sa.String(128),
            sa.ForeignKey("tenants.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("snapshot_type", sa.String(64), nullable=False),
        sa.Column("entity_type", sa.String(64), nullable=False),
        sa.Column("entity_key", sa.String(256), nullable=False),
        sa.Column("payload_json", postgresql.JSONB(), nullable=False, server_default="{}"),
        sa.Column("checksum", sa.String(64), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
    )
    op.create_index("ix_config_snapshots_tenant_id", "config_snapshots", ["tenant_id"])
    op.create_index("ix_config_snapshots_entity", "config_snapshots", ["entity_type", "entity_key"])

    op.create_table(
        "config_diffs",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column(
            "tenant_id",
            sa.String(128),
            sa.ForeignKey("tenants.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "before_snapshot_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("config_snapshots.id", ondelete="SET NULL"),
        ),
        sa.Column(
            "after_snapshot_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("config_snapshots.id", ondelete="SET NULL"),
        ),
        sa.Column("diff_type", sa.String(64), nullable=False),
        sa.Column("entity_type", sa.String(64), nullable=False),
        sa.Column("entity_key", sa.String(256), nullable=False),
        sa.Column("changes_json", postgresql.JSONB(), nullable=False, server_default="{}"),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
    )
    op.create_index("ix_config_diffs_tenant_id", "config_diffs", ["tenant_id"])

    op.create_table(
        "drift_events",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column(
            "tenant_id",
            sa.String(128),
            sa.ForeignKey("tenants.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "diff_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("config_diffs.id", ondelete="SET NULL"),
        ),
        sa.Column("event_type", sa.String(64), nullable=False),
        sa.Column("severity", sa.String(32), nullable=False, server_default="info"),
        sa.Column("status", sa.String(32), nullable=False, server_default="open"),
        sa.Column("title", sa.String(512), nullable=False),
        sa.Column("message", sa.Text()),
        sa.Column("details_json", postgresql.JSONB(), nullable=False, server_default="{}"),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("acknowledged_at", sa.DateTime(timezone=True)),
    )
    op.create_index("ix_drift_events_tenant_id", "drift_events", ["tenant_id"])
    op.create_index("ix_drift_events_status", "drift_events", ["status"])


def downgrade() -> None:
    op.drop_table("drift_events")
    op.drop_table("config_diffs")
    op.drop_table("config_snapshots")
