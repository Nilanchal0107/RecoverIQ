"""Each test gets its own fresh database on the server in DATABASE_URL (Test Plan §1: never SQLite, never the demo database)."""
import os
import uuid

import pytest
from fastapi.testclient import TestClient
from psycopg import connect as raw_connect
from psycopg.conninfo import make_conninfo

os.environ.setdefault("JWT_SECRET", "test-only-secret-not-for-real-use-0123456789")
from app import db, main, migrate  # noqa: E402  (after env is set)

ADMIN_URL = os.environ["DATABASE_URL"]
PASSWORD = "test-pass-123"  # synthetic test account


@pytest.fixture
def conn():
    name = "t_" + uuid.uuid4().hex[:12]
    with raw_connect(ADMIN_URL, autocommit=True) as admin:
        admin.execute(f'CREATE DATABASE "{name}"')
    url = make_conninfo(ADMIN_URL, dbname=name)
    c = db.connect(url)
    migrate.run(c)
    c.commit()
    main.app.dependency_overrides[db.get_db] = lambda: c  # the test's own connection; it commits itself
    yield c
    main.app.dependency_overrides.clear()
    c.close()
    with raw_connect(ADMIN_URL, autocommit=True) as admin:
        admin.execute(f'DROP DATABASE "{name}" WITH (FORCE)')


@pytest.fixture
def client(conn):
    return TestClient(main.app)


def sign_in(client, email) -> dict:
    r = client.post("/api/auth/login", json={"email": email, "password": PASSWORD})
    assert r.status_code == 200, r.text
    return {"Authorization": "Bearer " + r.json()["access_token"]}
