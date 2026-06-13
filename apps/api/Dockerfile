FROM python:3.11-slim

WORKDIR /app

RUN apt-get update && apt-get install -y --no-install-recommends curl && rm -rf /var/lib/apt/lists/*

COPY apps/api/requirements.txt ./apps/api/
COPY packages/db/requirements.txt ./packages/db/
RUN pip install --no-cache-dir -r apps/api/requirements.txt -r packages/db/requirements.txt

COPY apps/api/src ./src
COPY apps/api/tests ./apps/api/tests
COPY apps/api/entrypoint.sh ./entrypoint.sh
COPY packages/db ./packages/db
COPY packages/correlation-core/src ./packages/correlation-core/src
COPY packages/smartapi-client/src ./packages/smartapi-client/src
COPY packages/shared-types/src ./packages/shared-types/src
COPY packages/llm-client/src ./packages/llm-client/src
COPY packages/llm-client/tests ./packages/llm-client/tests
COPY data ./data
COPY scripts/seed_topology.py ./scripts/seed_topology.py
COPY scripts/seed_correlation_rules.py ./scripts/seed_correlation_rules.py
COPY scripts/seed_knowledge_tags.py ./scripts/seed_knowledge_tags.py
COPY scripts/seed_optical_inventory.py ./scripts/seed_optical_inventory.py
COPY scripts/seed_runbook_templates.py ./scripts/seed_runbook_templates.py
COPY scripts/seed_tenants.py ./scripts/seed_tenants.py
COPY scripts/seed_geomaps.py ./scripts/seed_geomaps.py
COPY scripts/export_geomaps.py ./scripts/export_geomaps.py
COPY scripts/repair_db_schema.py ./scripts/repair_db_schema.py

ENV PYTHONPATH=/app/src:/app/packages/db/src:/app/packages/correlation-core/src:/app/packages/smartapi-client/src:/app/packages/shared-types/src:/app/packages/llm-client/src

RUN chmod +x /app/entrypoint.sh

EXPOSE 8000

HEALTHCHECK CMD curl -f http://localhost:8000/health || exit 1

ENTRYPOINT ["/app/entrypoint.sh"]
