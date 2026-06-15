# Handoff — Status Atual

**Data:** 2026-06-11  
**Fase:** MVP 4.3 — War Room & Executive Dashboard concluído  
**Versão:** 1.0.0

## O Que Foi Feito (MVP 1)

- [x] Alembic migrations — 9 tabelas + TimescaleDB hypertable em `measures`
- [x] Package `packages/db` — models, repositories, sanitize
- [x] Collector real com jobs assíncronos:
  - `alarm/state` — 10s
  - `alarm/count` — 30s
  - `alarm/summary` — 30s
  - `inventory/state` — 5min
  - `measures/state` — 30s
- [x] Normalização Padtec → modelo interno (`normalize_alarm_state`, etc.)
- [x] Deduplicação por `(source_id, external_id)`
- [x] `collector_runs` e `audit_logs`
- [x] API REST:
  - `GET /api/v1/alarms/active`
  - `GET /api/v1/alarms/summary`
  - `GET /api/v1/alarms/{id}`
  - `GET /api/v1/collector/status`
  - `GET /api/v1/inventory/devices`
  - `GET /api/v1/measures/recent`
- [x] Testes: 36 passando (`make test`)
- [x] Sanitização de JWT em logs

## Como Subir

```bash
cd /opt/k3g-optical-copilot
make setup
make up          # API roda migrations no startup
make health
make test
```

## Verificar Dados

```bash
curl http://localhost:8000/api/v1/alarms/active
curl http://localhost:8000/api/v1/collector/status
```

## Configuração Smart API

```env
SMARTAPI_URL=http://108.165.140.144:8181/nms-api/v1/
SMARTAPI_TOKEN=<jwt>
SMARTAPI_MOCK=false
```

Collector usa `network_mode: host` para acessar Smart API externa (Linux).

## MVP 1.5 — Dashboard

- [x] Dashboard operacional com cards e saúde
- [x] Tela alarmes com filtros, ordenação, paginação
- [x] Tela equipamentos enriquecida
- [x] Tela métricas com gráficos Recharts
- [x] Auto-refresh 30s, skeletons, estados vazios/erro
- [x] API: `/dashboard/overview`, `/dashboard/health`, `/dashboard/devices`, `/dashboard/metrics/alarms`

## Topologia DWDM (camada de contexto)

- [x] Migration 002 — `optical_sites`, `optical_links`, `optical_boards`, `optical_dependencies`, `topology_conflicts`
- [x] Seed `data/optical-topology.json` — backbone MNS→BVA (8 sites, 7 links)
- [x] `TopologyRepository` — vizinhos, path, alarmes por padrão Smart API
- [x] API:
  - `GET /api/v1/topology/sites`
  - `GET /api/v1/topology/links`
  - `GET /api/v1/topology/boards`
  - `GET /api/v1/topology/site/{site}`
  - `GET /api/v1/topology/path/{site}`
- [x] Dashboard `/optical-map` — backbone com status e contagem de alarmes
- [x] `make seed-topology` — popular banco manualmente

```bash
make migrate
make seed-topology
curl http://localhost:8000/api/v1/topology/sites
```

## MVP 2 — Incident Engine

- [x] Migration 003 — `incidents`, `incident_alarm_links`, `incident_timeline`, `incident_notes`
- [x] `IncidentRepository` — ciclo de vida, link/unlink alarmes, notas, timeline, auditoria
- [x] Integração topologia no detalhe do incidente (`site_code` → impacto potencial)
- [x] API:
  - `POST /api/v1/incidents`
  - `GET /api/v1/incidents`
  - `GET /api/v1/incidents/{id}`
  - `PATCH /api/v1/incidents/{id}`
  - `POST /api/v1/incidents/{id}/notes`
  - `GET /api/v1/incidents/{id}/timeline`
  - `POST /api/v1/incidents/{id}/link-alarm`
  - `POST /api/v1/incidents/{id}/unlink-alarm`
- [x] Dashboard `/incidents` e `/incidents/{id}`
- [x] Testes: `test_incidents.py`, `test_incident_api.py`, `test_incident_timeline.py`

```bash
curl -X POST http://localhost:8000/api/v1/incidents \
  -H "Content-Type: application/json" \
  -d '{"title":"Falha JNDA","priority":"P1","site_code":"JNDA"}'
```

## MVP 2.1 — Correlation Engine

- [x] Migration 004 — correlation + event groups
- [x] `packages/correlation-core` — 5 regras determinísticas
- [x] `correlation-worker` — 30s poll (`AUTO_CREATE_INCIDENT=false` default)
- [x] APIs correlations + event-groups + manual run
- [x] Dashboard `/correlations`, `/event-groups`
- [x] Testes: rules, link_failure, flapping, event_groups

