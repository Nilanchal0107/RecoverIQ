#!/usr/bin/env bash
# NFR-A1 (AD-15): nightly pg_dump of the database, copied to Azure Blob Storage in the same India region (CR-09).
#   tools/backup.sh                 dump now and upload it as recoveriq-<IST date>.dump
#   tools/backup.sh fetch FILE [D]  download the dump of IST date D (default today, i.e. last night's) to FILE
# BACKUP_BLOB_SAS_URL is the container URL with a SAS token (create, write, read), from the environment or .env.
# Nightly from cron on the VM at 02:30 India time (21:00 UTC), before the 03:00 demo reset:
#   0 21 * * * cd /path/to/RecoverIQ && tools/backup.sh >> backup.log 2>&1
# Personal fields are ciphertext in the dump (R16-BR3). Old dumps still hold erased values (OQ-31).
set -euo pipefail
cd "$(dirname "$0")/.."
SAS="${BACKUP_BLOB_SAS_URL:-$(sed -n 's/^BACKUP_BLOB_SAS_URL=//p' .env 2>/dev/null | head -1)}"
[ -n "$SAS" ] || { echo "set BACKUP_BLOB_SAS_URL (container URL with a SAS token)" >&2; exit 1; }
blob() { echo "${SAS%%\?*}/recoveriq-$1.dump?${SAS#*\?}"; }

if [ "${1:-}" = fetch ]; then
  curl -fsS -o "${2:?fetch needs a file}" "$(blob "${3:-$(TZ=Asia/Kolkata date +%F)}")"
  exit 0
fi

DAY="$(TZ=Asia/Kolkata date +%F)"
mkdir -p backups
FILE="backups/recoveriq-$DAY.dump"
docker compose exec -T db pg_dump -U postgres -Fc recoveriq > "$FILE"
curl -fsS -X PUT -H "x-ms-blob-type: BlockBlob" -H "x-ms-version: 2021-08-06" -T "$FILE" "$(blob "$DAY")"
find backups -name 'recoveriq-*.dump' -mtime +7 -delete  # shortcut: local copies kept 7 days; Blob retention is set on the container
echo "backup $FILE uploaded at $(date -Is)"
