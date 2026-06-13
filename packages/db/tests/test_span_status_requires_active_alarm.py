"""Span status must be justified by active alarms."""

import os

import pytest

from db.span_status_engine import SpanStatusEngine

pytestmark = pytest.mark.skipif(
    not os.getenv("TEST_DATABASE_URL"),
    reason="TEST_DATABASE_URL not set",
)


def test_span_status_requires_active_alarm(span_status_db):
    from span_test_helpers import add_span_alarm

    session, tenant = span_status_db
    add_span_alarm(session, tenant, physical_id="1670")

    engine = SpanStatusEngine(session)
    engine.recompute(tenant)

    row = engine.get_status_row(tenant, "JNDA", "RLIS", "WORKING")
    assert row is not None
    assert row.active_alarm_count >= 1
    assert len(row.active_alarm_ids) >= 1
    assert engine.path_status(tenant, "JNDA", "RLIS", "WORKING") == "degradation"

    audit = engine.audit(tenant)
    jnda_rlis = next(
        (a for a in audit if a["site_code"] == "JNDA" and a["neighbor_site"] == "RLIS" and a["path_type"] == "WORKING"),
        None,
    )
    assert jnda_rlis is not None
    assert jnda_rlis["active_alarm_count"] >= 1
    assert not jnda_rlis["stale"]
    assert len(jnda_rlis["justifying_alarms"]) >= 1
    assert jnda_rlis["justifying_alarms"][0]["board_id"] == "JNDA-1670"
