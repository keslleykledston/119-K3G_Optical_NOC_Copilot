# Product Requirements Document — K3G Optical NOC Copilot

## Problema

Operadores de NOC óptico dependem de múltiplas ferramentas fragmentadas para monitorar alarmes Padtec via Smart API. Falta:

- Histórico centralizado e correlacionado
- Visão unificada de incidentes
- RCA assistida por IA com evidências
- Memória operacional persistente (runbooks, lições aprendidas)
- Auditoria de ações sensíveis

## Objetivo

Construir uma plataforma de observabilidade óptica que consuma a **Smart API Padtec** em modo **read-only** por padrão, armazene histórico, correlacione eventos, gere incidentes e ofereça dashboards operacionais com copiloto IA via llama.cpp remoto.

## Usuários

| Persona | Necessidade |
|---------|-------------|
| NOC Analyst | Monitorar alarmes, triagem, escalação |
| Optical Engineer | Análise de degradação óptica, medições |
| Incident Manager | Gestão de ciclo de vida de incidentes |
| DevOps/SRE | Saúde da plataforma, integrações |
| Security Engineer | Auditoria, RBAC, conformidade |

## Casos de Uso

1. **UC-01** — Visualizar alarmes ativos e histórico por site/dispositivo
2. **UC-02** — Receber incidentes correlacionados automaticamente
3. **UC-03** — Consultar inventário e medições ópticas
4. **UC-04** — Gerar resumo/RCA com IA baseada em evidências
5. **UC-05** — Pesquisar memória local (incidentes, runbooks, RCA)
6. **UC-06** — Auditar ações sensíveis (login, alteração de status)
7. **UC-07** — Dashboard operacional com severidade mapeada P1–P4

## Escopo

- Coleta periódica: alarmes, inventário, medições
- Armazenamento em PostgreSQL/TimescaleDB
- Correlação determinística de eventos
- API REST FastAPI + Dashboard React
- Integração LLM read-only (resumo, explicação, classificação)
- Memória local Markdown (Obsidian-compatible)
- Docker Compose para deploy local/VM
- Grafana para observabilidade interna

## Fora de Escopo (fase inicial)

- Escrita/alteração em equipamentos de rede
- Integração com ticketing externo (ServiceNow, etc.)
- Qdrant/vector search (fase futura)
- Multi-tenant SaaS
- Collector completo com produção real
- Dashboard completo com todos os widgets

## Critérios de Sucesso

- [ ] Coleta estável de alarmes sem perda > 1% em 24h
- [ ] Tempo de detecção de incidente correlacionado < 2 min após alarme
- [ ] Dashboard carrega alarmes ativos em < 3s
- [ ] RCA IA inclui evidências e score de confiança
- [ ] 100% das ações sensíveis auditadas
- [ ] Zero credenciais hardcoded no repositório
- [ ] Testes passando em CI local (`make test`)
