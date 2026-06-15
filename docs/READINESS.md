# Production Readiness Checklist — K3G Optical NOC Copilot

Use antes de operação 24x7 ou deploy em produção.

## Infraestrutura

- [ ] `docker compose ps` — todos os serviços `Up` (sem restart loop)
- [ ] `GET /api/v1/system/health` — `overall: ok` ou `warning` documentado
- [ ] Dashboard `/system-health` — workers com último ciclo recente
- [ ] Migration DB = head (`migrations.current` == `migrations.head`)
- [ ] PostgreSQL backup configurado (`make backup`)

## Workers

- [ ] `correlation-worker` — estável, sem crash loop
- [ ] `optical-health-worker` — ciclo a cada 5 min
- [ ] `notification-reminder-worker` — ciclo a cada 60s
- [ ] `collector` — última coleta alarm_state < 2 min

## Integrações

- [ ] `SMARTAPI_TOKEN` válido e coleta retornando dados
- [ ] Smart API acessível da VM (`network_mode: host` no collector)
- [ ] Redis respondendo
- [x] LLM/Hermes — `LLM_ENABLED=true`, gateway `devops.k3gsolutions.com.br:18088`, `connected: true`
- [x] Hermes shadow mode — `HERMES_SHADOW_MODE=true`, sem auto-ações
- [x] Firewall devops — UFW 18088 liberado para `108.165.140.144` (NOC egress)

## Testes

- [ ] `TEST_DATABASE_URL` apontando para banco de teste dedicado
- [ ] `make test-integration` passando
- [ ] Nenhum teste usando banco `k3g_noc` de produção

## Segurança / Config

- [ ] `.env` não commitado
- [ ] JWT Smart API não exposto em logs
- [ ] `AUTO_CREATE_INCIDENT=false` (padrão)
- [ ] `PROACTIVE_AUTO_CREATE_INCIDENT=false` (padrão)

## Multi-Tenant (MVP 4.4)

- [ ] Migration `016` aplicada (`tenants`, `network_domains` existem)
- [ ] Seed tenants: `default`, `demo-dwdm`, `demo-ipmpls`, `demo-gpon`
- [ ] `GET /api/v1/tenants` lista tenants
- [ ] Header `X-Tenant` em requests do dashboard
- [ ] Incidentes isolados entre tenants (teste manual ou `test_tenant_isolation.py`)
- [ ] Seletor de tenant visível na sidebar

```bash
curl http://localhost:8000/api/v1/tenants
curl http://localhost:8000/api/v1/incidents -H "X-Tenant: default"
curl http://localhost:8000/api/v1/incidents -H "X-Tenant: demo-dwdm"
```

## Assistente Autônomo (MVP 5.0)

- [ ] Migration `018` aplicada
- [ ] `autonomous-assistant-worker` em execução
- [ ] P1 recente gera análise em `autonomous_analyses`
- [ ] Dashboard `/assistant` acessível

## Daily NOC Briefing (MVP 5.1)

- [ ] Migration `019` aplicada (`daily_briefings` existe)
- [ ] `daily-briefing-worker` em execução
- [ ] `POST /api/v1/briefings/generate` gera briefing para tenant
- [ ] Dashboard `/briefings` — histórico e detalhe
- [ ] Envio `daily_summary` via integrações (Telegram/Email/WhatsApp/Webhook)
- [ ] Auditoria `briefing_generated` / `briefing_sent` em `audit_logs`

```bash
curl -X POST http://localhost:8000/api/v1/briefings/generate \
  -H "X-Tenant: default" -H "Content-Type: application/json" -d '{"send":false}'
curl http://localhost:8000/api/v1/briefings -H "X-Tenant: default"
```
- [ ] Painel Hermes visível em detalhe de incidente
- [ ] Análises contêm evidências e confiança

```bash
curl http://localhost:8000/api/v1/assistant/analyses -H "X-Tenant: default"
```

## Integrações Externas (MVP 4.5)

- [ ] Migration `017` aplicada
- [ ] `integration-delivery-worker` em execução
- [ ] `GET /api/v1/integrations` lista endpoints do tenant
- [ ] Dashboard `/integrations` acessível
- [ ] Teste de webhook/Telegram via `POST .../test`
- [ ] Eventos em `integration_events` com status `sent` ou retry

```bash
curl http://localhost:8000/api/v1/integrations -H "X-Tenant: default"
curl http://localhost:8000/api/v1/integrations/events -H "X-Tenant: default"
```

## Internacionalização (MVP 4.6)

- [ ] Migration `015` aplicada (`user_preferences` existe)
- [ ] `GET/PATCH /api/v1/preferences` respondendo
- [ ] Seletor PT/EN/ES visível na sidebar e login
- [ ] Troca de idioma sem reload da página
- [ ] Preferência persiste após refresh (`X-User: noc`)
- [ ] Testes i18n passando (`test_user_preferences`, `test_preferences_api`, `test_prompts_i18n`)

```bash
curl http://localhost:8000/api/v1/preferences -H "X-User: noc"
curl -X PATCH http://localhost:8000/api/v1/preferences \
  -H "X-User: noc" -H "Content-Type: application/json" \
  -d '{"language":"es-ES"}'
```

## Operação NOC

- [ ] Dashboard acessível (porta 5173)
- [ ] Auto-refresh operacional
- [ ] Topologia seedada (`make seed-topology`)
- [ ] Regras de correlação seedadas (`make seed-correlation-rules`)
- [ ] War Room `/war-room` — fullscreen, refresh 15s, topologia MNS→BVA
- [ ] Executive Dashboard `/executive` — MTTA/MTTR/MTBF, export CSV/PDF
- [ ] Views materializadas refresh (`v_war_room_status`, `v_executive_metrics`)

```bash
curl http://localhost:8000/api/v1/war-room
curl "http://localhost:8000/api/v1/executive/overview?period=7d"
curl "http://localhost:8000/api/v1/executive/export/csv?period=7d"
```

## Phase 5.0.6 — Audit Center & Smart API Collectors

- [ ] Migration `036` aplicada (`make migrate`)
- [ ] `GET /api/v1/audit/overview` retorna métricas 24h
- [ ] `GET /api/v1/audit/collector-health` mostra jobs e atrasos
- [ ] Dashboard `/audit` carrega eventos reais
- [ ] Dashboard `/integrations` aba Smart API — CRUD + test connection
- [ ] Tokens nunca em claro na API (`[REDACTED]`)
- [ ] Collector registra `collector_run_late` quando atrasado

```bash
curl http://localhost:8000/api/v1/audit/events -H "X-Tenant: default"
curl http://localhost:8000/api/v1/integrations/smartapi -H "X-Tenant: default"
```

## Phase 5.1.5 — Operational Learning Engine

- [ ] Migration `028` aplicada
- [ ] `GET/POST/PATCH /api/v1/learning` respondendo
- [ ] `POST /api/v1/learning/rebuild-patterns` agrega patterns
- [ ] Dashboard `/learning` acessível
- [ ] Draft criado ao resolver/fechar incidente
- [ ] Hermes context inclui operational_learning
- [ ] Auditoria `learning_record_created` em `audit_logs`

```bash
curl http://localhost:8000/api/v1/learning -H "X-Tenant: default"
curl http://localhost:8000/api/v1/learning/summary -H "X-Tenant: default"
curl -X POST http://localhost:8000/api/v1/learning/rebuild-patterns \
  -H "X-Tenant: default" -H "X-Role: operator"
```

## Pós-deploy

```bash
curl http://localhost:8000/api/v1/system/health | jq .
docker compose logs correlation-worker --tail 20
make health
```
