# SMARTAPI_DATA_MODEL.md

**Status:** DRAFT (synthetic payloads) — awaiting validation from Task 1 (KGS-93: payload capture)  
**Owners:** ARCHITECT (schema) + SMARTAPI_ENGINEER (validation, credentials)  
**Last Updated:** 2026-06-11  
**Approval Gate:** ARCHITECT, SMARTAPI_ENGINEER, OPTICAL_ENGINEER

---

## Overview

Internal data contract for Smart API Padtec integration. Defines Device, Incident, and Event entities with Padtec field mappings. Schema is complete and ready for code generation (DTOs, OpenAPI). **Validation against real payloads deferred to Task 1 (KGS-93).**

---

## 1. Device Entity

**Source Endpoint:** `/devices` (GET)  
**Internal Use:** Inventory, device status monitoring, configuration storage

### Schema

```json
{
  "id": {
    "type": "string (UUID v4)",
    "required": true,
    "description": "Internal device ID (generated from Padtec identifier)"
  },
  "padtec_id": {
    "type": "string",
    "required": true,
    "description": "Padtec device identifier (e.g., 'device-001-slot-5')"
  },
  "model": {
    "type": "string",
    "required": true,
    "example": "Padtec 1670 Flex",
    "description": "Device model/type"
  },
  "serial_number": {
    "type": "string",
    "required": false,
    "example": "SN-2024-0001",
    "description": "Hardware serial number"
  },
  "status": {
    "type": "enum (online | offline | degraded | alarm)",
    "required": true,
    "description": "Current operational status"
  },
  "location": {
    "type": "object",
    "required": true,
    "properties": {
      "site": {
        "type": "string",
        "example": "SAO_PAULO_CENTRAL",
        "description": "Data center or PoP identifier"
      },
      "rack": {
        "type": "string",
        "example": "RACK_A3",
        "description": "Physical rack position"
      },
      "shelf": {
        "type": "integer",
        "example": 2,
        "description": "Shelf number within rack (0-based)"
      },
      "slot": {
        "type": "integer",
        "example": 5,
        "description": "Slot number within shelf (0-based)"
      }
    }
  },
  "config": {
    "type": "object",
    "required": true,
    "properties": {
      "wavelength_nm": {
        "type": "integer",
        "example": 1550,
        "description": "Operating wavelength in nanometers"
      },
      "tx_power_dbm": {
        "type": "number",
        "example": 2.5,
        "description": "Transmit power (dBm)"
      },
      "rx_power_dbm": {
        "type": "number",
        "example": -18.3,
        "description": "Receive power (dBm)"
      },
      "bit_rate_gbps": {
        "type": "number",
        "example": 400.0,
        "description": "Configured bit rate (Gbps)"
      },
      "fec_mode": {
        "type": "string",
        "example": "HD-FEC",
        "description": "Forward Error Correction mode"
      }
    }
  },
  "software_version": {
    "type": "string",
    "required": false,
    "example": "v2.5.1-release",
    "description": "Firmware version"
  },
  "last_heartbeat": {
    "type": "string (ISO 8601)",
    "required": false,
    "example": "2026-06-11T10:30:45.123Z",
    "description": "Last communication timestamp"
  },
  "created_at": {
    "type": "string (ISO 8601)",
    "required": true,
    "description": "Record creation timestamp"
  },
  "updated_at": {
    "type": "string (ISO 8601)",
    "required": true,
    "description": "Record last modification timestamp"
  }
}
```

### Padtec Field Mapping

