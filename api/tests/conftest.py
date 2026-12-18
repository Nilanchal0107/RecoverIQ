"""Each test gets its own new database (Test Plan §1: never SQLite, never the demo database).

Two logins, as in production (R15-BR4; Decision Log 2026-12-09):
- `admin`: the owner. It runs the migrations, and the tamper tests use it to change audit rows.
- `conn`: a member of `recoveriq_app`. The API under test uses this login, so each test also proves that
  the API works with the restricted rights.
"""
import base64
import os
import uuid

import pytest
from fastapi.testclient import TestClient
from psycopg import connect as raw_connect
from psycopg.conninfo import make_conninfo

os.environ.setdefault("JWT_SECRET", "test-only-secret-not-for-real-use-0123456789")
# Test-only personal-field keys (R16-BR5): fixed bytes, never used outside the tests.
TEST_KEYS = {
    "PII_ENC_KEY": base64.b64encode(bytes([1]) * 32).decode(),
    "PII_ENC_KEY_ID": "test-k1",
    "PII_BIDX_KEY": base64.b64encode(bytes([2]) * 32).decode(),
}
for _name, _value in TEST_KEYS.items():
    os.environ.setdefault(_name, _value)
ADMIN_URL = os.environ.get("MIGRATION_DATABASE_URL") or os.environ["DATABASE_URL"]  # the owner login
# These imports come after the environment is set, because app.config reads it at import.
from app import main, migrate  # noqa: E402
from app.core import db  # noqa: E402
from app.core.security import make_token  # noqa: E402
from app.domain import sessions  # noqa: E402

PASSWORD = "test-pass-123"  # synthetic test account
APP_LOGIN = "recoveriq_test_api"
APP_PASSWORD = "test-only-app-password"  # synthetic; this login exists only on test servers


@pytest.fixture(scope="session")
def app_login():
    """Make the restricted login role one time for the test run. A role belongs to the whole server."""
    with raw_connect(ADMIN_URL, autocommit=True) as admin:
        admin.execute(
            """
            DO $$ BEGIN
              IF NOT EXISTS (SELECT FROM pg_roles WHERE rolname = 'recoveriq_app') THEN
                CREATE ROLE recoveriq_app NOLOGIN;
              END IF;
            END $$
            """
        )
        if not admin.execute("SELECT 1 FROM pg_roles WHERE rolname = %s", (APP_LOGIN,)).fetchone():
            admin.execute(f"CREATE ROLE {APP_LOGIN} LOGIN PASSWORD '{APP_PASSWORD}' IN ROLE recoveriq_app")
    return APP_LOGIN


@pytest.fixture(scope="session")
def migrated_template(app_login):
    """Migrate one database per test run; each test copies it, which is much faster than migrating again."""
    name = "tmpl_" + uuid.uuid4().hex[:12]
    with raw_connect(ADMIN_URL, autocommit=True) as admin:
        admin.execute(f'CREATE DATABASE "{name}"')
    with db.connect(make_conninfo(ADMIN_URL, dbname=name)) as owner:
        migrate.run(owner)
    yield name
    with raw_connect(ADMIN_URL, autocommit=True) as admin:
        admin.execute(f'DROP DATABASE "{name}" WITH (FORCE)')


@pytest.fixture
def database(app_login, migrated_template):
    """A new database with all migrations. Yield (owner URL, restricted URL)."""
    name = "t_" + uuid.uuid4().hex[:12]
    with raw_connect(ADMIN_URL, autocommit=True) as admin:
        admin.execute(f'CREATE DATABASE "{name}" TEMPLATE "{migrated_template}"')
    owner_url = make_conninfo(ADMIN_URL, dbname=name)
    yield owner_url, make_conninfo(ADMIN_URL, dbname=name, user=app_login, password=APP_PASSWORD)
    with raw_connect(ADMIN_URL, autocommit=True) as admin:
        admin.execute(f'DROP DATABASE "{name}" WITH (FORCE)')


@pytest.fixture
def conn(database):
    c = db.connect(database[1])

    def shared():
        # The app uses the test's own connection. It commits and rolls back as db.get_db does, so a test
        # can see that an error rolls back the request, but not a write that the code commits first.
        try:
            yield c
        except BaseException:
            c.rollback()
            raise
        else:
            c.commit()

    main.app.dependency_overrides[db.get_db] = shared
    yield c
    main.app.dependency_overrides.clear()
    c.close()


@pytest.fixture
def admin(database):
    with db.connect(database[0]) as c:
        yield c


@pytest.fixture
def client(conn):
    return TestClient(main.app)


def sign_in(client, email, password=PASSWORD) -> dict:
    r = client.post("/api/auth/login", json={"email": email, "password": password})
    assert r.status_code == 200, r.text
    return {"Authorization": "Bearer " + r.json()["access_token"]}


def token_for(conn, user_id) -> dict:
    """A live session and token for any user, also roles that cannot sign in on the web (R17-AC1)."""
    u = conn.execute("SELECT * FROM app_user WHERE id = %s", (user_id,)).fetchone()
    sid, _ = sessions.start(conn, u["id"])
    conn.commit()
    return {"Authorization": "Bearer " + make_token(u["id"], u["lender_id"], u["role"], sid)}


def events(conn, lender_id) -> list[dict]:
    return conn.execute("SELECT * FROM audit_event WHERE lender_id = %s ORDER BY seq", (lender_id,)).fetchall()