```bash
# Executar correlação manualmente
curl -X POST http://localhost:8000/api/v1/correlations/run

# Habilitar criação automática de incidentes
AUTO_CREATE_INCIDENT=true docker compose up -d correlation-worker
```

## MVP 2.2 — Knowledge Engine

- [x] Migration 005 — knowledge + runbooks
- [x] Draft automático de incidentes resolvidos e correlações relevantes
- [x] APIs: `/knowledge`, `/runbooks` (CRUD + pesquisa)
- [x] Dashboard `/knowledge`, `/runbooks`
- [x] Testes: `test_knowledge.py`, `test_runbooks.py`, `test_knowledge_api.py`

```bash
curl http://localhost:8000/api/v1/knowledge?search=JNDA
curl -X POST http://localhost:8000/api/v1/knowledge \
  -H "Content-Type: application/json" \
  -d '{"title":"Lição aprendida","site_code":"JNDA","tags":["los"]}'
```

## MVP 2.3 — Optical Inventory Intelligence

- [x] Migration 006 — tipos, funções, subracks, dependências
- [x] Seed `data/optical-inventory.json` + link com `optical_boards`
- [x] APIs: `/optical/boards`, `/dependencies`, `/site/{site}`
- [x] Enriquecimento de alarmes (`GET /alarms/{id}?inventory=true`)
- [x] Dashboard `/optical-inventory`
- [x] Testes: `test_optical_inventory.py`, `test_optical_inventory_api.py`

```bash
make migrate
make seed-topology
make seed-optical-inventory
curl http://localhost:8000/api/v1/optical/site/JNDA
curl http://localhost:8000/api/v1/optical/boards?site=JNDA
```

## MVP 2.4 — Runbook Engine

- [x] Migration 007 — templates, steps, executions
- [x] 5 templates seedados com passos estruturados
- [x] APIs: `/runbooks`, `POST /runbooks/execute`, `/runbooks/executions`
- [x] Correlação → `recommended_runbook_code`; incidente vincula template
- [x] Dashboard `/runbooks`, `/runbooks/executions`
- [x] Testes: `test_runbook_engine.py`, `test_runbook_api.py`

```bash
make seed-runbook-templates
curl http://localhost:8000/api/v1/runbooks
curl -X POST http://localhost:8000/api/v1/runbooks/execute \
  -H "Content-Type: application/json" \
  -d '{"template_code":"LOSS_OF_SIGNAL","executed_by":"noc"}'
```

## MVP 3.0 — Hermes Copilot

- [x] Migration 008 — ai_reports, conversations, messages, feedback
- [x] `packages/llm-client` + `HermesService`
- [x] APIs `/api/v1/ai/*` com fallback determinístico
- [x] Dashboard `/ai-copilot`
- [x] Testes: `test_llm_client.py`, `test_ai_context_builder.py`, `test_ai_api.py`, `test_ai_sanitization.py`

```bash
# .env — gateway remoto K3G Manifest
LLM_ENABLED=true
LLM_BASE_URL=http://devops.k3gsolutions.com.br:18088/v1
LLM_API_KEY=<token>
LLM_MODEL=local_engineer
LLM_TIMEOUT=90
LLM_MAX_TOKENS=2000
HERMES_ENABLED=true
HERMES_SHADOW_MODE=true
HERMES_REQUIRE_EVIDENCE=true
HERMES_MIN_CONFIDENCE=70
AUTO_CREATE_INCIDENT=false
AUTO_APPROVE_RCA=false
AUTO_EXECUTE=false

curl http://localhost:8000/api/v1/ai/health          # connected, llm_enabled, shadow_mode
curl http://localhost:8000/api/v1/assistant/config
curl -X POST http://localhost:8000/api/v1/ai/incidents/{id}/explain -H "X-Tenant: default"
```

**Rede:** UFW em `devops.k3gsolutions.com.br` deve liberar `18088/tcp` para o egress público do NOC (`108.165.140.144`) e sub-rede `10.3.10.0/24`. Ver `docs/LLM_INTEGRATION.md`.

## MVP 3.1 — RCA Workflow Engine

- [x] Migration 009 — `rca_reports`, `rca_comments`, `rca_links`
- [x] `RcaRepository` com approve → Knowledge Record publicado
- [x] APIs `/api/v1/rca` (list, get, create, patch, approve, reject, comment)
- [x] Dashboard `/rca`, `/rca/{id}`
- [x] Auditoria: `rca_created`, `rca_reviewed`, `rca_approved`, `rca_rejected`
- [x] Testes: `test_rca_engine.py`, `test_rca_api.py`

