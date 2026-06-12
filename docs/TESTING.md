# Testing — K3G Optical NOC Copilot

## Estratégia

| Camada | Ferramenta | Escopo |
|--------|------------|--------|
| Unit | pytest | Parsers, regras, workers (sem DB) |
| Integration | pytest + PostgreSQL | API endpoints, repositórios |
| Frontend | vitest | Componentes, rotas |
| E2E | playwright (futuro) | Fluxos NOC críticos |

## Regra crítica: TEST_DATABASE_URL

**Nunca** usar o banco dev/prod nos testes de integração.

```bash
export TEST_DATABASE_URL="postgresql+psycopg2://k3g:changeme@localhost:5432/k3g_test"
make test-integration
```

Se `TEST_DATABASE_URL` **não** estiver definido:

- Testes que precisam de PostgreSQL são **pulados** (`pytest.skip`)
- `make test` executa apenas testes unitários seguros
- Workers e produção **não** são afetados

Helper: `packages/db/src/db/testing.py` → `require_test_database_url()`

## Comandos

```bash
make test              # unitários + integração (integração skipped sem TEST_DATABASE_URL)
make test-integration  # exige TEST_DATABASE_URL
make lint
make health            # healthcheck operacional
```

## Estrutura

```text
apps/api/tests/
apps/collector/tests/
apps/correlation-worker/tests/
packages/db/tests/
packages/correlation-core/tests/
packages/smartapi-client/tests/
packages/llm-client/tests/
```

## Regressão

Ao corrigir bug, adicionar teste:

```python
# Regression: correlation-worker crash loop — structlog kwargs on stdlib Logger
def test_correlation_worker_startup_log_does_not_raise():
    ...
```

## CI local recomendado

1. Criar banco `k3g_test` dedicado
2. Exportar `TEST_DATABASE_URL`
3. `make test-integration`
4. `make up && make health`
