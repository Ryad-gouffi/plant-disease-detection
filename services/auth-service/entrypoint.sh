#!/bin/sh
set -e

echo "[auth-service] Waiting for PostgreSQL..."

until python << 'EOF'
import psycopg2, os, sys
try:
    psycopg2.connect(
        host=os.environ.get('DB_HOST', 'auth-db'),
        dbname=os.environ['AUTH_DB_NAME'],
        user=os.environ['AUTH_DB_USER'],
        password=os.environ['AUTH_DB_PASS'],
        port=5432
    )
    sys.exit(0)
except Exception as e:
    sys.exit(1)
EOF
do
  echo "[auth-service] DB not ready, retrying..."
  sleep 2
done

echo "[auth-service] DB is ready. Running migrations..."
python manage.py migrate --noinput

echo "[auth-service] Starting server..."
exec gunicorn auth_project.wsgi:application \
  --bind 0.0.0.0:8001 \
  --workers 2 \
  --timeout 60