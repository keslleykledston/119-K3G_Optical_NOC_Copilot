FROM python:3.11-slim

WORKDIR /app

COPY apps/daily-briefing-worker/requirements.txt ./apps/daily-briefing-worker/
COPY packages/db/requirements.txt ./packages/db/
COPY packages/llm-client/requirements.txt ./packages/llm-client/
RUN pip install --no-cache-dir \
    -r apps/daily-briefing-worker/requirements.txt \
    -r packages/db/requirements.txt \
    -r packages/llm-client/requirements.txt

COPY apps/daily-briefing-worker/src ./src
COPY packages/db ./packages/db
COPY packages/correlation-core/src ./packages/correlation-core/src
COPY packages/llm-client/src ./packages/llm-client/src

ENV PYTHONPATH=/app/src:/app/packages/db/src:/app/packages/correlation-core/src:/app/packages/llm-client/src

CMD ["python", "-m", "daily_briefing_worker.main"]
