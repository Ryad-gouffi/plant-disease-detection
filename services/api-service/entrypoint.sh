#!/bin/sh
set -e

echo "[api-service] Waiting for PostgreSQL..."

until python << 'EOF'
import psycopg2, os, sys
try:
    psycopg2.connect(
        host=os.environ.get('DB_HOST', 'api-db'),
        dbname=os.environ['API_DB_NAME'],
        user=os.environ['API_DB_USER'],
        password=os.environ['API_DB_PASS'],
        port=5432
    )
    sys.exit(0)
except Exception:
    sys.exit(1)
EOF
do
  echo "[api-service] DB not ready, retrying..."
  sleep 2
done

echo "[api-service] Waiting for RabbitMQ..."
until python << 'EOF'
import pika, os, sys
try:
    params = pika.URLParameters(os.environ['RABBITMQ_URL'])
    conn = pika.BlockingConnection(params)
    conn.close()
    sys.exit(0)
except Exception:
    sys.exit(1)
EOF
do
  echo "[api-service] RabbitMQ not ready, retrying..."
  sleep 2
done

echo "[api-service] DB and RabbitMQ ready. Running migrations..."
python manage.py migrate --noinput

echo "[api-service] Starting server..."
exec gunicorn api_project.wsgi:application \
  --bind 0.0.0.0:8002 \
  --workers 2 \
  --timeout 60