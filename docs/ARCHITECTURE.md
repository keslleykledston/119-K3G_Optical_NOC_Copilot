# Architecture — K3G Optical NOC Copilot

## Visão Geral

```text
Smart API Padtec
   ↓
Collector
   ↓
PostgreSQL/TimescaleDB
   ↓
Correlation Worker
   ↓
FastAPI (API)
   ↓
Dashboard (React)
   ↓
AI Agent Gateway
   ↓
llama.cpp remoto
```

## Componentes

### apps/collector

Responsável por polling read-only da Smart API com jobs assíncronos:

| Job | Intervalo | Endpoint |
|-----|-----------|----------|
| alarm_state | 10s | `/alarm/state` |
| alarm_count | 30s | `/alarm/count` |
| alarm_summary | 30s | `/alarm/summary` |
| inventory_state | 5min | `/inventory/state` |
| measures_state | 30s | `/measures/state` |

Persiste em PostgreSQL via `packages/db`. Registra `collector_runs`. Usa `network_mode: host` no Linux para acesso à Smart API externa.

### apps/worker

Processa filas Redis, executa regras de correlação determinísticas, cria/atualiza incidentes, dispara notificações internas. *(MVP 2.1 — correlação automática ainda não implementada.)*

### Incident Engine (MVP 2)

Entidade central do NOC. Um incidente agrupa um ou mais alarmes com ciclo de vida manual:

| Tabela | Propósito |
|--------|-----------|
| `incidents` | Título, prioridade, status, site, timestamps de ciclo de vida |
| `incident_alarm_links` | N:N incidente ↔ alarme |
| `incident_timeline` | Eventos auditáveis (criação, status, nota, link) |
| `incident_notes` | Notas de analistas |

API: `/api/v1/incidents` — CRUD + notas + link/unlink + timeline.

Integração com topologia: quando `site_code` está definido, o detalhe inclui vizinhos, dependências e impacto potencial via `TopologyRepository`.

Toda alteração gera entrada em `audit_logs` e evento na timeline.

### Event Intelligence + Correlation Engine (MVP 2.1)

Pipeline determinístico:

```text
Alarm → Event Group → Correlation → Incident (opcional)
```

| Componente | Função |
|------------|--------|
| `correlation_rules` | Regras REGRA-001..005 habilitáveis |
| `event_groups` | Agrupamento de alarmes por tipo/site |
| `correlation_results` | Resultado com confidence, evidências, incident_id |
| `correlation-worker` | Poll 30s, executa regras, audita |

Regras em `packages/correlation-core` — puras, testáveis, sem LLM.

`AUTO_CREATE_INCIDENT=false` (padrão): sugere incidente em `evidence_json`. `true`: cria via `IncidentRepository`.

API: `/api/v1/correlations`, `/event-groups`, `POST /correlations/run`.

### Knowledge Engine (MVP 2.2)

Persistência determinística de conhecimento operacional:

| Tabela | Função |
|--------|--------|
| `knowledge_records` | Título, causa raiz, resolução, tags, status |
| `knowledge_links` | Associações com incidentes, correlações, alarmes |
| `knowledge_tags` | Catálogo de tags (los, site-failure, etc.) |
| `runbooks` | Procedimentos em Markdown |

Fluxos automáticos:
- Incidente → `RESOLVED`/`CLOSED` → knowledge draft
- Correlação relevante (confidence ≥ 75%) → knowledge draft

API: `/api/v1/knowledge`, `/api/v1/runbooks`.

### Optical Inventory Intelligence (MVP 2.3)

Contexto operacional DWDM para enriquecer alarmes de forma determinística:

| Tabela | Função |
|--------|--------|
| `optical_board_types` | Catálogo de tipos (Amplifier, OPS, MUX, etc.) |
| `optical_board_roles` | Funções operacionais das placas |
| `optical_subracks` | Subracks por site |
| `optical_board_dependencies` | Dependências entre placas (span, proteção) |

