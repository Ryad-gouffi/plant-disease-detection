#!/bin/sh
set -e

echo "[ui-service] Waiting for auth-service..."
until curl -sf http://auth-service:8001/auth/health/ > /dev/null 2>&1; do
  echo "[ui-service] auth-service not ready, retrying in 3s..."
  sleep 3
done

echo "[ui-service] Waiting for api-service..."
until curl -sf http://api-service:8002/api/health/ > /dev/null 2>&1; do
  echo "[ui-service] api-service not ready, retrying in 3s..."
  sleep 3
done

echo "[ui-service] All services ready. Starting Django..."
exec gunicorn ui_project.wsgi:application \
  --bind 0.0.0.0:8000 \
  --workers 2 \
  --timeout 60