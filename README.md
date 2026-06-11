# K3G Optical NOC Copilot

Plataforma de observabilidade óptica baseada na Smart API Padtec.

---

## Visão Geral

Sistema READ-ONLY para:
- 🔔 Coletar alarmes (Smart API Padtec)
- 📊 Coletar inventário e medições ópticas
- 📈 Armazenar histórico com análise temporal
- 🔗 Correlacionar eventos em incidentes
- 🤖 Gerar RCA automática via IA local
- 📚 Manter memória operacional persistente (Obsidian + Qdrant)
- 🖥️ Fornecer dashboard operacional para NOC

**Nenhuma automação altera equipamentos em produção** — somente análise e insight.

---

## Status Atual

**Fase:** 0 (Preparação) ✅ IN PROGRESS

**Progresso:**
- ✅ Operating model definido
- ✅ 13 boards especificados
- ✅ 13 agentes identificados
- ✅ RACI matrix completa
- ✅ Tools catalog (design)
- ✅ Memory strategy (Obsidian + Qdrant)
- ✅ Roadmap 6 fases
- ✅ AI governance

**Próximo:** Go/No-Go para Fase 1 (Smart API Connector)

---

## 📂 Documentação

Comece aqui: [BASE_DOCUMENTATION.md](./BASE_DOCUMENTATION.md)

### Core Docs
1. [OPERATING_MODEL.md](./OPERATING_MODEL.md) — Princípios, workflow, SLAs
2. [BOARDS.md](./BOARDS.md) — 13 boards com scope
3. [AGENTS.md](./AGENTS.md) — 13 agentes com responsabilidades
4. [RACI_MATRIX.md](./RACI_MATRIX.md) — Quem aprova o quê
5. [TOOLS_CATALOG.md](./TOOLS_CATALOG.md) — Ferramentas (design)
6. [MEMORY_STRATEGY.md](./MEMORY_STRATEGY.md) — Obsidian + Qdrant
7. [ROADMAP.md](./ROADMAP.md) — Timeline 6 fases
8. [GOVERNANCE.md](./GOVERNANCE.md) — AI ethics + ADR process

### Documentação Futura
- `PRD.md` — Product requirements
- `ARCHITECTURE.md` — C4 diagrams
- `SECURITY.md` — Threat model, RBAC
- `TESTING.md` — Test strategy
- `RUNBOOK.md` — Operational procedures
- `INTEGRATIONS.md` — API / Webhook specs
- `SLA.md` — Service level agreements

---

## 🏗️ Arquitetura (High Level)

```
[Smart API Padtec]
        ↓
   [Collector]
        ↓
   [Normalizer]
        ↓
[Timeseries DB] ← [Correlation Engine] → [Incidents]
        ↓                                      ↓
    [Dashboard] ← ← ← ← ← ← ← ← ← ← ← [RCA Generator]
                                            ↓
                                      [Memory (Obsidian)]
                                            ↓
                                    [Semantic Search (Qdrant)]
```

---

## 🚀 Roadmap (6 Fases)

| Fase | Objetivo | Timeline | SLA |
|------|----------|----------|-----|
| 0 | Estrutura + agentes + docs | Jan 2026 (4w) | - |
| 1 | Smart API collector + DB + dashboard | Feb-Mar (8w) | 99.5% |
| 2 | Correlation + incidents | Apr-May (8w) | 99.5% |
| 3 | LLM local + RCA automática | Jun-Jul (8w) | 99.9% |
| 4 | Memória (Obsidian + Qdrant) | Aug-Sep (8w) | 99.99% |
| 5 | Integrações (Slack, PagerDuty, API) | Oct-Nov (8w) | 99.95% |
| 6 | Produção + runbooks + SLA | Dec 2026-Jan 2027 (12w) | 99.5% |

**Total:** 52 semanas (Jan 2026 → Jan 2027)

---

## 👥 Agentes (13)

