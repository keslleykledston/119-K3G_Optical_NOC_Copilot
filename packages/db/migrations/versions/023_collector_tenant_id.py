"""collector multi-tenant isolation — phase 5.1.x

Revision ID: 023
Revises: 022
"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "023"
down_revision: Union[str, None] = "022"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

DEFAULT_TENANT = "default"

COLLECTOR_TABLES = [
    "alarm_state",
    "alarm_history",
    "inventory_devices",
    "measures",
    "collector_runs",
]


def upgrade() -> None:
    for table in COLLECTOR_TABLES:
        op.add_column(
            table,
            sa.Column("tenant_id", sa.String(128), nullable=False, server_default=DEFAULT_TENANT),
        )
        op.create_index(f"ix_{table}_tenant_id", table, ["tenant_id"])
        op.create_foreign_key(
            f"fk_{table}_tenant_id",
            table,
            "tenants",
            ["tenant_id"],
            ["id"],
            ondelete="CASCADE",
        )

    # alarm_state: replace unique constraint
    op.drop_constraint("uq_alarm_state_source_external", "alarm_state", type_="unique")
    op.create_unique_constraint(
        "uq_alarm_state_tenant_source_external",
        "alarm_state",
        ["tenant_id", "source_id", "external_id"],
    )

    # inventory_devices: replace unique constraint
    op.drop_constraint("uq_inventory_device_source_uid", "inventory_devices", type_="unique")
    op.create_unique_constraint(
        "uq_inventory_device_tenant_source_uid",
        "inventory_devices",
        ["tenant_id", "source_id", "device_uid"],
    )


def downgrade() -> None:
    op.drop_constraint("uq_inventory_device_tenant_source_uid", "inventory_devices", type_="unique")
    op.create_unique_constraint(
        "uq_inventory_device_source_uid", "inventory_devices", ["source_id", "device_uid"]
    )
    op.drop_constraint("uq_alarm_state_tenant_source_external", "alarm_state", type_="unique")
    op.create_unique_constraint(
        "uq_alarm_state_source_external", "alarm_state", ["source_id", "external_id"]
    )

    for table in reversed(COLLECTOR_TABLES):
        op.drop_constraint(f"fk_{table}_tenant_id", table, type_="foreignkey")
        op.drop_index(f"ix_{table}_tenant_id", table_name=table)
        op.drop_column(table, "tenant_id")
