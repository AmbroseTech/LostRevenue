#!/usr/bin/env bash
set -euo pipefail
mkdir -p backups
TS=$(date +%Y%m%d_%H%M%S)
docker compose exec -T postgres pg_dump -U "${POSTGRES_USER:-lostrevenue}" "${POSTGRES_DB:-lostrevenue}" > "backups/lostrevenue_${TS}.sql"
echo "Backup created: backups/lostrevenue_${TS}.sql"
