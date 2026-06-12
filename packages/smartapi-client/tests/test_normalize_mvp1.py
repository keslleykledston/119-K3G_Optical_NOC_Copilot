from smartapi_client.normalize import normalize_alarm_state


REAL_PADTEC = {
    "alarmUid": "172.30.0.21-2111235",
    "cardUid": "OPS-HB#2431",
    "locationSite": "04-INFORR-RNP-JNDA",
    "alarmSeverity": "CRITICAL",
    "alarmGroup": "LOS",
    "alarmName": "LOS - Rota de Trabalho",
    "alarmResource": "OPS-A",
    "alarmIsActive": True,
    "alarmStartDate": "2026-05-22 09:58:05",
    "cardModel": "OPS-HB",
    "port": None,
}


def test_normalize_alarm_state_real_payload():
    result = normalize_alarm_state(REAL_PADTEC, "source-1")
    assert result["external_id"] == "172.30.0.21-2111235"
    assert result["severity"] == "CRITICAL"
    assert result["priority"] == "P1"
    assert result["alarm_type"] == "LOS"
    assert result["device_name"] == "OPS-HB#2431"
    assert result["site_name"] == "04-INFORR-RNP-JNDA"
    assert result["status"] == "ACTIVE"
    assert result["board"] == "OPS-HB"
    assert result["raw_payload"] == REAL_PADTEC
