#!/usr/bin/env bash
# Ops verification checks for TK-04 (Test Plan §2–§3: R16-AC4, R16-AC6, CR-09).
# Usage:
#   ./tools/verify_tk04.sh [--api-url https://api.example.me] [--web-url https://recover-iq-nine.vercel.app] [--dump /path/to/dump.sql] [--allow-no-dump]
set -euo pipefail

API_URL="${PUBLIC_BASE_URL:-}"
WEB_URL="https://recover-iq-nine.vercel.app"
SCAN_ARGS=()

while [[ $# -gt 0 ]]; do
  case "$1" in
    --api-url) API_URL="${2:?missing value for --api-url}"; shift 2 ;;
    --web-url) WEB_URL="${2:?missing value for --web-url}"; shift 2 ;;
    --dump) SCAN_ARGS+=(--dump "${2:?missing value for --dump}"); shift 2 ;;
    --allow-no-dump) SCAN_ARGS+=(--allow-no-dump); shift ;;
    *) echo "Unknown argument: $1" >&2; exit 2 ;;
  esac
done

echo "==> Vault link check"
python3 tools/check_vault_links.py

./tools/secret_scan.sh "${SCAN_ARGS[@]}"

if [[ -z "$API_URL" ]]; then
  echo "SKIP: No --api-url / PUBLIC_BASE_URL supplied; skipping live R16-AC4 TLS/CORS checks."
  exit 0
fi

API_URL="${API_URL%/}"
API_HOST="${API_URL#https://}"
API_HOST="${API_HOST#http://}"
API_HOST="${API_HOST%%/*}"

echo "==> R16-AC4: HTTP redirects to HTTPS (http://$API_HOST)"
http_status_and_loc="$(curl -sS -o /dev/null -w '%{http_code} %{redirect_url}' "http://${API_HOST}/openapi.json")"
http_code="${http_status_and_loc%% *}"
redirect_url="${http_status_and_loc#* }"
echo "HTTP response: $http_status_and_loc"
case "$http_code" in
  301|302|307|308) ;;
  *) echo "FAIL: Expected HTTP redirect (301/302/307/308), got $http_code" >&2; exit 1 ;;
esac
if [[ "$redirect_url" != "https://${API_HOST}/"* ]]; then
  echo "FAIL: Expected redirect to https://${API_HOST}/..., got $redirect_url" >&2
  exit 1
fi

echo "==> R16-AC4: TLS 1.1 refused by server (${API_HOST}:443)"
# SECLEVEL=0 ensures OpenSSL 3 actually sends a TLS 1.1 ClientHello instead of failing client-side.
if tls11_out="$(openssl s_client -connect "${API_HOST}:443" -servername "${API_HOST}" -tls1_1 -cipher 'DEFAULT@SECLEVEL=0' </dev/null 2>&1)"; then
  echo "FAIL: TLS 1.1 connection succeeded; expected refusal (R16-BR4)" >&2
  exit 1
fi
echo "$tls11_out" | grep -qiE "protocol version|unsupported protocol|handshake failure|alert" || {
  echo "FAIL: Expected TLS protocol rejection from ${API_HOST}:443, got:" >&2
  echo "$tls11_out" >&2
  exit 1
}
echo "PASS: TLS 1.1 refused"

echo "==> R16-AC4: TLS 1.2+ accepted (${API_HOST}:443)"
curl -fsS --tlsv1.2 "https://${API_HOST}/openapi.json" >/dev/null
echo "PASS: TLS 1.2+ accepted"

echo "==> CR-09 / CORS: Vercel origin allowed (${WEB_URL} -> https://${API_HOST})"
cors_headers="$(curl -fsSI -X OPTIONS \
  -H "Origin: ${WEB_URL}" \
  -H "Access-Control-Request-Method: POST" \
  -H "Access-Control-Request-Headers: Authorization, Content-Type, Last-Event-ID" \
  "https://${API_HOST}/api/auth/login")"
echo "$cors_headers" | grep -iq "access-control-allow-origin: ${WEB_URL}" || {
  echo "FAIL: Missing Access-Control-Allow-Origin: ${WEB_URL}" >&2
  exit 1
}
echo "PASS: CORS preflight allows ${WEB_URL}"

echo "==> T-15: Vercel SPA deep link returns 200 (${WEB_URL}/signin)"
spa_code="$(curl -sS -o /dev/null -w '%{http_code}' "${WEB_URL}/signin")"
if [[ "$spa_code" != "200" ]]; then
  echo "FAIL: Expected 200 for ${WEB_URL}/signin, got $spa_code" >&2
  exit 1
fi
echo "PASS: Vercel SPA deep link returned 200"
