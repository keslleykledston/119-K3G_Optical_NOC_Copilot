#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

# shellcheck disable=SC1091
[ -f .env ] && source .env

if docker ps --filter name=k3g-api --filter status=running -q | grep -q .; then
  docker exec k3g-api python3 /app/scripts/seed_optical_inventory.py
else
  export PYTHONPATH="${ROOT}/packages/db/src:${PYTHONPATH:-}"
  python3 "${ROOT}/scripts/seed_optical_inventory.py"
fi
echo "Optical inventory seed complete."
