"""geomaps geographic layer tables

Revision ID: 030
Revises: 029
"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "030"
down_revision: Union[str, None] = "029"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "geo_sites",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("tenant_id", sa.String(128), nullable=False, index=True),
        sa.Column(
            "site_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("optical_sites.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column("code", sa.String(16), nullable=False),
        sa.Column("name", sa.String(128), nullable=False),
        sa.Column("latitude", sa.Float(), nullable=False),
        sa.Column("longitude", sa.Float(), nullable=False),
        sa.Column("address", sa.Text(), nullable=True),
        sa.Column("city", sa.String(128), nullable=True),
        sa.Column("state", sa.String(64), nullable=True),
        sa.Column("icon_type", sa.String(32), server_default="default"),
        sa.Column("color", sa.String(16), nullable=True),
        sa.Column("is_visible", sa.Boolean(), server_default="true", nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
    )
    op.create_index("ix_geo_sites_code", "geo_sites", ["code"])
    op.create_index("ix_geo_sites_tenant_code", "geo_sites", ["tenant_id", "code"], unique=True)

    op.create_table(
        "geo_links",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("tenant_id", sa.String(128), nullable=False, index=True),
        sa.Column(
            "optical_link_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("optical_links.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column("name", sa.String(256), nullable=False),
        sa.Column(
            "site_a_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("geo_sites.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "site_b_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("geo_sites.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("distance_km", sa.Float(), nullable=True),
        sa.Column("route_source", sa.String(32), server_default="straight"),
        sa.Column("default_color", sa.String(16), server_default="#22c55e"),
        sa.Column("current_color", sa.String(16), server_default="#22c55e"),
        sa.Column("current_status", sa.String(32), server_default="normal"),
        sa.Column("current_severity", sa.String(32), server_default="normal"),
        sa.Column("is_visible", sa.Boolean(), server_default="true", nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
    )
    op.create_index("ix_geo_links_site_a", "geo_links", ["site_a_id"])
    op.create_index("ix_geo_links_site_b", "geo_links", ["site_b_id"])

    op.create_table(
        "geo_link_geometries",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column(
            "geo_link_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("geo_links.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("geometry_type", sa.String(32), nullable=False),
        sa.Column("geojson", postgresql.JSONB(), nullable=False),
        sa.Column("original_filename", sa.String(256), nullable=True),
        sa.Column("original_file_type", sa.String(16), nullable=True),
        sa.Column("version", sa.Integer(), server_default="1"),
        sa.Column("is_active", sa.Boolean(), server_default="false", nullable=False),
        sa.Column("created_by", sa.String(128), server_default="system"),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
    )
    op.create_index("ix_geo_link_geometries_link", "geo_link_geometries", ["geo_link_id"])

    op.create_table(
        "geo_event_bindings",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("tenant_id", sa.String(128), nullable=False, index=True),
        sa.Column(
            "geo_link_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("geo_links.id", ondelete="CASCADE"),
            nullable=True,
        ),
        sa.Column(
            "optical_link_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("optical_links.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column("board_id", sa.String(64), nullable=True),
        sa.Column("alarm_rule_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("alarm_name_pattern", sa.String(256), nullable=True),
        sa.Column("event_type", sa.String(64), nullable=False),
        sa.Column("severity_weight", sa.Integer(), server_default="1"),
        sa.Column("color_override", sa.String(16), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
    )

    op.create_table(
        "geo_link_status_history",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column(
            "geo_link_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("geo_links.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("status", sa.String(32), nullable=False),
        sa.Column("severity", sa.String(32), nullable=False),
        sa.Column("color", sa.String(16), nullable=False),
        sa.Column("event_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("started_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("ended_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("duration_seconds", sa.Integer(), nullable=True),
        sa.Column("snapshot_json", postgresql.JSONB(), nullable=True),
    )
    op.create_index("ix_geo_link_status_history_link", "geo_link_status_history", ["geo_link_id"])

    op.create_table(
        "geo_map_layers",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("tenant_id", sa.String(128), nullable=False, index=True),
        sa.Column("name", sa.String(128), nullable=False),
        sa.Column("layer_type", sa.String(32), nullable=False),
        sa.Column("source_type", sa.String(32), nullable=False),
        sa.Column("config_json", postgresql.JSONB(), server_default="{}"),
        sa.Column("is_visible", sa.Boolean(), server_default="true", nullable=False),
        sa.Column("opacity", sa.Float(), server_default="1.0"),
        sa.Column("z_index", sa.Integer(), server_default="0"),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
    )

    op.create_table(
        "geo_map_styles",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("tenant_id", sa.String(128), nullable=False, unique=True),
        sa.Column("config_json", postgresql.JSONB(), server_default="{}"),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
    )


def downgrade() -> None:
    op.drop_table("geo_map_styles")
    op.drop_table("geo_map_layers")
    op.drop_table("geo_link_status_history")
    op.drop_table("geo_event_bindings")
    op.drop_table("geo_link_geometries")
    op.drop_table("geo_links")
    op.drop_table("geo_sites")
