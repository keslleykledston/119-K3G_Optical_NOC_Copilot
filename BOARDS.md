# K3G Optical NOC Copilot — Boards

## Board 00: Architecture & Documentation

**Objetivo:** Definir arquitetura do sistema, padrões, e documentação estratégica.

**Entregáveis:**
- ARCHITECTURE.md (diagrama C4, componentes, interfaces)
- ADR templates (Architecture Decision Records)
- API contracts (OpenAPI/Async specs)
- Security threat model
- Performance budgets

**Critérios de Aceite:**
- Arquitetura suporta Fase 1-3
- Todos os componentes documentados
- Padrões de erro bem definidos
- Trade-offs justificados

**Dependências:** Nenhuma (start)

**Owner:** Architect

---

## Board 01: Foundation

**Objetivo:** Setup de infraestrutura base, tooling, CI/CD.

**Entregáveis:**
- Git repository estruturado
- CI/CD pipeline (GitHub Actions / GitLab CI)
- Docker multi-stage builds
- Terraform/Helm IaC
- Secret management (Vault ou equiv)
- Code quality gates (SonarQube, linting)

**Critérios de Aceite:**
- Qualquer feature pode ser testada localmente
- Pipeline passa 100% antes de merge
- Secrets nunca aparecem em logs
- Build determinístico

**Dependências:** Board 00 (arquitetura)

**Owner:** DevOps Engineer

---

## Board 02: Smart API Collector

**Objetivo:** Implementar coletor de dados da Smart API Padtec (alarmes, inventário, medições).

**Entregáveis:**
- Connector para Smart API (HTTP client + auth)
- Collector service (poling/webhook)
- Data normalization (formato interno)
- Retry + backoff logic
- Circuit breaker para Smart API falha

**Critérios de Aceite:**
- Coleta 100% dos campos mapeados
- Coleta 50+ dispositivos sem timeout
- Falha em Smart API não mata collector
- Latência <30s do evento até storage

**Dependências:** Board 00, 01

**Owner:** SmartAPI Engineer

---

## Board 03: Database & History

**Objetivo:** Armazenar histórico de dados com query eficiente.

**Entregáveis:**
- Schema histórico (timeseries + events)
- Indexação (timestamp, device, alarm-type)
- Retention policy (30d hot, 365d cold)
- Migrations framework
- Backup/restore procedures
- Query templates (agregações comuns)

**Critérios de Aceite:**
- Armazena 1M eventos/dia
- Query de 30 dias <2s
- Backup automático diário
- Recovery point <1h

**Dependências:** Board 01, 02

**Owner:** Observability Engineer

---

## Board 04: Security & Audit

**Objetivo:** Auditoria, autenticação, autorização, criptografia.

**Entregáveis:**
- Audit log (imutável, assinado)
- RBAC (papéis, permissões)
- Credenciais zero em código
- TLS/mTLS entre serviços
- Secret rotation policy
- Compliance checklist (SOC2/ISO27001)

**Critérios de Aceite:**
- 100% das ações auditadas
- Nenhuma credencial em repositório
- RBAC testate
- Secrets rotacionam automaticamente

**Dependências:** Board 01, 00

**Owner:** Security Engineer

---

## Board 05: Correlation Engine

**Objetivo:** Correlacionar eventos para gerar incidentes.

**Entregáveis:**
- Event correlation rules (DSL ou engine)
- Incident grouping algorithm
- Severity scoring
- Suppression rules (duplicates)
- Threshold management
- Webhook output (incidentes)

**Critérios de Aceite:**
- Correlação <5s
- 80%+ precisão (true positive rate)
- Falsos positivos <5%
- Regras versionadas + testáveis

**Dependências:** Board 01, 03

**Owner:** Architect / Backend Engineer

---

## Board 06: Dashboard Frontend

**Objetivo:** Interface operacional para NOC.

**Entregáveis:**
- Live event stream (WebSocket)
- Device map (geolocalizado)
- Incident board (gerenciamento)
- Alarm timeline (histórico)
- Search (por device, tipo, período)
- Dark mode (NOC-friendly)

**Critérios de Aceite:**
- Carrega em <2s
- Atualiza em <1s (WebSocket)
- Mobile responsivo
- Acessibilidade (WCAG AA)

**Dependências:** Board 01, 05

**Owner:** Frontend Engineer

---

