#!/bin/sh
set -e

echo "[dl-service] Waiting for RabbitMQ..."

until curl -s -u "${RABBITMQ_USER}:${RABBITMQ_PASS}" \
  "http://rabbitmq:15672/api/healthchecks/node" | grep -q "ok"; do
  echo "[dl-service] RabbitMQ not ready, retrying..."
  sleep 3
done

echo "[dl-service] RabbitMQ ready!"
echo "[dl-service] Starting FastAPI + worker..."

python3 worker.py &
exec uvicorn main:app --host 0.0.0.0 --port 8003