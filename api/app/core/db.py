"""Database connection helper and FastAPI request session dependency."""

import psycopg
from psycopg.rows import dict_row

from . import config


def connect(url: str | None = None) -> psycopg.Connection:
    # shortcut: one connection per request, no pool; add psycopg_pool when load testing (R22) needs it.
    return psycopg.connect(url or config.DATABASE_URL, row_factory=dict_row)


def get_db():
    with connect() as conn:  # commits on success, rolls back on error
        yield conn
