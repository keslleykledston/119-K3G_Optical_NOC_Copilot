# Phase 0.5 — Architecture Freeze & Smart API Discovery

**Status:** In Progress  
**Owner:** CTO / Architect  
**Approval Gate:** PRODUCT_MANAGER, ARCHITECT, NOC_ANALYST, OPTICAL_ENGINEER  
**Target:** All docs approved before Phase 1 implementation starts

---

## Objetivo

Validação completa da Smart API Padtec antes do início do desenvolvimento. Fase 0.5 congela a arquitetura e produz artefatos de descoberta que guiam Phase 1.

**Bloqueadores de Implementação:**
- Nenhuma implementação de collector, banco ou frontend sai do zero até que TODOS os 8 documentos estejam aprovados pelos 4 stakeholders nomeados.

---

## 8 Issues Obrigatórias

### 1️⃣ Capturar payloads reais da Smart API
**Objetivo:** Extrair exemplos reais da API Padtec para análise de contrato de dados.

**Deliverables:**
- JSON de exemplo (GET /api/devices)
- JSON de exemplo (GET /api/incidents)
- JSON de exemplo (GET /api/events)
- Anotações sobre rate limits, auth, pagination

**Critério de Aceite:**
- Payloads capturados em staging Padtec
- Documentados em `examples/smartapi/`
- Validado contra Padtec API docs

**Assignee:** SMARTAPI_ENGINEER (especialista em integração)

---

### 2️⃣ Criar SMARTAPI_DATA_MODEL.md
**Objetivo:** Especificar o contrato de dados que a aplicação espera receber da Smart API.

**Deliverables:**
- OpenAPI schema (ou JSONSchema) das entidades principais:
  - Device (UUID, model, status, location, config)
  - Incident (id, severity, device_id, timestamp, description)
  - Event (id, type, device_id, timestamp, metadata)
- Mapeamento Padtec → modelo interno
- Restrições de tipo, tamanho, validação

**Critério de Aceite:**
- Validável contra payloads reais (Task 1)
- Aprovado por ARCHITECT + SMARTAPI_ENGINEER
- Pronto para geração de SDK/DTOs

**Assignee:** ARCHITECT + SMARTAPI_ENGINEER

---

### 3️⃣ Criar INCIDENT_MODEL.md
**Objetivo:** Especificar como a aplicação modela e processa incidentes.

**Deliverables:**
- Definição de Incident (fields, constraints)
- Estados e transições (new → acknowledged → resolved)
- Relacionamentos com Device, Event, RCA
- Enrichment fields (predicted_cause, ml_score)

**Critério de Aceite:**
- Cobrir 100% dos estados operacionais (NOC_ANALYST validar)
- Alinhado com SLA model (runbook mappings)
- Pronto para schema de banco

**Assignee:** NOC_ANALYST (lead) + SMARTAPI_ENGINEER + ARCHITECT

---

### 4️⃣ Criar SEVERITY_MAPPING.md
**Objetivo:** Mapear severidades Padtec → severidades internas + ações de alerta.

**Deliverables:**
- Tabela: Padtec severity → Internal (Critical/High/Medium/Low)
- Thresholds de alerta por severidade
- Escalation paths (e.g., High → notify engineer, Critical → page oncall)
- Exemplo: "Padtec 'ALARM' = Critical, page within 5 min"

**Critério de Aceite:**
- Alinhado com NOC runbooks + SLA
- Validado por NOC_ANALYST + OPTICAL_ENGINEER
- Implementável em Alerting rules

**Assignee:** NOC_ANALYST + OPTICAL_ENGINEER

---

### 5️⃣ Criar MEMORY_TEMPLATES
**Objetivo:** Especificar estrutura de "memory" que sistema usa para correlação e RCA.

**Deliverables:**
- Template de Event memory (timestamp, device_id, event_type, metadata)
- Template de Incident memory (id, severity, devices_affected, events)
- Template de Correlation entry (event_ids, confidence, rule_name)
- Exemplo de enrichment (e.g., "3 optical errors on device X in 5 min = likely fiber break")

