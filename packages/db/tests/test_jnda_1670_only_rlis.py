"""JNDA #1670 alarm impacts only JNDA→RLIS WORKING."""

import os

import pytest

from db.repositories.optical_inventory import OpticalInventoryRepository
from db.span_status_engine import SpanStatusEngine

pytestmark = pytest.mark.skipif(
    not os.getenv("TEST_DATABASE_URL"),
    reason="TEST_DATABASE_URL not set",
)


def test_1670_resolves_to_rlis_working_board(span_status_db):
    from span_test_helpers import add_span_alarm

    session, tenant = span_status_db
    alarm = add_span_alarm(session, tenant, physical_id="1670")

    enriched = OpticalInventoryRepository(session).enrich_alarm(alarm)
    assert enriched["neighbor_site"] == "RLIS"
    assert enriched["path_type"] == "WORKING"
    assert enriched["span_name"] == "JNDA ↔ RLIS"
    assert enriched["board"]["board_id"] == "JNDA-1670"


def test_1670_span_status_db_row(span_status_db):
    from span_test_helpers import add_span_alarm

    session, tenant = span_status_db
    add_span_alarm(session, tenant, physical_id="1670")

    engine = SpanStatusEngine(session)
    engine.recompute(tenant)
    row = engine.get_status_row(tenant, "JNDA", "RLIS", "WORKING")

    assert row is not None
    assert row.status == "DEGRADED"
    assert row.active_alarm_count == 1
    assert len(row.active_alarm_ids) == 1
