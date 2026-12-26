#!/bin/sh
set -e

echo "[privacylens-backend] Ensuring upload directory permissions (backend RW, analyzer-worker RO)..."
mkdir -p "${UPLOAD_DIR:-/app/uploads}"
chgrp 10001 "${UPLOAD_DIR:-/app/uploads}" 2>/dev/null || true
chmod 750 "${UPLOAD_DIR:-/app/uploads}" 2>/dev/null || true

echo "[privacylens-backend] Waiting for PostgreSQL to accept connections..."
python -c "
import sys, time, os
from sqlalchemy import create_engine, text

url = os.environ.get('DATABASE_URL', '').strip()
if url.startswith('postgres://'):
    url = 'postgresql+psycopg://' + url[len('postgres://'):]
elif url.startswith('postgresql://'):
    url = 'postgresql+psycopg://' + url[len('postgresql://'):]
for attempt in range(1, 31):
    try:
        eng = create_engine(url, pool_pre_ping=True)
        with eng.connect() as conn:
            conn.execute(text('SELECT 1'))
        eng.dispose()
        print(f'[privacylens-backend] PostgreSQL ready (attempt {attempt}).')
        sys.exit(0)
    except Exception as exc:
        print(f'[privacylens-backend] Waiting for DB ({attempt}/30): {type(exc).__name__}')
        time.sleep(1)
sys.exit(1)
"

echo "[privacylens-backend] Running Alembic database migrations..."
alembic upgrade head

if [ "${DEMO_MODE_ENABLED:-true}" = "true" ]; then
  echo "[privacylens-backend] Seeding idempotent DEMO dataset..."
  python -m app.database.seed
fi

PORT="${PORT:-8000}"
if [ "${ENVIRONMENT:-development}" = "production" ]; then
  echo "[privacylens-backend] Starting Uvicorn (production) on 0.0.0.0:${PORT}..."
  exec uvicorn app.main:app --host 0.0.0.0 --port "${PORT}"
else
  echo "[privacylens-backend] Starting Uvicorn (dev reload) on 0.0.0.0:${PORT} (watching app/ only)..."
  exec uvicorn app.main:app --host 0.0.0.0 --port "${PORT}" --reload --reload-dir app
fi