| Internal Field | Padtec Field (Inferred) | Notes |
|---|---|---|
| `padtec_id` | `id` (from `/devices` response) | Primary identifier in Padtec |
| `model` | `model` or `product_type` | Device model string |
| `serial_number` | `serial_number` or `sn` | Optional, may not always present |
| `status` | `status` | Expected: "online", "offline", "degraded" |
| `location.site` | `location.site` or `site_id` | Logical site grouping |
| `location.rack` | `location.rack` or `shelf_name` | Physical location |
| `location.shelf` | `location.shelf_number` or `shelf` | Numeric shelf ID |
| `location.slot` | `location.slot_number` or `slot` | Numeric slot ID |
| `config.wavelength_nm` | `config.wavelength` or `wavelength_nm` | In nm (not μm) |
| `config.tx_power_dbm` | `config.tx_power` or `transmit_power_dbm` | Signed dBm value |
| `config.rx_power_dbm` | `config.rx_power` or `receive_power_dbm` | Signed dBm value |
| `config.bit_rate_gbps` | `config.bit_rate` or `bit_rate_gbps` | In Gbps |
| `config.fec_mode` | `config.fec` or `fec_mode` | FEC algorithm (HD-FEC, RS-FEC, etc.) |
| `software_version` | `firmware_version` or `version` | Version string |
| `last_heartbeat` | `last_seen` or `last_check_in` | Timestamp from Padtec |

---

## 2. Incident Entity

**Source Endpoint:** `/alarms` (GET)  
**Internal Use:** Alert aggregation, severity mapping, SLA tracking, RCA correlation

### Schema

```json
{
  "id": {
    "type": "string (UUID v4)",
    "required": true,
    "description": "Internal incident ID (generated, not from Padtec)"
  },
  "padtec_alarm_id": {
    "type": "string",
    "required": true,
    "description": "Padtec alarm identifier (cross-reference)"
  },
  "device_id": {
    "type": "string (UUID v4)",
    "required": true,
    "description": "Internal Device UUID (foreign key)"
  },
  "padtec_device_id": {
    "type": "string",
    "required": true,
    "description": "Padtec device identifier (denormalized for quick lookup)"
  },
  "severity": {
    "type": "enum (CRITICAL | HIGH | MEDIUM | LOW | INFO)",
    "required": true,
    "description": "Internal severity level (mapped from Padtec raw severity)"
  },
  "padtec_severity": {
    "type": "string",
    "required": true,
    "example": "ALARM",
    "description": "Raw Padtec severity string (before mapping)"
  },
  "alarm_type": {
    "type": "string",
    "required": true,
    "example": "OPTICAL_POWER_LOSS",
    "description": "Alarm category (e.g., thermal, optical, configuration)"
  },
  "description": {
    "type": "string",
    "required": true,
    "example": "Rx power below threshold: -22 dBm (threshold: -20 dBm)",
    "description": "Human-readable alarm description"
  },
  "timestamp": {
    "type": "string (ISO 8601)",
    "required": true,
    "description": "Alarm occurrence time (from Padtec)"
  },
  "acknowledged_at": {
    "type": "string (ISO 8601)",
    "required": false,
    "description": "Time alarm was acknowledged by operator"
  },
  "acknowledged_by": {
    "type": "string",
    "required": false,
    "description": "Username/agent ID of acknowledger"
  },
  "resolved_at": {
    "type": "string (ISO 8601)",
    "required": false,
    "description": "Time alarm was resolved or cleared"
  },
  "state": {
    "type": "enum (ACTIVE | ACKNOWLEDGED | RESOLVED | SUPPRESSED)",
    "required": true,
    "description": "Current incident state"
  },
  "metadata": {
    "type": "object",
    "required": false,
    "description": "Additional Padtec fields (threshold values, current readings, etc.)",
    "properties": {
      "current_value": {
        "type": "number",
        "example": -22.5,
        "description": "Current measurement value"
      },
      "threshold_value": {
        "type": "number",
        "example": -20,
        "description": "Threshold that triggered alarm"
      },
      "threshold_type": {
        "type": "string",
        "example": "LOWER_LIMIT",
        "description": "Type of threshold (MIN/MAX/RANGE)"
      },
      "padtec_attributes": {
        "type": "object",
        "description": "Any additional Padtec-specific fields"
      }
    }
  },
  "created_at": {
    "type": "string (ISO 8601)",
    "required": true,
    "description": "Record creation timestamp (NOC system time)"
  },
  "updated_at": {
    "type": "string (ISO 8601)",
    "required": true,
    "description": "Record last update timestamp"
  }
}
```

### Padtec Field Mapping