`optical_boards` (topologia) ganha FKs para tipo, função e subrack. Mapeamento determinístico `cardModel` → tipo via `inventory_mapping.py`.

Enriquecimento de alarmes: `site_code` (via `smartapi_patterns`), placa (match `board`/`device_name`), função, dependências e impacto potencial.

API: `/api/v1/optical/boards`, `/dependencies`, `/site/{site}`. Alarm detail inclui `inventory` quando `?inventory=true`.

### Runbook Engine (MVP 2.4)

Troubleshooting padronizado com templates estruturados:

| Tabela | Função |
|--------|--------|
| `runbook_templates` | Templates por código (LOSS_OF_SIGNAL, etc.) |
| `runbook_steps` | Passos ordenados por template |
| `runbook_executions` | Execuções com estado por passo |

Mapeamento determinístico `correlation_type` → `recommended_runbook_code`. Incidentes ganham `runbook_template_id` e `runbook_execution_id`.

API: `/api/v1/runbooks`, `POST /runbooks/execute`, `/runbooks/executions`.

### Hermes Copilot (MVP 3.0)

IA read-only via llama.cpp (OpenAI-compatible):

| Componente | Função |
|------------|--------|
| `packages/llm-client` | Cliente HTTP, context builder, HermesService |
| `ai_reports` | Resumos, RCA drafts, mensagens NOC persistidos |
| `ai_conversations` / `ai_messages` | Histórico de chat (base) |
| `ai_feedback` | Avaliação de relatórios |

Fluxo: dados determinísticos → sanitização → LLM → parse JSON → `ai_reports`.

API: `/api/v1/ai/*`. Dashboard: `/ai-copilot`.

**Restrições:** IA não altera rede, não fecha/cria incidentes, não é fonte da verdade.

### RCA Workflow Engine (MVP 3.1)

Artefato auditável de análise de causa raiz, complementar ao Knowledge Engine:

| Tabela | Função |
|--------|--------|
| `rca_reports` | RCA formal com status (`draft` → `review` → `approved`/`rejected`) |
| `rca_comments` | Comentários de revisão |
| `rca_links` | Associações a knowledge, runbook, correlação |

Fluxo: AI Draft (`ai_reports`) → revisão humana → aprovação → `knowledge_records` publicado (Case Library).

API: `/api/v1/rca`. Dashboard: `/rca`, `/rca/{id}`.

### Case Similarity Engine (MVP 3.2)

Similaridade determinística por campos estruturados (sem embeddings nesta fase):

| Tabela | Função |
|--------|--------|
| `case_similarity_index` | Assinatura indexada por incident/rca/knowledge/correlation |
| `case_similarity_matches` | Histórico de buscas com score e motivos |

Scoring: site, alarm type, correlation type, board, topology span, tags, runbook — normalizado 0–100.

API: `/api/v1/cases/similar/*`, `/cases/index`, `POST /cases/reindex`.

Preparado para embeddings/Qdrant em fase futura.

### Proactive Optical Health (MVP 3.3)

Detecção determinística de degradação óptica (sem LLM):

| Tabela | Função |
|--------|--------|
| `optical_health_checks` | Snapshot check vs baseline por métrica |
| `optical_health_trends` | Tendência em janela de 30 min (slope) |
| `proactive_alerts` | Alertas proativos com evidência JSON |

Métricas: RX_POWER, TX_POWER, FEC, BER, OSNR. Baseline: média 24h → 2h → unknown.

Worker: `apps/optical-health-worker` (poll 300s). API: `/api/v1/health/*`.

Integração: Case Similarity (H005 ELEVATED_RISK), sugestão de incidente via auditoria (não auto-create).

### NOC Notifications (MVP 4.1)

Alerta sonoro e lembretes para alarmes/incidentes não tratados:

| Tabela | Função |
|--------|--------|
| `notification_preferences` | Preferências por usuário (som, lembrete, intervalo) |
| `incident_reminders` | Estado de acknowledge/mute/último lembrete por incidente |
| `notification_events` | Eventos de notificação (alarme novo, lembrete, etc.) |

