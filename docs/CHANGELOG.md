# Changelog

## [0.1.0] — 2026-06-11

### Added

- Estrutura inicial do monorepo K3G Optical NOC Copilot
- Documentação completa (PRD, MVP, Architecture, Security, Agents, Tools, Memory)
- Memória local com templates Obsidian-compatible
- Regras Cursor em `.cursor/rules/`
- Docker Compose com postgres-timescale, redis, api, collector, worker, dashboard, grafana
- API skeleton: `/health`, `/version`, `/api/v1/status`
- Dashboard skeleton com rotas NOC
- Collector skeleton com config loader e scheduler placeholder
- Smart API client mock
- Correlation-core com severity mapping
- Testes mínimos: healthcheck, config, severity, correlation placeholder
- Scripts: setup, healthcheck, test-all, backup
- Makefile com comandos operacionais

### Not Included

- Collector completo com Smart API real
- Dashboard completo com widgets
- Integração produção Padtec
- Autenticação JWT completa (MVP 2)
