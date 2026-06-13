"""Neighbor isolation — alarms must not cross neighbor boundaries."""

import os

import pytest

from db.repositories.topology import TopologyRepository
from db.span_status_engine import SpanStatusEngine

pytestmark = pytest.mark.skipif(
    not os.getenv("TEST_DATABASE_URL"),
    reason="TEST_DATABASE_URL not set",
)


def test_1670_rlis_alarm_isolated_from_abon(span_status_db):
    from span_test_helpers import add_span_alarm

    session, tenant = span_status_db
    add_span_alarm(session, tenant, physical_id="1670")

    engine = SpanStatusEngine(session)
    engine.recompute(tenant)

    rlis_row = engine.get_status_row(tenant, "JNDA", "RLIS", "WORKING")
    abon_row = engine.get_status_row(tenant, "JNDA", "ABON", "WORKING")

    assert rlis_row is not None
    assert rlis_row.active_alarm_count == 1
    assert abon_row is not None
    assert abon_row.active_alarm_count == 0
    assert abon_row.status == "OK"


def test_topology_neighbors_reflect_isolation(span_status_db):
    from span_test_helpers import add_span_alarm

    session, tenant = span_status_db
    add_span_alarm(session, tenant, physical_id="1670")

    neighbors = TopologyRepository(session)._get_neighbors(tenant, "JNDA")
    rlis = next(n for n in neighbors if n["code"] == "RLIS")
    abon = next(n for n in neighbors if n["code"] == "ABON")

    assert rlis["working_status"] == "degradation"
    assert rlis["protection_status"] == "ok"
    assert abon["working_status"] == "ok"
    assert abon["protection_status"] == "ok"