Worker: `apps/notification-reminder-worker` (poll 60s). API: `/api/v1/notifications/*`.

Som só após interação do usuário (política do navegador). Lembrete bloqueado em INVESTIGATING/RESOLVED/CLOSED, mute ou preferência desabilitada.

### System Health (MVP 3.4)

Endpoint consolidado: `GET /api/v1/system/health`

Verifica: API, PostgreSQL, Redis, collector, workers (via audit_logs), Smart API, LLM, migrations.

Dashboard: `/system-health`. Checklist: `docs/READINESS.md`.

Testes de integração exigem `TEST_DATABASE_URL` — nunca usam banco dev/prod (`db/testing.py`).

### Operations & SLA Engine (MVP 4.2)

NOC multi-analista com atribuição de incidentes e engine de SLA.

| Tabela | Propósito |
|--------|-----------|
| `incident_assignments` | Histórico de atribuição (assigned_to, assigned_at, released_at) |
| `incident_sla` | Deadlines de resposta/resolução por prioridade, status SLA |
| `analyst_activity` | Ações do analista (assigned, released, response_recorded) |

SLA padrão: P1 15min/4h · P2 30min/8h · P3 4h/24h · P4 8h/72h.

Fluxos:
- Novo incidente → SLA criado automaticamente, sem responsável
- P1 sem responsável → `NotificationEvent` imediato (`p1_unassigned`)
- Assign → registra resposta, auditoria `incident_assigned`
- Release → auditoria `incident_released`
- Avaliação SLA → `sla_warning` / `sla_breached` em `audit_logs`

API: `/api/v1/incidents/unassigned`, `/overdue`, `/{id}/assign`, `/{id}/release`, `/api/v1/operations/*`.

Dashboard: `/operations` — filas, top analistas, tempo médio resposta/resolução.

Integração: Notification Engine (P1 + lembretes), Knowledge/RCA via incidentes enriquecidos.

### War Room & Executive Dashboard (MVP 4.3)

Duas visões agregadas sem novas tabelas — composição de repositórios existentes.

| Visão | Rota | API | Refresh |
|-------|------|-----|---------|
| War Room | `/war-room` | `GET /api/v1/war-room`, `/war-room/site/{code}` | 15s |
| Executive | `/executive` | `GET /api/v1/executive/*`, `/export/csv`, `/export/pdf` | 60s |

Views materializadas: `v_war_room_status`, `v_executive_metrics` (migration 014, refresh 5 min).

**War Room:** P1/P2 ativos, sem responsável, SLA vencido, risco óptico, alarmes críticos, backbone MNS→BVA, correlações, alertas proativos, status workers. Alerta visual/sonoro em novo P1/P2.

**Executive:** incidentes por prioridade, MTTA, MTTR, SLA cumprido/violado %, top sites, tipos de correlação, causas RCA, alertas proativos, knowledge/RCA aprovados. Filtros: hoje, 7d, 30d, custom.

Repositórios: `WarRoomRepository`, `ExecutiveRepository`.

Auditoria: `war_room_viewed`, `executive_dashboard_viewed`.

### apps/api

FastAPI modular com rotas versionadas (`/api/v1`). Expõe alarmes, incidentes, inventário, topologia DWDM, auditoria e proxy read-only para o agent gateway.

### Multi-Tenant (MVP 4.4)

Plataforma multi-cliente com isolamento lógico por `tenant_id`.

| Tabela | Função |
|--------|--------|
| `tenants` | Cliente/organização (`id` slug: `default`, `demo-dwdm`, …) |
| `network_domains` | Domínios de rede por tenant (DWDM, IP/MPLS, GPON, CDN, IX, BACKBONE) |
| `tenant_users` | Membership usuário ↔ tenant com role (viewer/operator/manager/admin) |

