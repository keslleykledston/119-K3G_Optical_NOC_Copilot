# K3G Optical NOC Copilot

Plataforma de observabilidade óptica para a **Smart API Padtec**. Coleta alarmes, inventário e medições em modo **read-only**, correlaciona eventos, gera incidentes e oferece copiloto IA via llama.cpp remoto.

## Stack

| Camada | Tecnologia |
|--------|------------|
| Backend | Python 3.11, FastAPI, SQLAlchemy, Alembic |
| Frontend | React, Vite, TypeScript, TailwindCSS |
| Banco | PostgreSQL + TimescaleDB |
| Cache | Redis |
| IA | llama.cpp (OpenAI-compatible) |
| Deploy | Docker Compose |

## Início Rápido

```bash
cd /opt/k3g-optical-copilot

# 1. Setup (cria .env, instala deps)
make setup

# 2. Editar .env com suas configurações
# cp .env.example .env  # já feito pelo setup

# 3. Subir todos os serviços
make up

# 4. Verificar saúde
make health

# 5. Rodar testes
make test
```

## Serviços

| Serviço | URL | Porta |
|---------|-----|-------|
| API | http://localhost:8000/health | 8000 |
| Dashboard | http://localhost:5173 | 5173 |
| Grafana | http://localhost:3000 | 3000 |
| PostgreSQL | localhost | 5432 |
| Redis | localhost | 6379 |

## Comandos

```bash
make setup    # Instalar dependências e criar .env
make up       # Subir Docker Compose
make down     # Parar serviços
make logs     # Ver logs
make test     # Rodar todos os testes
make lint     # Lint Python + frontend
make format   # Formatar código
make health   # Healthcheck completo
make backup   # Backup DB + memória
```

## Estrutura

```text
apps/           # api, collector, worker, dashboard, agent-gateway
packages/       # smartapi-client, correlation-core, shared-types
memory/         # Memória local Markdown (Obsidian)
tools/          # Catálogo de tools para agent gateway
docs/           # Documentação completa
.cursor/rules/  # Regras Cursor para desenvolvimento
```

## Documentação

- [PRD](docs/PRD.md) — Requisitos de produto
- [MVP](docs/MVP.md) — Fases de entrega
- [Architecture](docs/ARCHITECTURE.md) — Arquitetura
- [Security](docs/SECURITY.md) — Segurança e RBAC
- [Agents](docs/AGENTS.md) — Personas de desenvolvimento
- [Tools](docs/TOOLS.md) — Catálogo de tools
- [Handoff](docs/HANDOFF.md) — Status atual

## Fase Atual

**MVP 1.5** — Dashboard operacional NOC com auto-refresh 30s.

- `/dashboard` — cards, saúde, alarmes críticos
- `/alarms` — tabela com filtros e ordenação
- `/devices` — inventário enriquecido
- `/metrics` — gráficos Recharts

Próximo: **MVP 2** — correlação + incidentes.

## Regras

1. Read-only por padrão
2. Nunca hardcodar credenciais
3. Toda ação sensível gera auditoria
4. Todo bug corrigido gera teste de regressão
5. IA não executa alteração em rede

## Licença

Proprietário — K3G
