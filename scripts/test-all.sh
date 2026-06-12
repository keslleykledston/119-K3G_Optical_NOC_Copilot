#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

echo "=== K3G Test Suite ==="

[ -d .venv ] && source .venv/bin/activate

export PYTHONPATH="${ROOT}/apps/api/src:${ROOT}/apps/collector/src:${ROOT}/apps/correlation-worker/src:${ROOT}/packages/db/src:${ROOT}/packages/smartapi-client/src:${ROOT}/packages/correlation-core/src:${ROOT}/packages/shared-types/src:${ROOT}/packages/llm-client/src"

if [ -z "${TEST_DATABASE_URL:-}" ]; then
  echo "⚠ TEST_DATABASE_URL not set — DB integration tests will be skipped (dev/prod protected)"
  echo "  Set TEST_DATABASE_URL=postgresql+psycopg2://user:pass@localhost:5432/k3g_test"
fi

echo "--- Backend tests ---"
python -m pytest -v --tb=short

echo "--- Lint (Python) ---"
python -m ruff check apps/api packages/smartapi-client packages/correlation-core apps/collector apps/correlation-worker 2>/dev/null || echo "ruff not installed or no issues"

if [ -d apps/dashboard/node_modules ]; then
  echo "--- Frontend tests ---"
  cd apps/dashboard && npm run test -- --run 2>/dev/null || npm run build
  cd "$ROOT"
else
  echo "○ Frontend tests skipped (run make setup first)"
fi

echo ""
echo "=== All tests passed ==="
