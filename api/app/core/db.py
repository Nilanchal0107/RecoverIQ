"""Database connection helper and FastAPI request session dependency."""

import psycopg
from psycopg.conninfo import make_conninfo
from psycopg.rows import dict_row

from . import config


def connect(url: str | None = None) -> psycopg.Connection:
    # shortcut: one connection per request, no pool; add psycopg_pool when load testing (R22) needs it.
    return psycopg.connect(url or config.DATABASE_URL, row_factory=dict_row)


def listener_dsn(conn: psycopg.Connection) -> str:
    """Connection string for an async LISTEN connection targeting the same database as `conn`."""
    return make_conninfo(config.DATABASE_URL, dbname=conn.info.dbname)


def get_db():
    with connect() as conn:  # commits on success, rolls back on error
        yield conn
