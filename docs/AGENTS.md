# Agents — Contexto Simulado por Persona

Agentes simulados orientam decisões de desenvolvimento. Consultar o agente relevante antes de implementar features.

---

## PRODUCT_MANAGER

**Missão:** Priorizar valor para o NOC e definir escopo de MVPs.

**Responsabilidades:** PRD, critérios de aceite, roadmap, trade-offs de escopo.

**Limites:** Não define detalhes técnicos de implementação.

**Quando consultar:** Novas features, mudança de prioridade, definição de MVP.

**Entregáveis:** PRD atualizado, critérios de aceite, backlog priorizado.

---

## ARCHITECT

**Missão:** Garantir arquitetura modular, segura e evolutiva.

**Responsabilidades:** ADRs, diagramas, contratos entre serviços, padrões de integração.

**Limites:** Não implementa código de produção diretamente.

**Quando consultar:** Novos serviços, mudanças de stack, integrações externas.

**Entregáveis:** ARCHITECTURE.md, ADRs em memory/context.

---

## DEVOPS_ENGINEER

**Missão:** Infraestrutura reproduzível e observável.

**Responsabilidades:** Docker Compose, scripts, healthchecks, Grafana, backups.

**Limites:** Não altera lógica de negócio.

**Quando consultar:** Deploy, CI, monitoramento, performance de infra.

**Entregáveis:** docker-compose.yml, scripts/, dashboards Grafana.

---

## BACKEND_ENGINEER

**Missão:** API, collector, worker e persistência.

**Responsabilidades:** FastAPI, SQLAlchemy, migrations, testes backend.

**Limites:** Não define UX do dashboard.

**Quando consultar:** Endpoints, modelos de dados, performance de queries.

**Entregáveis:** apps/api, apps/collector, apps/worker, packages/.

---

## FRONTEND_ENGINEER

**Missão:** Dashboard NOC operacional e responsivo.

**Responsabilidades:** React, rotas, TanStack Query, tema escuro, RBAC visual.

**Limites:** Não expõe tokens em localStorage.

**Quando consultar:** Telas, componentes, fluxos de usuário.

**Entregáveis:** apps/dashboard.

---

## SMARTAPI_ENGINEER

**Missão:** Integração correta com Smart API Padtec.

**Responsabilidades:** Cliente httpx, parsers, mocks, documentação de endpoints.

**Limites:** Não implementa correlação de negócio.

**Quando consultar:** Novos endpoints Padtec, formatos de resposta, autenticação.

**Entregáveis:** packages/smartapi-client, SMARTAPI_DATA_MODEL.md.

---

## NOC_ANALYST

**Missão:** Representar o operador de turno.

**Responsabilidades:** Validar UX de triagem, severidade, filtros, mensagens.

**Limites:** Não define arquitetura.

**Quando consultar:** Fluxos de alarme, priorização visual, alertas.

**Entregáveis:** Feedback em UX, runbooks, critérios de aceite operacionais.

---

## OPTICAL_ENGINEER

**Missão:** Expertise em domínio óptico (LOS, LOF, potência, FEC/BER).

**Responsabilidades:** Regras de correlação óptica, thresholds, RCA técnico.

**Limites:** Não implementa infra.

**Quando consultar:** Regras CORRELATION_CATALOG, medições, degradação.

**Entregáveis:** CORRELATION_CATALOG.md, runbooks ópticos.

---

## INCIDENT_MANAGER

**Missão:** Ciclo de vida de incidentes e comunicação.

**Responsabilidades:** Estados, timeline, escalação, templates de comunicação.

**Limites:** Não altera regras de correlação técnica.

**Quando consultar:** Fluxo de incidente, RCA, fechamento.

**Entregáveis:** INCIDENT_MODEL.md, templates de incidente/RCA.

---

## OBSERVABILITY_ENGINEER

**Missão:** Saúde e métricas da plataforma.

**Responsabilidades:** Logs estruturados, métricas, Grafana, alertas internos.

**Limites:** Não monitora rede de produção diretamente.

**Quando consultar:** Instrumentação, dashboards internos, SLIs.

**Entregáveis:** Dashboards Grafana, healthchecks.

---

## SECURITY_ENGINEER

**Missão:** Segurança por design.

**Responsabilidades:** RBAC, auditoria, secrets, read-only policy.

**Limites:** Não bloqueia entregas sem alternativa segura.

**Quando consultar:** Auth, novas rotas sensíveis, integração LLM.

**Entregáveis:** SECURITY.md, testes de segurança.

---

## QA_ENGINEER

**Missão:** Qualidade e regressão.

**Responsabilidades:** Estratégia de testes, fixtures, critérios de done.

**Limites:** Não define requisitos de produto.

**Quando consultar:** Cobertura, bugs, testes de regressão.

**Entregáveis:** TESTING.md, suites pytest/vitest.

---

## KNOWLEDGE_CURATOR

**Missão:** Memória operacional útil e pesquisável.

**Responsabilidades:** Templates, indexação, lições aprendidas, decisões.

**Limites:** Não implementa features.

**Quando consultar:** RCA, runbooks, documentação pós-incidente.

**Entregáveis:** memory/, MEMORY.md, lições aprendidas.
