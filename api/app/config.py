"""Settings from environment variables (Integration Specs §3). The API refuses to start without the
settings it needs (see main.py). Migrations need only MIGRATION_DATABASE_URL (see migrate.py)."""
import os

# The API logs in as the restricted user: it cannot change or delete audit rows (R15-BR4).
DATABASE_URL = os.environ.get("DATABASE_URL", "")
# Migrations and the seed log in as the owner of the tables (Decision Log 2026-12-09).
MIGRATION_DATABASE_URL = os.environ.get("MIGRATION_DATABASE_URL") or DATABASE_URL
JWT_SECRET = os.environ.get("JWT_SECRET", "")
CORS_ALLOWED_ORIGINS = os.environ.get("CORS_ALLOWED_ORIGINS", "http://localhost:5173").split(",")
ACCESS_TOKEN_SECONDS = 15 * 60  # R17-BR6: web access token, 15 minutes
REFRESH_SESSION_SECONDS = 12 * 60 * 60  # R17-BR6: web refresh, 12 hours from sign-in
MIGRATIONS_DIR = os.environ.get("MIGRATIONS_DIR", os.path.join(os.path.dirname(__file__), "..", "migrations"))
