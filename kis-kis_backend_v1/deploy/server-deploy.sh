#!/bin/bash
# Run on the server after files are uploaded to ~/kis-kis-backend
set -euo pipefail

cd ~/kis-kis-backend

COMPOSE_FILE="${COMPOSE_FILE:-docker-compose.prod.http.yml}"

echo "==> Using compose file: $COMPOSE_FILE"

if [ ! -f .env ]; then
  echo "ERROR: .env not found in $(pwd)"
  exit 1
fi

# Ensure production flags
grep -q '^APP_ENV=' .env || echo 'APP_ENV=production' >> .env
sed -i 's/^APP_ENV=.*/APP_ENV=production/' .env 2>/dev/null || true

grep -q '^ENABLE_API_DOCS=' .env || echo 'ENABLE_API_DOCS=true' >> .env
grep -q '^UVICORN_WORKERS=' .env || echo 'UVICORN_WORKERS=1' >> .env
sed -i 's/^UVICORN_WORKERS=.*/UVICORN_WORKERS=1/' .env 2>/dev/null || true
grep -q '^RUN_MIGRATIONS=' .env || echo 'RUN_MIGRATIONS=true' >> .env

echo "==> Building and starting containers..."
docker compose -f "$COMPOSE_FILE" down 2>/dev/null || true
docker compose -f "$COMPOSE_FILE" up -d --build

echo "==> Waiting for health..."
sleep 15
for i in 1 2 3 4 5; do
  if curl -sf http://127.0.0.1:8000/health/ready; then
    echo ""
    break
  fi
  echo "Retry $i/5..."
  sleep 5
done || {
  echo "Health check failed. Logs:"
  docker compose -f "$COMPOSE_FILE" logs --tail=80
  exit 1
}

echo ""
echo "==> Deployment successful!"
echo "Local:  curl http://127.0.0.1:8000/health"
echo "Public: curl http://$(curl -s ifconfig.me 2>/dev/null || hostname -I | awk '{print $1}'):8000/health"
