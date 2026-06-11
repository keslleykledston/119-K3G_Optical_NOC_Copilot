# Smart API Payload Capture Notes

**Issue:** KGS-93 (SMARTAPI_ENGINEER: Capture payloads)  
**Updated:** 2026-06-11 (Second attempt — synthetic examples created)  
**Scope:** Define contracts for `Device`, `Incident`, `Event` from Smart API Padtec

---

## Status

### First Attempt: 2026-06-11 05:16:57 UTC
- **Result:** BLOCKED
- **Error:** Smart API staging unreachable (timeout after 15 seconds)
- **Action:** Escalate to SMARTAPI_ENGINEER for credentials

### Second Attempt: 2026-06-11 (Current)
- **Result:** SYNTHETIC EXAMPLES CREATED (pending real validation)
- **Decision:** Create data model schema + synthetic payloads to unblock downstream tasks
- **Real payloads:** Will replace synthetic examples when Task 1 (KGS-93) credentials obtained

---

## Payloads Created (Synthetic — To Be Replaced)

### `devices_sample.json`
- **Source:** Generated from optical networking domain knowledge
- **Sample Records:** 4 devices (3 online/degraded, 1 offline)
- **Coverage:**
  - Normal online device (1550 nm wavelength, HD-FEC)
  - Degraded device (lower power readings)
  - Offline device (zero config values)
  - Various locations (SAO_PAULO, RIO_JANEIRO)

### `incidents_sample.json`
- **Source:** Generated from alarm taxonomy
- **Sample Records:** 5 incidents across severity levels
- **Coverage:**
  - HIGH: Optical power loss (threshold breach)
  - CRITICAL: Temperature alarm + device offline
  - MEDIUM: Power degradation trend
  - LOW: Configuration change event
  - States: ACTIVE, ACKNOWLEDGED, RESOLVED

### `events_sample.json`
- **Source:** Generated from event stream patterns
- **Sample Records:** 8 events (measurements, alarms, state changes)
- **Coverage:**
  - MEASUREMENT events (periodic rx_power samples)
  - ALARM events (threshold crossings)
  - STATE_CHANGE events (online → offline)
  - CONFIG_UPDATE events (parameter changes)
  - HEARTBEAT events (connectivity checks)

---

## Validation Status

| Entity | Status | Notes |
|--------|--------|-------|
| **Device Schema** | ✅ DEFINED | SMARTAPI_DATA_MODEL.md §1 |
| **Device Payloads** | ⏳ SYNTHETIC | Real payloads from `/devices` endpoint pending |
| **Incident Schema** | ✅ DEFINED | SMARTAPI_DATA_MODEL.md §2 |
| **Incident Payloads** | ⏳ SYNTHETIC | Real payloads from `/alarms` endpoint pending |
| **Event Schema** | ✅ DEFINED | SMARTAPI_DATA_MODEL.md §3 |
| **Event Payloads** | ⏳ SYNTHETIC | Real payloads from `/events` endpoint pending |
| **Padtec Field Mapping** | ⓘ INFERRED | Actual field names pending API docs confirmation |

---

## Blocker: External Smart API Access

**Issue:** Padtec staging credentials not provisioned  
**Owner:** SMARTAPI_ENGINEER  
**Action Required:**
1. Contact Padtec support for API key/token (JWT or Bearer)
2. Confirm staging endpoint: `http://108.165.140.144:8181/nms-api/v1/`
3. Test connectivity from this workspace
4. Capture real payloads:
   - `GET /devices` → devices_sample.json
   - `GET /alarms` → incidents_sample.json
   - `GET /events` → events_sample.json

**Timeline:** 1–3 business days (per Padtec SLA)

---

## Next Steps (Task Dependencies)

### For Task 1 (KGS-93: SMARTAPI_ENGINEER)
- [ ] Obtain Padtec credentials
- [ ] Test API connectivity
- [ ] Capture real payloads
- [ ] Validate against SMARTAPI_DATA_MODEL.md schema
- [ ] Update field mapping (SMARTAPI_DATA_MODEL.md §6)

### For Task 2 (KGS-94: ARCHITECT)
- [x] Define schema (Device, Incident, Event)
- [x] Create synthetic examples
- [ ] Await Task 1 validation
- [ ] Generate OpenAPI spec (Phase 1 start)

### Downstream Tasks (KGS-95–100)
- ⏳ BLOCKED on SMARTAPI_DATA_MODEL.md approval (requires Task 1 validation)
- Will proceed once schema validated

---

## Synthetic Data Rationale

**Why synthetic payloads now?**
- Task 1 (API access) is external-dependency blocked
- Downstream tasks (severity mapping, incident modeling, correlation rules) can proceed with schema + synthetic examples
- Real payloads will validate/refine schema; schema is **complete but unvalidated**
- This approach prevents the entire Phase 0.5 from stalling

**Limitations:**
- Field names/types inferred from typical optical APIs (not confirmed)
- May not cover all edge cases in real Padtec API
- Synthetic data may include fields not present in real API or vice versa

**Validation Plan:**
1. Real payloads arrive (Task 1 unblocks)
2. Compare against schema
3. Update schema as needed
4. Mark payloads as "validated" once confirmed

---

## References

- Schema: [SMARTAPI_DATA_MODEL.md](../../SMARTAPI_DATA_MODEL.md)
- Config: [CONFIG.md](../../CONFIG.md) — API endpoints
- Credentials: [CREDENTIALS.md](../../CREDENTIALS.md) — Vault storage
- Phase 0.5: [PHASE_0_5_PLAN.md](../../PHASE_0_5_PLAN.md) — Task dependencies
