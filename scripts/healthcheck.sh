#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

# shellcheck disable=SC1091
[ -f .env ] && source .env

PASS=0
FAIL=0

check() {
  local name="$1"
  local cmd="$2"
  if eval "$cmd" >/dev/null 2>&1; then
    echo "✓ $name"
    PASS=$((PASS + 1))
  else
    echo "✗ $name"
    FAIL=$((FAIL + 1))
  fi
}

echo "=== K3G Healthcheck ==="

check "Docker daemon" "docker info"
check "Container: postgres" "docker compose ps postgres-timescale 2>/dev/null | grep -q Up || docker ps --filter name=k3g-postgres --filter status=running -q"
check "Container: redis" "docker compose ps redis 2>/dev/null | grep -q Up || docker ps --filter name=k3g-redis --filter status=running -q"
check "Container: api" "docker compose ps api 2>/dev/null | grep -q Up || docker ps --filter name=k3g-api --filter status=running -q"
check "API /health" "curl -sf http://localhost:${API_PORT:-8000}/health"
check "API /version" "curl -sf http://localhost:${API_PORT:-8000}/version"
check "Redis ping" "docker compose exec -T redis redis-cli ping 2>/dev/null | grep -q PONG || redis-cli -h localhost ping 2>/dev/null | grep -q PONG"
check "Postgres ready" "docker compose exec -T postgres-timescale pg_isready -U ${POSTGRES_USER:-k3g} 2>/dev/null || pg_isready -h localhost -U ${POSTGRES_USER:-k3g} 2>/dev/null"

if [ -n "${SMARTAPI_URL:-}" ] && [ -n "${SMARTAPI_TOKEN:-}" ] && [ "${SMARTAPI_MOCK:-true}" != "true" ]; then
  check "Smart API /alarm/count" "curl -sf --max-time 10 -H 'Authorization: ${SMARTAPI_TOKEN}' '${SMARTAPI_URL%/}/alarm/count'"
else
  echo "○ Smart API — skipped (mock mode or not configured)"
fi

if [ -n "${LLM_BASE_URL:-}" ] && [ "${LLM_BASE_URL}" != "http://llm-host:8080" ]; then
  check "LLM remote" "curl -sf --max-time 5 ${LLM_BASE_URL}/v1/models || curl -sf --max-time 5 ${LLM_BASE_URL}/health"
else
  echo "○ LLM remote — skipped (not configured)"
fi

echo ""
echo "Results: $PASS passed, $FAIL failed"
[ "$FAIL" -eq 0 ] && exit 0 || exit 1
