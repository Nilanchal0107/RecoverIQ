"""Check every lender's audit chain (R15-BR3), e.g. on a restored dump (NFR-A1).
Run: MIGRATION_DATABASE_URL=... python -m app.chain_check. Exit 1 if any chain is broken."""

import sys

from .core import config
from .core.db import connect
from .domain import audit


def check_all(conn) -> bool:
    ok = True
    for lender in conn.execute("SELECT id, name FROM lender ORDER BY name").fetchall():
        r = audit.verify(conn, lender["id"])
        ok &= r["ok"]
        broken = "" if r["ok"] else f" first_broken_seq={r['first_broken_seq']}"
        print(
            f"{'ok' if r['ok'] else 'FAIL'} {lender['id']}{broken} {lender['name']}: {r['checked']} events checked"
        )
    return ok


if __name__ == "__main__":
    with connect(config.MIGRATION_DATABASE_URL) as c:
        sys.exit(0 if check_all(c) else 1)
