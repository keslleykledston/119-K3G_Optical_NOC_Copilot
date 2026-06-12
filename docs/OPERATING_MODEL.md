# Operating Model — K3G Optical NOC Copilot

## Ambientes

| Ambiente | Propósito | Smart API |
|----------|-----------|-----------|
| `development` | Dev local com mocks | Mock/simulator |
| `staging` | Validação pré-produção | Lab Padtec |
| `production` | NOC operacional | Produção (read-only) |

## Ciclo de Desenvolvimento

1. Consultar `docs/` e `memory/context/` antes de alterar código
2. Implementar com testes
3. Atualizar `memory/context/current-status.md`
4. Decisões relevantes em `architecture-decisions.md`
5. `make test && make lint` antes de merge

## Operação Diária (NOC)

1. Verificar `make health`
2. Monitorar Grafana interno
3. Triagem de alarmes no dashboard
4. Incidentes correlacionados na fila de investigação
5. RCA via copiloto IA com evidências
6. Fechamento com lição aprendida em memória

## Escalação

| Severidade | SLA Ack | SLA Resolve |
|------------|---------|-------------|
| P1 | 15 min | 4h |
| P2 | 30 min | 8h |
| P3 | 2h | 24h |
| P4 | 4h | 72h |

## Backup

- Banco: `make backup` ou `scripts/backup.sh` (diário recomendado)
- Memória markdown: incluída no backup
- Retenção: 30 dias local, política externa TBD

## Incidentes da Plataforma

Se a própria plataforma falhar:

1. Verificar containers: `docker compose ps`
2. Logs: `make logs`
3. Healthcheck: `scripts/healthcheck.sh`
4. Restaurar backup se necessário
