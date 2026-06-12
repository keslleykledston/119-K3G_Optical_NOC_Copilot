#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
# shellcheck source=/dev/null
source "${ROOT}/.env" 2>/dev/null || true
cd "${ROOT}"
python3 scripts/seed_runbook_templates.py
