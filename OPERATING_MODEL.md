# K3G Optical NOC Copilot — Operating Model

## Princípios Obrigatórios

1. **Read-only por padrão** — Nenhuma alteração automática em equipamentos sem aprovação explícita
2. **Zero credenciais hardcoded** — Todas as credenciais via secrets manager
3. **Auditoria total** — Toda ação gera log auditado
4. **Teste por correção** — Cada fix deve incluir teste
5. **Memória de análise** — Toda análise relevante armazenada persistentemente
6. **IA não-destrutiva** — IA não altera produção de forma autônoma
7. **Documentação de decisões** — Toda decisão técnica em ADR

## Fluxo de Trabalho Padrão

```
Issue
  ↓
Planejamento (escopo, design, bloqueadores)
  ↓
Implementação (código, features, integrações)
  ↓
Teste (unit, integration, E2E, manual)
  ↓
Documentação (código, arquitetura, runbooks)
  ↓
Memória (RCA, lições aprendidas, conhecimento)
  ↓
Review (código, decisões, impacto)
  ↓
Merge (main branch)
```

## Atribuições de Responsabilidade

### Cada Decisão Precisa:
- Owner técnico (arquiteto ou lead do domínio)
- Justificativa (trade-offs, alternativas consideradas)
- Data de revisão (quando reavalia-se a decisão)
- Impacto (performance, segurança, manutenibilidade)

### Cada Issue Precisa:
- Objetivo claro
- Critério de aceite
- Blockers identificados
- Owner nomeado
- Data-alvo de conclusão

### Cada Deploy Precisa:
- Plano de rollback
- Healthchecks
- Métricas de sucesso
- Runbook de incident

## Governança de IA

Prioridade de ferramentas (usar a primeira disponível):

1. **Ferramental determinístico** (scripts, consultas, automação sem ML)
2. **Memória local** (Obsidian + Qdrant)
3. **Hermes** (IA local, proprietária, baixo latência, sem custo)
4. **Qwen** (IA local, código aberto, sem custo)
5. **Codex** (análise de código, refactoring, testes)
6. **Claude** (análise complexa, RCA, planejamento estratégico)

**Justificar sempre uso de Claude/Codex** — é mais caro. "Porque é bom" não é justificativa.

## Controles de Qualidade

### Antes de Merge:
- [ ] Testes passam
- [ ] SonarQube OK (ou justificativa no review)
- [ ] Documentação atualizada
- [ ] CHANGELOG adicionado
- [ ] Nenhuma credencial/PII em evidência

### Antes de Deploy:
- [ ] Code review aprovado
- [ ] Testes em staging OK
- [ ] Runbook atualizado
- [ ] Stakeholders cientes
- [ ] Plano de rollback escrito

### Monitoramento:
- Erros apontam para runbook
- Alertas nomeados (quem é paged)
- Dashboard de saúde operacional
- SLA de resposta: crítico ≤15min, alto ≤1h

## Documentação Viva

Documentação não é opcional. Vive junto ao código:

- `docs/` — arquitetura, decisões, fluxos
- `ADR/` — decision records (decisões técnicas)
- `RUNBOOK.md` — como operar em produção
- Comentários no código APENAS para o "por quê", não o "o quê"
- Issue descriptions com contexto histórico (links para ADRs/runbooks)

## Incidentes

Quando algo quebra em produção:

1. **Detecção** (alerta automático)
2. **Resposta** (page on-call, runbook)
3. **Mitigação** (fix temporário ou rollback)
4. **Resolução** (root cause fix)
5. **RCA** (post-mortem em 48h)
6. **Memória** (lição aprendida em Obsidian)
7. **Prevenção** (monitoramento + teste adicionado)

RCA segue template:
- O quê deu errado
- Por quê deu errado (chain of causation)
- Como nós não pegamos antes (monitoring gap)
- O que muda agora (fix + prevention)

## Roadmap Fases

Projeto dividido em 6 fases:

| Fase | Objetivo | Entregas | Owner |
|------|----------|----------|-------|
| 0 | Preparação | Estrutura, agentes, boards | CEO |
| 1 | MVP Operacional | Coletor Smart API, histórico | Backend + DevOps |
| 2 | Correlação | Motor de eventos, incidentes | Backend + Architect |
| 3 | IA | LLM local, RCA automática | AI Engineer + Backend |
| 4 | Memória | Obsidian + Qdrant integrado | Memory Curator |
| 5 | Integrações | Webhooks, APIs externas | Backend + Security |
| 6 | Produção | Deploy, runbooks, SLA | DevOps + NOC |