**Isolamento:** header `X-Tenant` (default `default`). `api/tenant.py` → `get_tenant_id` valida tenant ativo; repositórios filtram `.where(Model.tenant_id == tenant_id)`.

**Escopo tenant_id:** incidents, correlation_*, event_groups, knowledge_records, runbook_templates, rca_reports, optical_sites/links/boards, proactive_alerts, notification_*.

**Frontend:** `TenantSelector` + `X-Tenant` em `api.ts`; evento `k3g:tenant-changed` invalida React Query.

**Workers:** correlation, optical-health e notification-reminder iteram tenants ativos.

**Auditoria:** `tenant_created`, `tenant_updated`, `tenant_selected`, `tenant_access_denied`.

### Autonomous Optical Assistant (MVP 5.0)

Hermes evolui de copilot reativo para analista autônomo **somente consultivo**.

| Tabela | Função |
|--------|--------|
| `autonomous_analyses` | Análises geradas por triggers (P1/P2/correlação/RCA) |
| `analysis_recommendations` | Recomendações estruturadas (next_action, runbook) |

**Pipeline:** Alarm → Correlation → Incident → Case Similarity → Knowledge → Runbook → Hermes Analysis.

**Engine:** `AutonomousAnalysisEngine` — monta contexto via `build_autonomous_context`, chama LLM ou fallback, persiste análise em `draft`.

**Worker:** `autonomous-assistant-worker` — scan por tenant a cada 60s.

**Restrições:** Não executa mudanças, não altera rede, não fecha/cria incidentes. `FORBIDDEN_AUTONOMOUS_ACTIONS` sanitiza recomendações.

**APIs:** `GET /api/v1/assistant/analyses`, approve/reject.

### Daily NOC Briefing (MVP 5.1)

Resumo operacional diário por tenant, gerado automaticamente às 07:00 (timezone do tenant).

| Tabela | Função |
|--------|--------|
| `daily_briefings` | Snapshot diário: métricas 24h, summary, executive_summary, top_sites |

**Coleta:** incidentes abertos/fechados, SLA met/breached, alertas proativos, RCA aprovados, knowledge novos, sites degradados, top sites.

**Geração:** `BriefingRepository` — Hermes gera `executive_summary` via `build_briefing_context` + `AutonomousAnalysisEngine.generate_from_context`.

**Worker:** `daily-briefing-worker` — poll 60s; para cada tenant ativo, gera às 07:00 local se ainda não existir briefing do dia; auto-send opcional (`DAILY_BRIEFING_AUTO_SEND`).

**Entrega:** `emit_integration_event(..., "daily_summary", ...)` — Telegram, Email, WhatsApp, Webhook.

**APIs:** `GET /api/v1/briefings`, `GET .../{id}`, `POST .../generate`, `POST .../{id}/send`, `GET .../{id}/export`.

**Dashboard:** `/briefings` — histórico, detalhe, export PDF (print HTML).

**Auditoria:** `briefing_generated`, `briefing_sent`.

### Foundation For Digital Twin (Phase 5.1.X)

Base arquitetural para Capacity Planner, Time Machine, Digital Twin e Change Impact Analyzer.

| Módulo | Tabelas | APIs / Dashboard |
|--------|---------|------------------|
| Data Quality | `data_quality_rules`, `data_quality_findings`, `data_quality_score` | `/api/v1/data-quality`, `/data-quality` |
| Service Inventory | `customers`, `services`, `service_circuits`, `service_channels`, `service_dependencies` | `/api/v1/services`, `/services`, `/customer-impact` |
| Dependency Graph | `graph_nodes`, `graph_edges`, `graph_snapshots` | `/api/v1/graph`, path, impact |
| Config Drift | `config_snapshots`, `config_diffs`, `drift_events` | `/api/v1/drift`, `/drift` |
| Operational Learning | `learning_records`, `resolution_patterns`, `successful_actions` | `/api/v1/learning`, `/learning` |

