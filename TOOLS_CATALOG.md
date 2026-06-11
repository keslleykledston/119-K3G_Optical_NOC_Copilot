# K3G Optical NOC Copilot — Tools Catalog

Catálogo de ferramentas planejadas. Especificação SEM implementação.

---

## Smart API Tools

### tool_smartapi_connector
**Nome:** Smart API Connector  
**Objetivo:** Conectar com Padtec Smart API, coletar alarmes/inventário/medições  
**Entrada:** Smart API host, credenciais (via Vault), device list  
**Saída:** JSON normalizado (alarme, medição, evento)  
**Critério de Uso:** Executa a cada 30s (poling) ou webhook (event-driven)  
**Owner:** SmartAPI Engineer  

### tool_smartapi_validator
**Nome:** Field Validator  
**Objetivo:** Validar campos brutos de Smart API contra schema esperado  
**Entrada:** JSON bruto do Smart API  
**Saída:** Validated struct ou erro com campo inválido  
**Critério de Uso:** Pipeline de ingestão, antes de storage  
**Owner:** SmartAPI Engineer + Optical Engineer  

### tool_device_mapper
**Nome:** Device Mapper  
**Objetivo:** Mapear device ID Padtec → ID interno, geolocalização, metadata  
**Entrada:** Device ID Padtec  
**Saída:** Device record (ID interno, location, type, owner, SLA)  
**Critério de Uso:** On-demand lookup, cache 1h  
**Owner:** SmartAPI Engineer + Optical Engineer  

---

## Incident & Correlation Tools

### tool_correlation_engine
**Nome:** Event Correlator  
**Objetivo:** Correlacionar eventos brutos em incidentes  
**Entrada:** Evento (timestamp, device, tipo, severidade)  
**Saída:** Grupo de incidentes ou update a incidente existente  
**Critério de Uso:** Executa a cada 5s sobre evento queue  
**Owner:** Backend Engineer (Correlation board)  

### tool_incident_scorer
**Nome:** Incident Severity Scorer  
**Objetivo:** Calcular severidade agregada de incidente  
**Entrada:** Incidente (eventos agrupados)  
**Saída:** Score (1-5), SLA response time  
**Critério de Uso:** Após correlação, antes de notificação  
**Owner:** Backend Engineer + NOC Analyst  

### tool_suppress_duplicates
**Nome:** Suppression Rules Engine  
**Objetivo:** Suprimir eventos duplicados ou falsos positivos  
**Entrada:** Regra (condição), evento  
**Saída:** Suprimido? (sim/não)  
**Critério de Uso:** Antes de correlação  
**Owner:** NOC Analyst  

### tool_escalation_router
**Nome:** Escalation Router  
**Objetivo:** Rotear incidente para on-call correto  
**Entrada:** Incidente (severidade, componente, owner)  
**Saída:** on-call ID, canal (Slack, PagerDuty)  
**Critério de Uso:** Após incidente gerado, antes de notificação  
**Owner:** Incident Manager + DevOps  

---

## Audit & Compliance Tools

### tool_audit_logger
**Nome:** Audit Log Writer  
**Objetivo:** Registrar ação em log imutável, assinado  
**Entrada:** Ação (quem, o quê, quando, por quê)  
**Saída:** Log entry (hash chain, timestamp)  
**Critério de Uso:** Toda mutação em dados/config  
**Owner:** Security Engineer  

### tool_rbac_checker
**Nome:** RBAC Authorizer  
**Objetivo:** Verificar se usuário tem permissão para ação  
**Entrada:** User, action, resource  
**Saída:** Permitido? + razão (se negado)  
**Critério de Uso:** Before REST API handler, before CLI command  
**Owner:** Security Engineer + Backend  

### tool_secret_manager
**Nome:** Secret Rotator  
**Objetivo:** Rotacionar secrets (DB creds, API keys)  
**Entrada:** Secret type, rotation frequency  
**Saída:** Nova secret gerada, old revoked  
**Critério de Uso:** Automático (daily/weekly), manual on-demand  
**Owner:** Security Engineer + DevOps  

