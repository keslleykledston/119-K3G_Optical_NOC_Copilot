.PHONY: setup up down logs test lint format health backup migrate clean

COMPOSE := docker compose

setup:
	@bash scripts/setup.sh

up:
	$(COMPOSE) up -d --build

down:
	$(COMPOSE) down

logs:
	$(COMPOSE) logs -f

test:
	@bash scripts/test-all.sh

test-integration:
	@if [ -z "$$TEST_DATABASE_URL" ]; then echo "ERROR: set TEST_DATABASE_URL first"; exit 1; fi
	@bash scripts/test-all.sh

lint:
	cd apps/api && python -m ruff check . 2>/dev/null || true
	cd packages/smartapi-client && python -m ruff check . 2>/dev/null || true
	cd packages/correlation-core && python -m ruff check . 2>/dev/null || true
	cd apps/collector && python -m ruff check . 2>/dev/null || true
	@if [ -d apps/dashboard/node_modules ]; then cd apps/dashboard && npm run lint; fi

format:
	cd apps/api && python -m ruff format . 2>/dev/null || true
	cd packages/smartapi-client && python -m ruff format . 2>/dev/null || true
	cd packages/correlation-core && python -m ruff format . 2>/dev/null || true
	cd apps/collector && python -m ruff format . 2>/dev/null || true

health:
	@bash scripts/healthcheck.sh

migrate:
	@bash scripts/migrate.sh

seed-topology:
	@bash scripts/seed-topology.sh

seed-correlation-rules:
	@bash scripts/seed-correlation-rules.sh

seed-optical-inventory:
	@bash scripts/seed-optical-inventory.sh

seed-runbook-templates:
	@bash scripts/seed-runbook-templates.sh

backup:
	@bash scripts/backup.sh

clean:
	$(COMPOSE) down -v
	find . -type d -name __pycache__ -exec rm -rf {} + 2>/dev/null || true
	find . -type d -name .pytest_cache -exec rm -rf {} + 2>/dev/null || true
