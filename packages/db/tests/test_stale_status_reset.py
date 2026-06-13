"""Stale span status resets to OK after alarm clears."""

import os
import uuid
from datetime import datetime, timezone

import pytest

from db.models import AlarmState
from db.span_status_engine import SpanStatusEngine

pytestmark = pytest.mark.skipif(
    not os.getenv("TEST_DATABASE_URL"),
    reason="TEST_DATABASE_URL not set",
)


def test_stale_status_reset(span_status_db):
    from span_test_helpers import add_span_alarm

    session, tenant = span_status_db
    alarm = add_span_alarm(session, tenant, physical_id="1670")

    engine = SpanStatusEngine(session)
    engine.recompute(tenant)
    assert engine.path_status(tenant, "JNDA", "RLIS", "WORKING") == "degradation"

    alarm.status = "CLEARED"
    session.commit()

    engine.recompute(tenant)
    assert engine.path_status(tenant, "JNDA", "RLIS", "WORKING") == "ok"

    row = engine.get_status_row(tenant, "JNDA", "RLIS", "WORKING")
    assert row.status == "OK"
    assert row.active_alarm_count == 0


def test_stale_db_row_treated_as_ok_on_read(span_status_db):
    session, tenant = span_status_db
    engine = SpanStatusEngine(session)
    engine.ensure_catalog(tenant)

    row = engine.get_status_row(tenant, "JNDA", "ABON", "WORKING")
    assert row is not None
    row.status = "DEGRADED"
    row.active_alarm_count = 0
    row.active_alarm_ids = []
    session.commit()

    effective = engine.api_status_for_endpoint(tenant, "JNDA", "ABON", "WORKING")
    assert effective["stale"] is True
    assert effective["status"] == "ok"

    audit = engine.audit(tenant)
    abon = next(
        (a for a in audit if a["site_code"] == "JNDA" and a["neighbor_site"] == "ABON" and a["path_type"] == "WORKING"),
        None,
    )
    assert abon is not None
    assert abon["stale"] is True
    assert abon["status"] == "ok"
