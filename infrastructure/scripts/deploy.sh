#!/usr/bin/env bash
set -euo pipefail

# Production deployment script for LostRevenue
# Validates required environment variables/secrets and deploys via Docker Compose.

if [ ! -f .env ]; then
  echo "ERROR: .env file not found. Copy .env.example to .env and configure production secrets."
  exit 1
fi

set -a
source .env
set +a

if [ -z "${SECRET_KEY:-}" ] || [ "${SECRET_KEY}" = "change-me-in-production-use-64-char-random-hex" ]; then
  echo "ERROR: SECRET_KEY must be set to a strong random value in .env"
  exit 1
fi

if [ "${PAYMENT_PROVIDER:-local}" = "pesapal" ]; then
  if [ -z "${PESAPAL_CONSUMER_KEY:-}" ] || [ -z "${PESAPAL_CONSUMER_SECRET:-}" ]; then
    echo "ERROR: PAYMENT_PROVIDER=pesapal requires PESAPAL_CONSUMER_KEY and PESAPAL_CONSUMER_SECRET."
    exit 1
  fi
fi

echo "==> Validating Docker Compose production configuration..."
docker compose -f docker-compose.yml -f docker-compose.prod.yml config -q

echo "==> Building and deploying LostRevenue containers..."
docker compose -f docker-compose.yml -f docker-compose.prod.yml up -d --build --remove-orphans

echo "==> Waiting for backend health check..."
for i in $(seq 1 30); do
  if curl -fsS http://127.0.0.1/health >/dev/null 2>&1 || curl -fsS http://127.0.0.1:8080/health >/dev/null 2>&1; then
    echo "==> Deployment healthy!"
    exit 0
  fi
  sleep 2
done

echo "WARNING: Health check did not respond within 60s. Check 'docker compose logs'."
exit 1
