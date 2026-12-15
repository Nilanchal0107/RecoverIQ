#!/usr/bin/env bash
# Reset the demo database to the golden dump (Seed Data Spec §5 Reset; NFR-A10).
#   tools/reset_demo.sh golden   take the golden dump right after a clean seed (python -m app.seed)
#   tools/reset_demo.sh          reset: stop API, drop and recreate the database, restore, migrate, start API
# Nightly, from cron on the VM at 03:00 India time (Decision Log 2026-12-07):
#   0 3 * * * TZ=Asia/Kolkata cd /path/to/RecoverIQ && tools/reset_demo.sh >> reset.log 2>&1
# The golden dump holds synthetic data only and stays on the VM, outside the repository.
set -euo pipefail
cd "$(dirname "$0")/.."
GOLDEN="${GOLDEN_DUMP:-golden.dump}"
DB=recoveriq
psql_admin() { docker compose exec -T db psql -U postgres -v ON_ERROR_STOP=1 "$@"; }

if [ "${1:-}" = golden ]; then
  docker compose exec -T db pg_dump -U postgres -Fc "$DB" > "$GOLDEN"
  echo "golden dump written to $GOLDEN"
  exit 0
fi

[ -s "$GOLDEN" ] || { echo "no golden dump at $GOLDEN: run '$0 golden' after a clean seed" >&2; exit 1; }
docker compose stop api
psql_admin -d postgres -c "DROP DATABASE IF EXISTS $DB WITH (FORCE)" -c "CREATE DATABASE $DB"
docker compose exec -T db pg_restore -U postgres -d "$DB" --no-owner --role=postgres < "$GOLDEN"
docker compose run --rm migrate  # applies any migration newer than the dump
docker compose start api  # the simulated offset is part of the dump, taken after the clock was cleared
echo "demo reset from $GOLDEN at $(date -Is)"
