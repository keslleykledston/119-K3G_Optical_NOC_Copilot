FROM python:3.11-slim

WORKDIR /app

COPY apps/foundation-worker/requirements.txt ./apps/foundation-worker/
COPY packages/db/requirements.txt ./packages/db/
RUN pip install --no-cache-dir -r apps/foundation-worker/requirements.txt -r packages/db/requirements.txt

COPY apps/foundation-worker/src ./src
COPY packages/db ./packages/db
COPY packages/correlation-core/src ./packages/correlation-core/src

ENV PYTHONPATH=/app/src:/app/packages/db/src:/app/packages/correlation-core/src

CMD ["python", "-m", "foundation_worker.main"]
