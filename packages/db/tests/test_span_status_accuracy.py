"""Span status accuracy — per site + neighbor + path_type."""

import os

import pytest

from db.span_status_engine import SpanStatusEngine

pytestmark = pytest.mark.skipif(
    not os.getenv("TEST_DATABASE_URL"),
    reason="TEST_DATABASE_URL not set",
)


def test_1670_degrades_rlis_working_only(span_status_db):
    from span_test_helpers import add_span_alarm

    session, tenant = span_status_db
    add_span_alarm(session, tenant, physical_id="1670")

    engine = SpanStatusEngine(session)
    engine.recompute(tenant)

    assert engine.path_status(tenant, "JNDA", "RLIS", "WORKING") == "degradation"
    assert engine.path_status(tenant, "JNDA", "RLIS", "PROTECTION") == "ok"
    assert engine.path_status(tenant, "JNDA", "ABON", "WORKING") == "ok"
    assert engine.path_status(tenant, "JNDA", "ABON", "PROTECTION") == "ok"


def test_1701_degrades_rlis_protection_only(span_status_db):
    from span_test_helpers import add_span_alarm

    session, tenant = span_status_db
    add_span_alarm(session, tenant, physical_id="1701")

    engine = SpanStatusEngine(session)
    engine.recompute(tenant)

    assert engine.path_status(tenant, "JNDA", "RLIS", "PROTECTION") == "degradation"
    assert engine.path_status(tenant, "JNDA", "RLIS", "WORKING") == "ok"


def test_no_alarm_all_ok(span_status_db):
    session, tenant = span_status_db
    engine = SpanStatusEngine(session)
    engine.recompute(tenant)

    for neighbor, path in (("RLIS", "WORKING"), ("RLIS", "PROTECTION"), ("ABON", "WORKING"), ("ABON", "PROTECTION")):
        assert engine.path_status(tenant, "JNDA", neighbor, path) == "ok"
