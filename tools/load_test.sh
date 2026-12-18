#!/usr/bin/env bash
# R22-AC1 (Test Plan §2, Ops; R22-BR1): with 50,000 cases the queue loads in under 2 s at p95 on the VM.
# On the VM, once (the nightly reset removes the load-test lender again):
#   docker compose run --rm -e SEED_PASSWORD migrate python -m app.seed --load
#   SEED_PASSWORD=... tools/load_test.sh [api-url]        default http://localhost:8000
# LOAD_USERS (default 20) and LOAD_DURATION (default 3m) set the run. Prints the line to post on the issue.
set -euo pipefail
cd "$(dirname "$0")"
: "${SEED_PASSWORD:?set SEED_PASSWORD, the password the load-test lender was seeded with}"
API="${1:-http://localhost:8000}"
USERS="${LOAD_USERS:-20}"
DURATION="${LOAD_DURATION:-3m}"
OUT="$(mktemp -d)"
docker run --rm --network host -e SEED_PASSWORD -e LOAD_SLUG -v "$PWD/load:/mnt/load:ro" -v "$OUT:/out" \
  locustio/locust:2.37.0 -f /mnt/load/locustfile.py --headless --only-summary \
  -u "$USERS" -r 5 -t "$DURATION" --host "$API" --csv /out/r22
VM_SIZE="$(curl -fsS -H Metadata:true --max-time 2 \
  'http://169.254.169.254/metadata/instance/compute/vmSize?api-version=2021-02-01&format=text' || echo not-an-azure-vm)"
NOTE="users=$USERS duration=$DURATION vm=$VM_SIZE stats=$OUT/r22_stats.csv"
python3 - "$OUT/r22_stats.csv" "$NOTE" <<'PY'
import csv, sys, datetime
row = next(r for r in csv.DictReader(open(sys.argv[1])) if r["Name"] == "queue")
p95, n, fails = float(row["95%"]), int(row["Request Count"]), int(row["Failure Count"])
ok = n > 0 and fails == 0 and p95 < 2000
print(f"R22-AC1 · {'PASS' if ok else 'FAIL'} · <name> · {datetime.date.today()} · hosted · "
      f"queue p95={p95:.0f} ms requests={n} failures={fails} {sys.argv[2]}")
sys.exit(0 if ok else 1)
PY
