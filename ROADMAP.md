# K3G Optical NOC Copilot — Roadmap

6 fases de desenvolvimento com deliverables e SLAs.

---

## Fase 0: Preparação (Board 00, 01, 04)

**Timeline:** Janeiro 2026 (4 semanas)

**Objetivo:** Estrutura base, agentes, documentação, infra

**Deliverables:**
- ✅ Boards criados (13 boards em Paperclip)
- ✅ Agentes contratados (13 agentes)
- ✅ RACI matrix definida
- ✅ Documentação base (ADR template, runbook template)
- ✅ Git repository estruturado
- ✅ CI/CD pipeline (GitHub Actions)
- ✅ Secret management (Vault)
- ✅ Security threat model
- ✅ Obsidian vault inicializado
- ✅ Qdrant deployment

**Owner:** CEO (você), Architect, DevOps Engineer

**Blocker:** Nenhum

**Exit Criteria:**
- [ ] Board 00, 01, 04 100% complete
- [ ] Todos 13 agentes operacionais
- [ ] Documentação revisada por Architect
- [ ] CI/CD pipeline testa 100% antes de merge
- [ ] Zero secrets em repo

---

## Fase 1: MVP Operacional (Board 02, 03, 06)

**Timeline:** Fevereiro - Março 2026 (8 semanas)

**Objetivo:** Coletar dados de Smart API, armazenar, visualizar

**Deliverables:**
- Smart API Connector (poling 30s)
- Database schema (timeseries)
- Raw event dashboard (WebSocket)
- Retention policy (30d hot, 365d cold)
- Runbook: Collector failure response

**Owner:** SmartAPI Engineer (colector), Backend Engineer (DB), Frontend Engineer (dashboard)

**Dependencies:** Board 00, 01, 04

**Acceptance:**
- [ ] Coleta 100% dos alarmes do Smart API
- [ ] 50+ dispositivos simultâneos <5s latency
- [ ] Dashboard carrega <2s, atualiza <1s
- [ ] 100% uptime em 7 dias de teste

**SLA Target:** 99.5% disponibilidade

---

## Fase 2: Correlação (Board 05, 07)

**Timeline:** Abril - Maio 2026 (8 semanas)

**Objetivo:** Agrupar eventos em incidentes, gerar RCA automática

**Deliverables:**
- Correlation engine (eventos → incidentes)
- Incident severity scoring
- RCA generator (LLM local)
- Webhook notifications (Slack, PagerDuty)
- Runbook: Incident response flow

**Owner:** Backend Engineer (correlation), AI Engineer (RCA), Integration Engineer (webhooks)

**Dependencies:** Fase 1

**Acceptance:**
- [ ] Correlação <5s
- [ ] True positive rate 80%+
- [ ] False positives <5%
- [ ] RCA gera em <30s (Hermes/Qwen)

**SLA Target:** 99.5% correlação accuracy

---

## Fase 3: IA (Board 07 extended, 08)

**Timeline:** Junho - Julho 2026 (8 semanas)

**Objetivo:** LLM local, memória operacional, RAG

**Deliverables:**
- llama.cpp deployment (Hermes/Qwen)
- Context injector (histórico + runbooks)
- RCA archival (Obsidian + Qdrant)
- Memory search API (semantic search)
- AI governance policy

**Owner:** AI Engineer, Knowledge Curator

**Dependencies:** Fase 2

**Acceptance:**
- [ ] LLM responde <30s (latência)
- [ ] Memory search precision 80%+
- [ ] RCA automation 95%+ completeness
- [ ] Zero hallucinations (verified by human)

**SLA Target:** 99.9% LLM availability (local)

---

## Fase 4: Memória (Board 08 full)

**Timeline:** Agosto - Setembro 2026 (8 semanas)

**Objetivo:** Memória operacional persistente, search, analytics

**Deliverables:**
- Obsidian vault com 100% RCAs (backfill)
- Qdrant indexing (embeddings)
- Memory dashboard (search + visualize)
- Analytics: Most common failures
- Decision registry (ADRs versionadas)

**Owner:** Knowledge Curator, Observability Engineer

**Dependencies:** Fase 3

**Acceptance:**
- [ ] 100% RCAs indexadas
- [ ] Search latency <2s
- [ ] Recall 90%+ (encontra similar RCAs)
- [ ] Zero data loss (replicação)

**SLA Target:** 99.99% memory durability

---

## Fase 5: Integrações (Board 10, 11)

**Timeline:** Outubro - Novembro 2026 (8 semanas)

**Objetivo:** Webhooks, APIs públicas, runbooks automáticos, SLAs

**Deliverables:**
- REST API (CRUD de regras, devices, incidents)
- Webhook outbound (customer integrations)
- Slack bot (incident commands)
- PagerDuty sync
- On-call schedule automation
- SLA monitoring + reporting

**Owner:** Backend Engineer (API), Integration Engineer, DevOps Engineer

**Dependencies:** Fase 2, 4

**Acceptance:**
- [ ] API 100% tested (openapi-spec)
- [ ] Webhook delivery 99.9% (with retry)
- [ ] Slack bot <2s latency
- [ ] SLA dashboard real-time

**SLA Target:** 99.95% API availability

---

## Fase 6: Produção (Board 11, 12)

**Timeline:** Dezembro 2026 - Janeiro 2027 (12 semanas)

**Objetivo:** Deploy em produção, runbooks, SLA operacional, monitoring

