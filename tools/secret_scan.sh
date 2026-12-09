#!/usr/bin/env bash
# Secret scan across git history, working tree, docs vault, and database dump (R16-BR5, R16-AC6).
# Usage: ./tools/secret_scan.sh --dump /path/to/pg_dump.sql [--allow-no-dump]
set -euo pipefail

DUMP_FILE=""
ALLOW_NO_DUMP=0

while [[ $# -gt 0 ]]; do
  case "$1" in
    --dump) DUMP_FILE="${2:?missing value for --dump}"; shift 2 ;;
    --allow-no-dump) ALLOW_NO_DUMP=1; shift ;;
    *) echo "Unknown argument: $1" >&2; exit 2 ;;
  esac
done

command -v gitleaks >/dev/null 2>&1 || {
  echo "ERROR: gitleaks is not installed on PATH (Test Plan §2, R16-AC6)." >&2
  exit 1
}

echo "==> R16-AC6: gitleaks git repository scan"
gitleaks git --verbose --redact

echo "==> R16-AC6: gitleaks Obsidian vault scan (docs/)"
gitleaks dir docs --verbose --redact

# Also scan modified tracked files and untracked non-ignored files in the working tree.
mapfile -d '' dirty_files < <(git ls-files -m -o --exclude-standard -z)
if (( ${#dirty_files[@]} > 0 )); then
  tmp_dirty="$(mktemp -d)"
  trap 'rm -rf "$tmp_dirty"' EXIT
  for f in "${dirty_files[@]}"; do
    [[ -f "$f" ]] || continue
    mkdir -p "$tmp_dirty/$(dirname "$f")"
    cp "$f" "$tmp_dirty/$f"
  done
  echo "==> R16-AC6: gitleaks uncommitted working-tree scan (${#dirty_files[@]} file(s))"
  gitleaks dir "$tmp_dirty" --verbose --redact
fi

if [[ -n "$DUMP_FILE" ]]; then
  [[ -f "$DUMP_FILE" ]] || { echo "FAIL: Dump file not found: $DUMP_FILE" >&2; exit 1; }
  echo "==> R16-AC6: gitleaks database dump scan ($DUMP_FILE)"
  gitleaks dir "$DUMP_FILE" --verbose --redact
elif [[ "$ALLOW_NO_DUMP" -eq 1 ]]; then
  echo "WARN: Database dump scan skipped (--allow-no-dump)."
else
  echo "FAIL: Pass --dump <pg_dump.sql> to complete R16-AC6 database dump scan." >&2
  exit 1
fi
