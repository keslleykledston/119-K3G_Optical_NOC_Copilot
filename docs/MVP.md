# MVP — Fases de Entrega

## MVP 1 — Coleta + Banco + Dashboard Básico

**Objetivo:** Dados fluindo da Smart API para o banco com visualização mínima.

### Entregas

- Collector com scheduler e persistência
- Migrations Alembic (alarmes, inventário, medições)
- Smart API client com autenticação via env
- Dashboard: alarmes ativos, lista de dispositivos
- Healthchecks e logs estruturados

### Critérios de Aceite

- [x] Collector coleta `alarm/state` a cada intervalo configurável (10s default)
- [x] Dados persistidos em TimescaleDB com timestamp
- [x] API expõe `GET /api/v1/alarms/active`
- [ ] Dashboard exibe tabela de alarmes com severidade mapeada (MVP 1.1)
- [x] `make health` retorna OK para serviços core

---

## MVP 2 — Incident Engine (manual)

**Objetivo:** Entidade central do NOC — incidentes agrupando alarmes com ciclo de vida auditado.

### Entregas

- [x] Tabelas: `incidents`, `incident_alarm_links`, `incident_timeline`, `incident_notes`
- [x] Estados: NEW → CORRELATED → INVESTIGATING → IDENTIFIED → RESOLVED → CLOSED
- [x] Prioridades P1–P4
- [x] API REST completa (criar, listar, detalhe, patch, notas, link/unlink alarme, timeline)
- [x] Integração topologia (impacto potencial por `site_code`)
- [x] Auditoria em toda alteração (status, nota, associação de alarme)
- [x] Dashboard `/incidents` e `/incidents/{id}`
- [ ] Worker de correlação automática (MVP 2.1 — futuro)
- [ ] Detecção de flapping (MVP 2.1 — futuro)

### Critérios de Aceite

- [x] Abrir incidente manualmente
- [x] Associar e desassociar alarmes
- [x] Adicionar notas
- [x] Visualizar timeline
- [x] Fechar incidente (transições de status)
- [x] Consultar impacto topológico quando `site_code` definido
- [x] Timeline e ações auditadas em `audit_logs`
- [ ] Correlação automática (fora do escopo desta entrega)

---

## MVP 2.1 — Event Intelligence + Correlation Engine

**Objetivo:** Transformar alarmes brutos em eventos correlacionados de forma determinística.

### Entregas

- [x] Tabelas: `correlation_rules`, `correlation_results`, `event_groups`, `event_group_members`
- [x] 5 regras determinísticas (REGRA-001 a REGRA-005)
- [x] `correlation-worker` — execução a cada 30s
- [x] APIs: correlations, event-groups, `POST /correlations/run`
- [x] Dashboard `/correlations` e `/event-groups`
- [x] Integração Incident Engine (`AUTO_CREATE_INCIDENT=false` por padrão)
- [x] Evidências completas + auditoria

### Critérios de Aceite

- [x] Agrupar alarmes em event groups
- [x] Detectar flapping (REGRA-004)
- [x] Detectar falha de enlace (REGRA-003)
- [x] Detectar falha de site (REGRA-002)
- [x] Produzir evidências reproduzíveis
- [x] Sem IA / sem LLM

---

## MVP 2.2 — Knowledge Engine

**Objetivo:** Transformar incidentes resolvidos e correlações relevantes em conhecimento persistente.

### Entregas

- [x] Tabelas: `knowledge_records`, `knowledge_links`, `knowledge_tags`, `runbooks`
- [x] Draft automático: incidente RESOLVED/CLOSED → knowledge draft
- [x] Draft automático: correlação relevante (confidence ≥ 75%)
- [x] APIs knowledge + runbooks (CRUD, pesquisa)
- [x] Dashboard `/knowledge`, `/runbooks`

### Critérios de Aceite

- [x] Criar conhecimento e associar incidente/correlação
- [x] Pesquisar conhecimento
- [x] Manter runbooks
- [x] Sem IA / sem embeddings

---

## MVP 2.3 — Optical Inventory Intelligence

