from unittest.mock import patch

from db.integrations.zabbix_bridge import ZabbixBridge


@patch.object(ZabbixBridge, "_call")
def test_zabbix_login_and_receive(mock_call):
    mock_call.side_effect = [
        (200, "auth-token-xyz"),
        (200, [{"eventid": "1", "name": "High CPU"}]),
    ]
    bridge = ZabbixBridge("https://zabbix.example", "user", "pass")
    events = bridge.receive_events(limit=10)
    assert len(events) == 1
    assert events[0]["eventid"] == "1"


@patch.object(ZabbixBridge, "_call")
def test_zabbix_send_incident(mock_call):
    mock_call.side_effect = [
        (200, "auth-token"),
        (200, "sent"),
    ]
    bridge = ZabbixBridge("https://zabbix.example", "user", "pass")
    code, result = bridge.send_incident({"title": "P1", "message": "Outage"})
    assert code == 200
    assert "sent" in result