## Board 07: AI Agent / LLM

**Objetivo:** RCA automática e análise inteligente via IA local.

**Entregáveis:**
- llama.cpp integration
- RCA prompt templates
- Context injection (histórico + runbooks)
- Token budget limits (local execution)
- Fallback (quando IA falha)
- Result caching (respostas comuns)

**Critérios de Aceite:**
- RCA gera em <30s (Hermes/Qwen)
- Não altera produção
- IA nunca sai sem logging
- Usuário pode rejeitar RCA

**Dependências:** Board 01, 03, 05

**Owner:** AI Engineer / Observability Engineer

---

## Board 08: Memory & Knowledge

**Objetivo:** Memória operacional persistente (Obsidian + Qdrant).

**Entregáveis:**
- Obsidian vault estruturado
- Qdrant deployment (embeddings)
- Sync: incidentes → memória
- Templates: RCA, runbook, lição aprendida
- RAG (Retrieval Augmented Generation)
- Versionamento (git-backed)

**Critérios de Aceite:**
- RCA automático armazenado
- Busca semântica funciona
- Retenção: SLA por tipo (RCA ∞, evento 90d)
- Zero PII em memória pública

**Dependências:** Board 01, 05, 07

**Owner:** Knowledge Curator / Memory Engineer

---

## Board 09: Testing & Simulator

**Objetivo:** Teste automatizado e simulador de eventos.

**Entregáveis:**
- Unit tests (80%+ coverage)
- Integration tests (fim-a-fim)
- E2E tests (UI + API)
- Simulator (gera alarmes fictícios)
- Load test (500 qps)
- Chaos engineering (falha injetada)

**Critérios de Aceite:**
- 80%+ cobertura de código
- Simulator 10M eventos/dia
- Testes rodam em <10m
- Todos os blocos testáveis

**Dependências:** Board 01, 02, 03, 05, 06

**Owner:** QA Engineer

---

## Board 10: Integrations

**Objetivo:** Integrações com sistemas externos (Slack, PagerDuty, etc).

**Entregáveis:**
- Slack notifications (incidentes críticos)
- PagerDuty escalação
- Webhook outbound (customers)
- API REST (CRUD de regras)
- Grafana datasource (opcional)
- Syslog output (SIEM)

**Critérios de Aceite:**
- Notificação entrega em <2s
- Retry automático com backoff
- Rate limiting respeitado
- Nenhuma cascata de notificações

**Dependências:** Board 01, 05, 06

**Owner:** Backend Engineer / Integrations

---

## Board 11: Operations & Runbooks

**Objetivo:** Manuais operacionais, SLAs, escalação.

**Entregáveis:**
- Runbook template (estrutura)
- Runbooks por componente (5+)
- On-call schedule (automation)
- SLA definition (99.5% uptime)
- Escalation policy (crítico: 15min)
- Change calendar (janelas de deploy)

**Critérios de Aceite:**
- Runbook cobre 90%+ dos incidents
- SLA monitorado em dashboard
- Escalação automática funciona
- On-call tem acesso total

**Dependências:** Board 00, 04, 06

**Owner:** Incident Manager / DevOps

---

## Board 12: Technical Debt

**Objetivo:** Backlog de refactorings, otimizações, atualizações.

**Entregáveis:**
- Debt register (issues categorizadas)
- Tech debt metrics (cyclomatic complexity, etc)
- Refactoring roadmap (Q por Q)
- Dependency audit (vulnerabilities)
- Performance profiling (hotspots)

**Critérios de Aceite:**
- Debt priorizado por impacto
- Zero critical vulnerabilities
- Nenhuma dependência >2 versões old

**Dependências:** Board 01, 09

**Owner:** Architect / Senior Backend Engineer

---

## Resumo de Dependências

```
00 (Arch) ← START
  ↓
01 (Foundation)
  ├→ 02 (Smart API)
  │  └→ 03 (Database)
  │     └→ 05 (Correlation)
  │        ├→ 06 (Dashboard)
  │        ├→ 07 (AI)
  │        └→ 08 (Memory)
  │
  ├→ 04 (Security)
  │
  ├→ 09 (Testing) ← todos acima
  │
  ├→ 10 (Integrations) ← 05, 06
  │
  └→ 11 (Operations) ← 00, 04, 06
     ← 12 (TechDebt) ← 01, 09
```

