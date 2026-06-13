"""Repair missing core Smart API tables (alarm_state, smartapi_sources).

Revision ID: 035
Revises: 034
"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op
from sqlalchemy import inspect
from sqlalchemy.dialects import postgresql

revision: str = "035"
down_revision: Union[str, None] = "034"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

DEFAULT_TENANT = "default"


def _has_table(name: str) -> bool:
    bind = op.get_bind()
    return name in inspect(bind).get_table_names()


def upgrade() -> None:
    if not _has_table("smartapi_sources"):
        op.create_table(
            "smartapi_sources",
            sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
            sa.Column("name", sa.String(128), nullable=False, unique=True),
            sa.Column("base_url", sa.String(512), nullable=False),
            sa.Column("is_active", sa.Boolean(), nullable=False, server_default="true"),
            sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
            sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
        )

    if not _has_table("alarm_state"):
        op.create_table(
            "alarm_state",
            sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
            sa.Column("tenant_id", sa.String(128), nullable=False, server_default=DEFAULT_TENANT),
            sa.Column("source_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("smartapi_sources.id")),
            sa.Column("external_id", sa.String(256), nullable=False),
            sa.Column("external_hash", sa.String(64), nullable=False),
            sa.Column("severity", sa.String(32), nullable=False),
            sa.Column("priority", sa.String(16), nullable=False),
            sa.Column("alarm_type", sa.String(64), nullable=False),
            sa.Column("alarm_name", sa.String(512), nullable=False),
            sa.Column("device_name", sa.String(256), nullable=False),
            sa.Column("site_name", sa.String(256), nullable=False),
            sa.Column("resource", sa.String(256)),
            sa.Column("board", sa.String(128)),
            sa.Column("port", sa.String(128)),
            sa.Column("status", sa.String(32), nullable=False),
            sa.Column("first_seen_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("last_seen_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("raw_payload", postgresql.JSONB(), nullable=False),
            sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
            sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
            sa.UniqueConstraint(
                "tenant_id", "source_id", "external_id", name="uq_alarm_state_tenant_source_external"
            ),
        )
        op.create_index("ix_alarm_state_severity", "alarm_state", ["severity"])
        op.create_index("ix_alarm_state_site_name", "alarm_state", ["site_name"])
        op.create_index("ix_alarm_state_device_name", "alarm_state", ["device_name"])
        op.create_index("ix_alarm_state_alarm_type", "alarm_state", ["alarm_type"])
        op.create_index("ix_alarm_state_status", "alarm_state", ["status"])
        op.create_index("ix_alarm_state_last_seen_at", "alarm_state", ["last_seen_at"])
        op.create_index("ix_alarm_state_tenant_id", "alarm_state", ["tenant_id"])
        if _has_table("tenants"):
            op.create_foreign_key(
                "fk_alarm_state_tenant_id",
                "alarm_state",
                "tenants",
                ["tenant_id"],
                ["id"],
                ondelete="CASCADE",
            )


def downgrade() -> None:
    if _has_table("alarm_state"):
        op.drop_table("alarm_state")
    if _has_table("smartapi_sources"):
        op.drop_table("smartapi_sources")
