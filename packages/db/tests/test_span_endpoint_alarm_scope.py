"""Map segments must not inflate endpoint alarm counts via site-wide fallback."""

from __future__ import annotations

from unittest.mock import MagicMock

from db.repositories.span_endpoints import SpanEndpointRepository


def test_serialize_endpoint_uses_span_status_alarm_ids_only():
    repo = SpanEndpointRepository(MagicMock())
    endpoint = MagicMock()
    endpoint.id = "ep-1"
    endpoint.span_id = "span-1"
    endpoint.site_code = "ABON"
    endpoint.board_id = "ABON-1682"
    endpoint.path_type = "WORKING"
    endpoint.neighbor_site = "JNDA"
    endpoint.endpoint_role = "SOURCE"
    endpoint.tenant_id = "default"

    board = MagicMock()
    board.board_id = "ABON-1682"
    board.physical_id = "1682"
    board.board_model = "HOA2-HA-E21211-HA"
    board.neighbor_site = "JNDA"
    board.path_type = "WORKING"
    board.operational_role = "Amplificador"
    board.operational_function = None
    board.transport_medium = "SUB"
    board.span_name = "ABON ↔ JNDA"
    board.protection_pair_board_id = None

    span = MagicMock()
    span.span_label = "ABON ↔ JNDA"
    span.site_a = "ABON"
    span.site_b = "JNDA"

    engine = MagicMock()
    engine.api_status_for_endpoint.return_value = {
        "status": "ok",
        "active_alarm_count": 0,
        "active_alarm_ids": [],
    }
    engine.alarms_for_ids.return_value = []

    repo.db.get.return_value = span

    payload = repo._serialize_endpoint(
        endpoint,
        board=board,
        tenant_id="default",
        span_engine=engine,
    )

    assert payload["endpoint_status"] == "ok"
    assert payload["endpoint_alarm_count"] == 0
    assert payload["endpoint_alarm_ids"] == []
    engine.alarms_for_ids.assert_called_once_with([])
