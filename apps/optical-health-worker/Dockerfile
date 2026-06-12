FROM python:3.11-slim

WORKDIR /app

COPY apps/optical-health-worker/requirements.txt ./apps/optical-health-worker/
COPY packages/db/requirements.txt ./packages/db/
RUN pip install --no-cache-dir \
    -r apps/optical-health-worker/requirements.txt \
    -r packages/db/requirements.txt

COPY apps/optical-health-worker/src ./src
COPY packages/db ./packages/db

ENV PYTHONPATH=/app/src:/app/packages/db/src

CMD ["python", "-m", "optical_health_worker.main"]
