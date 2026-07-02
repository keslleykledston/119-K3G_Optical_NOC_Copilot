FROM python:3.11-slim

WORKDIR /app

COPY apps/collector/requirements.txt ./apps/collector/
COPY packages/db/requirements.txt ./packages/db/
COPY packages/smartapi-client/requirements.txt ./packages/smartapi-client/
RUN pip install --no-cache-dir \
    -r apps/collector/requirements.txt \
    -r packages/db/requirements.txt \
    -r packages/smartapi-client/requirements.txt

COPY apps/collector/src ./src
COPY apps/collector/entrypoint.sh ./entrypoint.sh
COPY packages/db ./packages/db
COPY packages/smartapi-client/src ./packages/smartapi-client/src
COPY packages/correlation-core/src ./packages/correlation-core/src
COPY packages/shared-types/src ./packages/shared-types/src

ENV PYTHONPATH=/app/src:/app/packages/db/src:/app/packages/smartapi-client/src:/app/packages/correlation-core/src:/app/packages/shared-types/src

RUN chmod +x /app/entrypoint.sh
ENTRYPOINT ["/app/entrypoint.sh"]
