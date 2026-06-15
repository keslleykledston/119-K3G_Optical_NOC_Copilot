# Current Status

## LLM Remote Integration — K3G Manifest Gateway (2026-06-12)

- `.env` configurado: `LLM_ENABLED=true`, modelo `local_engineer`, timeout 90s, flags HERMES/AUTO_*
- `GET /api/v1/ai/health` retorna `connected`, `llm_enabled`, `shadow_mode`
- `LlmClient.healthcheck` via `GET /v1/models`; logs sanitizados (`_safe_error`)
- Docker Compose `x-llm-env` propagado para `api`, `autonomous-assistant-worker`, `daily-briefing-worker`
- LLM ao vivo: incident explain e alarm summarize com contexto DWDM (`dwdm_narrative`, `board_context`)
- **Rede:** porta `18088` pode dar timeout no host da VM; containers Docker alcançam o gateway. Liberar firewall se necessário.

```bash
curl http://localhost:8000/api/v1/ai/health
curl http://localhost:8000/api/v1/assistant/config
```

## PHASE 5.0.3 — Operational Friendly Names (complete)
- Migration 029: `operational_name`, `operational_purpose`, `impact_description`, `operator_hint`, `hermes_hint` on `optical_board_roles` and `optical_alarm_mapping`
- Seed: `data/optical-operational-roles.json` via `OperationalRolesRepository.seed()`
- `build_alarm_friendly_description()` for NOC/Hermes operational alarm text
- APIs and dashboard show operational names (model/board_id as secondary detail)

**Atualizado:** 2026-06-12

## LLM remoto — Hermes Copilot (integrado)
- Gateway: `http://devops.k3gsolutions.com.br:18088/v1` (llama-server, modelo `local_engineer`)
- UFW devops liberado para `108.165.140.144` e `10.3.10.0/24` na porta 18088
- `GET /api/v1/ai/health` → `connected: true`, `shadow_mode: true`
- Hermes responde com LLM real (`llm_used: true`); fallback só se gateway indisponível
- Contexto DWDM operacional ativo (OPS/HOA friendly names, hermes_hint)

## Fase Atual

**Phase 5.1.5 — Operational Learning Engine** ✅ Concluído

## Phase 5.1.5 Highlights

- Migration `028`: schema completo learning_records / resolution_patterns / successful_actions
- Draft automático em incident RESOLVED/CLOSED (timeline, notes, runbook, RCA aprovado)
- APIs `GET/POST/PATCH /api/v1/learning`, patterns, actions, rebuild-patterns
- Dashboard `/learning` com métricas de sucesso/falha e padrões por alarme/correlação
- Hermes context: operational_learning, resolution_patterns, successful_actions
- Case similarity com resolving_actions; runbook suggestions por success rate
- RBAC `learning:write` para POST/PATCH/rebuild
- Testes: learning records, patterns, API, Hermes context

## Phase 5.1.X (anterior)

- Migrations `020`–`027`: foundation, drift, hermes shadow mode
- Data Quality, Service Inventory, Dependency Graph, Config Drift
- Tenant-Aware Collector, RBAC, foundation-worker

## Phase 5.0.6 — Audit Center & Smart API Collectors ✅

- Migration 036 aplicada
- `/audit` com 7 abas operacionais
- `/integrations` aba Smart API (CRUD, rotate token, test connection/job)
- Collector DB-first + fallback `.env` + late detection
- Testes: `apps/api/tests/test_audit_*.py`, `test_smartapi_*.py`, `test_collector_*.py`, dashboard vitest

## Próximo

- Capacity Planner
- Time Machine
- Optical Digital Twin
- Change Impact Analyzer
