FROM python:3.11-slim

WORKDIR /app

COPY apps/correlation-worker/requirements.txt ./apps/correlation-worker/
COPY packages/db/requirements.txt ./packages/db/
RUN pip install --no-cache-dir \
    -r apps/correlation-worker/requirements.txt \
    -r packages/db/requirements.txt

COPY apps/correlation-worker/src ./src
COPY packages/db ./packages/db
COPY packages/correlation-core/src ./packages/correlation-core/src
COPY packages/shared-types/src ./packages/shared-types/src
COPY data ./data

ENV PYTHONPATH=/app/src:/app/packages/db/src:/app/packages/correlation-core/src:/app/packages/shared-types/src

CMD ["python", "-m", "correlation_worker.main"]
