from datetime import datetime, timezone

from correlation_core.rules import rule_003_link_failure
from correlation_core.types import AlarmContext, CorrelationContext, TopologyLink


def _los_alarm(id: str, site_code: str) -> AlarmContext:
    now = datetime.now(timezone.utc).isoformat()
    return AlarmContext(
        id=id,
        external_id=f"ext-{id}",
        severity="CRITICAL",
        alarm_type="LOS",
        alarm_name="LOS",
        device_name=f"dev-{site_code}",
        site_name=site_code,
        site_code=site_code,
        board=None,
        port=None,
        status="ACTIVE",
        first_seen_at=now,
        last_seen_at=now,
    )


def test_link_failure_adjacent_sites():
    ctx = CorrelationContext(
        alarms=[_los_alarm("a1", "JNDA"), _los_alarm("a2", "RLIS")],
        links=[TopologyLink("JNDA", "RLIS", 138.0)],
        dependencies=[],
        measures=[],
        alarm_events=[],
    )
    matches = rule_003_link_failure(ctx)
    assert len(matches) == 1
    assert matches[0].correlation_type == "LINK_FAILURE"
    assert matches[0].confidence == 85.0
    assert set(matches[0].affected_sites) == {"JNDA", "RLIS"}
    assert matches[0].evidence["topology_used"] is True


def test_link_failure_no_match_single_site():
    ctx = CorrelationContext(
        alarms=[_los_alarm("a1", "JNDA")],
        links=[TopologyLink("JNDA", "RLIS", 138.0)],
        dependencies=[],
        measures=[],
        alarm_events=[],
    )
    assert len(rule_003_link_failure(ctx)) == 0
