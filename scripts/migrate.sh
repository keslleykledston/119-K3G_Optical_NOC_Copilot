#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"

# shellcheck disable=SC1091
[ -f "$ROOT/.env" ] && source "$ROOT/.env"

if docker ps --filter name=k3g-api --filter status=running -q | grep -q .; then
  docker exec k3g-api sh -c 'cd /app/packages/db && alembic -c alembic.ini upgrade head'
else
  cd "$ROOT/packages/db"
  if command -v alembic >/dev/null 2>&1; then
    alembic -c alembic.ini upgrade head
  else
    echo "ERROR: alembic not found and k3g-api is not running. Start the stack first: docker compose up -d api" >&2
    exit 1
  fi
fi
echo "Migrations applied."
