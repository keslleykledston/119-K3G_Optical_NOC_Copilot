FROM python:3.11-slim

WORKDIR /app

COPY apps/integration-delivery-worker/requirements.txt ./apps/integration-delivery-worker/
COPY packages/db/requirements.txt ./packages/db/
RUN pip install --no-cache-dir \
    -r apps/integration-delivery-worker/requirements.txt \
    -r packages/db/requirements.txt

COPY apps/integration-delivery-worker/src ./src
COPY packages/db ./packages/db

ENV PYTHONPATH=/app/src:/app/packages/db/src

CMD ["python", "-m", "integration_delivery_worker.main"]
