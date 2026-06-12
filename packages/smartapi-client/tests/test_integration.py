import os

import pytest

from smartapi_client.client import SmartAPIClient
from smartapi_client.config import SmartAPIConfig


@pytest.mark.integration
@pytest.mark.asyncio
async def test_real_smartapi_alarm_state():
    token = os.environ.get("SMARTAPI_TOKEN", "")
    url = os.environ.get("SMARTAPI_URL", "")
    if not token or not url:
        pytest.skip("SMARTAPI_TOKEN and SMARTAPI_URL required for integration test")

    config = SmartAPIConfig(
        SMARTAPI_URL=url,
        SMARTAPI_TOKEN=token,
        SMARTAPI_MOCK=False,
    )
    client = SmartAPIClient(config)
    summary = await client.get_alarm_summary()
    assert "TOTAL" in summary or "total" in summary

    alarms = await client.get_alarm_state()
    assert isinstance(alarms, list)
    if alarms:
        assert "severity" in alarms[0]
        assert "alarm_type" in alarms[0]
