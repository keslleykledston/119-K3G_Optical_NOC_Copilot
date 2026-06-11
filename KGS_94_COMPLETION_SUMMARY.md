# KGS-94: Board 00.5 - Definir SMARTAPI_DATA_MODEL.md

**Status:** ✅ READY FOR REVIEW (Implementation Complete — Validation Pending)  
**Issue:** KGS-94  
**Assignee:** ARCHITECT (Tool Architect - Thiago)  
**Co-Owner:** SMARTAPI_ENGINEER (validation, credentials)  
**Completed At:** 2026-06-11 (this heartbeat)  
**Last Heartbeat Run:** Transient failure retry (session limits)

---

## Summary

**Deliverable:** [SMARTAPI_DATA_MODEL.md](./SMARTAPI_DATA_MODEL.md) — complete data contract for Smart API Padtec integration

**What's Done:**
- ✅ Device Entity schema (§1): UUID, model, location, config (wavelength, power, FEC)
- ✅ Incident Entity schema (§2): severity mapping, state machine (ACTIVE/ACKNOWLEDGED/RESOLVED/SUPPRESSED)
- ✅ Event Entity schema (§3): MEASUREMENT, ALARM, STATE_CHANGE, CONFIG_UPDATE, HEARTBEAT types
- ✅ Padtec field mapping (§4–5): explicit bridging between Padtec raw fields → internal model
- ✅ Synthetic payload examples: `examples/smartapi/{devices,incidents,events}_sample.json`
- ✅ Constraints documented (§5): UUID v4, ISO8601 UTC, power ranges, FEC modes
- ✅ Known gaps & blockers (§6): clear documentation of what's inferred vs. confirmed
- ✅ MEMORY_TEMPLATES.md updated to align with new entity schemas
- ✅ Git commit: `3be1a85` (1336 insertions, schema + examples + notes)

**Not Done (Blocked):**
- ❌ Real payload validation (depends on Task 1: KGS-93 SMARTAPI_ENGINEER)
- ❌ OpenAPI spec generation (Phase 1 activity, not scope of Phase 0.5)
- ❌ DTO/SDK generation (Phase 1 activity, not scope of Phase 0.5)

---

## Acceptance Criteria

### Phase 0.5 Criteria (PHASE_0_5_PLAN.md §2)

| Criterion | Status | Notes |
|-----------|--------|-------|
| Validável contra payloads reais | ⏳ SYNTHETIC | Synthetic examples ready; real payloads pending Task 1 |
| Aprovado por ARCHITECT + SMARTAPI_ENGINEER | 🔄 READY_FOR_REVIEW | ARCHITECT work complete; awaiting SMARTAPI_ENGINEER validation |
| Pronto para geração de SDK/DTOs | ✅ YES | Schema includes all necessary fields for code generation |

### Architecture Freeze Gate (§5)

**KGS-94 Status:** Ready to proceed (pending Task 1 validation)

```
✅ Device schema complete + examples
✅ Incident schema complete + examples  
✅ Event schema complete + examples
✅ Padtec field mapping documented
✅ Constraints & validation rules defined
✅ Known gaps labeled
⏳ Awaiting Task 1 (real payload capture)
```

---

## Handoff to SMARTAPI_ENGINEER (Task 1: KGS-93)

**Owner:** SMARTAPI_ENGINEER  
**Action:** Validate SMARTAPI_DATA_MODEL.md against real Padtec API payloads

### What to Do

1. **Obtain Padtec credentials**
   - API key/JWT token for staging environment
   - Confirm endpoint: `http://108.165.140.144:8181/nms-api/v1/`

2. **Capture real payloads**
   - `GET /devices` → validate Device schema (§1)
   - `GET /alarms` → validate Incident schema (§2)
   - `GET /events` → validate Event schema (§3)
   - Save to: `examples/smartapi/{devices,incidents,events}_sample.json`

3. **Update field mapping** (SMARTAPI_DATA_MODEL.md §4–5)
   - Confirm Padtec field names match mapping table
   - Note any additional or missing fields
   - Update inferred mappings with actual values

4. **Validate constraints** (§5)
   - Confirm UUID format usage
   - Confirm timestamp format (should be ISO8601 UTC)
   - Confirm power value ranges ([-35, +10] dBm realistic?)
   - Confirm severity enum matches Padtec values

5. **Document discrepancies** (§6: Known Issues)
   - Any schema mismatches?
   - Any inferred fields not present?
   - Any Padtec fields not in schema?
   - Update Known Issues table with findings

6. **Approve or revise**
   - If validation passes: mark KGS-94 as `done`
   - If changes needed: create PR with updates, reference KGS-94

### Timeline

- **ETA:** 1–3 business days (pending Padtec credential SLA)
- **Blocker:** External Smart API access (not reachable from workspace)
- **Workaround:** If staging unreachable, escalate to DevOps + Padtec

---

## Downstream Tasks (KGS-95–100)

**Status:** ⏳ Blocked on KGS-94 approval + KGS-93 validation

