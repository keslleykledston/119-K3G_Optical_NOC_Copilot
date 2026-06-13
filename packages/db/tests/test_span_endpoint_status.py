"""Span endpoint status scoped to neighbor + path_type."""

from __future__ import annotations

import uuid
from types import SimpleNamespace

import pytest

from db.dwdm_engineering_map import engineering_by_board_id
from db.repositories.span_endpoints import SpanEndpointRepository


def _board(**kwargs):
    return SimpleNamespace(**kwargs)


def test_endpoint_status_from_alarms():
    repo = SpanEndpointRepository.__new__(SpanEndpointRepository)
    critical = [_board(severity="CRITICAL", alarm_name="LOS", alarm_type="LOS")]
    minor = [_board(severity="MINOR", alarm_name="TEMP_HIGH", alarm_type="TEMP")]
    gain = [_board(severity="WARNING", alarm_name="gain out of range", alarm_type="UNKNOWN")]

    assert SpanEndpointRepository._endpoint_status(critical) == "critical"
    assert SpanEndpointRepository._endpoint_status(minor) == "warning"
    assert SpanEndpointRepository._endpoint_status(gain) == "degradation"
    assert SpanEndpointRepository._endpoint_status([]) == "ok"


@pytest.mark.skipif(
    not __import__("os").getenv("TEST_DATABASE_URL"),
    reason="TEST_DATABASE_URL not set",
)
def test_1670_alarm_does_not_affect_abon_span(span_status_db):
    from db.repositories.topology import TopologyRepository
    from span_test_helpers import add_span_alarm

    session, tenant = span_status_db
    add_span_alarm(session, tenant, physical_id="1670")

    topo = TopologyRepository(session)
    neighbors = topo._get_neighbors(tenant, "JNDA")
    rlis = next(n for n in neighbors if n["code"] == "RLIS")
    abon = next(n for n in neighbors if n["code"] == "ABON")

    assert rlis["working_status"] == "degradation"
    assert rlis["protection_status"] == "ok"
    assert abon["working_status"] == "ok"
    assert abon["protection_status"] == "ok"
