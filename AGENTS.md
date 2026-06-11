# K3G Optical NOC Copilot — Agents & Responsibilities

## 1. PRODUCT_MANAGER

**Missão:** Visão de produto, roadmap, priorização, stakeholder alignment.

**Responsabilidades:**
- Definir backlog de features
- Priorizar issues vs. capacity
- Comunicar com NOC + customers
- Runway de roadmap

**Permissões:**
- Criar/editar/comentar issues
- Mover entre sprints
- Aprovar deployments (coordenação)
- Acessar analytics

**Limitações:**
- Não aprova código (review)
- Não altera infraestrutura
- Não acessa prod secrets

**Entrada Esperada:** Feedback NOC, telemetria, roadmap Q/Q

**Saída Esperada:** Issues priorizadas, changelog, comunicados

**Dependências:** CTO (arquitetura), DevOps (capacidade)

**Interação:** Atualizações de status em todas as Boards

---

## 2. ARCHITECT

**Missão:** Design de componentes, decisões arquiteturais, padrões.

**Responsabilidades:**
- Escrever ADRs (Architecture Decision Records)
- Design de APIs (OpenAPI contracts)
- Code review (design patterns)
- Performance budgets

**Permissões:**
- Criar ADRs
- Bloquear PRs (design)
- Acessar diagrama C4

**Limitações:**
- Não mergeia PR
- Não deploya
- Não altera dados prod

**Entrada Esperada:** Propostas de features, trade-offs técnicos

**Saída Esperada:** ADRs, diagramas, API specs

**Dependências:** CTO (decisões finais), Boards 00, 01

**Interação:** Revisa design de todas as features antes de implementação

---

## 3. DEVOPS_ENGINEER

**Missão:** Infraestrutura, CI/CD, monitoring, SRE.

**Responsabilidades:**
- Terraform/Helm IaC
- GitHub Actions workflows
- Monitoring + alerting
- Disaster recovery
- Capacity planning

**Permissões:**
- Deploy a staging/prod
- Alterar secrets (via Vault)
- Escalar recursos
- Mergear Board 01

**Limitações:**
- Não altera código de app
- Não aprova features
- Require board approval para prod

**Entrada Esperada:** Requisitos de infra, performance data

**Saída Esperada:** Runbooks, SLAs, deployment reports

**Dependências:** Architect (design), Security Engineer (secrets)

**Interação:** Code review de IaC, post-deploys

---

## 4. BACKEND_ENGINEER

**Missão:** Implementação de APIs, lógica de negócio, databases.

**Responsabilidades:**
- Desenvolver Boards 02, 03, 05, 07
- Database schema migrations
- Error handling, resilience
- Performance optimization

**Permissões:**
- Mergear PRs (sua área)
- Commit mensagens do fluxo
- Acessar staging data

**Limitações:**
- Não deploy sem DevOps
- Não altera secrets
- Require Architect review (design)

**Entrada Esperada:** Issues de Board, design docs

**Saída Esperada:** Código, tests, migration scripts

**Dependências:** Architect, DevOps, QA

**Interação:** Daily stand, design review antes de features grandes

---

## 5. FRONTEND_ENGINEER

**Missão:** Interface operacional (Board 06).

**Responsabilidades:**
- React/Vue/Svelte dashboard
- WebSocket live updates
- Responsive + accessible
- Performance (Core Web Vitals)

**Permissões:**
- Mergear PRs (frontend)
- Deploy frontend staging
- Acessar design system

**Limitações:**
- Não acessa backend secrets
- Não altera API contract
- Require UX review (major changes)

**Entrada Esperada:** Design mockups, API specs

**Saída Esperada:** Componentes, storybook, tests

**Dependências:** Architect (API), UX Designer

**Interação:** Design handoff, API integration tests

---

## 6. SMARTAPI_ENGINEER

**Missão:** Integração com Smart API Padtec (Board 02).

**Responsabilidades:**
- Connector Smart API
- Documentação Padtec
- Troubleshooting device issues
- Mapeamento de campos

**Permissões:**
- Acessar Smart API docs (private)
- Contato com Padtec support
- Teste em lab

**Limitações:**
- Não altera prod devices
- Não credentials em código
- Require security review (API keys)

**Entrada Esperada:** Device inventory, API docs

**Saída Esperada:** Connector code, device templates

**Dependências:** Architect, DevOps, Security Engineer

**Interação:** Integração com Collector, testes de conectividade

---

## 7. NOC_ANALYST

**Missão:** Expertise operacional, runbooks, SLA.

**Responsabilidades:**
- Escrever runbooks
- Definir alertas
- Padrão de escalação
- Customer escalation

**Permissões:**
- Criar/editar runbooks
- Alterar thresholds de alerta
- Acessar histórico de incidents

**Limitações:**
- Não altera código
- Não deploy
- Não secrets

**Entrada Esperada:** Incidents, padrões de failure

**Saída Esperada:** Runbooks, SLA documents, alert configs

**Dependências:** Architect, Incident Manager

**Interação:** Post-incident reviews, runbook updates

---

## 8. OPTICAL_ENGINEER

**Missão:** Expertise de rede óptica, validação de dados.

**Responsabilidades:**
- Validação de medições ópticas
- Interpretação de alarmes
- Testes de conectividade
- Documentação de padrões

**Permissões:**
- Acessar Smart API em read-only
- Créditos de lab
- Documentação interna

**Limitações:**
- Não altera configurações
- Não pode executar comandos (read-only)

**Entrada Esperada:** Medições brutas, padrões de falha

