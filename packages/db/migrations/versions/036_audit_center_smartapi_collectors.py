"""PHASE 5.0.6 — Audit center fields and Smart API collector configuration.

Revision ID: 036
Revises: 035
"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op
from sqlalchemy import inspect
from sqlalchemy.dialects import postgresql

revision: str = "036"
down_revision: Union[str, None] = "035"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

DEFAULT_TENANT = "default"

DEFAULT_JOBS_CONFIG = {
    "collect_alarm_state": True,
    "collect_alarm_history": False,
    "collect_alarm_count": True,
    "collect_alarm_summary": True,
    "collect_inventory_state": True,
    "collect_measures_state": True,
    "interval_alarm_state_seconds": 300,
    "interval_alarm_history_seconds": 300,
    "interval_alarm_count_seconds": 300,
    "interval_alarm_summary_seconds": 300,
    "interval_inventory_seconds": 300,
    "interval_measures_seconds": 30,
    "tolerance_seconds": 60,
    "timeout_seconds": 30,
    "retry_count": 3,
    "backoff_seconds": 5,
}


def _has_column(table: str, column: str) -> bool:
    bind = op.get_bind()
    cols = [c["name"] for c in inspect(bind).get_columns(table)]
    return column in cols


def upgrade() -> None:
    # audit_logs extensions
    for col, coltype in [
        ("tenant_id", sa.String(128)),
        ("severity", sa.String(16)),
        ("source", sa.String(64)),
        ("message", sa.Text()),
    ]:
        if not _has_column("audit_logs", col):
            op.add_column(
                "audit_logs",
                sa.Column(
                    col,
                    coltype,
                    nullable=True,
                    server_default=DEFAULT_TENANT if col == "tenant_id" else ("INFO" if col == "severity" else ("api" if col == "source" else None)),
                ),
            )

    # collector_runs extensions
    for col, coltype, default in [
        ("duration_ms", sa.Integer(), None),
        ("items_collected", sa.Integer(), "0"),
        ("expected_interval_seconds", sa.Integer(), None),
        ("late_by_seconds", sa.Integer(), None),
        ("is_late", sa.Boolean(), "false"),
        ("details_json", postgresql.JSONB(), None),
    ]:
        if not _has_column("collector_runs", col):
            kwargs = {"nullable": True}
            if default is not None:
                kwargs["server_default"] = default
            op.add_column("collector_runs", sa.Column(col, coltype, **kwargs))

    # smartapi_sources extensions
    smartapi_cols = [
        ("tenant_id", sa.String(128), DEFAULT_TENANT),
        ("token_enc", sa.Text(), None),
        ("scheme", sa.String(16), "http"),
        ("host", sa.String(256), None),
        ("port", sa.Integer(), None),
        ("api_path", sa.String(256), "/nms-api/v1"),
        ("auth_type", sa.String(32), "jwt_header"),
        ("token_expires_at", sa.DateTime(timezone=True), None),
        ("jobs_config", postgresql.JSONB(), None),
    ]
    for col, coltype, default in smartapi_cols:
        if not _has_column("smartapi_sources", col):
            kwargs: dict = {"nullable": True}
            if default is not None:
                kwargs["server_default"] = default
            op.add_column("smartapi_sources", sa.Column(col, coltype, **kwargs))

    if _has_column("smartapi_sources", "jobs_config"):
        import json

        op.execute(
            f"UPDATE smartapi_sources SET jobs_config = '{json.dumps(DEFAULT_JOBS_CONFIG)}'::jsonb WHERE jobs_config IS NULL"
        )


def downgrade() -> None:
    for table, cols in [
        ("audit_logs", ["tenant_id", "severity", "source", "message"]),
        (
            "collector_runs",
            [
                "duration_ms",
                "items_collected",
                "expected_interval_seconds",
                "late_by_seconds",
                "is_late",
                "details_json",
            ],
        ),
        (
            "smartapi_sources",
            [
                "tenant_id",
                "token_enc",
                "scheme",
                "host",
                "port",
                "api_path",
                "auth_type",
                "token_expires_at",
                "jobs_config",
            ],
        ),
    ]:
        for col in cols:
            if _has_column(table, col):
                op.drop_column(table, col)
