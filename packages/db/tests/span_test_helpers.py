"""Helpers for span status integration tests."""

from __future__ import annotations

import uuid
from datetime import datetime, timezone

from db.models import AlarmState, SmartAPISource


def add_span_alarm(session, tenant, *, physical_id: str, site_name: str = "JNDA", severity: str = "MINOR"):
    now = datetime.now(timezone.utc)
    source = SmartAPISource(
        id=uuid.uuid4(),
        name=f"span-test-{uuid.uuid4().hex[:6]}",
        base_url="http://test",
        is_active=True,
    )
    session.add(source)
    session.flush()
    alarm = AlarmState(
        id=uuid.uuid4(),
        tenant_id=tenant,
        source_id=source.id,
        external_id=f"ext-{physical_id}-{uuid.uuid4().hex[:6]}",
        external_hash=f"hash-{physical_id}-{uuid.uuid4().hex[:6]}",
        severity=severity,
        priority="P4",
        alarm_type="GAIN",
        alarm_name="Ganho fora da região controlada",
        device_name=physical_id,
        site_name=site_name,
        board="HOA2-HA-E21211-HA",
        status="ACTIVE",
        first_seen_at=now,
        last_seen_at=now,
    )
    session.add(alarm)
    session.commit()
    return alarm
