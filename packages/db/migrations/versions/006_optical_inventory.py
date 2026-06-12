"""optical inventory intelligence mvp 2.3

Revision ID: 006
Revises: 005
Create Date: 2026-06-11
"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "006"
down_revision: Union[str, None] = "005"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "optical_board_types",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("name", sa.String(64), nullable=False, unique=True),
        sa.Column("category", sa.String(64)),
        sa.Column("description", sa.Text()),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
    )
    op.create_index("ix_optical_board_types_name", "optical_board_types", ["name"])

    op.create_table(
        "optical_board_roles",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("name", sa.String(64), nullable=False, unique=True),
        sa.Column("description", sa.Text()),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
    )
    op.create_index("ix_optical_board_roles_name", "optical_board_roles", ["name"])

    op.create_table(
        "optical_subracks",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("site_code", sa.String(16), nullable=False),
        sa.Column("name", sa.String(128), nullable=False),
        sa.Column("description", sa.Text()),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
    )
    op.create_index("ix_optical_subracks_site_code", "optical_subracks", ["site_code"])

    op.create_table(
        "optical_board_dependencies",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("source_board", sa.String(64), nullable=False),
        sa.Column("target_board", sa.String(64), nullable=False),
        sa.Column("dependency_type", sa.String(64), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
    )
    op.create_index(
        "ix_optical_board_dependencies_source", "optical_board_dependencies", ["source_board"]
    )

    op.add_column(
        "optical_boards",
        sa.Column("subrack_id", postgresql.UUID(as_uuid=True), nullable=True),
    )
    op.add_column(
        "optical_boards",
        sa.Column("board_type_id", postgresql.UUID(as_uuid=True), nullable=True),
    )
    op.add_column(
        "optical_boards",
        sa.Column("board_role_id", postgresql.UUID(as_uuid=True), nullable=True),
    )
    op.create_foreign_key(
        "fk_optical_boards_subrack_id",
        "optical_boards",
        "optical_subracks",
        ["subrack_id"],
        ["id"],
        ondelete="SET NULL",
    )
    op.create_foreign_key(
        "fk_optical_boards_board_type_id",
        "optical_boards",
        "optical_board_types",
        ["board_type_id"],
        ["id"],
        ondelete="SET NULL",
    )
    op.create_foreign_key(
        "fk_optical_boards_board_role_id",
        "optical_boards",
        "optical_board_roles",
        ["board_role_id"],
        ["id"],
        ondelete="SET NULL",
    )


def downgrade() -> None:
    op.drop_constraint("fk_optical_boards_board_role_id", "optical_boards", type_="foreignkey")
    op.drop_constraint("fk_optical_boards_board_type_id", "optical_boards", type_="foreignkey")
    op.drop_constraint("fk_optical_boards_subrack_id", "optical_boards", type_="foreignkey")
    op.drop_column("optical_boards", "board_role_id")
    op.drop_column("optical_boards", "board_type_id")
    op.drop_column("optical_boards", "subrack_id")
    op.drop_table("optical_board_dependencies")
    op.drop_table("optical_subracks")
    op.drop_table("optical_board_roles")
    op.drop_table("optical_board_types")
