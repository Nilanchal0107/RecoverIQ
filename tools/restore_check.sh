#!/usr/bin/env bash
# NFR-A1 (Test Plan §4 Operations checks): restore last night's dump into a fresh container and run the chain check.
#   tools/restore_check.sh [dump-file]   default: download last night's dump from Azure Blob (tools/backup.sh fetch)
# The fresh container is the compose service `restore-check` (profile "restore"); it and its volume are removed after.
set -euo pipefail
cd "$(dirname "$0")/.."
DUMP="${1:-}"
if [ -z "$DUMP" ]; then DUMP="$(mktemp)"; tools/backup.sh fetch "$DUMP"; fi
[ -s "$DUMP" ] || { echo "no dump at $DUMP" >&2; exit 1; }
rc() { docker compose --profile restore "$@"; }
trap 'rc rm -sfv restore-check >/dev/null 2>&1' EXIT
rc up -d --wait restore-check
rc exec -T restore-check psql -U postgres -v ON_ERROR_STOP=1 -c "CREATE DATABASE recoveriq"
# Roles are not in a dump, so grants are skipped; the check reads as the owner.
rc exec -T restore-check pg_restore -U postgres -d recoveriq --no-owner --no-privileges --exit-on-error < "$DUMP"
rc run --rm --no-deps -e MIGRATION_DATABASE_URL=postgresql://postgres:restore-check-only@restore-check:5432/recoveriq \
  migrate python -m app.chain_check
echo "NFR-A1 · PASS · <name> · $(date +%F) · hosted · restored $(basename "$DUMP") into a fresh container; chain check ok"
