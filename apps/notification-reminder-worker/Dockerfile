FROM python:3.11-slim

WORKDIR /app

COPY apps/notification-reminder-worker/requirements.txt ./apps/notification-reminder-worker/
COPY packages/db/requirements.txt ./packages/db/
RUN pip install --no-cache-dir \
    -r apps/notification-reminder-worker/requirements.txt \
    -r packages/db/requirements.txt

COPY apps/notification-reminder-worker/src ./src
COPY packages/db ./packages/db

ENV PYTHONPATH=/app/src:/app/packages/db/src

CMD ["python", "-m", "notification_reminder_worker.main"]
