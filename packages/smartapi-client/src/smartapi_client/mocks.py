MOCK_ALARM_STATE = [
    {
        "id": "alm-001",
        "device_id": "dev-mux-01",
        "site": "SITE-A",
        "severity": "CRITICAL",
        "alarm_type": "LOS",
        "message": "Loss of Signal on port 1",
        "raised_at": "2026-06-11T10:00:00Z",
    },
    {
        "id": "alm-002",
        "device_id": "dev-amp-02",
        "site": "SITE-A",
        "severity": "MAJOR",
        "alarm_type": "POWER_LOW",
        "message": "RX power below threshold",
        "raised_at": "2026-06-11T10:05:00Z",
    },
]

MOCK_INVENTORY = [
    {
        "device_id": "dev-mux-01",
        "site": "SITE-A",
        "model": "Padtec MUX 400G",
        "role": "MUX",
        "status": "DEGRADED",
    },
    {
        "device_id": "dev-amp-02",
        "site": "SITE-A",
        "model": "Padtec AMP EDFA",
        "role": "AMP",
        "status": "UP",
    },
]

MOCK_MEASURES = [
    {
        "device_id": "dev-mux-01",
        "measure_type": "RX_POWER",
        "value": -40.0,
        "unit": "dBm",
        "timestamp": "2026-06-11T10:00:00Z",
    },
    {
        "device_id": "dev-amp-02",
        "measure_type": "RX_POWER",
        "value": -15.2,
        "unit": "dBm",
        "timestamp": "2026-06-11T10:05:00Z",
    },
]