---

## Memory & Knowledge Tools

### tool_rca_archiver
**Nome:** RCA Archiver  
**Objetivo:** Armazenar RCA em Obsidian, indexar em Qdrant  
**Entrada:** RCA (título, incidente ID, contexto, lições)  
**Saída:** Archive link, embedding (Qdrant), backlink em related  
**Critério de Uso:** 24h após incident closure  
**Owner:** Knowledge Curator + Incident Manager  

### tool_memory_search
**Nome:** Memory Search (RAG)  
**Objetivo:** Buscar similar RCAs/runbooks via semantic search  
**Entrada:** Query (natural language)  
**Saída:** Ranked results (RCA, runbook, decision)  
**Critério de Uso:** On-demand durante incident response  
**Owner:** Knowledge Curator  

### tool_runbook_renderer
**Nome:** Runbook Renderer  
**Objetivo:** Renderizar runbook com contexto injetado (device, alerta)  
**Entrada:** Runbook template, context (device, error)  
**Saída:** HTML/Markdown com valores preenchidos  
**Critério de Uso:** On-demand durante incident  
**Owner:** Knowledge Curator + NOC  

### tool_decision_tracker
**Nome:** ADR Tracker  
**Objetivo:** Registrar e rever decisões arquiteturais  
**Entrada:** ADR (status, data, author, rationale)  
**Saída:** ADR versionada, notificação de revisão  
**Critério de Uso:** Trimestral review  
**Owner:** Knowledge Curator + Architect  

---

## LLM & Analysis Tools

### tool_rca_generator
**Nome:** RCA Generator (LLM-backed)  
**Objetivo:** Gerar RCA automática com LLM local (Hermes/Qwen)  
**Entrada:** Incidente (eventos, runbook, histórico)  
**Saída:** RCA draft (causa raiz, timeline, prevenção)  
**Critério de Uso:** 30s após incident closure, opcional (usuário pode rejeitar)  
**Owner:** AI Engineer  
**Limitation:** Não deve alterar produção, não deve fazer promises sem evidência  

### tool_anomaly_detector
**Nome:** Anomaly Detector  
**Objetivo:** Detectar padrão anômalo em métricas  
**Entrada:** Métrica (séries temporais)  
**Saída:** Anomalia? (sim/não, confiança %)  
**Critério de Uso:** Contínuo (sliding window)  
**Owner:** Observability Engineer + AI Engineer  

### tool_context_injector
**Nome:** Context Injector (for LLM)  
**Objetivo:** Buscar contexto relevante para RCA (memória, runbooks, correlação)  
**Entrada:** Incidente ID  
**Saída:** Contexto estruturado (causa provável, histórico similar, runbook)  
**Critério de Uso:** Antes de RCA generator  
**Owner:** AI Engineer + Knowledge Curator  

---

## Observability Tools

### tool_metric_aggregator
**Nome:** Metric Aggregator  
**Objetivo:** Agregar métricas (sum, avg, p99) por período  
**Entrada:** Métrica, período, granularidade  
**Saída:** Série temporal agregada  
**Critério de Uso:** Dashboard, SLA computation  
**Owner:** Observability Engineer  

### tool_sli_calculator
**Nome:** SLI Calculator  
**Objetivo:** Calcular SLI (uptime %, error rate %, latency p99)  
**Entrada:** Período, definição de SLI  
**Saída:** SLI % vs. SLO  
**Critério de Uso:** Hourly, daily, monthly  
**Owner:** Observability Engineer + DevOps  

### tool_dashboard_renderer
**Nome:** Dashboard Renderer (Frontend)  
**Objetivo:** Renderizar dashboard operacional com live data  
**Entrada:** Dashboard config (layout, queries)  
**Saída:** HTML/React component com WebSocket  
**Critério de Uso:** Frontend, on-demand  
**Owner:** Frontend Engineer + Observability  

---

## Testing & QA Tools

