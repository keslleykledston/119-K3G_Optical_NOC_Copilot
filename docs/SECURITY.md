# Security — K3G Optical NOC Copilot

## Princípios

1. **Read-only por padrão** — nenhum serviço altera equipamentos de rede
2. **Zero secrets no código** — apenas `.env` (nunca commitado)
3. **Defesa em profundidade** — RBAC + auditoria + rate limit

## RBAC

| Role | Permissões |
|------|------------|
| `viewer` | Leitura de alarmes, incidentes, dashboards |
| `analyst` | viewer + atualizar status de incidente |
| `engineer` | analyst + acesso a medições e RCA |
| `admin` | engineer + gestão de usuários e integrações |

## Autenticação JWT

- Tokens assinados com `JWT_SECRET` (mín. 32 chars)
- Expiração configurável (`JWT_EXPIRE_MINUTES`, default 480)
- Refresh via endpoint dedicado (fase MVP 2)
- **Nunca** armazenar JWT em `localStorage` no frontend

## Secrets

- Todas as credenciais via variáveis de ambiente
- `.env.example` documenta variáveis sem valores reais
- Smart API: `SMARTAPI_URL`, `SMARTAPI_TOKEN` (JWT, sem logar valor)
- Alternativa futura: `SMARTAPI_USERNAME`, `SMARTAPI_PASSWORD` via `/admin/login`
- LLM: `LLM_BASE_URL`, `LLM_API_KEY` (opcional)

## Smart API Collector Tokens (Phase 5.0.6)

- Tokens JWT/API-key armazenados em `smartapi_sources.token_enc` via Fernet (`INTEGRATION_ENCRYPTION_KEY`)
- Respostas API sempre retornam `token: [REDACTED]`; campo `token_configured` indica presença
- Rotação via `POST /api/v1/integrations/smartapi/{id}/rotate-token` — audita `smartapi_token_updated` sem logar valor
- Logs sanitizados: `Authorization`, `token`, `jwt`, `api_key` (`db/sanitize.py`, structlog em `api/main.py`)

## Auditoria

Toda ação sensível gera registro em `audit_logs`:

- Login/logout
- Alteração de status de incidente
- Criação/fechamento de incidente
- Consulta LLM com contexto de incidente
- Alteração de configuração
- Coletor: `collector_run_started/completed/failed/late`, `smartapi_auth_failed`, `smartapi_connection_failed`
- Integrações Smart API: `collector_config_updated`, `smartapi_endpoint_updated`, `smartapi_token_updated`, `collector_manual_test_*`

Campos: `timestamp`, `user_id`, `action`, `resource`, `details` (sanitizado), `ip`, `success`.

## Rate Limiting

- API: 100 req/min por IP (configurável)
- Smart API client: respeitar limites do upstream
- LLM: 10 req/min por usuário

## CORS

- Origens permitidas via `CORS_ORIGINS` (lista separada por vírgula)
- Default: `http://localhost:5173` (dev), domínio de produção em deploy

## Proteção de Rotas

- Rotas `/api/v1/admin/*` exigem role `admin`
- Rotas de escrita em incidentes exigem `analyst`+
- Health/version públicos sem auth
- Agent gateway: somente tools read-only registradas

## Logs sem Vazamento

- Sanitizar tokens, passwords e API keys antes de logar
- Middleware de redação em structlog
- Nunca logar corpo completo de `admin/login`

## Read-Only Policy

- Collector: apenas GET na Smart API
- IA: proibida de executar comandos SSH/SNMP/NETCONF
- Tools de simulador: apenas em ambiente `ENV=development`