**Objetivo:** Criar contexto operacional das placas DWDM para enriquecer alarmes.

### Entregas

- [x] Tabelas: `optical_board_types`, `optical_board_roles`, `optical_subracks`, `optical_board_dependencies`
- [x] Catálogo de 10 tipos DWDM (Amplifier, ROA, OPS, WSS, etc.)
- [x] APIs: `/api/v1/optical/boards`, `/dependencies`, `/site/{site}`
- [x] Enriquecimento determinístico de alarmes (site, placa, função, dependências, impacto)
- [x] Dashboard `/optical-inventory`

### Critérios de Aceite

- [x] Dado um alarme, identificar site, placa, função e dependências
- [x] Impacto potencial calculado deterministicamente
- [x] Sem IA

---

## MVP 2.4 — Runbook Engine

**Objetivo:** Padronizar troubleshooting com templates e execuções rastreáveis.

### Entregas

- [x] Tabelas: `runbook_templates`, `runbook_steps`, `runbook_executions`
- [x] 5 templates iniciais (LOSS_OF_SIGNAL, LINK_FAILURE, SITE_FAILURE, FLAPPING, OPTICAL_DEGRADATION)
- [x] APIs: `/runbooks`, `/runbooks/execute`, `/runbooks/executions`
- [x] Correlação sugere runbook; incidente vincula runbook
- [x] Dashboard `/runbooks`, `/runbooks/executions`

### Critérios de Aceite

- [x] Toda correlação indica runbook recomendado
- [x] Executar e rastrear troubleshooting
- [x] Sem IA

---

## MVP 3.0 — Hermes Copilot

**Objetivo:** IA read-only via llama.cpp para explicar incidentes, correlações e alarmes.

### Entregas

- [x] `packages/llm-client` + integração llama.cpp (`LLM_INTEGRATION.md`)
- [x] Context builder determinístico + sanitização
- [x] `ai_reports` com RCA draft e mensagem NOC
- [x] Dashboard `/ai-copilot` + botões em incidente/correlação
- [x] Fallback determinístico

### Critérios de Aceite

- [x] IA nunca executa comandos de rede
- [x] Toda resposta salva em `ai_reports` com confiança e `sources_used`
- [x] Fallback quando LLM indisponível
- [x] Sem secrets no contexto LLM

---

## MVP 3.1 — RCA Workflow Engine

**Objetivo:** Transformar RCA drafts em documentos operacionais revisáveis, auditáveis e reutilizáveis (complementa o Knowledge Engine).

### Entregas

- [x] Migration `009`: `rca_reports`, `rca_comments`, `rca_links`
- [x] APIs `/api/v1/rca` (CRUD, approve, reject, comment)
- [x] Fluxo: AI Draft → Review → Approved → Knowledge Record → Case Library
- [x] Dashboard `/rca`, `/rca/{id}` com comparação incidente/correlação/AI draft
- [x] Auditoria: `rca_created`, `rca_reviewed`, `rca_approved`, `rca_rejected`
- [x] Integração: botão RCA draft em incidente cria workflow formal

### Critérios de Aceite

- [x] Todo incidente importante pode gerar RCA formal
- [x] Todo RCA aprovado publica registro reutilizável no Knowledge Engine

---

## MVP 3.2 — Case Similarity Engine

**Objetivo:** Encontrar incidentes, RCAs, correlações e knowledge records semelhantes via scoring determinístico (sem IA generativa).

### Entregas

- [x] Migration `010`: `case_similarity_index`, `case_similarity_matches`
- [x] Indexação automática: RCA aprovado, knowledge published, incidente CLOSED, correlação conf ≥75
- [x] Scoring determinístico normalizado (0–100) com `reasons_json`
- [x] APIs `/api/v1/cases/similar/*`, `/cases/index`, `POST /cases/reindex`
- [x] Dashboard `/cases` + painéis em incidente e RCA
- [x] `AiContextBuilder` expõe `similar_cases` (sem chamar LLM)
- [x] Testes: scoring, indexing, API