**Phase 5.1.5 — Operational Learning Engine**

- Draft automático ao fechar/resolver incidente (timeline, notes, runbook execution, RCA aprovado)
- `POST /api/v1/learning/rebuild-patterns` agrega patterns e successful_actions
- Hermes recebe `operational_learning`, `resolution_patterns`, `successful_actions` no contexto
- Case similarity inclui `resolving_actions` em matches de incidentes fechados
- **Sem** ações automáticas, mudanças de rede ou auto-aprovação de RCA

**Auditoria:** `learning_record_created`, `learning_record_updated`, `resolution_patterns_rebuilt`, `successful_action_registered`

**Collector tenant isolation:** `tenant_id` em `alarm_state`, `alarm_history`, `inventory_devices`, `measures`, `collector_runs` (migration 023). Env `COLLECTOR_TENANT_ID`.

### Audit Center & Smart API Collectors (Phase 5.0.6)

**Migration 036:** estende `audit_logs` (tenant_id, severity, source, message), `collector_runs` (duration_ms, items_collected, expected_interval_seconds, late_by_seconds, is_late, details_json), `smartapi_sources` (host, port, scheme, api_path, token_enc, jobs_config).

**APIs de auditoria:** `GET /api/v1/audit/events`, `/collector-runs`, `/collector-health`, `/backend-errors`, `/security-events`, `/timeline`, `/overview`.

**Smart API management:** `GET/POST/PATCH /api/v1/integrations/smartapi`, `POST .../rotate-token`, `.../test-connection`, `.../test-job`.

**Collector:** carrega `smartapi_sources` habilitados do banco; fallback `.env` se vazio; suporta multi-collector por tenant; loop de detecção de atraso (`collector_run_late`); intervalos por job via `jobs_config`.

**Dashboard:** `/audit` (7 abas: Visão Geral, Timeline, Collectors, Workers, Erros, Segurança, Integrações); `/integrations` aba Smart API DWDM.

**RBAC:** `db/permissions.py` — matrix viewer/operator/manager/admin. `api/rbac.py` — `require_permission`, `get_permissions`.

**Worker:** `foundation-worker` — data quality scan + graph sync + drift detection por tenant (poll 3600s).

### External Integrations (MVP 4.5)

Comunicação outbound com sistemas externos, isolada por `tenant_id`.

| Tabela | Função |
|--------|--------|
| `integration_endpoints` | Configuração por tipo (telegram, whatsapp, email, webhook, grafana, zabbix, netbox, n8n) |
| `integration_events` | Fila de entrega, retry (1m/5m/15m), dead-letter |

**Segurança:** `db/encryption.py` (Fernet) — secrets em `configuration_json` criptografados; resposta API mascara `[REDACTED]`; logs sanitizados.

**Dispatcher:** `db/integrations/dispatcher.py` — fan-out a partir de `notification_events`, SLA breached, RCA approved, proactive critical, system health critical.

**Worker:** `integration-delivery-worker` — processa `pending`/`failed` por tenant.

**APIs:** `GET/POST/PATCH /api/v1/integrations`, `POST .../test`, `GET .../events`.

**Dashboard:** `/integrations` — abas por tipo, CRUD, teste, histórico de eventos.

### Internationalization (MVP 4.6)

Suporte a três locales: `pt-BR` (padrão), `en-US`, `es-ES`.

**Frontend (`apps/dashboard`)**

```text
src/i18n/
  index.ts              # init react-i18next, changeAppLocale()
  locales/
    pt-BR/ en-US/ es-ES/
      common.json dashboard.json incidents.json … (12 namespaces)
```

- Toda string de UI via `useTranslation(namespace)` + `t("key")`
- `LanguageSelector` — sidebar (compacto PT/EN/ES), login (select)
- `LocaleBootstrap` — carrega preferência do usuário na inicialização
- `api.ts` — headers `Accept-Language`, `X-Locale`, `X-User` em todas as requests
- `dateFnsLocale(i18n.language)` para formatação de datas