| Agente | Missão | Boards Principais |
|--------|--------|------------------|
| PRODUCT_MANAGER | Roadmap + priorização | 00, 11 |
| ARCHITECT | Design + ADRs | 00, 05 |
| DEVOPS_ENGINEER | Infra + CI/CD + SRE | 01, 11 |
| BACKEND_ENGINEER | APIs + lógica | 02, 03, 05, 07 |
| FRONTEND_ENGINEER | Dashboard | 06 |
| SMARTAPI_ENGINEER | Connector Padtec | 02 |
| NOC_ANALYST | Runbooks + SLAs | 11 |
| OPTICAL_ENGINEER | Expertise óptica | 02, 05 |
| INCIDENT_MANAGER | RCA + resposta | 05, 08, 11 |
| OBSERVABILITY_ENGINEER | Métricas + dados | 03, 05, 07 |
| SECURITY_ENGINEER | Auditoria + compliance | 04 |
| QA_ENGINEER | Testes + simulador | 09 |
| KNOWLEDGE_CURATOR | Memória operacional | 08 |

---

## 📊 Boards (13)

| Board | Foco | Status |
|-------|------|--------|
| 00 | Architecture & Documentation | 📋 Design |
| 01 | Foundation (Infra, CI/CD) | 📋 Design |
| 02 | Smart API Collector | 📋 Design (Fase 1) |
| 03 | Database & History | 📋 Design (Fase 1) |
| 04 | Security & Audit | 📋 Design |
| 05 | Correlation Engine | 📋 Design (Fase 2) |
| 06 | Dashboard Frontend | 📋 Design (Fase 1) |
| 07 | AI Agent / LLM | 📋 Design (Fase 3) |
| 08 | Memory & Knowledge | 📋 Design (Fase 4) |
| 09 | Testing & Simulator | 📋 Design (Fase 1) |
| 10 | Integrations | 📋 Design (Fase 5) |
| 11 | Operations & Runbooks | 📋 Design (Fase 6) |
| 12 | Technical Debt | 📋 Backlog |

---

## 🔐 Princípios Obrigatórios

1. **Read-Only por defaut** — Nenhuma alteração automática
2. **Zero credenciais hardcoded** — Vault obrigatório
3. **Auditoria total** — Toda ação loggada
4. **Teste por correção** — Bug fix = test adicionado
5. **Memória de análise** — RCA armazenado
6. **IA não-destrutiva** — IA nunca altera prod
7. **Decisão documentada** — ADR para arquitetura

---

## 🛠️ Stack (Planejado)

**Backend:**
- Language: Go / Python
- Framework: Gin / FastAPI
- Database: PostgreSQL (timeseries) ou InfluxDB/TimescaleDB
- Message queue: Kafka (events)
- Cache: Redis

**Frontend:**
- Framework: React/Vue/Svelte
- Charts: Plotly / Chart.js
- Real-time: WebSocket

**IA & Memory:**
- LLM local: llama.cpp (Hermes / Qwen)
- Vector DB: Qdrant
- Knowledge: Obsidian (markdown)

**Infra:**
- Container: Docker
- Orchestration: Kubernetes (Helm)
- IaC: Terraform
- Secret: Vault
- CI/CD: GitHub Actions

---

## 📝 Como Contribuir

1. **Leia** [OPERATING_MODEL.md](./OPERATING_MODEL.md)
2. **Encontre seu papel** em [AGENTS.md](./AGENTS.md)
3. **Verifique RACI** em [RACI_MATRIX.md](./RACI_MATRIX.md)
4. **Siga workflow** em OPERATING_MODEL (Issue → Plan → Code → Test → Doc → Memory → Review → Merge)
5. **Governança IA:** [GOVERNANCE.md](./GOVERNANCE.md)

---

## 🚨 Bloqueadores Atuais

- [ ] Paperclip API inacessível (infra issue) — Workaround: docs locais criados, prontos para import quando API voltar

---

## 📞 Contato & Support

**Slack Channel:** #k3g-optical-noc  
**Product Manager:** [TBD]  
**Architect:** [TBD]  
**On-Call:** Vide schedule  

---

## 📄 Licença

Internal — K3G Solutions

---

## Changelog

| Date | Change |
|------|--------|
| 2026-01-15 | Fase 0 docs created (BASE_DOCUMENTATION + 7 core docs) |
| 2026-02-15 | TODO: Fase 0 board/agent creation + go/no-go Fase 1 |

---

**Last Updated:** 2026-01-15  
**Author:** CEO (Beto)  
**Status:** Fase 0 Preparação 60% (docs complete, boards/agents pending)