### Critérios de Aceite

- [x] RCA aprovado entra no índice
- [x] Knowledge published entra no índice
- [x] Incidente fechado entra no índice
- [x] Dado um incidente, retorna casos semelhantes com score e motivos
- [x] Painel de incidente mostra casos semelhantes

---

## MVP 3.3 — Proactive Optical Health

**Objetivo:** Camada determinística de saúde óptica proativa usando medidas históricas, alarmes, topologia, inventário e casos semelhantes. Sem IA para detecção.

### Entregas

- [x] Migration `011`: `optical_health_checks`, `optical_health_trends`, `proactive_alerts`
- [x] Baseline por site/placa/porta/métrica (24h → 2h → unknown)
- [x] Regras H001–H005 (RX, FEC, BER, LOW_RX, ELEVATED_RISK)
- [x] Worker `optical-health-worker` (poll 5 min)
- [x] APIs `/api/v1/health/optical`, `/proactive-alerts`, `POST /health/run`
- [x] Dashboard `/optical-health`, card "Risco óptico", status `degradation` no mapa
- [x] Sugestão de incidente (não auto-create; `PROACTIVE_AUTO_CREATE_INCIDENT=false`)
- [x] Hermes: `POST /api/v1/ai/proactive-alerts/{id}/explain` (só explicação)
- [x] Auditoria: `optical_health_run`, `proactive_alert_*`, `proactive_incident_suggested`
- [x] Testes: baseline, rules, alerts, API

### Critérios de Aceite

- [x] Sistema calcula baseline
- [x] Sistema detecta degradação RX/FEC/BER
- [x] Sistema cria `proactive_alerts`
- [x] Dashboard mostra risco óptico
- [x] Nenhuma IA é usada para detectar
- [x] Incidente só é sugerido, não criado por padrão

---

## MVP 3.4 — Stabilization & Production Readiness

**Objetivo:** Estabilizar ambiente antes de operação 24x7.

### Entregas

- [x] Correção correlation-worker restart loop (logging stdlib)
- [x] `TEST_DATABASE_URL` obrigatório para testes de integração
- [x] `GET /api/v1/system/health` consolidado
- [x] Dashboard `/system-health`
- [x] Logs padronizados dos workers (`worker_run`, audit `worker_failed`/`worker_recovered`)
- [x] `docs/READINESS.md` checklist
- [x] Teste regressão `test_runner.py`

### Critérios de Aceite

- [x] correlation-worker estável
- [x] `make test` não usa banco dev/prod por acidente
- [x] `/api/v1/system/health` mostra estado real
- [x] HANDOFF.md atualizado

---

## MVP 4.4 — Multi-Tenant / Multi-Rede

**Objetivo:** Plataforma multi-cliente e multi-domínio de rede na mesma instância.

### Entregas

- [x] Migration `016`: `tenants`, `network_domains`, `tenant_users`
- [x] `tenant_id` em incidentes, correlações, knowledge, runbooks, RCA, topologia, alertas proativos, notificações
- [x] Tenant padrão `default` — dados legados preservados
- [x] APIs CRUD `/api/v1/tenants`, domínios `/tenants/{id}/domains`
- [x] Isolamento obrigatório via header `X-Tenant` + `get_tenant_id`
- [x] Seletor de tenant no dashboard (sidebar + login), persistência `localStorage`
- [x] War Room, Executive, Operations, Knowledge, RCA, Incidents, Correlations, Optical Health, AI Copilot filtrados por tenant
- [x] Hermes recebe `tenant_id` no contexto
- [x] Seed: `default`, `demo-dwdm`, `demo-ipmpls`, `demo-gpon`
- [x] Auditoria: `tenant_created`, `tenant_updated`, `tenant_selected`, `tenant_access_denied`
- [x] Testes: `test_tenant_isolation.py`, `test_tenant_api.py`, `test_multi_domain.py`, `test_dashboard_tenant_filter.py`

### Critérios de Aceite

