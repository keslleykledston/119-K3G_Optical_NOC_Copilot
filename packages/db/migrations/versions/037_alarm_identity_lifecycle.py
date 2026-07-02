"""PHASE 5.0.7 — Alarm identity, lifecycle, history and treatment tracking.

Revision ID: 037
Revises: 036
"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op
from sqlalchemy import inspect
from sqlalchemy.dialects import postgresql

revision: str = "037"
down_revision: Union[str, None] = "036"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

DEFAULT_TENANT = "default"


def _has_table(table: str) -> bool:
    bind = op.get_bind()
    return table in inspect(bind).get_table_names()


def _has_column(table: str, column: str) -> bool:
    bind = op.get_bind()
    if not _has_table(table):
        return False
    cols = [c["name"] for c in inspect(bind).get_columns(table)]
    return column in cols


def upgrade() -> None:
    if not _has_table("alarm_fingerprints"):
        op.create_table(
            "alarm_fingerprints",
            sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
            sa.Column("tenant_id", sa.String(128), nullable=False, server_default=DEFAULT_TENANT),
            sa.Column("source_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("smartapi_sources.id"), nullable=False),
            sa.Column("fingerprint_hash", sa.String(64), nullable=False),
            sa.Column("site_code", sa.String(16)),
            sa.Column("site_name", sa.String(256)),
            sa.Column("neighbor_site", sa.String(16)),
            sa.Column("span_name", sa.String(256)),
            sa.Column("path_type", sa.String(32)),
            sa.Column("medium", sa.String(32)),
            sa.Column("board_id", sa.String(64)),
            sa.Column("board_code", sa.String(128)),
            sa.Column("card_model", sa.String(128)),
            sa.Column("card_part", sa.String(32)),
            sa.Column("card_uid", sa.String(256)),
            sa.Column("port", sa.String(128)),
            sa.Column("alarm_name", sa.String(512), nullable=False),
            sa.Column("alarm_group", sa.String(64)),
            sa.Column("alarm_resource", sa.String(256)),
            sa.Column("severity_base", sa.String(32)),
            sa.Column("friendly_name", sa.String(512)),
            sa.Column("friendly_description", sa.Text()),
            sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
            sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
            sa.UniqueConstraint("tenant_id", "source_id", "fingerprint_hash", name="uq_alarm_fingerprint_tenant_source_hash"),
        )
        op.create_index("ix_alarm_fingerprints_site_code", "alarm_fingerprints", ["site_code"])
        op.create_index("ix_alarm_fingerprints_board_id", "alarm_fingerprints", ["board_id"])
        op.create_index("ix_alarm_fingerprints_alarm_name", "alarm_fingerprints", ["alarm_name"])

    if not _has_table("alarm_instances"):
        op.create_table(
            "alarm_instances",
            sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
            sa.Column("tenant_id", sa.String(128), nullable=False, server_default=DEFAULT_TENANT),
            sa.Column("source_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("smartapi_sources.id"), nullable=False),
            sa.Column("fingerprint_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("alarm_fingerprints.id", ondelete="CASCADE"), nullable=False),
            sa.Column("current_alarm_uid", sa.String(256)),
            sa.Column("external_id", sa.String(256)),
            sa.Column("status", sa.String(32), nullable=False, server_default="ACTIVE"),
            sa.Column("severity_current", sa.String(32)),
            sa.Column("first_seen_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("last_seen_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("cleared_at", sa.DateTime(timezone=True)),
            sa.Column("acknowledged_at", sa.DateTime(timezone=True)),
            sa.Column("acknowledged_by", sa.String(128)),
            sa.Column("occurrence_number", sa.Integer(), nullable=False, server_default="1"),
            sa.Column("repeat_count", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("is_flapping", sa.Boolean(), nullable=False, server_default="false"),
            sa.Column("is_recurrent", sa.Boolean(), nullable=False, server_default="false"),
            sa.Column("last_event_hash", sa.String(64)),
            sa.Column("active_duration_seconds", sa.Integer()),
            sa.Column("linked_incident_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("incidents.id", ondelete="SET NULL")),
            sa.Column("linked_correlation_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("correlation_results.id", ondelete="SET NULL")),
            sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
            sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        )
        op.create_index("ix_alarm_instances_status", "alarm_instances", ["status"])
        op.create_index("ix_alarm_instances_fingerprint_id", "alarm_instances", ["fingerprint_id"])
        op.create_index("ix_alarm_instances_last_seen_at", "alarm_instances", ["last_seen_at"])
        op.create_index("ix_alarm_instances_is_flapping", "alarm_instances", ["is_flapping"])
        op.create_index("ix_alarm_instances_is_recurrent", "alarm_instances", ["is_recurrent"])

    if not _has_table("alarm_identity_events"):
        op.create_table(
            "alarm_identity_events",
            sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
            sa.Column("tenant_id", sa.String(128), nullable=False, server_default=DEFAULT_TENANT),
            sa.Column("source_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("smartapi_sources.id"), nullable=False),
            sa.Column("fingerprint_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("alarm_fingerprints.id", ondelete="CASCADE"), nullable=False),
            sa.Column("instance_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("alarm_instances.id", ondelete="CASCADE"), nullable=False),
            sa.Column("event_type", sa.String(64), nullable=False),
            sa.Column("alarm_uid", sa.String(256)),
            sa.Column("external_id", sa.String(256)),
            sa.Column("severity", sa.String(32)),
            sa.Column("raw_payload", postgresql.JSONB()),
            sa.Column("event_hash", sa.String(64)),
            sa.Column("collected_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        )
        op.create_index("ix_alarm_identity_events_instance_id", "alarm_identity_events", ["instance_id"])
        op.create_index("ix_alarm_identity_events_fingerprint_id", "alarm_identity_events", ["fingerprint_id"])
        op.create_index("ix_alarm_identity_events_event_type", "alarm_identity_events", ["event_type"])
        op.create_index("ix_alarm_identity_events_collected_at", "alarm_identity_events", ["collected_at"])
        op.create_index("ix_alarm_identity_events_event_hash", "alarm_identity_events", ["event_hash"])

    if not _has_table("alarm_treatments"):
        op.create_table(
            "alarm_treatments",
            sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
            sa.Column("tenant_id", sa.String(128), nullable=False, server_default=DEFAULT_TENANT),
            sa.Column("alarm_instance_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("alarm_instances.id", ondelete="CASCADE"), nullable=False),
            sa.Column("incident_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("incidents.id", ondelete="SET NULL")),
            sa.Column("correlation_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("correlation_results.id", ondelete="SET NULL")),
            sa.Column("rca_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("rca_reports.id", ondelete="SET NULL")),
            sa.Column("author", sa.String(128), nullable=False, server_default="noc"),
            sa.Column("treatment_type", sa.String(64), nullable=False),
            sa.Column("message", sa.Text(), nullable=False),
            sa.Column("visibility", sa.String(32), nullable=False, server_default="INTERNAL"),
            sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
            sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        )
        op.create_index("ix_alarm_treatments_instance_id", "alarm_treatments", ["alarm_instance_id"])
        op.create_index("ix_alarm_treatments_incident_id", "alarm_treatments", ["incident_id"])

    if not _has_table("alarm_statistics"):
        op.create_table(
            "alarm_statistics",
            sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
            sa.Column("tenant_id", sa.String(128), nullable=False, server_default=DEFAULT_TENANT),
            sa.Column("fingerprint_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("alarm_fingerprints.id", ondelete="CASCADE"), nullable=False),
            sa.Column("total_occurrences", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("total_active_time_seconds", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("mttr_seconds", sa.Integer()),
            sa.Column("last_occurrence_at", sa.DateTime(timezone=True)),
            sa.Column("last_clear_at", sa.DateTime(timezone=True)),
            sa.Column("flap_count", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("recurrent_count", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("linked_incident_count", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("successful_treatment_count", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
            sa.UniqueConstraint("tenant_id", "fingerprint_id", name="uq_alarm_statistics_tenant_fingerprint"),
        )
        op.create_index("ix_alarm_statistics_fingerprint_id", "alarm_statistics", ["fingerprint_id"])

    if not _has_column("incident_alarm_links", "alarm_instance_id"):
        op.add_column(
            "incident_alarm_links",
            sa.Column(
                "alarm_instance_id",
                postgresql.UUID(as_uuid=True),
                sa.ForeignKey("alarm_instances.id", ondelete="SET NULL"),
                nullable=True,
            ),
        )
        op.create_index("ix_incident_alarm_links_alarm_instance_id", "incident_alarm_links", ["alarm_instance_id"])

    if not _has_column("rca_links", "alarm_instance_id"):
        op.add_column(
            "rca_links",
            sa.Column(
                "alarm_instance_id",
                postgresql.UUID(as_uuid=True),
                sa.ForeignKey("alarm_instances.id", ondelete="SET NULL"),
                nullable=True,
            ),
        )
    if not _has_column("rca_links", "fingerprint_id"):
        op.add_column(
            "rca_links",
            sa.Column(
                "fingerprint_id",
                postgresql.UUID(as_uuid=True),
                sa.ForeignKey("alarm_fingerprints.id", ondelete="SET NULL"),
                nullable=True,
            ),
        )


def downgrade() -> None:
    if _has_column("rca_links", "fingerprint_id"):
        op.drop_column("rca_links", "fingerprint_id")
    if _has_column("rca_links", "alarm_instance_id"):
        op.drop_column("rca_links", "alarm_instance_id")
    if _has_column("incident_alarm_links", "alarm_instance_id"):
        op.drop_index("ix_incident_alarm_links_alarm_instance_id", table_name="incident_alarm_links")
        op.drop_column("incident_alarm_links", "alarm_instance_id")
    for table in (
        "alarm_statistics",
        "alarm_treatments",
        "alarm_identity_events",
        "alarm_instances",
        "alarm_fingerprints",
    ):
        if _has_table(table):
            op.drop_table(table)
