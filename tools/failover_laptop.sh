#!/usr/bin/env bash
# NFR-A2 (Integration - Hosting §7): the VM is down, so run the same Docker Compose file on a laptop.
# Needs: the repository, Docker, and the VM's .env copied from the team's secret store (never committed).
#   tools/failover_laptop.sh [dump-file]   default: download last night's dump from Azure Blob
set -euo pipefail
cd "$(dirname "$0")/.."
[ -f .env ] || { echo "copy the VM's .env here first" >&2; exit 1; }
DUMP="${1:-}"
if [ -z "$DUMP" ]; then DUMP="backups/failover.dump"; mkdir -p backups; tools/backup.sh fetch "$DUMP"; fi
COMPOSE_PROFILES= docker compose up -d --wait db  # no Caddy on the laptop
COMPOSE_PROFILES= GOLDEN_DUMP="$DUMP" tools/reset_demo.sh  # same restore as the nightly reset
COMPOSE_PROFILES= docker compose up -d api
curl -fsS --retry 10 --retry-connrefused --retry-delay 2 -o /dev/null http://localhost:8000/openapi.json
cat <<MSG
API up on http://localhost:8000 from $(basename "$DUMP").
Next, by hand (NFR-A2):
  1. cd web && VITE_API_BASE_URL=http://localhost:8000 npm run dev, then sign in at http://localhost:5173 and open the queue.
  2. No tunnel reaches the laptop: replay saved provider payloads for webhooks; Razorpay test payments are also found by the poller (R10-BR4).
  3. Post: NFR-A2 · PASS · <name> · $(date +%F) · local
MSG