- [x] Tenant criado via API
- [x] Dashboards respeitam tenant
- [x] Nenhum incidente aparece em outro tenant
- [x] War Room e Executive respeitam tenant
- [x] AI Copilot recebe `tenant_id`
- [x] Testes de isolamento passam

---

## MVP 5.0 — Autonomous Optical Assistant

**Objetivo:** Hermes como analista óptico assistido por evidências — apenas analisa e recomenda.

### Entregas

- [x] Migration `018`: `autonomous_analyses`, `analysis_recommendations`
- [x] Autonomous Analysis Engine (`llm_client/autonomous_engine.py`)
- [x] Context Builder completo: incident, alarms, timeline, correlations, similar_cases, knowledge, runbooks, topology, inventory, proactive_alerts
- [x] Worker `autonomous-assistant-worker` (poll 60s)
- [x] Triggers: P1, P2, correlação ≥85%, RCA aprovado
- [x] Tipos: incident_review, risk_assessment, rca_suggestion, runbook_recommendation, executive_summary, daily_summary
- [x] APIs `/api/v1/assistant/analyses` + approve/reject
- [x] Dashboard `/assistant` + painel Hermes em incidente e RCA
- [x] Segurança: sem execução automática; filtro de ações proibidas
- [x] Auditoria: `autonomous_analysis_created/reviewed/approved/rejected`
- [x] Testes: autonomous, context builder, analysis generation, assistant API

### Critérios de Aceite

- [x] Novo P1 gera análise automática
- [x] Nova correlação relevante (≥85) gera análise
- [x] Hermes usa casos semelhantes, knowledge, runbooks, topologia, inventário
- [x] Resposta possui evidências
- [x] Nenhuma ação executada automaticamente

---

## MVP 5.1 — Daily NOC Briefing

**Objetivo:** Gerar resumo operacional diário automaticamente às 07:00 por tenant.

### Entregas

- [x] Migration `019`: `daily_briefings`
- [x] Coleta últimas 24h: incidentes, SLA, alertas proativos, RCA, knowledge, topologia
- [x] Autonomous Assistant gera `executive_summary` (Hermes)
- [x] Worker `daily-briefing-worker` (poll 60s, hora configurável)
- [x] Envio via integrações: Telegram, Email, WhatsApp, Webhook (`daily_summary`)
- [x] APIs `GET/POST /api/v1/briefings`, `POST .../generate`, `POST .../send`, export HTML/PDF
- [x] Dashboard `/briefings` — histórico, detalhe, export PDF
- [x] Auditoria: `briefing_generated`, `briefing_sent`
- [x] Testes: API, geração, scheduler

### Critérios de Aceite

- [x] Todo tenant ativo recebe briefing diário (worker percorre tenants)
- [x] Métricas 24h consolidadas por tenant
- [x] Envio via canais de integração configurados
- [x] Histórico consultável no dashboard

---

## Phase 5.1.X — Foundation For Digital Twin

**Objetivo:** Fechar débitos arquiteturais antes de Capacity Planner, Time Machine, Digital Twin e Change Impact Analyzer.

### Entregas

- [x] Migrations `020`–`025`
- [x] Data Quality Engine — rules, findings, score 0–100, `/data-quality`
- [x] Service Inventory — customers, services, circuits, channels, `/services`, `/customer-impact`
- [x] Dependency Graph — graph_nodes/edges/snapshots, `/graph`, `/graph/path`, `/graph/impact`
- [x] Tenant-Aware Collector — `tenant_id` em collector tables, `COLLECTOR_TENANT_ID`
- [x] RBAC — permission matrix, `require_permission` nas novas APIs
- [x] Config Drift — snapshots, diffs, events, `/drift`
- [x] Operational Learning — learning_records, patterns, hook incident close
- [x] Worker `foundation-worker`

## Phase 5.1.5 — Operational Learning Engine

**Objetivo:** Registrar ações de analistas, outcomes e padrões de resolução para melhorar Knowledge, Case Similarity, RCA e Hermes. Sem ações automáticas, sem mudanças de rede, sem auto-aprovação de RCA.

### Entregas

