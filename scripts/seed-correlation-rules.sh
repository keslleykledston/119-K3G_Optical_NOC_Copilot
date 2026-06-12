#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

# shellcheck disable=SC1091
[ -f .env ] && source .env

export PYTHONPATH="${ROOT}/packages/db/src:${PYTHONPATH:-}"
python3 "${ROOT}/scripts/seed_correlation_rules.py"
echo "Correlation rules seed complete."
