#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT/packages/db"

# shellcheck disable=SC1091
[ -f "$ROOT/.env" ] && source "$ROOT/.env"

alembic -c alembic.ini upgrade head
echo "Migrations applied."
