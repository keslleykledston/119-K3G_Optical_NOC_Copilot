"""PHASE 5.0.7 — Alarm ticket number and display line.

Revision ID: 038
Revises: 037
"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op
from sqlalchemy import inspect

revision: str = "038"
down_revision: Union[str, None] = "037"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def _has_column(table: str, column: str) -> bool:
    bind = op.get_bind()
    if table not in inspect(bind).get_table_names():
        return False
    return column in [c["name"] for c in inspect(bind).get_columns(table)]


def upgrade() -> None:
    if not _has_column("alarm_instances", "ticket_number"):
        op.add_column(
            "alarm_instances",
            sa.Column("ticket_number", sa.Integer(), nullable=True),
        )
        op.execute(
            """
            WITH numbered AS (
                SELECT id,
                       ROW_NUMBER() OVER (
                           PARTITION BY tenant_id ORDER BY first_seen_at, id
                       ) AS tn
                FROM alarm_instances
            )
            UPDATE alarm_instances ai
            SET ticket_number = numbered.tn
            FROM numbered
            WHERE ai.id = numbered.id
            """
        )
        op.alter_column("alarm_instances", "ticket_number", nullable=False)
        op.create_unique_constraint(
            "uq_alarm_instances_tenant_ticket",
            "alarm_instances",
            ["tenant_id", "ticket_number"],
        )
        op.create_index("ix_alarm_instances_ticket_number", "alarm_instances", ["ticket_number"])

    if not _has_column("alarm_fingerprints", "friendly_alarm_line"):
        op.add_column("alarm_fingerprints", sa.Column("friendly_alarm_line", sa.Text()))


def downgrade() -> None:
    if _has_column("alarm_fingerprints", "friendly_alarm_line"):
        op.drop_column("alarm_fingerprints", "friendly_alarm_line")
    if _has_column("alarm_instances", "ticket_number"):
        op.drop_index("ix_alarm_instances_ticket_number", table_name="alarm_instances")
        op.drop_constraint("uq_alarm_instances_tenant_ticket", "alarm_instances", type_="unique")
        op.drop_column("alarm_instances", "ticket_number")