```bash
curl http://localhost:8000/api/v1/rca
curl -X POST http://localhost:8000/api/v1/rca \
  -H "Content-Type: application/json" \
  -d '{"incident_id":"<uuid>","title":"RCA — Falha SP01","ai_report_id":"<uuid>"}'
curl -X POST http://localhost:8000/api/v1/rca/<id>/approve -H "X-Actor: lead"
```

## MVP 3.2 — Case Similarity Engine

- [x] Migration 010 — `case_similarity_index`, `case_similarity_matches`
- [x] `CaseSimilarityRepository` + scoring em `db/case_scoring.py`
- [x] APIs `/api/v1/cases/similar/*`, `/cases/index`, `POST /cases/reindex`
- [x] Dashboard `/cases` + painéis em incidente/RCA
- [x] `similar_cases` no `AiContextBuilder`
- [x] Testes: `test_case_similarity_scoring.py`, `test_case_indexing.py`, `test_case_similarity_api.py`

```bash
curl http://localhost:8000/api/v1/cases/index
curl http://localhost:8000/api/v1/cases/similar/incidents/{id}
curl -X POST http://localhost:8000/api/v1/cases/reindex
```

## MVP 3.3 — Proactive Optical Health

- [x] Migration 011 — `optical_health_checks`, `optical_health_trends`, `proactive_alerts`
- [x] `optical_health_rules.py` + `OpticalHealthRepository`
- [x] Worker `optical-health-worker` (5 min)
- [x] APIs `/api/v1/health/optical`, `/proactive-alerts`, `POST /health/run`
- [x] Dashboard `/optical-health`, card risco óptico, degradação no mapa
- [x] Hermes explain: `POST /api/v1/ai/proactive-alerts/{id}/explain`
- [x] Testes: `test_optical_health_*.py`, `test_proactive_alerts.py`, `test_optical_health_api.py`

```bash
curl http://localhost:8000/api/v1/health/optical
curl http://localhost:8000/api/v1/health/proactive-alerts
curl -X POST http://localhost:8000/api/v1/health/run -H "X-Actor: noc"
```

Env: `PROACTIVE_AUTO_CREATE_INCIDENT=false`, `OPTICAL_HEALTH_POLL_SECONDS=300`

## MVP 4.1 — NOC Alert Sound & Reminder Loop

- [x] Migration 012 — `notification_preferences`, `incident_reminders`, `notification_events`
- [x] Worker `notification-reminder-worker` (poll 60s)
- [x] APIs `/api/v1/notifications/preferences`, `/pending`, `/events`
- [x] `POST /api/v1/incidents/{id}/acknowledge`, `POST /api/v1/incidents/{id}/mute`
- [x] Dashboard: som NOC, toasts, badge sem feedback, Assumir/Silenciar
- [x] Testes: `test_notification_reminders.py`, `test_notifications_api.py`

```bash
curl http://localhost:8000/api/v1/notifications/pending
curl http://localhost:8000/api/v1/notifications/preferences
curl -X POST http://localhost:8000/api/v1/incidents/{id}/acknowledge -H "X-Actor: noc"
```

Env: `NOTIFICATION_REMINDER_POLL_SECONDS=60`

## MVP 3.4 — Stabilization & Production Readiness

### correlation-worker restart loop — CORRIGIDO

**Causa raiz:** `runner.py` usava logging estilo structlog (`interval=`, `error=`, `**result`) com `logging.getLogger()` stdlib. Python rejeita kwargs desconhecidos → crash imediato → Docker restart loop.

**Correção:** Alinhar logs ao padrão `%s` dos outros workers + audit `worker_failed`/`worker_recovered`.

**Regressão:** `apps/correlation-worker/tests/test_correlation_worker_runner.py`

```bash
docker compose logs correlation-worker --tail 5
# Esperado: correlation_worker_started poll_interval=30 ...
pytest apps/correlation-worker/tests/test_correlation_worker_runner.py -v
```

### Test database

```bash
export TEST_DATABASE_URL="postgresql+psycopg2://k3g:changeme@localhost:5432/k3g_test"
make test-integration
```

Sem `TEST_DATABASE_URL`, testes de integração DB são **skipped** — nunca usa `k3g_noc` dev/prod.

### System health

```bash
curl http://localhost:8000/api/v1/system/health | jq .
```

Dashboard: http://localhost:5173/system-health

Checklist: `docs/READINESS.md`

## MVP 4.4 — Multi-Tenant

