# K3G Optical NOC Copilot — Base Documentation Index

Documentação base do projeto. Todos os docs têm versionamento em git.

---

## 📋 Navigation Quick Links

| Document | Purpose | Owner | Status |
|----------|---------|-------|--------|
| [OPERATING_MODEL.md](./OPERATING_MODEL.md) | Princípios, workflow, controles | CEO | ✅ Complete |
| [BOARDS.md](./BOARDS.md) | 13 boards com escopo + dependências | CEO | ✅ Complete |
| [AGENTS.md](./AGENTS.md) | 13 agentes com responsabilidades | CEO | ✅ Complete |
| [RACI_MATRIX.md](./RACI_MATRIX.md) | Matriz de responsabilidades | CEO | ✅ Complete |
| [TOOLS_CATALOG.md](./TOOLS_CATALOG.md) | Catálogo de ferramentas (design) | Architect | ✅ Complete |
| [MEMORY_STRATEGY.md](./MEMORY_STRATEGY.md) | Obsidian + Qdrant strategy | Knowledge Curator | ✅ Complete |
| [ROADMAP.md](./ROADMAP.md) | 6 fases, timeline, SLAs | Product Manager | ✅ Complete |
| [GOVERNANCE.md](./GOVERNANCE.md) | AI governance, ADR process | CEO | ✅ Complete |
| **PRD.md** | Product requirements (TODO) | Product Manager | 🔲 Pending |
| **MVP.md** | MVP specification (TODO) | Product Manager | 🔲 Pending |
| **ARCHITECTURE.md** | System C4 diagrams (TODO) | Architect | 🔲 Pending |
| **SECURITY.md** | Threat model, RBAC spec (TODO) | Security Engineer | 🔲 Pending |
| **TESTING.md** | Test strategy, coverage goals (TODO) | QA Engineer | 🔲 Pending |
| **RUNBOOK.md** | Operational runbooks (TODO) | NOC Analyst | 🔲 Pending |
| **CHANGELOG.md** | Release notes (TODO) | Product Manager | 🔲 Pending |

---

## 🎯 Fase 0 Exit Criteria Checklist

Antes de iniciar Fase 1, estes itens DEVEM estar 100% completos:

### Estrutura de Projeto
- [ ] 13 Boards criados em Paperclip com descrição completa
- [ ] Cada board tem: objetivo, entregáveis, critérios, dependências
- [ ] Dependências entre boards mapeadas (DAG)

### Agentes
- [ ] 13 agentes criados em Paperclip
- [ ] Cada agente tem: missão, responsabilidades, permissões, limitações
- [ ] RACI matrix definida (R/A/C/I para 50+ atividades)
- [ ] Chain of command claro (CEO → CTO/CMO/UXDesigner)

### Documentação
- [ ] Este arquivo (BASE_DOCUMENTATION.md) ✅
- [ ] OPERATING_MODEL.md com workflow padrão ✅
- [ ] BOARDS.md com especificação de cada board ✅
- [ ] AGENTS.md com especialidades de cada agente ✅
- [ ] RACI_MATRIX.md com aprovadores e responsáveis ✅
- [ ] TOOLS_CATALOG.md (design, sem código) ✅
- [ ] MEMORY_STRATEGY.md (Obsidian + Qdrant) ✅
- [ ] ROADMAP.md com 6 fases e timeline ✅
- [ ] GOVERNANCE.md com AI ethics e ADR process ✅

### Infra & Tooling
- [ ] Git repository estruturado (com .gitignore, branch protection)
- [ ] CI/CD pipeline (GitHub Actions com linting + tests)
- [ ] Vault (secret management)
- [ ] Obsidian vault inicializado (vazio, pronto para RCA)
- [ ] Qdrant deployment planejado (não precisa rodar ainda)

### Segurança
- [ ] Threat model draft
- [ ] RBAC template definido
- [ ] Audit log design (imutável, assinado)
- [ ] Zero secrets em repo (verified by CI)

### Comunicação
- [ ] Slack/comunicação de projeto estabelecida
- [ ] Standup diário definido (horário + participantes)
- [ ] Escalation policy clara
- [ ] Runbook de onboarding para novos agentes

---

## 📚 Documentação por Fase

### Fase 0: Preparação
- [OPERATING_MODEL.md](./OPERATING_MODEL.md) — workflow e princípios
- [BOARDS.md](./BOARDS.md) — escopo de boards
- [AGENTS.md](./AGENTS.md) — especialidades de agentes
- [RACI_MATRIX.md](./RACI_MATRIX.md) — quem aprova o quê
- [GOVERNANCE.md](./GOVERNANCE.md) — AI governance

### Fase 1: MVP Operacional
- **ARCHITECTURE.md** (TODO: Architect escreveria)
  - C4 Level 1-3
  - Smart API connector design
  - Database schema (timeseries)
  - Dashboard wireframes

- **TESTING.md** (TODO: QA escreveria)
  - Unit test strategy (80%+ coverage)
  - Integration test scenarios
  - Simulator specification

### Fase 2: Correlação
- **ADR-001-correlation-engine.md**
  - Design de correlação
  - Algoritmo de grouping
  - Threshold tuning

- **RUNBOOK.md** (starter)
  - Incident response flow
  - Correlation failure handling
  - False positive suppression

### Fase 3: IA & RCA
- **TOOLS_CATALOG.md** (atualizando)
  - RCA generator spec
  - LLM prompt engineering
  - Context injection strategy

