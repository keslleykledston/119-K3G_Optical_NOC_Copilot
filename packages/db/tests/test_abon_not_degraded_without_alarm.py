"""ABON must not show degraded without an active alarm."""

import os

import pytest

from db.repositories.span_endpoints import SpanEndpointRepository
from db.span_status_engine import SpanStatusEngine

pytestmark = pytest.mark.skipif(
    not os.getenv("TEST_DATABASE_URL"),
    reason="TEST_DATABASE_URL not set",
)


def test_abon_not_degraded_without_alarm(span_status_db):
    from span_test_helpers import add_span_alarm

    session, tenant = span_status_db
    add_span_alarm(session, tenant, physical_id="1670")

    engine = SpanStatusEngine(session)
    engine.recompute(tenant)

    assert engine.path_status(tenant, "JNDA", "ABON", "WORKING") == "ok"
    assert engine.path_status(tenant, "JNDA", "ABON", "PROTECTION") == "ok"

    audit = engine.audit(tenant)
    abon_entries = [a for a in audit if a["site_code"] == "JNDA" and a["neighbor_site"] == "ABON"]
    assert abon_entries
    for entry in abon_entries:
        assert entry["status"] == "ok"
        assert not entry["stale"]


def test_abon_map_segments_ok(span_status_db):
    from span_test_helpers import add_span_alarm

    session, tenant = span_status_db
    add_span_alarm(session, tenant, physical_id="1670")

    segments = SpanEndpointRepository(session).map_segments(tenant)
    jnda_abon = [s for s in segments if {s["site_a"], s["site_b"]} == {"JNDA", "ABON"}]

    for seg in jnda_abon:
        if seg.get("endpoint_a"):
            assert seg["endpoint_a"]["endpoint_status"] == "ok"
        if seg.get("endpoint_b"):
            assert seg["endpoint_b"]["endpoint_status"] == "ok"
