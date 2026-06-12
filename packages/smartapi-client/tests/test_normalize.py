from smartapi_client.normalize import normalize_alarm, normalize_inventory, normalize_measure


def test_normalize_alarm_padtec_fields():
    raw = {
        "alarmUid": "172.30.0.21-2111235",
        "cardUid": "OPS-HB#2431",
        "locationSite": "04-INFORR-RNP-JNDA",
        "alarmSeverity": "CRITICAL",
        "alarmGroup": "LOS",
        "alarmName": "LOS - Rota de Trabalho",
        "alarmIsActive": True,
        "alarmStartDate": "2026-05-22 09:58:05",
        "alarmEndDate": None,
    }
    result = normalize_alarm(raw)
    assert result["id"] == "172.30.0.21-2111235"
    assert result["device_id"] == "OPS-HB#2431"
    assert result["site"] == "04-INFORR-RNP-JNDA"
    assert result["severity"] == "CRITICAL"
    assert result["alarm_type"] == "LOS"


def test_normalize_measure_padtec_fields():
    raw = {
        "cardUid": "TMD400G-9A#276",
        "measureGroup": "POUT",
        "measureName": "Pout (Port 1)",
        "measureValue": "7.560",
        "locationSite": "04-INFORR-RNP-JNDA",
    }
    result = normalize_measure(raw)
    assert result["device_id"] == "TMD400G-9A#276"
    assert result["measure_type"] == "POUT"
    assert result["value"] == "7.560"


def test_normalize_inventory_padtec_fields():
    raw = {
        "cardUid": "MDDC21401ST2#294",
        "locationSite": "01-INFORR-MNS-KTG",
        "cardModel": "MDDC21401ST2",
        "cardFamily": "MUX_DEMUX",
        "cardIsActive": True,
    }
    result = normalize_inventory(raw)
    assert result["device_id"] == "MDDC21401ST2#294"
    assert result["family"] == "MUX_DEMUX"
