"""Test helpers for alarm identity tests."""

from __future__ import annotations

import uuid
from datetime import datetime, timezone

from db.models import AlarmState


def make_alarm(
    source_id,
    *,
    external_id: str = "uid-1",
    alarm_name: str = "Ganho fora da região controlada",
    severity: str = "MINOR",
    site_name: str = "JNDA",
    board: str = "HOA2-HA-E21211-HA",
    port: str = "port",
    resource: str = "alarm_resource",
    device_name: str = "HOA2 #1670",
    status: str = "ACTIVE",
    tenant_id: str = "default",
) -> AlarmState:
    now = datetime.now(timezone.utc)
    return AlarmState(
        id=uuid.uuid4(),
        tenant_id=tenant_id,
        source_id=source_id,
        external_id=external_id,
        external_hash="hash",
        severity=severity,
        priority="P3",
        alarm_type="OPTICAL",
        alarm_name=alarm_name,
        device_name=device_name,
        site_name=site_name,
        resource=resource,
        board=board,
        port=port,
        status=status,
        first_seen_at=now,
        last_seen_at=now,
        raw_payload={"alarmUid": external_id},
    )
