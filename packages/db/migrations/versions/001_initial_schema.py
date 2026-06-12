"""initial schema mvp1

Revision ID: 001
Revises:
Create Date: 2026-06-11
"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "001"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.execute("CREATE EXTENSION IF NOT EXISTS timescaledb CASCADE")

    op.create_table(
        "smartapi_sources",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("name", sa.String(128), nullable=False, unique=True),
        sa.Column("base_url", sa.String(512), nullable=False),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default="true"),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
    )

    op.create_table(
        "alarm_state",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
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
        sa.UniqueConstraint("source_id", "external_id", name="uq_alarm_state_source_external"),
    )
    op.create_index("ix_alarm_state_severity", "alarm_state", ["severity"])
    op.create_index("ix_alarm_state_site_name", "alarm_state", ["site_name"])
    op.create_index("ix_alarm_state_device_name", "alarm_state", ["device_name"])
    op.create_index("ix_alarm_state_alarm_type", "alarm_state", ["alarm_type"])
    op.create_index("ix_alarm_state_status", "alarm_state", ["status"])
    op.create_index("ix_alarm_state_last_seen_at", "alarm_state", ["last_seen_at"])

    op.create_table(
        "alarm_events",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("source_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("smartapi_sources.id")),
        sa.Column("external_id", sa.String(256), nullable=False),
        sa.Column("event_type", sa.String(64), nullable=False),
        sa.Column("severity", sa.String(32)),
        sa.Column("status", sa.String(32)),
        sa.Column("details", postgresql.JSONB()),
        sa.Column("event_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
    )
    op.create_index("ix_alarm_events_source_id", "alarm_events", ["source_id"])
    op.create_index("ix_alarm_events_external_id", "alarm_events", ["external_id"])
    op.create_index("ix_alarm_events_event_at", "alarm_events", ["event_at"])
    op.create_index("ix_alarm_events_event_type", "alarm_events", ["event_type"])

    op.create_table(
        "alarm_history",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("source_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("smartapi_sources.id")),
        sa.Column("external_id", sa.String(256), nullable=False),
        sa.Column("severity", sa.String(32), nullable=False),
        sa.Column("alarm_type", sa.String(64), nullable=False),
        sa.Column("alarm_name", sa.String(512), nullable=False),
        sa.Column("device_name", sa.String(256), nullable=False),
        sa.Column("site_name", sa.String(256), nullable=False),
        sa.Column("status", sa.String(32), nullable=False),
        sa.Column("collected_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("raw_payload", postgresql.JSONB(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
    )
    op.create_index("ix_alarm_history_source_id", "alarm_history", ["source_id"])
    op.create_index("ix_alarm_history_external_id", "alarm_history", ["external_id"])
    op.create_index("ix_alarm_history_collected_at", "alarm_history", ["collected_at"])
    op.create_index("ix_alarm_history_severity", "alarm_history", ["severity"])

    op.create_table(
        "inventory_devices",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("source_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("smartapi_sources.id")),
        sa.Column("device_uid", sa.String(256), nullable=False),
        sa.Column("device_name", sa.String(512)),
        sa.Column("site_name", sa.String(256), nullable=False),
        sa.Column("model", sa.String(128)),
        sa.Column("family", sa.String(128)),
        sa.Column("is_active", sa.Boolean(), server_default="true"),
        sa.Column("firmware", sa.String(128)),
        sa.Column("hardware", sa.String(128)),
        sa.Column("raw_payload", postgresql.JSONB(), nullable=False),
        sa.Column("last_seen_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
        sa.UniqueConstraint("source_id", "device_uid", name="uq_inventory_device_source_uid"),
    )
    op.create_index("ix_inventory_devices_site_name", "inventory_devices", ["site_name"])
    op.create_index("ix_inventory_devices_device_uid", "inventory_devices", ["device_uid"])

    op.create_table(
        "inventory_ports",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("device_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("inventory_devices.id")),
        sa.Column("port_name", sa.String(128), nullable=False),
        sa.Column("resource", sa.String(256)),
        sa.Column("is_active", sa.Boolean(), server_default="true"),
        sa.Column("last_seen_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
        sa.UniqueConstraint("device_id", "port_name", name="uq_inventory_port_device_name"),
    )
    op.create_index("ix_inventory_ports_port_name", "inventory_ports", ["port_name"])

    op.create_table(
        "measures",
        sa.Column("collected_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("source_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("smartapi_sources.id")),
        sa.Column("measure_uid", sa.String(256), nullable=False),
        sa.Column("device_uid", sa.String(256), nullable=False),
        sa.Column("site_name", sa.String(256), nullable=False),
        sa.Column("measure_type", sa.String(64), nullable=False),
        sa.Column("measure_name", sa.String(256)),
        sa.Column("value", sa.String(64)),
        sa.Column("value_numeric", sa.Float()),
        sa.Column("port", sa.String(128)),
        sa.Column("raw_payload", postgresql.JSONB(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
        sa.PrimaryKeyConstraint("collected_at", "id"),
    )
    op.create_index("ix_measures_device_uid", "measures", ["device_uid"])
    op.create_index("ix_measures_site_name", "measures", ["site_name"])
    op.create_index("ix_measures_measure_type", "measures", ["measure_type"])

    op.execute(
        "SELECT create_hypertable('measures', 'collected_at', if_not_exists => TRUE, migrate_data => TRUE)"
    )

    op.create_table(
        "collector_runs",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("source_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("smartapi_sources.id")),
        sa.Column("job_name", sa.String(64), nullable=False),
        sa.Column("status", sa.String(32), nullable=False),
        sa.Column("records_fetched", sa.Integer(), server_default="0"),
        sa.Column("records_written", sa.Integer(), server_default="0"),
        sa.Column("error_message", sa.Text()),
        sa.Column("started_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("finished_at", sa.DateTime(timezone=True)),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
    )
    op.create_index("ix_collector_runs_job_name", "collector_runs", ["job_name"])
    op.create_index("ix_collector_runs_started_at", "collector_runs", ["started_at"])
    op.create_index("ix_collector_runs_status", "collector_runs", ["status"])

    op.create_table(
        "audit_logs",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("actor", sa.String(128), nullable=False),
        sa.Column("action", sa.String(128), nullable=False),
        sa.Column("resource", sa.String(256), nullable=False),
        sa.Column("details", postgresql.JSONB()),
        sa.Column("success", sa.Boolean(), server_default="true"),
        sa.Column("ip_address", sa.String(64)),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
    )
    op.create_index("ix_audit_logs_action", "audit_logs", ["action"])
    op.create_index("ix_audit_logs_created_at", "audit_logs", ["created_at"])
    op.create_index("ix_audit_logs_resource", "audit_logs", ["resource"])


def downgrade() -> None:
    op.drop_table("audit_logs")
    op.drop_table("collector_runs")
    op.drop_table("measures")
    op.drop_table("inventory_ports")
    op.drop_table("inventory_devices")
    op.drop_table("alarm_history")
    op.drop_table("alarm_events")
    op.drop_table("alarm_state")
    op.drop_table("smartapi_sources")