**Critério de Aceite:**
- Suficiente para alimentar CORRELATION_CATALOG
- Pronto para migration scripts
- Validado por ARCHITECT + OBSERV_ENGINEER

**Assignee:** ARCHITECT + OBSERV_ENGINEER

---

### 6️⃣ Criar CORRELATION_CATALOG.md
**Objetivo:** Documentar regras de correlação que ligam eventos a incidentes.

**Deliverables:**
- Tabela de 20+ regras de exemplo (pode ser template para expandir):
  - Rule: "3+ OPTICAL_POWER_LOSS events on same device → predict fiber break"
  - Rule: "TEMPERATURE_ALARM + POWER_REDUCED → thermal throttle suspected"
  - Fields: rule_id, antecedents (event patterns), consequent (incident prediction), confidence
- Algoritmo de dedução (score calculation)
- Fallback behavior (when confidence < threshold)

**Critério de Aceite:**
- Cobrindo 80% dos padrões operacionais (NOC_ANALYST validar)
- Executável em CORRELATION_ENGINE (pseudocódigo)
- Rastreável até logs de incidentes reais

**Assignee:** OBSERV_ENGINEER (lead) + NOC_ANALYST

---

### 7️⃣ Criar EVENT_LIFECYCLE.md
**Objetivo:** Documentar estados e transições de um evento desde ingeste até resolução.

**Deliverables:**
- State machine: INGESTED → PROCESSED → CORRELATED → ARCHIVED
- Timestamps em cada estado (for SLI definition)
- TTL / retention rules (e.g., "retain 90 days, then archive")
- Relacionamento com Incident (quando evento ativa incidente)

**Critério de Aceite:**
- Pronto para implementação de state machine
- Alinhado com observability SLIs
- Documentado com exemplos (normal event, anomaly event)

**Assignee:** ARCHITECT + OBSERV_ENGINEER

---

### 8️⃣ Criar RCA_LIFECYCLE.md
**Objetivo:** Documentar ciclo de vida de Root Cause Analysis (RCA) de incidente.

**Deliverables:**
- Estados: INITIATED → INVESTIGATING → ML_SCORING → HUMAN_REVIEW → RESOLVED
- Workflow: Who investigates, when ML scores, when escalate to human
- Enrichment data (device telemetry, event timeline, correlation score)
- Output: RCA record with root_cause, confidence, remediation_steps
- Handoff para Knowledge Base (tutorial update)

**Critério de Aceite:**
- Claro para time NOC entender fluxo
- Integrado com Incident model (Task 3)
- Pronto para runbook automation

**Assignee:** NOC_ANALYST (lead) + ARCHITECT

---

## Critério de Aceite Global (Architecture Freeze)

✅ Todas 8 issues em `done`  
✅ Documentos aprovados por:
  - PRODUCT_MANAGER (alignment com roadmap)
  - ARCHITECT (technical soundness)
  - NOC_ANALYST (operational feasibility)
  - OPTICAL_ENGINEER (device reality check)

✅ Sem PRs mergeadas de collector/DB/frontend até este gate passar

---

## Próximos Passos

1. **Agora:** Triage & atribuir cada task
2. **Semana 1:** Issues 1–2 (payload capture + data model)
3. **Semana 2:** Issues 3–5 (incident, severity, memory)
4. **Semana 3:** Issues 6–8 (correlation, event, RCA)
5. **Semana 4:** Approvals + Architecture Freeze
6. **Semana 5:** Phase 1 kickoff (implementation)

---

## Links Relacionados

- [RACI_MATRIX.md](./RACI_MATRIX.md) — ownership clarity
- [BOARDS.md](./BOARDS.md) — board definitions
- [ROADMAP.md](./ROADMAP.md) — Phase 1–4 timeline