**Deliverables:**
- Produção deployment (Kubernetes)
- Runbooks completos (50+)
- SLA 99.5% uptime
- 24/7 on-call coverage
- Incident post-mortem routine
- Technical debt reduction (Board 12)

**Owner:** DevOps Engineer, Incident Manager, NOC Analyst

**Dependencies:** Todas as fases anteriores

**Acceptance:**
- [ ] 7 dias production testing (0 incidents)
- [ ] All runbooks tested in prod
- [ ] Monitoring alert no false positives >5%
- [ ] Customer feedback positive (NPS 8+)

**SLA Target:** 99.5% uptime (SLA contractual)

---

## Timeline Visual

```
2026

 JAN      FEB      MAR      APR      MAY      JUN      JUL      AUG      SEP      OCT      NOV      DEC      JAN 2027
 |--------|--------|--------|--------|--------|--------|--------|--------|--------|--------|--------|--------|---------|
 Phase 0                                                                                                          
 Preparation                                                                                                    
 (4 weeks)                                                                                                      
           |--------|--------|                                                                                  
           Phase 1: MVP (Smart API + DB + Dashboard)                                                          
           (8 weeks)                                                                                            
                             |--------|--------|                                                              
                             Phase 2: Correlation (Events → Incidents)                                        
                             (8 weeks)                                                                         
                                               |--------|--------|                                            
                                               Phase 3: AI & RCA                                              
                                               (8 weeks)                                                       
                                                                   |--------|--------|                        
                                                                   Phase 4: Memory                            
                                                                   (8 weeks)                                  
                                                                                       |--------|--------|    
                                                                                       Phase 5: Integrations  
                                                                                       (8 weeks)              
                                                                                                               |--------|--------|--------|
                                                                                                               Phase 6: Production (12 weeks)

 Cumulative: 52 weeks = 1 year (Jan 2026 → Jan 2027)
```

---

## Dependências Entre Fases

```
Fase 0 (Prep)
    ↓
Fase 1 (MVP: Smart API + DB + Dashboard)
    ├→ Fase 2 (Correlation + RCA)
    │  ├→ Fase 3 (LLM local)
    │  │  └→ Fase 4 (Memory)
    │  │     └→ Fase 5 (Integrations)
    │  │        └→ Fase 6 (Production)
    │  └→ Fase 5 (Integrations) [paralelo]
    │     └→ Fase 6 (Production)
    └→ Fase 4 (Memory) [após RCA]
```

### Paralelização Possível
- Fase 0: Paralelo (infra + docs + agentes)
- Fase 1: Sequencial (coletor → DB → dashboard)
- Fase 2 & 4: Podem iniciar enquanto 1 conclui
- Fase 5: Após Fase 2 complete
- Fase 6: Após Fase 5 complete

**Tempo Total:** 48 semanas (paralelo) vs 52 semanas (sequencial)

---

## Go/No-Go Criteria

Antes de avançar para próxima fase:

### Fim Fase 0 → Fase 1
- [ ] Boards 00, 01, 04 100% defined in Paperclip
- [ ] 13 agentes onboarded + treinados
- [ ] RACI matrix implementada
- [ ] CI/CD pipeline passing 100%

### Fim Fase 1 → Fase 2
- [ ] Smart API connector coleta 100% dos campos
- [ ] Database stress tested (1M events/day)
- [ ] Dashboard WebSocket live tested (50+ devices)
- [ ] 7 dias de operação estável

### Fim Fase 2 → Fase 3
- [ ] Correlation engine 80%+ accurate (validated)
- [ ] Webhook notifications 99.9% delivered
- [ ] Runbook testada em scenario real

### Fim Fase 3 → Fase 4
- [ ] LLM local <30s latency (validated)
- [ ] RCA automation 95%+ completeness
- [ ] Governance policy implementada

### Fim Fase 4 → Fase 5
- [ ] Memory search precision 80%+
- [ ] 100% RCAs indexed + searchable
- [ ] No data loss in replication

### Fim Fase 5 → Fase 6
- [ ] API 100% tested
- [ ] Webhook delivery 99.9%+
- [ ] SLA monitoring real-time

### Fim Fase 6
- [ ] 7 dias produção 99.5%+ uptime
- [ ] Customer SLA met
- [ ] Runbooks validated
- [ ] Post-mortem routine operacional

---

## Budget & Resource Allocation

Fase 0: CEO + Architect + DevOps = 4 FTE
Fase 1: SmartAPI + Backend + Frontend = 6 FTE
Fase 2: Backend + AI + Integration = 5 FTE
Fase 3: AI + Observability = 3 FTE
Fase 4: Knowledge Curator + Observability = 2 FTE
Fase 5: Backend + Integration + DevOps = 4 FTE
Fase 6: DevOps + Incident Manager + NOC = 3 FTE

**Pico:** Fase 1-2 (11 FTE)
**Sustain:** Fase 6 (on-call rotation)

---

## Riscos & Mitigação

| Risco | Probabilidade | Impacto | Mitigação |
|-------|---------------|---------|-----------|
| Smart API instability | Medium | High | Board 02: Retry + circuit breaker |
| LLM latency unacceptable | Low | Medium | Fallback: template RCA |
| Memory indexing lag | Low | Low | Async indexing + queue |
| Database performance <SLA | Medium | High | Board 03: Load test early |
| Agent shortage | High | Critical | Hire cross-functional, remote |
| Scope creep | High | High | Strict board management, CEO veto |

