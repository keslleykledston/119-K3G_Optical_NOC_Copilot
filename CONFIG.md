# K3G Optical NOC Copilot — API Configuration & Endpoints

**⚠️ SECURITY WARNING:** Never commit credentials to git. Use Vault or environment variables.

---

## Paperclip API

**Endpoint:** `http://127.0.0.1:3100/`

**Usage:** Project management, boards, agents, issues, approvals

**Authentication:** Bearer token (injected via Paperclip runtime)

**Key Routes:**
- `GET /api/agents/me` — Current agent identity
- `POST /api/companies/{id}/issues` — Create issues
- `PATCH /api/issues/{id}` — Update issue
- `POST /api/issues/{id}/comments` — Add comment

**Reference:** See `paperclip` skill documentation

---

## Smart API (Padtec)

**Endpoint:** `http://108.165.140.144:8181/nms-api/v1/`

**Usage:** Collect alarms, inventory, measurements from optical devices

**Authentication:** Bearer token (JWT)

**Credential Storage:** ⚠️ See [CREDENTIALS.md](./CREDENTIALS.md)

**Key Resources:**
- `/devices` — Device inventory
- `/alarms` — Active alarms
- `/measurements` — Optical measurements
- `/events` — Event stream

**Owner:** SMARTAPI_ENGINEER

**Documentation:** Contact Padtec support for API docs

---

## Local Services

| Service | URL | Status | Owner |
|---------|-----|--------|-------|
| Paperclip API | `http://127.0.0.1:3100/` | ✅ Active | DevOps |
| Smart API | `http://108.165.140.144:8181/nms-api/v1/` | ✅ Available | SMARTAPI_ENGINEER |
| Obsidian | Local file | ✅ Ready | KNOWLEDGE_CURATOR |
| Qdrant | Planned | ⏳ Phase 4 | OBSERVABILITY_ENGINEER |

---

## Usage Guidelines

### For Developers

1. **Never hardcode credentials** in code or docs
2. **Use Vault** for credential storage (see CREDENTIALS.md)
3. **Use environment variables** for local development
4. **Rotate tokens** regularly (Vault auto-rotate enabled)
5. **Audit all API calls** via Paperclip/Smart API logs

### For Board Owners

- Smart API board: Get credentials from SMARTAPI_ENGINEER (not directly from this doc)
- Paperclip API: Use localhost:3100 for all Paperclip operations
- Vault access: Request from SECURITY_ENGINEER

---

## Discovery Phase (Fase 0.5)

Smart API discovery tasks (blocking Phase 1):

1. **Device Inventory Mapping** → Map Padtec devices to internal IDs
2. **Alarm Field Extraction** → Extract all alarm fields from Smart API
3. **Measurement Format** → Normalize measurement data
4. **Event Schema** → Document event structure
5. **Rate Limits & Quotas** → Identify Smart API limits
6. **Error Handling** → Map Smart API error codes
7. **Authentication Flow** → Document credential lifecycle
8. **Performance Baseline** → Measure latency, throughput

**Status:** Awaiting credential provisioning by SMARTAPI_ENGINEER

---

**Last Updated:** 2026-06-11  
**Owner:** ARCHITECT  
**Review Date:** 2026-03-15 (quarterly)
