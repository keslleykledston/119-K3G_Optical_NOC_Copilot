"""Normalize Padtec Smart API fields to internal K3G format."""

from datetime import datetime
from typing import Any

from correlation_core.severity import map_severity_to_priority


def _parse_dt(value: Any) -> datetime | None:
    if not value:
        return None
    if isinstance(value, datetime):
        return value
    for fmt in ("%Y-%m-%d %H:%M:%S", "%Y-%m-%dT%H:%M:%SZ", "%Y-%m-%dT%H:%M:%S"):
        try:
            return datetime.strptime(str(value), fmt)
        except ValueError:
            continue
    return None


def _to_float(value: Any) -> float | None:
    if value is None:
        return None
    try:
        return float(str(value).replace(",", "."))
    except ValueError:
        return None


def normalize_alarm_state(raw: dict, source_id: str | None = None) -> dict:
    """Normalize Padtec alarm payload to internal alarm_state model."""
    external_id = raw.get("alarmUid") or raw.get("id") or ""
    severity = (raw.get("alarmSeverity") or raw.get("severity") or "WARNING").upper()
    is_active = raw.get("alarmIsActive", True)
    status = "ACTIVE" if is_active else "CLEARED"
    first_seen = _parse_dt(raw.get("alarmStartDate") or raw.get("raised_at"))

    return {
        "source_id": source_id,
        "external_id": external_id,
        "external_hash": external_id,
        "severity": severity,
        "priority": map_severity_to_priority(severity),
        "alarm_type": (raw.get("alarmGroup") or raw.get("alarm_type") or "UNKNOWN").upper(),
        "alarm_name": raw.get("alarmName") or raw.get("message") or "",
        "device_name": raw.get("cardUid") or raw.get("device_id") or "",
        "site_name": raw.get("locationSite") or raw.get("site") or "",
        "resource": raw.get("alarmResource") or raw.get("resource"),
        "board": raw.get("cardModel") or raw.get("card_model"),
        "port": raw.get("port") or raw.get("alarmResource"),
        "status": status,
        "first_seen_at": first_seen,
        "last_seen_at": _parse_dt(raw.get("updatedAt") or raw.get("updated_at")),
        "raw_payload": raw,
    }


def normalize_alarm(raw: dict) -> dict:
    """Backward-compatible alias."""
    n = normalize_alarm_state(raw)
    return {
        "id": n["external_id"],
        "device_id": n["device_name"],
        "site": n["site_name"],
        "severity": n["severity"],
        "alarm_type": n["alarm_type"],
        "message": n["alarm_name"],
        "resource": n["resource"],
        "is_active": n["status"] == "ACTIVE",
        "raised_at": n["first_seen_at"],
        "cleared_at": raw.get("alarmEndDate"),
        "ack_at": raw.get("alarmAckDate"),
        "dataprovider": raw.get("locationDataprovider"),
        "card_model": n["board"],
        "port": n["port"],
        "updated_at": raw.get("updatedAt"),
        "_raw": raw,
    }


def normalize_inventory_device(raw: dict, source_id: str | None = None) -> dict:
    return {
        "source_id": source_id,
        "device_uid": raw.get("cardUid") or raw.get("device_id") or "",
        "device_name": raw.get("cardName") or raw.get("name"),
        "site_name": raw.get("locationSite") or raw.get("site") or "",
        "model": raw.get("cardModel") or raw.get("model"),
        "family": raw.get("cardFamily") or raw.get("family"),
        "is_active": raw.get("cardIsActive", raw.get("is_active", True)),
        "firmware": raw.get("cardFirmwareVersion") or raw.get("firmware"),
        "hardware": raw.get("cardHardwareVersion") or raw.get("hardware"),
        "port": raw.get("port"),
        "resource": raw.get("alarmResource"),
        "raw_payload": raw,
    }


def normalize_inventory(raw: dict) -> dict:
    n = normalize_inventory_device(raw)
    return {
        "device_id": n["device_uid"],
        "site": n["site_name"],
        "name": n["device_name"],
        "model": n["model"],
        "family": n["family"],
        "is_active": n["is_active"],
        "firmware": n["firmware"],
        "hardware": n["hardware"],
        "dataprovider": raw.get("locationDataprovider"),
        "updated_at": raw.get("updatedAt"),
        "_raw": raw,
    }


def normalize_measure_record(raw: dict, source_id: str | None = None) -> dict:
    value = raw.get("measureValue") or raw.get("value")
    return {
        "source_id": source_id,
        "measure_uid": raw.get("measureUid") or raw.get("measure_id") or "",
        "device_uid": raw.get("cardUid") or raw.get("device_id") or "",
        "site_name": raw.get("locationSite") or raw.get("site") or "",
        "measure_type": (raw.get("measureGroup") or raw.get("measure_type") or "UNKNOWN").upper(),
        "measure_name": raw.get("measureName") or raw.get("name"),
        "value": str(value) if value is not None else None,
        "value_numeric": _to_float(value),
        "port": raw.get("port"),
        "raw_payload": raw,
    }


def normalize_measure(raw: dict) -> dict:
    n = normalize_measure_record(raw)
    return {
        "device_id": n["device_uid"],
        "site": n["site_name"],
        "measure_id": n["measure_uid"],
        "measure_type": n["measure_type"],
        "name": n["measure_name"],
        "value": n["value"],
        "port": n["port"],
        "resource": raw.get("measureResource"),
        "is_up": raw.get("cardIsUp"),
        "updated_at": raw.get("updatedAt"),
        "_raw": raw,
    }
