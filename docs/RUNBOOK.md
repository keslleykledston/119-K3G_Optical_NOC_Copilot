# Runbook — Operação Inicial

## Subir o Projeto

```bash
cd /opt/k3g-optical-copilot
make setup
make up
make health
```

## Verificar Serviços

| Serviço | URL | Porta |
|---------|-----|-------|
| API | http://localhost:8000/health | 8000 |
| Dashboard | http://localhost:5173 | 5173 |
| Grafana | http://localhost:3000 | 3000 |
| Postgres | localhost:5432 | 5432 |
| Redis | localhost:6379 | 6379 |

## Troubleshooting

### API não responde

```bash
docker compose logs api
curl -s http://localhost:8000/health
```

### Collector parado

```bash
docker compose logs collector
# Verificar SMARTAPI_BASE_URL no .env
```

### LLM indisponível

- Copiloto usa fallback determinístico
- Verificar `LLM_BASE_URL` em `.env`
- `scripts/healthcheck.sh` reporta status

### Banco não conecta

```bash
docker compose ps postgres-timescale
docker compose exec postgres-timescale pg_isready
```

## Backup e Restore

```bash
make backup
# Arquivos em backups/YYYY-MM-DD/
```

## Modo Read-Only

Confirmar `READ_ONLY_MODE=true` em produção. Collector não deve ter endpoints de escrita configurados.
