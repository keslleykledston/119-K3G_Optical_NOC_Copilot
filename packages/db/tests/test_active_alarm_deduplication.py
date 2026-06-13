"""Active alarm deduplication — raw + enriched same event."""

import os
import uuid
from datetime import datetime, timezone

import pytest

from db.alarm_dedup import deduplicate_active_alarms
from db.models import AlarmState, SmartAPISource

pytestmark = pytest.mark.skipif(
    not os.getenv("TEST_DATABASE_URL"),
    reason="TEST_DATABASE_URL not set",
)


def _make_alarm(session, tenant, source_id, *, external_id, device_name, board, raw_uid):
    now = datetime.now(timezone.utc)
    alarm = AlarmState(
        id=uuid.uuid4(),
        tenant_id=tenant,
        source_id=source_id,
        external_id=external_id,
        external_hash=f"hash-{external_id}",
        severity="MINOR",
        priority="P4",
        alarm_type="GAIN",
        alarm_name="Ganho fora da região controlada",
        device_name=device_name,
        site_name="JNDA",
        board=board,
        status="ACTIVE",
        first_seen_at=now,
        last_seen_at=now,
        raw_payload={"alarmUid": raw_uid, "alarmStartDate": "2026-06-10 10:00:00"},
    )
    session.add(alarm)
    return alarm


def test_raw_and_enriched_same_alarm_uid_single_line(span_status_db):
    session, tenant = span_status_db
    source = SmartAPISource(
        id=uuid.uuid4(),
        name=f"dedup-{uuid.uuid4().hex[:6]}",
        base_url="http://test",
        is_active=True,
    )
    session.add(source)
    session.flush()

    alarm_uid = "172.30.0.21-1670-gain"
    raw = _make_alarm(
        session,
        tenant,
        source.id,
        external_id=f"raw-{alarm_uid}",
        device_name="HOA2-HA-E21211-HA#1670",
        board="HOA2-HA-E21211-HA",
        raw_uid=alarm_uid,
    )
    enriched = _make_alarm(
        session,
        tenant,
        source.id,
        external_id=f"enriched-{alarm_uid}",
        device_name="1670",
        board="HOA2-HA-E21211-HA",
        raw_uid=alarm_uid,
    )
    session.commit()

    deduped, duplicates = deduplicate_active_alarms([raw, enriched])
    assert len(deduped) == 1
    assert len(duplicates) == 1
    assert duplicates[0]["alarm_uid"] == alarm_uid
