"""Tests for resilient alarm fetch."""

from unittest.mock import AsyncMock, patch

import pytest

from smartapi_client.alarm_integrity import fetch_active_alarms_resilient, mismatch_message
from smartapi_client.client import SmartAPIClient
from smartapi_client.config import SmartAPIConfig


def test_mismatch_message():
    assert mismatch_message(fetched=10, summary_total=16, count_total=16) is not None
    assert mismatch_message(fetched=16, summary_total=16, count_total=16) is None


@pytest.mark.asyncio
async def test_fetch_resilient_retries_on_truncation():
    config = SmartAPIConfig(
        SMARTAPI_URL="http://test/nms-api/v1/",
        SMARTAPI_TOKEN="token",
        SMARTAPI_MOCK=False,
    )
    client = SmartAPIClient(config)

    default = [{"alarmUid": "a1", "alarmSeverity": "MINOR"}]
    extra = [{"alarmUid": "a2", "alarmSeverity": "WARNING"}]

    call_count = {"n": 0}

    async def fake_get_alarm_state(*, normalized=True, force_severity_merge=False, site=None):
        call_count["n"] += 1
        if force_severity_merge:
            return default + extra
        return default

    with patch.object(client, "get_alarm_summary", new=AsyncMock(return_value={"TOTAL": 2})):
        with patch.object(client, "get_alarm_count", new=AsyncMock(return_value={"total": 2})):
            with patch.object(client, "get_alarm_state", side_effect=fake_get_alarm_state):
                result = await fetch_active_alarms_resilient(client)

    assert result.mismatch_before_retry is True
    assert result.recovered is True
    assert result.fetched_count == 2
    assert call_count["n"] == 2
