"""Settings from environment variables (Integration Specs §3).

The API refuses to start without the settings it needs (see main.py).
Migrations need only MIGRATION_DATABASE_URL (see migrate.py).
"""

import os


def parse_origins(raw: str) -> list[str]:
    """Split comma-separated CORS origins, trimming whitespace and trailing slashes (CR-09, AD-16, API Contracts §1)."""
    return [origin.strip().rstrip("/") for origin in raw.split(",") if origin.strip()]


# The API logs in as the restricted user: it cannot change or delete audit rows (R15-BR4).
DATABASE_URL = os.environ.get("DATABASE_URL", "")
# Migrations and the seed log in as the owner of the tables (Decision Log 2026-12-09).
MIGRATION_DATABASE_URL = os.environ.get("MIGRATION_DATABASE_URL") or DATABASE_URL
JWT_SECRET = os.environ.get("JWT_SECRET", "")
# Allowed browser origins: Vercel web origin on the VM, localhost in local dev (CR-09, AD-16, API Contracts §1).
CORS_ALLOWED_ORIGINS = parse_origins(os.environ.get("CORS_ALLOWED_ORIGINS") or "http://localhost:5173")
ACCESS_TOKEN_SECONDS = 15 * 60  # R17-BR6: web and agent access tokens, 15 minutes
REFRESH_SESSION_SECONDS = 12 * 60 * 60  # R17-BR6: web refresh, 12 hours from sign-in
MIGRATIONS_DIR = os.environ.get(
    "MIGRATIONS_DIR",
    os.path.join(os.path.dirname(__file__), "..", "..", "migrations"),
)
