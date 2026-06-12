# LLM Integration — Hermes Copilot (MVP 3.0)

## Configuração

| Variável | Descrição | Default |
|----------|-----------|---------|
| `LLM_ENABLED` | Habilita chamadas ao modelo | `false` |
| `LLM_BASE_URL` | URL OpenAI-compatible (pode incluir `/v1`) | — |
| `LLM_MODEL` | Modelo principal | — |
| `LLM_MODEL_PRIMARY` | Alias legado do modelo | — |
| `LLM_API_KEY` | API key (Bearer) | — |
| `LLM_TIMEOUT` / `LLM_TIMEOUT_SECONDS` | Timeout HTTP (s) | `60` |
| `LLM_MAX_TOKENS` | Limite de resposta | `1200` |

### Hermes (PHASE 5.0.1 — shadow mode)

| Variável | Descrição | Default |
|----------|-----------|---------|
| `HERMES_ENABLED` | Habilita Hermes Copilot | `true` |
| `HERMES_SHADOW_MODE` | Observador apenas (sem auto-ações) | `true` |
| `HERMES_REQUIRE_EVIDENCE` | Exige evidências no contexto | `true` |
| `HERMES_MIN_CONFIDENCE` | Confiança mínima (0–100) | `70` |
| `AUTO_CREATE_INCIDENT` | Criação automática de incidentes | `false` |
| `AUTO_APPROVE_RCA` | Aprovação automática de RCA | `false` |
| `AUTO_EXECUTE` | Execução automática de runbooks | `false` |

Nunca hardcodar URL ou modelo — sempre via variáveis de ambiente.

## Gateway remoto (K3G Manifest)

Produção/dev remoto via Manifest/Gateway:

```env
LLM_ENABLED=true
LLM_BASE_URL=http://devops.k3gsolutions.com.br:18088/v1
LLM_API_KEY=<token>
LLM_MODEL=local_engineer
LLM_TIMEOUT=90
LLM_MAX_TOKENS=2000
```

### Requisito de rede

A VM do NOC Copilot (`smartapipadtec`, `10.3.10.150`) acessa o gateway via IP público de saída **`108.165.140.144`**.

No host `devops.k3gsolutions.com.br`, o `llama-server` escuta em `0.0.0.0:18088`. O UFW deve permitir:

| Origem | Porta | Serviço |
|--------|-------|---------|
| `108.165.140.144` | 18088/tcp | NOC Copilot (egress público) |
| `10.3.10.0/24` | 18088/tcp | Sub-rede NOC (acesso interno) |
| `172.17.0.0/16`, `172.24.0.0/16` | 18088/tcp | Docker bridge (containers) |

Se a porta estiver bloqueada, o healthcheck retorna `connected: false` e o Hermes usa fallback determinístico.

```bash
# Teste de conectividade a partir da VM
curl -s --connect-timeout 10 \
  -H "Authorization: Bearer $LLM_API_KEY" \
  http://devops.k3gsolutions.com.br:18088/v1/models
```

## Endpoints LLM

- `GET {LLM_BASE_URL}/models` — healthcheck (`LlmClient.healthcheck`)
- `POST {LLM_BASE_URL}/chat/completions` — inferência

## Pacote

`packages/llm-client` — `LlmClient`, `HermesService`, `AiContextBuilder`

## Fluxo

1. Montar pacote determinístico (`AiContextBuilder`) com contexto DWDM/operacional
2. Sanitizar secrets/JWT/raw_payload
3. Chamar gateway OpenAI-compatible (se `LLM_ENABLED=true`)
4. Parse JSON da resposta
5. Persistir em `ai_reports` com `prompt_hash` e `sources_used`
6. Fallback determinístico se LLM indisponível

## APIs

- `GET /api/v1/ai/health` — inclui `connected`, `llm_enabled`, `shadow_mode`
- `GET /api/v1/assistant/config` — flags Hermes (read-only)
- `POST /api/v1/ai/incidents/{id}/explain`
- `POST /api/v1/ai/incidents/{id}/rca-draft`
- `POST /api/v1/ai/incidents/{id}/noc-message`
- `POST /api/v1/ai/correlations/{id}/explain`
- `POST /api/v1/ai/alarms/{id}/summarize`
- `GET /api/v1/ai/reports`
- `POST /api/v1/ai/reports/{id}/feedback`

```bash
curl http://localhost:8000/api/v1/ai/health
curl http://localhost:8000/api/v1/assistant/config
curl -X POST http://localhost:8000/api/v1/ai/incidents/{id}/explain -H "X-Tenant: default"
```

## Docker Compose

Serviços `api`, `autonomous-assistant-worker` e `daily-briefing-worker` recebem o bloco `x-llm-env` (LLM + HERMES + AUTO_*).

## Segurança

- Nunca enviar token Smart API ao LLM
- Nunca enviar secrets — `strip_secrets_from_context()`
- Logs sanitizados (`_safe_error`) — JWT/Bearer redacted
- Salvar `prompt_hash`, não prompt completo
- `sources_used` obrigatório em todo relatório

## Proibições

- IA não altera rede
- IA não fecha/cria incidentes
- IA não é fonte primária da verdade

## Persistência

Tabelas: `ai_reports`, `ai_conversations`, `ai_messages`, `ai_feedback`

## Fallback

```
IA indisponível. Use correlação, runbook e evidências existentes.
```