| Internal Field | Padtec Field | Notes |
|---|---|---|
| `padtec_alarm_id` | `id` (from `/alarms` response) | Unique alarm ID in Padtec |
| `padtec_device_id` | `device_id` or `device.id` | Device that generated alarm |
| `severity` | `severity` (mapped via SEVERITY_MAPPING.md) | Internal enum after normalization |
| `padtec_severity` | `severity` | Raw string from Padtec (ALARM, WARNING, INFO, etc.) |
| `alarm_type` | `type` or `alarm_type` | Alarm category |
| `description` | `message` or `description` | Alarm text |
| `timestamp` | `timestamp` or `raised_at` | Alarm trigger time |
| `metadata.current_value` | `current_value` or `measured_value` | Current sensor reading |
| `metadata.threshold_value` | `threshold` or `limit_value` | Threshold that triggered |
| `metadata.threshold_type` | `threshold_type` | Type of limit (MIN/MAX) |
| State tracking (`acknowledged_at`, `state`) | `acknowledged` / `status` | Derived from Padtec state + local tracking |

---

## 3. Event Entity

**Source Endpoint:** `/events` (GET, possibly WebSocket stream)  
**Internal Use:** Raw event log, correlation engine input, audit trail

### Schema

```json
{
  "id": {
    "type": "string (UUID v4)",
    "required": true,
    "description": "Internal event ID"
  },
  "padtec_event_id": {
    "type": "string",
    "required": false,
    "description": "Padtec event identifier (if present)"
  },
  "device_id": {
    "type": "string (UUID v4)",
    "required": true,
    "description": "Internal Device UUID"
  },
  "padtec_device_id": {
    "type": "string",
    "required": true,
    "description": "Padtec device identifier"
  },
  "type": {
    "type": "enum (MEASUREMENT | ALARM | STATE_CHANGE | CONFIG_UPDATE | HEARTBEAT)",
    "required": true,
    "description": "Event classification"
  },
  "padtec_type": {
    "type": "string",
    "required": true,
    "example": "OPTICAL_POWER_MEASUREMENT",
    "description": "Raw event type from Padtec"
  },
  "timestamp": {
    "type": "string (ISO 8601)",
    "required": true,
    "description": "Event occurrence time"
  },
  "metadata": {
    "type": "object",
    "required": true,
    "description": "Event-specific data (varies by type)",
    "properties": {
      "measurement": {
        "type": "object",
        "description": "For MEASUREMENT events",
        "properties": {
          "metric": {
            "type": "string",
            "example": "rx_power_dbm"
          },
          "value": {
            "type": "number",
            "example": -18.5
          },
          "unit": {
            "type": "string",
            "example": "dBm"
          },
          "sample_time": {
            "type": "string (ISO 8601)"
          }
        }
      },
      "state_change": {
        "type": "object",
        "description": "For STATE_CHANGE events",
        "properties": {
          "from": {
            "type": "string",
            "example": "online"
          },
          "to": {
            "type": "string",
            "example": "offline"
          },
          "reason": {
            "type": "string"
          }
        }
      },
      "raw_payload": {
        "type": "object",
        "description": "Original Padtec event data (for debugging/validation)"
      }
    }
  },
  "severity": {
    "type": "enum (CRITICAL | HIGH | MEDIUM | LOW | INFO)",
    "required": false,
    "description": "Event severity (if applicable, e.g., for ALARM events)"
  },
  "correlation_group": {
    "type": "string (UUID v4)",
    "required": false,
    "description": "Correlation engine ID (populated post-processing)"
  },
  "created_at": {
    "type": "string (ISO 8601)",
    "required": true,
    "description": "Ingestion timestamp (NOC system time)"
  }
}
```

### Padtec Field Mapping

| Internal Field | Padtec Field | Notes |
|---|---|---|
| `padtec_event_id` | `id` (from `/events` stream) | May not be present for all events |
| `padtec_device_id` | `device_id` or `device.id` | Source device |
| `type` | Inferred from `event_type` or message | Classification for internal processing |
| `padtec_type` | `type` or `event_type` | Raw Padtec event type string |
| `timestamp` | `timestamp` or `occurred_at` | Event time (not ingestion time) |
| `metadata` | Entire event payload | Flexible, preserves Padtec structure |
| `severity` | `severity` (if present) | From alarm events; otherwise omitted |

