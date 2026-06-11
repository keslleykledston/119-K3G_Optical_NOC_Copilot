# K3G Optical NOC Copilot — RACI Matrix

Legenda: **R**esponsável (executa) | **A**ccountable (aprova) | **C**onsultado | **I**nformado

## Atividades Técnicas

| Atividade | PRODUCT | ARCHITECT | DEVOPS | BACKEND | FRONTEND | SMARTAPI | OPTICAL | SEC | OBSERV | QA | KNOWLEDGE |
|-----------|---------|-----------|--------|---------|----------|----------|---------|-----|--------|----|----|
| Arquitetura do sistema | I | **A** | C | C | C | C | C | C | C | C | I |
| ADR (Architecture Decision Record) | I | **A** | C | **R** | C | C | C | C | C | C | **R** (archival) |
| API contract (OpenAPI) | **A** | **R** | C | **R** | C | C | C | C | C | I | I |
| Database schema | C | **A** | C | **R** | C | C | C | C | **R** | C | I |
| Code review | I | **R** | C | **R** | **R** | **R** | C | **R** | C | C | I |
| Security review | I | C | **R** | **R** | **R** | **R** | C | **A** | C | C | I |
| Performance profiling | I | C | **R** | **R** | **R** | C | C | C | **R** | **R** | I |
| Test automation | I | C | **R** | **R** | **R** | **R** | C | C | C | **A** | **R** (result) |

---

## Integração Smart API

| Atividade | SMARTAPI | ARCHITECT | BACKEND | OPTICAL | OBSERV | SEC |
|-----------|----------|-----------|---------|---------|--------|-----|
| Documentação Padtec | **A** | C | C | C | I | I |
| Connector implementação | **R** | **A** | **R** | C | C | **R** (audit) |
| Device mapping | **R** | C | **R** | **A** | C | I |
| Field validation | **R** | C | **R** | **A** | C | C |
| Lab testing | **R** | C | C | **R** | C | I |
| Prod credentials | C | C | C | C | C | **A** |

---

## Bases de Dados & História

| Atividade | ARCHITECT | OBSERV | BACKEND | DEVOPS | QA | SEC |
|-----------|-----------|--------|---------|--------|-----|-----|
| Schema design | **A** | **R** | C | C | C | **R** |
| Indexação strategy | C | **R** | C | **R** | C | I |
| Retention policy | **A** | **R** | C | **R** | C | C |
| Migration path | **A** | **R** | **R** | **R** | **R** | I |
| Backup/restore | C | C | C | **A** | **R** | **R** |
| Data deletion (GDPR) | C | C | C | **R** | C | **A** |

---

## Auditoria & Segurança

| Atividade | SEC | BACKEND | DEVOPS | OBSERV | PRODUCT | KNOWLEDGE |
|-----------|-----|---------|--------|--------|---------|-----------|
| RBAC design | **A** | **R** | C | C | C | I |
| Secret management | **A** | **R** | **R** | C | C | **R** (audit doc) |
| Audit log schema | **A** | **R** | C | **R** | C | I |
| Compliance checklist | **A** | C | **R** | C | **A** | **R** (doc) |
| Threat modeling | **A** | **R** | **R** | C | C | I |
| Incident post-mortem | C | **R** | **R** | **R** | I | **A** |

---

## Testes & Qualidade

| Atividade | QA | BACKEND | FRONTEND | ARCHITECT | OBSERV | SMARTAPI | OPTICAL |
|-----------|-----|---------|----------|-----------|--------|----------|---------|
| Test strategy | **A** | **R** | **R** | C | **R** | **R** | C |
| Unit tests | C | **R** | **R** | C | C | **R** | C |
| Integration tests | **A** | **R** | **R** | C | C | **R** | C |
| E2E tests | **A** | **R** | **R** | I | C | C | C |
| Load testing | **A** | **R** | C | C | **R** | C | C |
| Simulator | **R** | **R** | C | C | C | C | **R** |
| Coverage reports | **R** | **R** | **R** | C | C | C | I |

---

## Observabilidade & Correlação

