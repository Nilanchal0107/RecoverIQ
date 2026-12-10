"""R16 Hosting, TLS, CORS, Vercel SPA routing and secret scan checks (TK-04: R16-AC4, R16-AC6, CR-09)."""
import json
from pathlib import Path

from fastapi.testclient import TestClient

from app import main
from app.core import config, db
from app.seed import seed_lender
from tests.conftest import PASSWORD

ROOT = Path(__file__).resolve().parents[2]
VERCEL_ORIGIN = "https://recover-iq-nine.vercel.app"


def _preflight(client: TestClient, origin: str):
    return client.options(
        "/api/auth/login",
        headers={
            "Origin": origin,
            "Access-Control-Request-Method": "POST",
            "Access-Control-Request-Headers": "Authorization, Content-Type, Last-Event-ID",
        },
    )


# CR-09 / R16-AC4 CORS -----------------------------------------------------------------------------------


def test_cr09_cors_allows_vercel_origin_and_refuses_unlisted_origin(conn, client):
    a = seed_lender(conn, "alpha", PASSWORD)
    conn.commit()
    exec_email = a["users"]["exec"][1]

    # Default local origin on main.app.
    local_preflight = _preflight(client, "http://localhost:5173")
    assert local_preflight.status_code == 200
    assert local_preflight.headers.get("access-control-allow-origin") == "http://localhost:5173"

    # Hosted Vercel origin parsed from comma-separated env with extra spaces and trailing slash.
    origins = config.parse_origins(f" {VERCEL_ORIGIN}/ , http://localhost:5173/ ")
    assert origins == [VERCEL_ORIGIN, "http://localhost:5173"]

    hosted_app = main.create_app(origins)
    hosted_app.dependency_overrides[db.get_db] = lambda: conn
    hosted = TestClient(hosted_app)

    ok_preflight = _preflight(hosted, VERCEL_ORIGIN)
    assert ok_preflight.status_code == 200
    assert ok_preflight.headers.get("access-control-allow-origin") == VERCEL_ORIGIN
    assert ok_preflight.headers.get("access-control-allow-credentials") != "true"
    allowed_headers = {h.strip().lower() for h in ok_preflight.headers.get("access-control-allow-headers", "").split(",")}
    assert {"authorization", "content-type", "last-event-id"} <= allowed_headers

    login = hosted.post("/api/auth/login", headers={"Origin": VERCEL_ORIGIN}, json={"email": exec_email, "password": PASSWORD})
    assert login.status_code == 200, login.text
    assert login.headers.get("access-control-allow-origin") == VERCEL_ORIGIN

    me = hosted.get(
        "/api/me",
        headers={"Origin": VERCEL_ORIGIN, "Authorization": "Bearer " + login.json()["access_token"]},
    )
    assert me.status_code == 200
    assert me.headers.get("access-control-allow-origin") == VERCEL_ORIGIN

    blocked = _preflight(hosted, "https://evil.example")
    assert "access-control-allow-origin" not in blocked.headers


# R16-AC4 / CR-09 Config ---------------------------------------------------------------------------------


def test_r16_ac4_caddy_and_compose_enforce_tls12_and_expose_only_caddy_externally():
    caddyfile = (ROOT / "Caddyfile").read_text(encoding="utf-8")
    assert "{$PUBLIC_BASE_URL}" in caddyfile
    assert "protocols tls1.2 tls1.3" in caddyfile
    assert "tls internal" not in caddyfile
    assert "reverse_proxy api:8000" in caddyfile

    compose = (ROOT / "docker-compose.yml").read_text(encoding="utf-8")
    assert "caddy:" in compose
    assert '"80:80"' in compose and '"443:443"' in compose
    assert "./Caddyfile:/etc/caddy/Caddyfile:ro" in compose
    assert "caddy_data:/data" in compose and "caddy_config:/config" in compose
    assert '"127.0.0.1:8000:8000"' in compose


def test_cr09_vercel_spa_rewrites_and_env_template():
    vercel = json.loads((ROOT / "web/vercel.json").read_text(encoding="utf-8"))
    assert {"source": "/(.*)", "destination": "/index.html"} in vercel["rewrites"]

    env_example = (ROOT / ".env.example").read_text(encoding="utf-8")
    for key in ("PUBLIC_BASE_URL=", "CORS_ALLOWED_ORIGINS=", "POSTGRES_PASSWORD=", "APP_DB_PASSWORD=", "JWT_SECRET="):
        assert key in env_example
    assert VERCEL_ORIGIN in env_example


def test_r16_ac6_ci_configures_gitleaks_for_repo_vault_and_dump():
    ci = (ROOT / ".github/workflows/ci.yml").read_text(encoding="utf-8")
    assert "secret-scan:" in ci
    assert "fetch-depth: 0" in ci
    assert "pg_dump" in ci
    assert "./tools/secret_scan.sh --dump /tmp/recoveriq_dump.sql" in ci