### Fase 4: Memória
- [MEMORY_STRATEGY.md](./MEMORY_STRATEGY.md) — Obsidian + Qdrant
  - Folder structure
  - RCA templates
  - Tagging taxonomy

### Fase 5: Integrações
- **INTEGRATIONS.md** (TODO)
  - REST API specification
  - Webhook contracts
  - Rate limiting policy

### Fase 6: Produção
- **SLA.md** (TODO)
  - 99.5% uptime SLA
  - RTO/RPO targets
  - Monitoring thresholds

- **RUNBOOK.md** (complete)
  - 50+ runbooks por componente
  - Escalation tree
  - Change management

---

## 🔗 Referências Entre Documentos

### Operating Model
→ Links para: BOARDS, AGENTS, RACI, GOVERNANCE

### BOARDS
→ Links para: OPERATING_MODEL (workflow), AGENTS (owners), RACI (approvals)

### AGENTS
→ Links para: RACI_MATRIX (responsibilities), OPERATING_MODEL (interactions)

### RACI Matrix
→ Links para: AGENTS (skills), BOARDS (activities), GOVERNANCE (AI approvals)

### Tools Catalog
→ Links para: BOARDS (which board uses it), AGENTS (owner), ROADMAP (when implemented)

### Memory Strategy
→ Links para: GOVERNANCE (data retention), ROADMAP (Phase 4), AGENTS (Knowledge Curator)

### Roadmap
→ Links para: BOARDS (scope), AGENTS (capacity), GOVERNANCE (AI cost), RACI (go/no-go)

### Governance
→ Links para: TOOLS_CATALOG (AI tools), RACI_MATRIX (approvals), ROADMAP (AI phases)

---

## 🔄 Update Process

Cada documento tem:
- **Last Updated:** [date]
- **Author:** [agent]
- **Reviewer:** [approver agent]
- **Review Date:** [quarterly]

Exemplo:

```
Last Updated: 2026-02-15
Author: John (Architect)
Reviewer: CEO
Review Date: 2026-05-15 (quarterly)
```

---

## 📖 Reading Order (Recomendado)

**Para novos agentes (onboarding):**

1. [OPERATING_MODEL.md](./OPERATING_MODEL.md) — Entenda o workflow
2. [AGENTS.md](./AGENTS.md) — Encontre seu papel
3. [RACI_MATRIX.md](./RACI_MATRIX.md) — Saiba quem aprova oq
4. [GOVERNANCE.md](./GOVERNANCE.md) — Entenda AI ethics
5. [BOARDS.md](./BOARDS.md) — Veja qual board sua equipe gerencia
6. [ROADMAP.md](./ROADMAP.md) — Veja quando sua tarefa entra

**Para CEO/Product Manager:**
1. [OPERATING_MODEL.md](./OPERATING_MODEL.md)
2. [BOARDS.md](./BOARDS.md)
3. [ROADMAP.md](./ROADMAP.md)
4. [RACI_MATRIX.md](./RACI_MATRIX.md)

**Para Architect/Tech Lead:**
1. [OPERATING_MODEL.md](./OPERATING_MODEL.md)
2. [BOARDS.md](./BOARDS.md)
3. [TOOLS_CATALOG.md](./TOOLS_CATALOG.md)
4. [GOVERNANCE.md](./GOVERNANCE.md)

**Para QA/Security/Observability:**
1. [RACI_MATRIX.md](./RACI_MATRIX.md) — Find your activities
2. [TOOLS_CATALOG.md](./TOOLS_CATALOG.md) — Tools you own/review
3. [ROADMAP.md](./ROADMAP.md) — Timeline for your phase

---

## 🎓 Training Materials (TODO)

- [ ] Video: Projeto overview (5 min)
- [ ] Video: Operating model walkthrough (10 min)
- [ ] Video: RACI matrix how-to (5 min)
- [ ] Interactive: Org chart (Miro/Figma)
- [ ] FAQ: Common questions

---

## 📞 Support & Escalation

**Questions about:**
- Operating Model → CEO
- Specific Board scope → Board owner (in AGENTS.md)
- RACI/Approvals → CEO
- AI governance → CEO
- Roadmap delays → Product Manager
- Tech decisions → Architect

---

## 📅 Next Steps (After Fase 0)

1. **Deploy** these 8 docs to all agents (wiki/repo)
2. **Train** all 13 agents on this structure (1-hour session)
3. **Review** checklist above (CEO sign-off)
4. **Approve** Fase 1 kick-off (board meeting)
5. **Start** Fase 1: Smart API Collector development

---

## 📊 Documentation Metrics

- Total docs in Fase 0: 8 (complete)
- Total docs planned (all phases): 14
- Coverage: 57% (8/14)
- Pending: PRD, MVP, ARCHITECTURE, SECURITY, TESTING, RUNBOOK, CHANGELOG, SLA, INTEGRATIONS (9 docs)

**Next Review Date:** 2026-02-15 (after Fase 0 approval)

---

## Changelog

| Date | Change | Author |
|------|--------|--------|
| 2026-01-15 | Initial creation (Fase 0 docs) | CEO (Beto) |
| 2026-02-15 | TODO: Add Fase 1-2 docs | Architect |
| 2026-03-15 | TODO: Add Fase 3-4 docs | AI Engineer |
| 2026-04-15 | TODO: Add Fase 5-6 docs | DevOps Engineer |