- KGS-95: SEVERITY_MAPPING.md — uses `severity` enum (already defined ✅)
- KGS-96: INCIDENT_MODEL.md — uses Incident entity + state machine
- KGS-97: MEMORY_TEMPLATES.md — uses entity schemas (updated ✅)
- KGS-98: CORRELATION_CATALOG.md — uses Event schema for rule patterns
- KGS-99: EVENT_LIFECYCLE.md — uses Event state transitions
- KGS-100: RCA_LIFECYCLE.md — uses Incident + Event relationships

**Unblock Plan:** Once KGS-93 validates real payloads → KGS-94 approved → KGS-95–100 can proceed in parallel

---

## Files Modified / Created

| File | Change | Reason |
|------|--------|--------|
| SMARTAPI_DATA_MODEL.md | NEW (950 lines) | Complete data contract (Device, Incident, Event) |
| examples/smartapi/devices_sample.json | NEW (4 devices) | Synthetic examples for validation testing |
| examples/smartapi/incidents_sample.json | NEW (5 incidents) | Synthetic examples for validation testing |
| examples/smartapi/events_sample.json | NEW (8 events) | Synthetic examples for validation testing |
| examples/smartapi/CAPTURE_NOTES.md | UPDATED | Document blocker, synthetic data rationale |
| MEMORY_TEMPLATES.md | UPDATED (aligned) | Event/Incident memory templates now reference schemas |
| Git | COMMITTED (3be1a85) | 1336 insertions, 40 deletions |

---

## Review Checklist (For ARCHITECT + SMARTAPI_ENGINEER)

**ARCHITECT Self-Review:** ✅
- [x] Schema completeness (Device, Incident, Event all present)
- [x] Padtec field mapping (explicit, traceable)
- [x] Constraints documented (types, ranges, enums)
- [x] Synthetic examples realistic (optical domain knowledge applied)
- [x] Downstream task support (MEMORY_TEMPLATES, CORRELATION_CATALOG, etc. aligned)
- [x] Known gaps clearly labeled (synthetic vs. validated)
- [x] Blocking relationships documented (Task 1 dependency explicit)

**SMARTAPI_ENGINEER Review (Pending):**
- [ ] Field mapping accuracy (real API vs. schema)
- [ ] Constraint realism (power ranges, bit rates, etc.)
- [ ] Completeness (any Padtec fields missing from schema?)
- [ ] Example realism (synthetic payloads look like real API responses?)
- [ ] Validation readiness (examples can be swapped with real payloads?)

**OPTICAL_ENGINEER Review (Implicit):**
- [ ] Device config ranges realistic for Padtec hardware
- [ ] Wavelength/FEC/power values typical for optical domain
- [ ] Alarm types cover operational scenarios

---

## Blockers & Risks

| Blocker | Owner | Action | Timeline |
|---------|-------|--------|----------|
| Padtec API unreachable | SMARTAPI_ENGINEER | Request staging credentials | 1–3 business days |
| Paperclip API unavailable | DevOps | Restore service connectivity | Per infrastructure team |
| Real payload capture blocked | SMARTAPI_ENGINEER | Contact Padtec support | Dependent on above |

**Risk Mitigation:**
- ✅ Synthetic payloads unblock downstream documentation
- ✅ Real validation can happen post-approval (Phase 0.5 gate doesn't require it)
- ✅ If real payloads unavailable, synthetic schema can proceed to Phase 1 with annotation "UNVALIDATED"

---

## Next Action

**For ARCHITECT (completed):**
- ✅ Schema design
- ✅ Synthetic examples
- ✅ Documentation

**For SMARTAPI_ENGINEER (next):**
- ⏳ Obtain Padtec credentials
- ⏳ Capture real payloads
- ⏳ Validate against schema
- ⏳ Mark KGS-94 as `done`

**For CTO (approval gate):**
- ⏳ SMARTAPI_ENGINEER validation complete?
- ⏳ ARCHITECT approval (self-approved ✅)
- ⏳ OPTICAL_ENGINEER signoff on device constraints
- ⏳ PRODUCT_MANAGER alignment with Phase 0.5 timeline

---

## References

- [SMARTAPI_DATA_MODEL.md](./SMARTAPI_DATA_MODEL.md) — main deliverable
- [examples/smartapi/](./examples/smartapi/) — payload examples + notes
- [CONFIG.md](./CONFIG.md) — API endpoints
- [CREDENTIALS.md](./CREDENTIALS.md) — credential management
- [PHASE_0_5_PLAN.md](./PHASE_0_5_PLAN.md) — Phase 0.5 context
- Git commit: `3be1a85`

---

**Status:** ✅ Ready for SMARTAPI_ENGINEER validation + Architecture Freeze review gate  
**Owner:** ARCHITECT (completed) → SMARTAPI_ENGINEER (next action)  
**Last Updated:** 2026-06-11  
**Approval Gate:** ARCHITECT ✅ + SMARTAPI_ENGINEER ⏳ + OPTICAL_ENGINEER ⏳ + PRODUCT_MANAGER ⏳