**Backend**

| Componente | Função |
|------------|--------|
| `user_preferences` | Idioma, tema, timezone por `user_id` |
| `UserPreferencesRepository` | CRUD + `resolve_language()` com prioridade |
| `api/i18n.py` | `resolve_request_language(request, db)` |
| `llm_client/prompts.py` | System/user prompts por locale |
| `llm_client/fallback.py` | Mensagens determinísticas por locale quando LLM off |

Prioridade de resolução: `X-Locale` → preferência usuário → tenant default → `Accept-Language` → `pt-BR`.

**Convenção para novos módulos**

1. Adicionar chaves em `src/i18n/locales/{pt-BR,en-US,es-ES}/<namespace>.json`
2. Registrar namespace em `src/i18n/index.ts`
3. Usar `useTranslation("<namespace>")` — sem strings hardcoded em JSX
4. Endpoints Hermes: passar `locale=resolve_request_language(request, db)`

### apps/dashboard

SPA React com TanStack Query. Tema escuro NOC. Autenticação JWT sem token em localStorage (httpOnly cookie ou session). i18n via `react-i18next` (MVP 4.6).

### apps/agent-gateway

Orquestra tools para o copiloto IA. Valida que nenhuma tool executa alteração em rede. Persiste respostas em `ai_reports`.

### packages/smartapi-client

Cliente httpx tipado com Pydantic. Mock mode para desenvolvimento sem API real.

### packages/correlation-core

Regras puras e testáveis de correlação, severidade e prioridade.

### packages/shared-types

Tipos compartilhados entre serviços.

## Banco de Dados

- **PostgreSQL 16 + TimescaleDB** — séries temporais de alarmes e medições
- **Redis** — cache de sessão Smart API, filas de correlação

### Topologia DWDM (camada de contexto)

Tabelas estáticas de contexto topológico, seedadas de `data/optical-topology.json`:

| Tabela | Propósito |
|--------|-----------|
| `optical_sites` | Sites do backbone (código, nome, sequência, padrões Smart API) |
| `optical_links` | Enlaces site_a ↔ site_b com distância e proteção |
| `optical_boards` | Placas por site (MUX, AMP, OPS, transponder) |
| `optical_dependencies` | Dependências entre placas (span, proteção) |
| `topology_conflicts` | Divergências inventário vs topologia esperada |

O campo `smartapi_patterns` em `optical_sites` correlaciona `locationSite` da Padtec (ex: `04-INFORR-RNP-JNDA`) ao código topológico (`JNDA`). Status do site derivado de alarmes ativos: 0=ok, 1-2=warning, 3+=critical.

API: `/api/v1/topology/sites`, `/links`, `/boards`, `/site/{code}`, `/path/{code}`.

Dashboard: `/optical-map` — visualização do backbone INFORR Manaus→Boa Vista.

## Fluxo de Dados

1. Collector autentica (token em Redis com TTL)
2. Poll `alarm/state`, `inventory/state`, `measures/state`
3. Upsert em hypertables TimescaleDB
4. Worker consome eventos novos
5. Correlation-core avalia regras
6. Incidentes criados/atualizados
7. API serve dados ao Dashboard
8. Agent Gateway consulta evidências + LLM para RCA

## Decisões Arquiteturais

| ID | Decisão | Rationale |
|----|---------|-----------|
| ADR-001 | Read-only por padrão | Segurança operacional; IA não altera rede |
| ADR-002 | Correlação determinística antes de IA | Reprodutibilidade e testes |
| ADR-003 | Memória em Markdown local | Obsidian-compatible, versionável |
| ADR-004 | Monorepo com packages compartilhados | Tipos e regras únicas |
| ADR-005 | Docker Compose para VM destino | Deploy simples sem Paperclip |

## Observabilidade Interna

- Logs estruturados JSON (structlog)
- Grafana com dashboards de saúde dos serviços
- Healthchecks em cada container
