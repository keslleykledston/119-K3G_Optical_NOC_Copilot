FROM python:3.11-slim

WORKDIR /app

COPY apps/autonomous-assistant-worker/requirements.txt ./apps/autonomous-assistant-worker/
COPY packages/db/requirements.txt ./packages/db/
COPY packages/llm-client/requirements.txt ./packages/llm-client/
RUN pip install --no-cache-dir \
    -r apps/autonomous-assistant-worker/requirements.txt \
    -r packages/db/requirements.txt \
    -r packages/llm-client/requirements.txt

COPY apps/autonomous-assistant-worker/src ./src
COPY packages/db ./packages/db
COPY packages/llm-client/src ./packages/llm-client/src

ENV PYTHONPATH=/app/src:/app/packages/db/src:/app/packages/llm-client/src

CMD ["python", "-m", "autonomous_assistant_worker.main"]
