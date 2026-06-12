#!/usr/bin/env bash
# Probe Smart API connectivity (read-only). Never prints token.
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

# shellcheck disable=SC1091
[ -f .env ] && source .env

if [ -z "${SMARTAPI_URL:-}" ] || [ -z "${SMARTAPI_TOKEN:-}" ]; then
  echo "ERROR: SMARTAPI_URL and SMARTAPI_TOKEN required in .env"
  exit 1
fi

if [ "${SMARTAPI_MOCK:-true}" = "true" ]; then
  echo "WARN: SMARTAPI_MOCK=true — set false to probe real API"
fi

BASE="${SMARTAPI_URL%/}"
AUTH="Authorization: ${SMARTAPI_TOKEN}"

echo "=== Smart API Probe ==="
echo "Base: $BASE"

for path in alarm/count alarm/summary alarm/state inventory/state measures/state; do
  code=$(curl -sS -o /tmp/probe.json -w "%{http_code}" --max-time 15 -H "$AUTH" "${BASE}/${path}" || echo "000")
  size=$(wc -c < /tmp/probe.json 2>/dev/null || echo 0)
  echo "GET /$path -> HTTP $code (${size} bytes)"
done

echo "=== Done ==="
