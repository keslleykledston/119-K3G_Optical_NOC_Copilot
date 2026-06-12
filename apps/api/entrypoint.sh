#!/usr/bin/env bash
set -euo pipefail

cd /app/packages/db
alembic -c alembic.ini upgrade head || {
  echo "WARN: migration failed, retrying from scratch check"
  alembic -c alembic.ini upgrade head
}

cd /app
python3 /app/scripts/seed_topology.py 2>/dev/null || true
python3 /app/scripts/seed_correlation_rules.py 2>/dev/null || true
python3 /app/scripts/seed_knowledge_tags.py 2>/dev/null || true
python3 /app/scripts/seed_optical_inventory.py 2>/dev/null || true
python3 /app/scripts/seed_geomaps.py 2>/dev/null || true
python3 /app/scripts/seed_runbook_templates.py 2>/dev/null || true
python3 /app/scripts/seed_tenants.py 2>/dev/null || true
exec uvicorn api.main:app --host 0.0.0.0 --port "${API_PORT:-8000}"