- [x] Migration `016` — tenants, network_domains, tenant_users, tenant_id columns
- [x] APIs `/api/v1/tenants` + domains
- [x] Isolamento `X-Tenant` em todos os módulos NOC
- [x] Seletor de tenant no dashboard
- [x] Seed: default, demo-dwdm, demo-ipmpls, demo-gpon

```bash
curl http://localhost:8000/api/v1/tenants
curl -X POST http://localhost:8000/api/v1/tenants \
  -H "Content-Type: application/json" \
  -d '{"id":"client-x","name":"Client X","default_language":"pt-BR"}'
curl http://localhost:8000/api/v1/incidents -H "X-Tenant: demo-dwdm"
curl -X POST http://localhost:8000/api/v1/tenants/demo-dwdm/select -H "X-Tenant: demo-dwdm"
```

## MVP 5.0 — Autonomous Optical Assistant

- [x] Migration `018` — autonomous_analyses, analysis_recommendations
- [x] Worker `autonomous-assistant-worker` (60s)
- [x] APIs `/api/v1/assistant/analyses`
- [x] Dashboard `/assistant` + painéis em incidente/RCA

```bash
curl http://localhost:8000/api/v1/assistant/analyses -H "X-Tenant: default"
curl -X POST http://localhost:8000/api/v1/assistant/analyses/{id}/approve -H "X-Tenant: default"
```

## MVP 4.5 — External Integrations

- [x] Migration `017` — integration_endpoints, integration_events
- [x] Providers: Telegram, WhatsApp (webhook), Email, Webhook, Grafana, Zabbix, NetBox, N8N
- [x] APIs `/api/v1/integrations` + test + events
- [x] Dashboard `/integrations`
- [x] Worker `integration-delivery-worker`

```bash
curl http://localhost:8000/api/v1/integrations -H "X-Tenant: default"
curl -X POST http://localhost:8000/api/v1/integrations \
  -H "X-Tenant: default" -H "Content-Type: application/json" \
  -d '{"type":"webhook","name":"NOC Hook","configuration":{"url":"https://hooks.example/noc","events":["p1_created"]}}'
curl -X POST http://localhost:8000/api/v1/integrations/{id}/test -H "X-Tenant: default"
```

## MVP 4.6 — Internationalization (i18n)

- [x] Migration `015` — `user_preferences`
- [x] API `/api/v1/preferences` (GET/PATCH)
- [x] Frontend `react-i18next` — pt-BR, en-US, es-ES
- [x] Seletor PT/EN/ES — sidebar + login
- [x] Hermes locale-aware (prompts + fallback)
- [x] Testes: `test_user_preferences.py`, `test_preferences_api.py`, `test_prompts_i18n.py`

```bash
# Preferências
curl http://localhost:8000/api/v1/preferences -H "X-User: noc"
curl -X PATCH http://localhost:8000/api/v1/preferences \
  -H "X-User: noc" -H "Content-Type: application/json" \
  -d '{"language":"en-US"}'

# Hermes com locale
curl -X POST http://localhost:8000/api/v1/ai/incidents/{id}/explain \
  -H "X-Locale: en-US" -H "X-User: noc"

# Testes i18n (no container API)
docker exec k3g-api sh -c '
  export TEST_DATABASE_URL="postgresql://k3g:PASSWORD@k3g-postgres:5432/k3g_test"
  python -m pytest \
    /app/packages/db/tests/test_user_preferences.py \
    /app/apps/api/tests/test_preferences_api.py \
    /app/packages/llm-client/tests/test_prompts_i18n.py -v
'
```

Migration: `cd /app/packages/db && alembic upgrade head` (head `015`).

## MVP 4.3 — War Room & Executive Dashboard

- [x] War Room fullscreen `/war-room` — P1/P2, SLA, topologia, workers (refresh 15s)
- [x] Executive Dashboard `/executive` — MTTA, MTTR, SLA %, top sites, RCA
- [x] APIs: `/api/v1/war-room`, `/api/v1/executive/*`
- [x] Filtros: hoje, 7d, 30d, customizado
- [x] Views materializadas (014) · refresh 5 min
- [x] Export PDF/CSV · MTBF · disponibilidade 24h/7d/30d
- [x] Auditoria: `war_room_viewed`, `executive_dashboard_viewed`, `executive_export_pdf`, `executive_export_csv`

```bash
curl http://localhost:8000/api/v1/war-room
curl "http://localhost:8000/api/v1/executive/overview?period=7d"
```

Dashboard: http://localhost:5173/war-room · http://localhost:5173/executive

## MVP 4.2 — Operations & SLA Engine

NOC operacional multi-analista com SLA, atribuição e filas operacionais.

