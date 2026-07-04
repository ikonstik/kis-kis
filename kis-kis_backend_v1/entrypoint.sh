#!/bin/bash
set -e

if [ "${RUN_MIGRATIONS:-true}" = "true" ]; then
  echo "Running database migrations..."
  alembic upgrade head
else
  echo "Skipping database migrations (RUN_MIGRATIONS=false)"
fi

WORKERS="${UVICORN_WORKERS:-1}"
echo "Starting application with ${WORKERS} worker(s)..."
exec uvicorn app.main:app --host 0.0.0.0 --port 8000 --workers "${WORKERS}"
