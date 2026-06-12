FROM python:3.11-slim

WORKDIR /app

COPY apps/weekly-hermes-report-worker/requirements.txt ./apps/weekly-hermes-report-worker/
COPY packages/db/requirements.txt ./packages/db/
COPY packages/llm-client/requirements.txt ./packages/llm-client/
RUN pip install --no-cache-dir \
    -r apps/weekly-hermes-report-worker/requirements.txt \
    -r packages/db/requirements.txt \
    -r packages/llm-client/requirements.txt

COPY apps/weekly-hermes-report-worker/src ./src
COPY packages/db ./packages/db
COPY packages/correlation-core/src ./packages/correlation-core/src
COPY packages/llm-client/src ./packages/llm-client/src

ENV PYTHONPATH=/app/src:/app/packages/db/src:/app/packages/correlation-core/src:/app/packages/llm-client/src

CMD ["python", "-m", "weekly_hermes_report_worker.main"]
