from datetime import datetime, timedelta, timezone

from correlation_core.rules import rule_004_flapping
from correlation_core.types import AlarmContext, AlarmEventContext, CorrelationContext


def test_flapping_three_events_in_window():
    now = datetime.now(timezone.utc)
    alarm = AlarmContext(
        id="a1",
        external_id="ext-1",
        severity="MAJOR",
        alarm_type="LOS",
        alarm_name="LOS flap",
        device_name="dev-flap",
        site_name="SITE-JNDA",
        site_code="JNDA",
        board=None,
        port=None,
        status="ACTIVE",
        first_seen_at=now.isoformat(),
        last_seen_at=now.isoformat(),
    )
    events = [
        AlarmEventContext(
            external_id="ext-1",
            device_name="dev-flap",
            alarm_type="LOS",
            event_type="RAISED",
            event_at=(now - timedelta(minutes=i * 2)).isoformat(),
        )
        for i in range(3)
    ]
    ctx = CorrelationContext(alarms=[alarm], links=[], dependencies=[], measures=[], alarm_events=events)
    matches = rule_004_flapping(ctx)
    assert len(matches) == 1
    assert matches[0].correlation_type == "FLAPPING"
    assert matches[0].confidence == 80.0


def test_flapping_insufficient_events():
    now = datetime.now(timezone.utc)
    alarm = AlarmContext(
        id="a1",
        external_id="ext-1",
        severity="MAJOR",
        alarm_type="LOS",
        alarm_name="LOS",
        device_name="dev-flap",
        site_name="SITE",
        site_code="JNDA",
        board=None,
        port=None,
        status="ACTIVE",
        first_seen_at=now.isoformat(),
        last_seen_at=now.isoformat(),
    )
    events = [
        AlarmEventContext("ext-1", "dev-flap", "LOS", "RAISED", now.isoformat()),
        AlarmEventContext("ext-1", "dev-flap", "LOS", "CLEARED", now.isoformat()),
    ]
    ctx = CorrelationContext(alarms=[alarm], links=[], dependencies=[], measures=[], alarm_events=events)
    assert len(rule_004_flapping(ctx)) == 0