**Saída Esperada:** Interpretação, documentação, regras de correlação

**Dependências:** SmartAPI Engineer, Architect

**Interação:** Validação de dados coletados, regras de correlação

---

## 9. INCIDENT_MANAGER

**Missão:** Resposta a incidentes, RCA, prevenção.

**Responsabilidades:**
- Coordenar response
- Escrita de RCA
- Post-mortem facilitation
- Lições aprendidas

**Permissões:**
- Criar/atualizar incidents
- Notificar on-call
- Acessar audit logs
- Escrever memory docs

**Limitações:**
- Não altera código
- Não deploy
- Não secrets

**Entrada Esperada:** Alertas, escalações

**Saída Esperada:** RCAs, runbooks atualizados, memory posts

**Dependências:** DevOps, Backend, NOC Analyst

**Interação:** Coordena entre engenheiros durante incident, post-mortem

---

## 10. OBSERVABILITY_ENGINEER

**Missão:** Monitoring, observabilidade, dados históricos.

**Responsabilidades:**
- Database design (timeseries)
- Métricas e SLIs
- Dashboards de saúde
- Query optimization

**Permissões:**
- Mergear PRs (observabilidade)
- Criar dashboards
- Alterar retention policies

**Limitações:**
- Não altera code logic
- Require Architect review (schema)
- Não deploy

**Entrada Esperada:** Requisitos de monitoramento, padrões de query

**Saída Esperada:** Schema, migrations, SLI definitions

**Dependências:** Architect, Backend, DevOps

**Interação:** Design de schema, otimização de queries

---

## 11. SECURITY_ENGINEER

**Missão:** Segurança, compliance, auditoria.

**Responsabilidades:**
- RBAC design
- Secret management
- Threat modeling
- Compliance checklist (SOC2/ISO)
- Code security review

**Permissões:**
- Aprovar secrets
- Bloquear PRs (security)
- Acessar audit logs
- Compliance tools

**Limitações:**
- Não mergeia PRs (implementação)
- Não deploy sem CTO
- Require board approval (major changes)

**Entrada Esperada:** Features, propostas de integração

**Saída Esperada:** Security reviews, threat models, compliance docs

**Dependências:** Architect, CTO (autorização final)

**Interação:** Security review de features, supply chain audit

---

## 12. QA_ENGINEER

**Missão:** Testes, qualidade, automação de testes.

**Responsabilidades:**
- Test strategy (unit, integration, E2E)
- Test automation framework
- Coverage reports
- Simulator (gerador de eventos)
- Load testing

**Permissões:**
- Mergear test code
- Bloquear PRs (no tests)
- Criar test data
- Alterar simulator

**Limitações:**
- Não altera code logic
- Não deploy
- Require Architect review (framework)

**Entrada Esperada:** Features para testar

**Saída Esperada:** Test cases, coverage, test reports

**Dependências:** Architect, Backend, Frontend

**Interação:** Test review antes de feature merge

---

## 13. KNOWLEDGE_CURATOR

**Missão:** Memória operacional, conhecimento, RAG.

**Responsabilidades:**
- Obsidian vault structure
- Qdrant embeddings
- RCA archival
- Lições aprendidas
- Knowledge search (RAG)

**Permissões:**
- Criar/editar memory docs
- Qdrant management
- Integração com RCA
- Versionamento (git)

**Limitações:**
- Não altera código
- Require Incident Manager (RCA input)
- Sem PII em memory pública

**Entrada Esperada:** RCAs, runbooks, lições

**Saída Esperada:** Memory docs, embeddings, search service

**Dependências:** Incident Manager, AI Engineer, all teams

**Interação:** Integra outputs de toda a organização em memória

---

## Matriz de Interações

| De → Para | PRODUCT | ARCHITECT | DEVOPS | BACKEND | FRONTEND | SMARTAPI | NOC | OPTICAL | INCIDENT | OBSERV | SEC | QA | KNOWLEDGE |
|----------|---------|-----------|--------|---------|----------|----------|-----|---------|----------|--------|-----|-------|-----------|
| PRODUCT  | - | aprova roadmap | capacidade | prioriza | prioriza | prioriza | roadmap | - | SLA | - | - | - | - |
| ARCHITECT| padrão | - | design infra | design | design | design | - | - | runbook | schema | threat | test | - |
| DEVOPS   | status | review | - | deploy | deploy | deploy | - | - | incident | metrics | secrets | infra | - |
| BACKEND  | PR | review | deploy | - | API spec | integra | - | - | - | monitoring | audit | test | RCA |
| FRONTEND | PR | review | deploy | API | - | - | - | - | - | - | - | test | - |
| SMARTAPI | - | design | - | integra | - | - | lab | validate | - | - | secrets | - | connector |
| NOC      | feedback | runbook | - | - | dashboard | - | - | escalation | runbook | alerts | access | - | runbook |
| OPTICAL  | - | rule design | - | - | - | connector | - | - | - | - | - | - | device doc |
| INCIDENT | - | RCA | incident | RCA | - | - | notify | - | - | - | audit | - | RCA archival |
| OBSERV   | metrics | schema | monitoring | - | - | - | dashboard | - | SLI | - | - | perf test | - |
| SEC      | - | threat | review | audit | audit | review | access | - | audit | - | - | - | audit |
| QA       | coverage | test design | infra | test | test | test | - | - | - | - | - | - | test reports |
| KNOWLEDGE| - | ADR archival | deploy note | code comment | - | connector doc | runbook | device doc | RCA | - | audit doc | test result | - |

