import pytest

from smartapi_client.client import SmartAPIClient
from smartapi_client.config import SmartAPIConfig


@pytest.fixture
def mock_client():
    config = SmartAPIConfig(SMARTAPI_MOCK=True, SMARTAPI_TOKEN="")
    return SmartAPIClient(config)


@pytest.mark.asyncio
async def test_login_mock(mock_client):
    token = await mock_client.login()
    assert token == "mock-token"


@pytest.mark.asyncio
async def test_get_alarm_state_mock(mock_client):
    alarms = await mock_client.get_alarm_state()
    assert len(alarms) == 2
    assert alarms[0]["alarm_type"] == "LOS"


@pytest.mark.asyncio
async def test_get_alarm_state_filter_site(mock_client):
    alarms = await mock_client.get_alarm_state(site="SITE-A")
    assert all(a["site"] == "SITE-A" for a in alarms)


@pytest.mark.asyncio
async def test_get_inventory_mock(mock_client):
    inventory = await mock_client.get_inventory_state()
    assert len(inventory) == 2


@pytest.mark.asyncio
async def test_get_measures_mock(mock_client):
    measures = await mock_client.get_measures_state("dev-mux-01")
    assert len(measures) == 1
    assert measures[0]["measure_type"] == "RX_POWER"