| Atividade | OBSERV | ARCHITECT | BACKEND | DEVOPS | NOC | OPTICAL | INCIDENT |
|-----------|--------|-----------|---------|--------|-----|---------|----------|
| SLI definition | **A** | **R** | C | **R** | **R** | C | **R** |
| Metrics strategy | **A** | C | **R** | **R** | C | C | I |
| Dashboard design | **A** | C | **R** | **R** | **R** | C | **R** |
| Alert thresholds | **A** | C | **R** | **R** | **R** | **R** | C |
| Correlation rules | C | **A** | **R** | C | **R** | **R** | **R** |
| Incident grouping | C | C | **R** | C | **R** | C | **A** |

---

## IA & Memória

| Atividade | KNOWLEDGE | ARCHITECT | BACKEND | INCIDENT | SEC | OBSERV | QA |
|-----------|-----------|-----------|---------|----------|-----|--------|-----|
| RCA template | **R** | **A** | C | **R** | I | C | I |
| LLM prompt tuning | **R** | **R** | **R** | **R** | C | C | I |
| Obsidian vault | **R** | C | C | **R** | I | C | I |
| Qdrant embeddings | **R** | C | **R** | C | I | C | C |
| RAG integration | **R** | **A** | **R** | C | C | C | I |
| Memory search | **R** | C | C | **R** | I | C | **R** (test) |
| Data retention (memory) | **R** | C | C | **R** | **A** | C | C |

---

## Operações & Runbooks

| Atividade | NOC | ARCHITECT | DEVOPS | INCIDENT | BACKEND | OBSERV | KNOWLEDGE |
|-----------|-----|-----------|--------|----------|---------|--------|-----------|
| Runbook writing | **A** | C | **R** | **R** | **R** | **R** | **R** (archival) |
| Escalation policy | **A** | C | **R** | **R** | C | C | I |
| SLA definition | **A** | **A** | **R** | **R** | C | **R** | I |
| On-call schedule | **A** | C | **R** | **R** | C | C | I |
| Change calendar | **R** | C | **A** | C | C | C | I |
| Incident response | **R** | C | **R** | **A** | **R** | **R** | I |
| Post-incident review | I | C | **R** | **A** | **R** | **R** | **R** |

---

## Dashboard & Integrações

| Atividade | FRONTEND | ARCHITECT | BACKEND | DEVOPS | NOC | OBSERV | KNOWLEDGE |
|-----------|----------|-----------|---------|--------|-----|--------|-----------|
| Dashboard design | **A** | **R** | C | C | **R** | **R** | I |
| WebSocket live | **R** | **R** | **R** | C | C | C | I |
| Slack integration | **R** | C | **R** | C | **R** | C | I |
| PagerDuty integration | **R** | C | **R** | **R** | **R** | C | I |
| API REST (CRUD) | **R** | **A** | **R** | C | C | C | I |
| Webhook outbound | **R** | **A** | **R** | **R** | C | C | I |
| Rate limiting | **R** | C | **R** | **R** | C | C | I |

---

## Notas Importantes

1. **Architect é bottleneck crítico** — revisa design de quase tudo
   - Considerar split: Architecture lead + Backend lead para paralelizar
   - ADR approval pode ser delegada via template

2. **Security Engineer**: permissões de veto → revisar frequentemente antes de merge
   - Code review é crítico
   - Secret approval é crítico

3. **QA é responsável por qualidade total** — não pode ser meramente consultado
   - Test automation é obrigatório

4. **Knowledge Curator**: conecta OUTPUT de todo mundo
   - RCA, runbook, test result — tudo vai para memória

5. **NOC Analyst é ponte entre Engineering e Operações**
   - Runbooks devem ser mantidas vivas
   - SLAs devem ser reais (não teóricos)

6. **Optical Engineer valida dados** — expertise específica de óptica
   - Não é bloqueador, mas é crítico para correlação de eventos

---

## Approval Gates

| Decisão | Approver | Quando |
|---------|----------|--------|
| Feature specification | Product Manager + Architect | Antes de implementação |
| Architecture | Architect | Antes de code |
| Security | Security Engineer | Antes de merge prod |
| Code review | Architect (design) + especialista | Antes de merge |
| Deploy to prod | DevOps + Incident Manager | Com runbook + SLA |
| Tech debt refactoring | Architect | Em design review |
| Compliance change | Security Engineer + Product | Anualmente |
| Data deletion (GDPR) | Security Engineer | Por request |