- [x] Migration `028`: `learning_records`, `resolution_patterns`, `successful_actions` (schema 5.1.5)
- [x] Hook em incident repository — draft ao RESOLVED/CLOSED (timeline, notes, runbook, RCA aprovado)
- [x] APIs: `GET/POST/PATCH /api/v1/learning`, `GET /patterns`, `GET /actions`, `POST /rebuild-patterns`
- [x] Dashboard `/learning` — records, patterns, success/failure, resolution time
- [x] Integração Hermes `context_builder` — operational_learning, resolution_patterns, successful_actions
- [x] Case similarity — `resolving_actions` em matches de incidentes
- [x] Runbook suggestions — ações ranqueadas por success rate
- [x] Auditoria: `learning_record_created`, `learning_record_updated`, `resolution_patterns_rebuilt`, `successful_action_registered`
- [x] Testes: `test_learning_records`, `test_resolution_patterns`, `test_learning_api`, `test_hermes_learning_context`

### Critérios de Aceite

- [x] Records persistidos por tenant com draft automático em resolução
- [x] Patterns reconstruíveis via API
- [x] Contexto Hermes enriquecido sem ações automáticas

- [x] Score de qualidade por tenant
- [x] Grafo operacional sincronizável
- [x] Collector multi-tenant
- [x] Drift e learning persistidos e auditáveis

---

## MVP 4.5 — External Integrations

**Objetivo:** Comunicação ativa com equipes NOC, gestores e sistemas externos.

### Entregas

- [x] Migration `017`: `integration_endpoints`, `integration_events`
- [x] Tipos: Telegram, WhatsApp, Email, Webhook, Grafana, Zabbix, NetBox, N8N
- [x] Telegram notifier (P1/P2, SLA, RCA, Proactive Critical, System Health)
- [x] WhatsApp provider abstraction (WebhookProvider MVP)
- [x] Email SMTP por tenant + templates
- [x] Webhook POST JSON com retry 1m/5m/15m e dead-letter
- [x] Grafana datasource bridge / annotations
- [x] Zabbix bridge bidirecional (receive events, send incidents)
- [x] NetBox consulta read-only (sites, regiões, devices, tenants)
- [x] N8N outbound webhook payload padrão
- [x] APIs `/api/v1/integrations` + test + events
- [x] Dashboard `/integrations` com abas por tipo
- [x] Integration delivery worker
- [x] Hooks em notification_events, SLA, RCA, proactive, system health
- [x] Encryption service para secrets (`INTEGRATION_ENCRYPTION_KEY`)
- [x] Auditoria: `integration_created`, `integration_updated`, `integration_tested`, `integration_event_sent`, `integration_event_failed`
- [x] Testes: API, Telegram, webhook retry, email templates, Zabbix

### Critérios de Aceite

- [x] Telegram funcionando (provider + API test)
- [x] Webhook funcionando com retry
- [x] Email funcionando (templates + SMTP provider)
- [x] Integrações por tenant (`tenant_id`)
- [x] Eventos auditados
- [x] Sem regressão nos MVPs anteriores

---

## MVP 4.6 — Internationalization (i18n) & Localization (l10n)

**Objetivo:** Operação da plataforma em múltiplos idiomas.

### Entregas

- [x] Migration `015`: tabela `user_preferences` (language, theme, timezone)
- [x] API `GET/PATCH /api/v1/preferences` — preferência por usuário (`X-User`)
- [x] Resolução de idioma: `X-Locale` > preferência usuário > tenant > `Accept-Language` > `pt-BR`
- [x] Multi-tenant preparado: `tenant-a`→pt-BR, `tenant-b`→en-US, `tenant-c`→es-ES
- [x] Frontend `react-i18next` — 12 namespaces × 3 locales (`pt-BR`, `en-US`, `es-ES`)
- [x] Seletor global: sidebar (PT/EN/ES), login, perfil
- [x] Troca de idioma sem reload; persistência em `user_preferences` + `localStorage`
- [x] `Accept-Language` / `X-Locale` em todas as requests do dashboard
- [x] Hermes: prompts, fallback e `preferred_language` no contexto por locale
- [x] Todas as páginas principais migradas para catálogo i18n
- [x] Testes: `test_user_preferences.py`, `test_preferences_api.py`, `test_prompts_i18n.py`