---

## 4. Synthetic Example Payloads

### 4.1 Device Payload (Synthetic)

**Real payloads will replace this section. See `examples/smartapi/devices_sample.json`**

```json
{
  "devices": [
    {
      "id": "550e8400-e29b-41d4-a716-446655440000",
      "padtec_id": "device-sao-001-rack-a3-shelf-2-slot-5",
      "model": "Padtec 1670 Flex",
      "serial_number": "SN-2024-0001",
      "status": "online",
      "location": {
        "site": "SAO_PAULO_CENTRAL",
        "rack": "RACK_A3",
        "shelf": 2,
        "slot": 5
      },
      "config": {
        "wavelength_nm": 1550,
        "tx_power_dbm": 2.5,
        "rx_power_dbm": -18.3,
        "bit_rate_gbps": 400.0,
        "fec_mode": "HD-FEC"
      },
      "software_version": "v2.5.1-release",
      "last_heartbeat": "2026-06-11T10:30:45.123Z",
      "created_at": "2026-06-01T08:00:00Z",
      "updated_at": "2026-06-11T10:30:45.123Z"
    }
  ]
}
```

### 4.2 Incident Payload (Synthetic)

**Real payloads will replace this section. See `examples/smartapi/incidents_sample.json`**

```json
{
  "incidents": [
    {
      "id": "660e8400-e29b-41d4-a716-446655440000",
      "padtec_alarm_id": "alarm-20260611-001",
      "device_id": "550e8400-e29b-41d4-a716-446655440000",
      "padtec_device_id": "device-sao-001-rack-a3-shelf-2-slot-5",
      "severity": "HIGH",
      "padtec_severity": "ALARM",
      "alarm_type": "OPTICAL_POWER_LOSS",
      "description": "Rx power below threshold: -22 dBm (threshold: -20 dBm)",
      "timestamp": "2026-06-11T10:25:30Z",
      "acknowledged_at": "2026-06-11T10:26:15Z",
      "acknowledged_by": "NOC_OPERATOR_001",
      "resolved_at": null,
      "state": "ACKNOWLEDGED",
      "metadata": {
        "current_value": -22.5,
        "threshold_value": -20,
        "threshold_type": "LOWER_LIMIT",
        "padtec_attributes": {
          "alarm_code": "POWER_LOSS_RX",
          "measurement_count": 3
        }
      },
      "created_at": "2026-06-11T10:25:30Z",
      "updated_at": "2026-06-11T10:26:15Z"
    }
  ]
}
```

### 4.3 Event Payload (Synthetic)

**Real payloads will replace this section. See `examples/smartapi/events_sample.json`**

```json
{
  "events": [
    {
      "id": "770e8400-e29b-41d4-a716-446655440000",
      "padtec_event_id": "evt-20260611-003",
      "device_id": "550e8400-e29b-41d4-a716-446655440000",
      "padtec_device_id": "device-sao-001-rack-a3-shelf-2-slot-5",
      "type": "MEASUREMENT",
      "padtec_type": "OPTICAL_POWER_MEASUREMENT",
      "timestamp": "2026-06-11T10:25:00Z",
      "metadata": {
        "measurement": {
          "metric": "rx_power_dbm",
          "value": -18.5,
          "unit": "dBm",
          "sample_time": "2026-06-11T10:25:00Z"
        }
      },
      "severity": "INFO",
      "correlation_group": null,
      "created_at": "2026-06-11T10:25:01Z"
    },
    {
      "id": "880e8400-e29b-41d4-a716-446655440000",
      "padtec_event_id": "evt-20260611-002",
      "device_id": "550e8400-e29b-41d4-a716-446655440000",
      "padtec_device_id": "device-sao-001-rack-a3-shelf-2-slot-5",
      "type": "ALARM",
      "padtec_type": "POWER_THRESHOLD_EXCEEDED",
      "timestamp": "2026-06-11T10:24:45Z",
      "metadata": {
        "raw_payload": {
          "type": "POWER_THRESHOLD_EXCEEDED",
          "device_id": "device-sao-001-rack-a3-shelf-2-slot-5",
          "measurement": "rx_power_dbm",
          "current_value": -21.8,
          "threshold": -20,
          "crossed_time": "2026-06-11T10:24:45Z"
        }
      },
      "severity": "HIGH",
      "correlation_group": null,
      "created_at": "2026-06-11T10:24:46Z"
    }
  ]
}
```

