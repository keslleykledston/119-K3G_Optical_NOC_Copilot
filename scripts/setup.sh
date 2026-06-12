#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

echo "=== K3G Optical NOC Copilot — Setup ==="

# Validate dependencies
MISSING=()
command -v docker >/dev/null 2>&1 || MISSING+=("docker")
command -v docker compose >/dev/null 2>&1 || command -v docker-compose >/dev/null 2>&1 || MISSING+=("docker compose")
command -v python3 >/dev/null 2>&1 || MISSING+=("python3")

if [ ${#MISSING[@]} -gt 0 ]; then
  echo "ERROR: Missing dependencies: ${MISSING[*]}"
  exit 1
fi

echo "✓ Docker and Python3 found"

# Create .env if not exists
if [ ! -f .env ]; then
  cp .env.example .env
  echo "✓ Created .env from .env.example — edit with your values"
else
  echo "✓ .env already exists"
fi

# Ensure directories
mkdir -p backups memory/incidents memory/rca memory/runbooks memory/decisions memory/lessons-learned
echo "✓ Directories ensured"

# Python venv (optional, for local dev without Docker)
if [ ! -d .venv ]; then
  if python3 -m venv .venv 2>/dev/null; then
    echo "✓ Created Python virtual environment"
  else
    echo "⚠ venv unavailable — install python3-venv or use Docker"
    echo "  apt install python3-venv python3-pip"
  fi
fi

if [ -f .venv/bin/activate ]; then
  # shellcheck disable=SC1091
  source .venv/bin/activate
  pip install -q -r apps/api/requirements.txt
  pip install -q -r apps/collector/requirements.txt
  pip install -q -r packages/smartapi-client/requirements.txt
  pip install -q -r packages/correlation-core/requirements.txt
  echo "✓ Python dependencies installed"
elif command -v pip3 >/dev/null 2>&1; then
  pip3 install -q -r apps/api/requirements.txt
  pip3 install -q -r apps/collector/requirements.txt
  pip3 install -q packages/smartapi-client/requirements.txt
  pip3 install -q -r packages/correlation-core/requirements.txt
  echo "✓ Python dependencies installed (system pip3)"
else
  echo "⚠ pip not available — Python deps will install via Docker on make up"
fi

# Dashboard dependencies
if command -v npm >/dev/null 2>&1; then
  if [ ! -d apps/dashboard/node_modules ]; then
    cd apps/dashboard && npm install --silent
    cd "$ROOT"
    echo "✓ Dashboard dependencies installed"
  else
    echo "✓ Dashboard node_modules exists"
  fi
else
  echo "⚠ npm not found — dashboard deps will install via Docker"
fi

echo ""
echo "=== Setup complete ==="
echo "Next steps:"
echo "  1. Edit .env with your configuration"
echo "  2. make up      — start all services"
echo "  3. make health  — verify health"
echo "  4. make test    — run tests"
