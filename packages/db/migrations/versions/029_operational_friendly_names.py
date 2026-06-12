"""operational friendly names phase 5.0.3

Revision ID: 029
Revises: 028
"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "029"
down_revision: Union[str, None] = "028"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    for col in (
        "operational_name",
        "operational_purpose",
        "impact_description",
        "friendly_name_template",
        "operator_hint",
        "hermes_hint",
    ):
        op.add_column("optical_board_roles", sa.Column(col, sa.Text()))

    op.add_column("optical_alarm_mapping", sa.Column("friendly_name_template", sa.Text()))
    op.add_column("optical_alarm_mapping", sa.Column("operator_hint", sa.Text()))
    op.add_column("optical_alarm_mapping", sa.Column("hermes_hint", sa.Text()))


def downgrade() -> None:
    for col in ("friendly_name_template", "operator_hint", "hermes_hint"):
        op.drop_column("optical_alarm_mapping", col)
    for col in (
        "hermes_hint",
        "operator_hint",
        "friendly_name_template",
        "impact_description",
        "operational_purpose",
        "operational_name",
    ):
        op.drop_column("optical_board_roles", col)
