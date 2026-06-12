FROM python:3.11-slim

WORKDIR /app

RUN echo "Worker skeleton — correlation engine in MVP 2" > /app/README.txt

CMD ["python", "-c", "import time; print('K3G Worker skeleton running (MVP 2)');\nwhile True: time.sleep(3600)"]
