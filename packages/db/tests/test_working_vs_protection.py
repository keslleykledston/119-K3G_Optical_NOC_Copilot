"""Working vs protection path independence."""

import os

import pytest

from db.repositories.span_endpoints import SpanEndpointRepository
from db.span_status_engine import SpanStatusEngine

pytestmark = pytest.mark.skipif(
    not os.getenv("TEST_DATABASE_URL"),
    reason="TEST_DATABASE_URL not set",
)


def test_working_and_protection_independent(span_status_db):
    from span_test_helpers import add_span_alarm

    session, tenant = span_status_db
    add_span_alarm(session, tenant, physical_id="1670")
    add_span_alarm(session, tenant, physical_id="1701")

    engine = SpanStatusEngine(session)
    engine.recompute(tenant)

    assert engine.path_status(tenant, "JNDA", "RLIS", "WORKING") == "degradation"
    assert engine.path_status(tenant, "JNDA", "RLIS", "PROTECTION") == "degradation"


def test_map_segments_dual_color(span_status_db):
    from span_test_helpers import add_span_alarm

    session, tenant = span_status_db
    add_span_alarm(session, tenant, physical_id="1670")

    segments = SpanEndpointRepository(session).map_segments(tenant)
    jnda_rlis = [s for s in segments if {s["site_a"], s["site_b"]} == {"JNDA", "RLIS"}]

    working = next(s for s in jnda_rlis if s["path_role"] == "WORKING")
    protection = next(s for s in jnda_rlis if s["path_role"] == "PROTECTION")

    assert working["endpoint_a"]["endpoint_status"] == "degradation"
    assert protection["endpoint_a"]["endpoint_status"] == "ok"


def test_1701_only_protection_degraded(span_status_db):
    from span_test_helpers import add_span_alarm

    session, tenant = span_status_db
    add_span_alarm(session, tenant, physical_id="1701")

    engine = SpanStatusEngine(session)
    engine.recompute(tenant)

    assert engine.path_status(tenant, "JNDA", "RLIS", "WORKING") == "ok"
    assert engine.path_status(tenant, "JNDA", "RLIS", "PROTECTION") == "degradation"