### tool_simulator
**Nome:** Event Simulator  
**Objetivo:** Gerar eventos fictícios para teste  
**Entrada:** Padrão (número eventos, delay, tipo, severity)  
**Saída:** Eventos injetados em queue de teste  
**Critério de Uso:** Test suite, chaos engineering  
**Owner:** QA Engineer  

### tool_load_tester
**Nome:** Load Tester  
**Objetivo:** Simular carga N qps  
**Entrada:** Padrão de carga (ramp, plateau, spike)  
**Saída:** Latência, erro rate, throughput  
**Critério de Uso:** Pre-deploy, capacity planning  
**Owner:** QA Engineer + Observability  

### tool_chaos_injector
**Nome:** Chaos Injector  
**Objetivo:** Injetar falhas controladas (latência, error, network partition)  
**Entrada:** Componente, tipo de falha, duração  
**Saída:** Simulação de falha, observar resilience  
**Critério de Uso:** Teste de recovery, runbook validation  
**Owner:** QA Engineer + DevOps  

---

## Integration Tools

### tool_webhook_dispatcher
**Nome:** Webhook Dispatcher  
**Objetivo:** Disparar webhooks outbound (Slack, PagerDuty, customer)  
**Entrada:** Evento (tipo, payload)  
**Saída:** Webhook delivery (status, retry count)  
**Critério de Uso:** Após incidente gerado, com rate limiting  
**Owner:** Backend Engineer + Integrations  

### tool_slack_formatter
**Nome:** Slack Message Formatter  
**Objetivo:** Formatar incidente/alerta para Slack  
**Entrada:** Incidente (device, severity, runbook)  
**Saída:** Rich message (blocks, buttons, links)  
**Critério de Uso:** Antes de webhook dispatch  
**Owner:** Backend Engineer + NOC  

### tool_pagerduty_escalator
**Nome:** PagerDuty Escalator  
**Objetivo:** Criar incident em PagerDuty com escalação  
**Entrada:** Incidente (severidade, owner, runbook link)  
**Saída:** PagerDuty incident ID, on-call notificado  
**Critério de Uso:** Severidade > média  
**Owner:** Incident Manager + Integration  

---

## Deployment & Infra Tools

### tool_helm_deployer
**Nome:** Helm Deployer  
**Objetivo:** Deploy Helm charts em staging/prod  
**Entrada:** Chart, values, namespace, version tag  
**Saída:** Deployment result (success/fail), health check  
**Critério de Uso:** CI/CD pipeline, manual rollback  
**Owner:** DevOps Engineer  

### tool_database_migrator
**Nome:** Database Migrator  
**Objetivo:** Executar migrations SQL com rollback  
**Entrada:** Migration file, target version  
**Saída:** Success/rollback, changelog update  
**Critério de Uso:** Pre-deploy, with backup  
**Owner:** Backend Engineer + DevOps  

### tool_secret_injector
**Nome:** Secret Injector  
**Objetivo:** Injetar secrets de Vault em Helm/env  
**Entrada:** Secret path, destination  
**Saída:** Secret mounted, audit logged  
**Critério de Uso:** Deploy pipeline  
**Owner:** DevOps + Security Engineer  

---

## Summary: Tool Dependencies

```
[Smart API] → [Validation] → [Correlation] → [Incident] → [Escalation] → [Notification]
                                                           ↓
                                               [RCA Gen] → [Memory] ← [Runbook Search]
                                               
[Metrics] → [SLI Calc] → [Dashboard]
          → [Anomaly Detect]

[Tests] ← [Simulator] ← [Chaos]
       ← [Load Test]

[Audit] → [RBAC] → [Secret Mgmt]
```

---

## Tool Approval Checklist

Antes de implementar uma tool:

- [ ] Entrada/saída bem definida
- [ ] Critério de uso claro (quando chamar?)
- [ ] Owner nomeado
- [ ] Erro handling definido
- [ ] Timeout defined
- [ ] Rate limiting (se applicable)
- [ ] Logging/audit (se aplicável)
- [ ] Test strategy (unit + integration)
- [ ] Rollback path (se stateful)

