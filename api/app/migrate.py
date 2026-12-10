"""Apply migrations/*.sql in name order, one time each. Run: python -m app.migrate

Migrations log in as the owner of the tables: MIGRATION_DATABASE_URL (Decision Log 2026-12-09).
"""
import os
import sys

from .core import config
from .core.db import connect


def run(conn, directory: str = config.MIGRATIONS_DIR) -> list[str]:
    conn.execute("CREATE TABLE IF NOT EXISTS schema_migration (name text PRIMARY KEY)")
    done = {r["name"] for r in conn.execute("SELECT name FROM schema_migration")}
    applied = []
    for name in sorted(f for f in os.listdir(directory) if f.endswith(".sql")):
        if name not in done:
            with open(os.path.join(directory, name)) as f:
                conn.execute(f.read())
            conn.execute("INSERT INTO schema_migration VALUES (%s)", (name,))
            applied.append(name)
    return applied


if __name__ == "__main__":
    if not config.MIGRATION_DATABASE_URL:
        sys.exit("Set MIGRATION_DATABASE_URL (Integration Specs §3).")
    with connect(config.MIGRATION_DATABASE_URL) as c:
        print("applied:", run(c) or "nothing new")
