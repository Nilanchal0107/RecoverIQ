"""Apply migrations/*.sql in name order, once each. Run: python -m app.migrate"""
import os

from . import config
from .db import connect


def run(conn, directory: str = config.MIGRATIONS_DIR) -> list[str]:
    conn.execute("CREATE TABLE IF NOT EXISTS schema_migration (name text PRIMARY KEY)")
    done = {r["name"] for r in conn.execute("SELECT name FROM schema_migration")}
    applied = []
    for name in sorted(f for f in os.listdir(directory) if f.endswith(".sql")):
        if name not in done:
            conn.execute(open(os.path.join(directory, name)).read())
            conn.execute("INSERT INTO schema_migration VALUES (%s)", (name,))
            applied.append(name)
    return applied


if __name__ == "__main__":
    with connect() as c:
        print("applied:", run(c) or "nothing new")
