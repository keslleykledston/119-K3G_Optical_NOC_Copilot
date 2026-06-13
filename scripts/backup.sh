#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

# shellcheck disable=SC1091
[ -f .env ] && source .env

TIMESTAMP=$(date +%Y%m%d_%H%M%S)
BACKUP_DIR="${ROOT}/backups/${TIMESTAMP}"
mkdir -p "$BACKUP_DIR"

echo "=== K3G Backup — $TIMESTAMP ==="

# Database backup
if docker compose ps postgres-timescale 2>/dev/null | grep -q Up; then
  docker compose exec -T postgres-timescale pg_dump \
    -U "${POSTGRES_USER:-k3g}" \
    -d "${POSTGRES_DB:-k3g_noc}" \
    > "${BACKUP_DIR}/database.sql"
  echo "✓ Database backup: ${BACKUP_DIR}/database.sql"
  if docker compose ps api 2>/dev/null | grep -q Up; then
    docker compose exec -T api python3 /app/scripts/export_geomaps.py \
      > "${BACKUP_DIR}/geomaps-export.log" 2>&1 || true
    cp data/geomaps-snapshot.json "${BACKUP_DIR}/geomaps-snapshot.json" 2>/dev/null || true
    echo "✓ GeoMap GPS snapshot: ${BACKUP_DIR}/geomaps-snapshot.json"
  fi
else
  echo "○ Database backup skipped (container not running)"
fi

# Memory markdown backup
tar -czf "${BACKUP_DIR}/memory.tar.gz" -C "${ROOT}" memory/
echo "✓ Memory backup: ${BACKUP_DIR}/memory.tar.gz"

# Config backup (no secrets)
cp .env.example "${BACKUP_DIR}/env.example"
[ -f docker-compose.yml ] && cp docker-compose.yml "${BACKUP_DIR}/"
echo "✓ Config backup: ${BACKUP_DIR}/"

echo ""
echo "Backup complete: ${BACKUP_DIR}"
