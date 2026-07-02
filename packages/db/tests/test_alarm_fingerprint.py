"""Tests for stable alarm fingerprint generation."""

from db.alarm_fingerprint import build_alarm_fingerprint


def test_alarm_1670_stable_fingerprint():
    alarm = {
        "site_code": "JNDA",
        "site_name": "JNDA",
        "alarm_name": "Ganho fora da região controlada",
        "board": "HOA2-HA-E21211-HA",
        "port": "port",
        "resource": "alarm_resource",
        "device_name": "HOA2 #1670",
        "severity": "MINOR",
    }
    board_context = {
        "neighbor_site": "RLIS",
        "path_type": "WORKING",
        "board_id": "1670",
        "physical_id": "1670",
    }
    h1, _ = build_alarm_fingerprint(
        alarm, board_context, tenant_id="default", source_id="smartapi-main"
    )
    h2, _ = build_alarm_fingerprint(
        alarm, board_context, tenant_id="default", source_id="smartapi-main"
    )
    assert h1 == h2
    assert len(h1) == 64


def test_fingerprint_ignores_timestamps_and_alarm_uid():
    alarm_a = {
        "site_code": "JNDA",
        "alarm_name": "LOS",
        "board": "OPS",
        "port": "1",
        "resource": "r",
        "device_name": "OPS #100",
    }
    alarm_b = {**alarm_a, "external_id": "different-uid"}
    ctx = {"neighbor_site": "RLIS", "path_type": "WORKING", "board_id": "100"}
    h_a, _ = build_alarm_fingerprint(alarm_a, ctx, tenant_id="default", source_id="src")
    h_b, _ = build_alarm_fingerprint(alarm_b, ctx, tenant_id="default", source_id="src")
    assert h_a == h_b


def test_different_logical_alarm_different_fingerprint():
    base = {
        "site_code": "JNDA",
        "alarm_name": "LOS",
        "board": "OPS",
        "port": "1",
        "resource": "r",
    }
    ctx = {"neighbor_site": "RLIS", "path_type": "WORKING", "board_id": "100"}
    h1, _ = build_alarm_fingerprint(base, ctx, tenant_id="default", source_id="src")
    h2, _ = build_alarm_fingerprint(
        {**base, "alarm_name": "LOF"}, ctx, tenant_id="default", source_id="src"
    )
    assert h1 != h2