---

## 5. Constraints & Validation Rules

| Constraint | Rule | Reason |
|---|---|---|
| **IDs** | UUID v4, non-null | Global unique identification |
| **Timestamps** | ISO 8601 UTC, no timezone offset | Consistent logging, cross-timezone analysis |
| **Severity** | One of {CRITICAL, HIGH, MEDIUM, LOW, INFO} | Enables SLA/escalation logic (see SEVERITY_MAPPING.md) |
| **Status** | One of {online, offline, degraded, alarm} | Device state machine |
| **Incident State** | One of {ACTIVE, ACKNOWLEDGED, RESOLVED, SUPPRESSED} | Operational tracking |
| **Device Location** | Non-empty site, rack, shelf, slot | Required for physical asset tracking |
| **Power Values** | Signed decimal, range [-35, +10] dBm | Physical optical constraints |
| **Bit Rate** | Positive decimal, range [1, 800] Gbps | Realistic transmission speeds |

---

## 6. Known Issues & Gaps

| Issue | Status | Notes |
|---|---|---|
| Real payload validation | ⏳ Blocked on Task 1 (KGS-93) | Synthetic examples used; will be replaced with real captures |
| Padtec field names | ⓘ Inferred | Exact field names in `/devices`, `/alarms`, `/events` responses TBD per Padtec API docs |
| Event streaming format | ⏳ Blocked on API exploration | `/events` may be polling vs. WebSocket; format TBD |
| Authentication details | ⓘ Deferred | See CREDENTIALS.md; JWT token format/refresh TBD |
| Rate limits & pagination | ⏳ Blocked on Task 1 | Will document in CONFIG.md once confirmed |
| Error response schema | ⏳ Blocked on Task 1 | Standard HTTP error codes assumed; details TBD |

---

## 7. Next Steps

### For Task 1 (KGS-93: SMARTAPI_ENGINEER)
1. Obtain Padtec staging credentials (API key, endpoint)
2. Capture real `/devices`, `/alarms`, `/events` payloads
3. Document in `examples/smartapi/{devices,incidents,events}_sample.json`
4. Validate this schema against real payloads
5. Update Padtec field mapping (§4 above) with actual field names

### For Task 2 (KGS-94: This Task, ARCHITECT)
1. ✅ Define schema (Device, Incident, Event) with synthetic examples
2. ⏳ Await Task 1 payload validation
3. Generate OpenAPI spec from this schema (Phase 1 start)
4. Create data layer DTOs/models (Phase 1 implementation)

### For Downstream Tasks
- **KGS-95 (SEVERITY_MAPPING.md):** Use `severity` enum defined here
- **KGS-96 (INCIDENT_MODEL.md):** Use `Incident` entity + state machine
- **KGS-97 (MEMORY_TEMPLATES.md):** Use entity schemas for memory structures
- **KGS-98 (CORRELATION_CATALOG.md):** Use Event schema for rule patterns
- **KGS-99 (EVENT_LIFECYCLE.md):** Use Event state transitions
- **KGS-100 (RCA_LIFECYCLE.md):** Use Incident + Event relationship

---

## Approval Checklist

- [ ] **ARCHITECT** — Schema completeness, internal consistency
- [ ] **SMARTAPI_ENGINEER** — Padtec field mapping validity (pending real payloads)
- [ ] **OPTICAL_ENGINEER** — Device config ranges and constraints (realistic for Padtec devices)
- [ ] **PRODUCT_MANAGER** — Alignment with Phase 1 roadmap

---

**Status:** Ready for review (synthetic data; pending Task 1 validation)  
**Last Updated:** 2026-06-11  
**Owner:** ARCHITECT  
**Co-owner:** SMARTAPI_ENGINEER