### Critérios de Aceite

- [x] PT-BR, EN-US e ES-ES funcionando
- [x] Preferência persiste por usuário (`X-User`)
- [x] Troca sem reload da página
- [x] Hermes responde no idioma selecionado (LLM + fallback determinístico)
- [x] Nenhuma tela principal com strings hardcoded na UI
- [x] Novos módulos devem seguir padrão i18n (documentado em `ARCHITECTURE.md`)

### Nota

Mensagens de notificação geradas no backend (`notification_events.title/message`) permanecem em PT até MVP futuro de templates por locale.

---

## MVP 4.3 — War Room & Executive Dashboard

**Objetivo:** Visões de alto valor operacional — War Room fullscreen e Executive Dashboard gerencial.

### Entregas

- [x] `GET /api/v1/war-room` — snapshot operacional consolidado
- [x] `GET /api/v1/executive/*` — overview, incidents, sla, rca, top-sites
- [x] Dashboard `/war-room` — fullscreen NOC 24×7, refresh 15s
- [x] Dashboard `/executive` — KPIs gerenciais com filtros de período
- [x] MTTA, MTTR, SLA cumprido/violado %
- [x] Auditoria: `war_room_viewed`, `executive_dashboard_viewed`
- [x] Views materializadas `v_war_room_status`, `v_executive_metrics` (migration 014, refresh 5 min)
- [x] Export PDF/CSV executive com auditoria
- [x] Topologia DWDM clicável (roxo = degradação)
- [x] Testes: `test_war_room_api.py`, `test_executive_dashboard_api.py`, `test_executive_metrics.py`, `test_executive_exports.py`

---

## MVP 4.2 — Operations & SLA Engine

**Objetivo:** NOC operacional multi-analista com SLA.

### Entregas

- [x] Migration `013`: `incident_assignments`, `incident_sla`, `analyst_activity`
- [x] SLA P1–P4 (resposta + resolução)
- [x] APIs assign/release/unassigned/overdue/analysts/sla
- [x] Dashboard `/operations`
- [x] P1 sem responsável → notificação imediata
- [x] Auditoria: `incident_assigned`, `incident_released`, `sla_breached`, `sla_warning`
- [x] Testes: `test_operations_sla.py`, `test_operations_api.py`

---

## MVP 4.1 — NOC Alert Sound & Reminder Loop

**Objetivo:** Alerta sonoro e lembrete visual recorrente para alarmes/incidentes não tratados.

### Entregas

- [x] Migration `012`: `notification_preferences`, `incident_reminders`, `notification_events`
- [x] Som curto para novo alarme CRITICAL/MAJOR e incidente P1/P2
- [x] Lembrete visual a cada 30 min para P1/P2 sem feedback
- [x] Worker `notification-reminder-worker` (poll 60s)
- [x] APIs `/api/v1/notifications/*`, `POST /incidents/{id}/acknowledge`, `POST /incidents/{id}/mute`
- [x] Dashboard: toast, toggle som NOC, badge "sem feedback", botões Assumir/Silenciar
- [x] Auditoria: `alert_sound_triggered`, `incident_reminder_sent`, `incident_acknowledged`, `incident_muted`, `notification_preferences_updated`
- [x] Testes: `test_notification_reminders.py`, `test_notifications_api.py`

### Critérios de Aceite

- [x] Novo P1/P2 toca som curto (após ativar som)
- [x] Incidente sem feedback gera lembrete a cada 30 minutos
- [x] Ao assumir ou adicionar nota, o lembrete para
- [x] Silenciar exige justificativa
- [x] Tudo fica auditado

---

## MVP 3.4+ — Agent Gateway + Memória (futuro)

- Agent Gateway com tools (`TOOLS.md`)
- Memória local searchable
- Simulador de alarmes para testes