- [x] Migration `013`: `incident_assignments`, `incident_sla`, `analyst_activity`
- [x] SLA P1–P4 (resposta + resolução automáticas)
- [x] APIs:
  - `POST /api/v1/incidents/{id}/assign`
  - `POST /api/v1/incidents/{id}/release`
  - `GET /api/v1/incidents/unassigned`
  - `GET /api/v1/incidents/overdue`
  - `GET /api/v1/operations/analysts`
  - `GET /api/v1/operations/sla`
  - `GET /api/v1/operations/dashboard`
- [x] Dashboard `/operations` — filas, analistas, métricas SLA
- [x] Listagem/detalhe de incidentes enriquecidos com `assigned_to`, `sla_status`
- [x] Badge vermelho "sem responsável" na listagem de incidentes
- [x] P1 sem responsável → notificação imediata (`p1_unassigned`)
- [x] Auditoria: `incident_assigned`, `incident_released`, `sla_breached`, `sla_warning`
- [x] Testes: `test_operations_sla.py`, `test_operations_api.py`

```bash
curl http://localhost:8000/api/v1/operations/dashboard
curl http://localhost:8000/api/v1/incidents/unassigned
curl -X POST http://localhost:8000/api/v1/incidents/{id}/assign \
  -H "Content-Type: application/json" -H "X-Actor: noc" \
  -d '{"assigned_to":"analyst-1"}'
```

Dashboard: http://localhost:5173/operations

## Phase 5.1.5 — Operational Learning Engine

- [x] Migration `028` — `learning_records`, `resolution_patterns`, `successful_actions` (schema 5.1.5)
- [x] Hook incident repository — draft em RESOLVED/CLOSED
- [x] APIs `/api/v1/learning`, `/patterns`, `/actions`, `/rebuild-patterns`
- [x] Dashboard `/learning`
- [x] Hermes context: operational_learning, resolution_patterns, successful_actions
- [x] Case similarity: resolving_actions em matches
- [x] RBAC `learning:write`
- [x] Testes: `test_learning_records`, `test_resolution_patterns`, `test_learning_api`, `test_hermes_learning_context`

```bash
curl http://localhost:8000/api/v1/learning -H "X-Tenant: default"
curl -X POST http://localhost:8000/api/v1/learning/rebuild-patterns \
  -H "X-Tenant: default" -H "X-Role: operator"
```

Dashboard: http://localhost:5173/learning

## Próximos Passos

1. Agent Gateway standalone (`apps/agent-gateway`)
2. Embeddings para busca semântica
3. Autenticação JWT no dashboard
4. Renovação automática de token Smart API

## Riscos Pendentes

| Risco | Impacto | Mitigação |
|-------|---------|-----------|
| Smart API intermitente (connection reset) | Alto | Backoff + retry; monitorar `collector_runs` |
| JWT expira | Alto | Implementar refresh/login automático |
| Collector host network (Linux only) | Médio | Documentado; alternativa: proxy sidecar |

## Pendências Smart API

- [ ] Confirmar estabilidade de conexão a partir da VM
- [ ] Paginação `alarm/history`
- [ ] Política de expiração do JWT

## Phase 5.0.6 — Audit Center & Smart API Collectors

- [x] Migration 036: audit_logs, collector_runs, smartapi_sources estendidos
- [x] APIs `/api/v1/audit/*` e `/api/v1/integrations/smartapi/*`
- [x] Collector multi-source DB-first com fallback `.env` e late detection
- [x] Dashboard `/audit` (7 abas) e `/integrations` aba Smart API
- [x] Tokens criptografados; resposta API `[REDACTED]`
- [x] Testes unitários/API criados (requer `TEST_DATABASE_URL` para integração)

**Cadastrar coletor:**
```bash
curl -X POST http://localhost:8000/api/v1/integrations/smartapi \
  -H "Content-Type: application/json" -H "X-Tenant: default" \
  -d '{"name":"DWDM INFORR","host":"108.165.140.144","port":8181,"api_path":"/nms-api/v1","token":"..."}'
```

**Testar conexão / job:**
```bash
curl -X POST http://localhost:8000/api/v1/integrations/smartapi/{id}/test-connection -H "X-Tenant: default"
curl -X POST http://localhost:8000/api/v1/integrations/smartapi/{id}/test-job \
  -H "Content-Type: application/json" -d '{"job_name":"alarm_state"}'
```

**Auditoria:**
```bash
curl http://localhost:8000/api/v1/audit/overview -H "X-Tenant: default"
curl http://localhost:8000/api/v1/audit/collector-health -H "X-Tenant: default"
```
