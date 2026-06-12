from datetime import datetime, timedelta, timezone

from correlation_core.rules import evaluate_all, rule_001_loss_of_signal, rule_002_site_failure
from correlation_core.types import AlarmContext, CorrelationContext, MeasurePoint


def _alarm(
    id: str,
    site_code: str,
    alarm_type: str = "LOS",
    device: str = "dev-1",
    port: str | None = "1",
) -> AlarmContext:
    now = datetime.now(timezone.utc).isoformat()
    return AlarmContext(
        id=id,
        external_id=f"ext-{id}",
        severity="CRITICAL",
        alarm_type=alarm_type,
        alarm_name="LOS alarm",
        device_name=device,
        site_name=f"SITE-{site_code}",
        site_code=site_code,
        board=f"{site_code}-MUX-01",
        port=port,
        status="ACTIVE",
        first_seen_at=now,
        last_seen_at=now,
    )


def test_rule_001_los_with_zero_rx_power():
    alarm = _alarm("a1", "JNDA")
    ctx = CorrelationContext(
        alarms=[alarm],
        links=[],
        dependencies=[],
        measures=[
            MeasurePoint(
                device_uid="dev-1",
                port="1",
                measure_type="RX_POWER",
                value_numeric=0.0,
                collected_at=datetime.now(timezone.utc).isoformat(),
            )
        ],
        alarm_events=[],
    )
    matches = rule_001_loss_of_signal(ctx)
    assert len(matches) == 1
    assert matches[0].correlation_type == "LOSS_OF_SIGNAL"
    assert matches[0].confidence == 95.0


def test_rule_002_site_failure_three_los():
    alarms = [_alarm(f"a{i}", "JNDA", device=f"dev-{i}") for i in range(3)]
    ctx = CorrelationContext(alarms=alarms, links=[], dependencies=[], measures=[], alarm_events=[])
    matches = rule_002_site_failure(ctx)
    assert len(matches) == 1
    assert matches[0].correlation_type == "SITE_FAILURE"
    assert len(matches[0].alarm_ids) == 3


def test_rule_002_ignores_old_alarms():
    old = datetime.now(timezone.utc) - timedelta(minutes=10)
    alarm = _alarm("a1", "JNDA")
    alarm.last_seen_at = old.isoformat()
    ctx = CorrelationContext(alarms=[alarm, alarm, alarm], links=[], dependencies=[], measures=[], alarm_events=[])
    matches = rule_002_site_failure(ctx)
    assert len(matches) == 0


def test_evaluate_all_deduplicates():
    alarms = [_alarm(f"a{i}", "JNDA", device=f"dev-{i}") for i in range(3)]
    ctx = CorrelationContext(alarms=alarms, links=[], dependencies=[], measures=[], alarm_events=[])
    results = evaluate_all(ctx)
    site_failures = [r for r in results if r.correlation_type == "SITE_FAILURE"]
    assert len(site_failures) == 1
