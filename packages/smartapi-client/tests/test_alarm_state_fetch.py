"""Tests for complete alarm/state fetch (Padtec truncates default page)."""

from unittest.mock import AsyncMock, patch

import pytest

from smartapi_client.client import SmartAPIClient, extract_alarm_total
from smartapi_client.config import SmartAPIConfig


def test_extract_alarm_total_padtec_summary():
    assert extract_alarm_total({"TOTAL": 24, "CRITICAL": 1}) == 24
    assert extract_alarm_total({"total": 10}) == 10
    assert extract_alarm_total({"count": 5}) == 5
    assert extract_alarm_total(None) is None


@pytest.fixture
def live_config():
    return SmartAPIConfig(
        SMARTAPI_URL="http://test/nms-api/v1/",
        SMARTAPI_TOKEN="test-token",
        SMARTAPI_MOCK=False,
    )


@pytest.mark.asyncio
async def test_get_alarm_state_merges_severity_pages_when_default_truncated(live_config):
    client = SmartAPIClient(live_config)

    default_page = [
        {
            "alarmUid": "dp-minor-1",
            "alarmSeverity": "MINOR",
            "alarmGroup": "GAIN",
            "cardUid": "HOA2#1",
            "locationSite": "03-INFORR-ABNR-01",
        }
    ]
    critical_page = [
        {
            "alarmUid": "dp-critical-1",
            "alarmSeverity": "CRITICAL",
            "alarmGroup": "LOS",
            "cardUid": "OPS-HB#2433",
            "locationSite": "02-INFORR-PFG-CNT",
            "alarmName": "LOS - Rota de Proteção",
        }
    ]

    async def fake_get(path: str, params: dict | None = None):
        if path == "alarm/state":
            if not params:
                return default_page
            if params.get("alarmSeverity") == "CRITICAL":
                return critical_page
            return []
        if path == "alarm/summary":
            return {"TOTAL": 2}
        if path == "alarm/count":
            return {"total": 2}
        raise AssertionError(f"unexpected path {path} params={params}")

    with patch.object(client, "_get", new=AsyncMock(side_effect=fake_get)):
        alarms = await client.get_alarm_state(normalized=False)

    assert len(alarms) == 2
    uids = {a["alarmUid"] for a in alarms}
    assert uids == {"dp-minor-1", "dp-critical-1"}
    assert any("2433" in a.get("cardUid", "") for a in alarms)


@pytest.mark.asyncio
async def test_get_alarm_state_skips_severity_fetch_when_default_complete(live_config):
    client = SmartAPIClient(live_config)

    full_page = [
        {"alarmUid": "a1", "alarmSeverity": "MINOR"},
        {"alarmUid": "a2", "alarmSeverity": "WARNING"},
    ]

    async def fake_get(path: str, params: dict | None = None):
        if path == "alarm/state" and not params:
            return full_page
        if path == "alarm/summary":
            return {"TOTAL": 2}
        raise AssertionError(f"unexpected path {path} params={params}")

    with patch.object(client, "_get", new=AsyncMock(side_effect=fake_get)):
        alarms = await client.get_alarm_state(normalized=False)

    assert len(alarms) == 2
    client._get.assert_awaited_once()
