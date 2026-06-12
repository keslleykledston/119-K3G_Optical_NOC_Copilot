"""optical topology dwdm context

Revision ID: 002
Revises: 001
Create Date: 2026-06-11
"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "002"
down_revision: Union[str, None] = "001"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "optical_sites",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("name", sa.String(128), nullable=False),
        sa.Column("code", sa.String(16), nullable=False, unique=True),
        sa.Column("group_name", sa.String(64)),
        sa.Column("dcn_ip", sa.String(64)),
        sa.Column("gateway", sa.String(64)),
        sa.Column("sequence", sa.Integer(), server_default="0"),
        sa.Column("smartapi_patterns", postgresql.JSONB(), nullable=False, server_default="[]"),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
    )
    op.create_index("ix_optical_sites_code", "optical_sites", ["code"])

    op.create_table(
        "optical_links",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("site_a", sa.String(16), nullable=False),
        sa.Column("site_b", sa.String(16), nullable=False),
        sa.Column("distance_km", sa.Float(), nullable=False),
        sa.Column("path_type", sa.String(32), server_default="backbone"),
        sa.Column("protection", sa.String(32)),
        sa.Column("status", sa.String(32), server_default="active"),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
    )
    op.create_index("ix_optical_links_site_a", "optical_links", ["site_a"])
    op.create_index("ix_optical_links_site_b", "optical_links", ["site_b"])

    op.create_table(
        "optical_boards",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("site", sa.String(16), nullable=False),
        sa.Column("slot", sa.String(16)),
        sa.Column("board_id", sa.String(64), nullable=False, unique=True),
        sa.Column("board_model", sa.String(128)),
        sa.Column("role", sa.String(64)),
        sa.Column("description", sa.Text()),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
    )
    op.create_index("ix_optical_boards_site", "optical_boards", ["site"])
    op.create_index("ix_optical_boards_board_id", "optical_boards", ["board_id"])

    op.create_table(
        "optical_dependencies",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("source_board", sa.String(64), nullable=False),
        sa.Column("target_board", sa.String(64), nullable=False),
        sa.Column("dependency_type", sa.String(64), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
    )
    op.create_index("ix_optical_dependencies_source", "optical_dependencies", ["source_board"])

    op.create_table(
        "topology_conflicts",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("conflict_type", sa.String(64), nullable=False),
        sa.Column("site", sa.String(16)),
        sa.Column("board", sa.String(64)),
        sa.Column("expected", sa.Text()),
        sa.Column("actual", sa.Text()),
        sa.Column("status", sa.String(32), server_default="open"),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
    )
    op.create_index("ix_topology_conflicts_site", "topology_conflicts", ["site"])
    op.create_index("ix_topology_conflicts_status", "topology_conflicts", ["status"])


def downgrade() -> None:
    op.drop_table("topology_conflicts")
    op.drop_table("optical_dependencies")
    op.drop_table("optical_boards")
    op.drop_table("optical_links")
    op.drop_table("optical_sites")
