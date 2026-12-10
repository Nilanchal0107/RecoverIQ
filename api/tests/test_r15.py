"""R15 Audit and Compliance: AC3 (actions built so far), AC4 (tamper part), AC5, and BR3 (Test Plan §2)."""
import json
import threading
import uuid

import psycopg
import pytest

from app.core import db
from app.domain import audit
from app.main import least_privilege_problem
from app.seed import seed_lender
from tests.conftest import PASSWORD, events, sign_in

REQUIRED = ("lender_id", "seq", "real_time", "actor_id", "actor_role", "action", "entity", "entity_id", "result",
            "payload", "payload_hash", "prev_hash", "hash")


def raw_personal_data(conn) -> set[str]:
    """Every raw name, email and phone number of every user. No payload may hold one (R15-BR2)."""
    values = set()
    for u in conn.execute("SELECT name, email, phone FROM app_user"):
        values |= {v.lower() for v in u.values() if v}
    return values


# R15-AC3 ------------------------------------------------------------------------------------------------


def test_r15_ac3_each_built_action_writes_one_event_with_the_br2_fields(conn, client):
    a = seed_lender(conn, "alpha", PASSWORD)
    s = seed_lender(conn, "setup", PASSWORD, with_exec=False)
    conn.commit()
    lender = a["lender"]

    def one_event(lender_id, action, result, call):
        before = len(events(conn, lender_id))
        response = call()
        new = events(conn, lender_id)[before:]
        assert [(e["action"], e["result"]) for e in new] == [(action, result)], (action, response.text)
        return response, new[0]

    exec_email = a["users"]["exec"][1]
    l1_email = a["users"]["l1.north"][1]
    login = lambda email, password=PASSWORD: client.post("/api/auth/login", json={"email": email, "password": password})
    r, _ = one_event(lender, "LOGIN", "OK", lambda: login(l1_email))
    l1 = {"Authorization": "Bearer " + r.json()["access_token"]}
    _, failed = one_event(lender, "LOGIN_FAILED", "REJECTED", lambda: login(exec_email, "wrong"))
    assert failed["payload"]["cause"] == "WRONG_PASSWORD"
    r, _ = one_event(lender, "USER_CREATED", "OK", lambda: client.post("/api/users", headers=l1, json={
        "role": "L2", "org_unit_id": str(a["branches"]["Alpha"]), "name": "Ravi Kumar Sharma",
        "email": "ravi.sharma@alpha.example", "phone": "+919876543221"}))
    target, their_password = f"/api/users/{r.json()['id']}", r.json()["initial_password"]
    _, updated = one_event(lender, "USER_UPDATED", "OK", lambda: client.patch(target, headers=l1, json={"phone": "+919800000077"}))
    assert updated["payload"]["changes"] == {"phone": {"from": "98XXXXXX21", "to": "98XXXXXX77"}}
    one_event(lender, "USER_DEACTIVATED", "OK", lambda: client.patch(target, headers=l1, json={"state": "DEACTIVATED"}))
    _, deactivated_login = one_event(lender, "LOGIN_FAILED", "REJECTED", lambda: login("ravi.sharma@alpha.example", their_password))
    one_event(lender, "AUDIT_EXPORTED", "OK", lambda: client.get("/api/audit-events?format=csv", headers=l1))
    one_event(lender, "LOGOUT", "OK", lambda: client.post("/api/auth/logout", headers=l1))

    r, _ = one_event(s["lender"], "LOGIN", "OK", lambda: login(s["users"]["setup"][1]))
    setup = {"Authorization": "Bearer " + r.json()["access_token"]}
    one_event(s["lender"], "FIRST_EXEC_CREATED", "OK", lambda: client.post(
        "/api/setup/first-exec", headers=setup, json={"name": "Asha Verma", "email": "asha.verma@setup.example"}))

    # Not audited: plain reads, an unknown email, and an out-of-scope 403 (R15-BR1, R17-BR4).
    before = len(events(conn, lender))
    ex = sign_in(client, exec_email)
    l2 = sign_in(client, a["users"]["l2.alpha"][1])
    after_sign_in = len(events(conn, lender))
    assert after_sign_in == before + 2
    client.get("/api/me", headers=ex)
    client.get("/api/users", headers=ex)
    client.get("/api/audit-events", headers=ex)
    client.post("/api/audit-events/verify", headers=ex, json={})
    login("nobody@alpha.example")
    assert client.get("/api/users", headers=l2).status_code == 403
    assert len(events(conn, lender)) == after_sign_in

    # Every event has the R15-BR2 fields, and no payload holds raw personal data.
    secrets = raw_personal_data(conn)
    for event in events(conn, lender) + events(conn, s["lender"]):
        assert all(event[f] is not None for f in REQUIRED), event
        assert event["simulated_time"] is not None  # the seeded lenders are in demo mode
        text = json.dumps(event["payload"]).lower()
        assert not [v for v in secrets if v in text], (event["action"], text)
    assert deactivated_login["payload"]["cause"] == "DEACTIVATED"


# R15-AC4 (tamper part) ----------------------------------------------------------------------------------

TAMPER = {
    "payload": "UPDATE audit_event SET payload = payload || '{\"cause\": \"EDITED\"}' WHERE lender_id = %s AND seq = 3",
    "action": "UPDATE audit_event SET action = 'LOGOUT' WHERE lender_id = %s AND seq = 3",
    "real_time": "UPDATE audit_event SET real_time = real_time - interval '1 day' WHERE lender_id = %s AND seq = 3",
    "hash": "UPDATE audit_event SET hash = sha256(hash) WHERE lender_id = %s AND seq = 3",
    "delete": "DELETE FROM audit_event WHERE lender_id = %s AND seq = 3",
}


@pytest.mark.parametrize("kind", TAMPER)
def test_r15_ac4_verify_chain_fails_at_the_edited_seq(conn, admin, client, kind):
    a = seed_lender(conn, "alpha", PASSWORD)
    conn.commit()
    for key in ("exec", "l1.north", "l2.alpha", "l2.bravo", "l1.south"):
        sign_in(client, a["users"][key][1])
    ex = sign_in(client, a["users"]["exec"][1])
    check = lambda body=None: client.post("/api/audit-events/verify", headers=ex, json=body or {}).json()
    assert check() == {"ok": True, "checked": 6, "first_broken_seq": None}

    conn.commit()  # a real request commits through get_db; the test connection commits by hand
    admin.execute(TAMPER[kind], (a["lender"],))  # what an attacker with psql could do
    admin.commit()
    assert check() == {"ok": False, "checked": 2, "first_broken_seq": 3}
    assert check({"from_seq": 4})["ok"] is (kind not in ("hash", "delete"))  # 4 links to the hash of 3
    assert check({"from_seq": 1, "to_seq": 2}) == {"ok": True, "checked": 2, "first_broken_seq": None}


def test_r15_ac4_events_link_by_the_published_hash_rule(conn):
    a = seed_lender(conn, "alpha", PASSWORD)
    for n in range(3):
        audit.record(conn, lender_id=a["lender"], actor_id=uuid.uuid4(), actor_role="SYSTEM", action="TEST",
                     entity="test", entity_id=uuid.uuid4(), payload={"n": n, "name": "ã unicode ✓"})
    conn.commit()
    rows = events(conn, a["lender"])
    assert [r["seq"] for r in rows] == [1, 2, 3]
    assert bytes(rows[0]["prev_hash"]) == bytes(32)
    for before, row in zip([None, *rows], rows):
        assert bytes(row["prev_hash"]) == (bytes(before["hash"]) if before else bytes(32))
        assert bytes(row["payload_hash"]) == audit.record_hash(row)
        assert bytes(row["hash"]) == audit.chain_hash(row["prev_hash"], row["payload_hash"], row["seq"])


def test_r15_ac4_audit_log_pages_and_follows_the_reader_scope(conn, client):
    a = seed_lender(conn, "alpha", PASSWORD)
    conn.commit()
    for key in ("exec", "l1.north", "l1.south", "l2.alpha", "l2.bravo", "l2.charlie"):
        sign_in(client, a["users"][key][1])
    actors = lambda h: sorted({e["actor_name"] for e in client.get("/api/audit-events?limit=200", headers=h).json()["items"]})

    l2 = sign_in(client, a["users"]["l2.alpha"][1])
    assert actors(l2) == ["l2.alpha (synthetic)"]
    l1 = sign_in(client, a["users"]["l1.north"][1])
    assert actors(l1) == ["exec (synthetic)", "l1.north (synthetic)", "l2.alpha (synthetic)", "l2.bravo (synthetic)"]
    ex = sign_in(client, a["users"]["exec"][1])
    assert len(actors(ex)) == 6

    page = client.get("/api/audit-events?limit=4", headers=ex).json()
    rest = client.get(f"/api/audit-events?limit=4&cursor={page['next_cursor']}", headers=ex).json()
    seqs = [e["seq"] for e in page["items"] + rest["items"]]
    assert seqs == sorted(seqs, reverse=True) and len(set(seqs)) == len(seqs) == 8
    assert rest["next_cursor"] is not None and len(page["items"][0]["hash"]) == 64
    only = client.get(f"/api/audit-events?actor_id={a['users']['l2.bravo'][0]}&action=LOGIN", headers=ex).json()["items"]
    assert [e["action"] for e in only] == ["LOGIN"]


# R15-AC5 ------------------------------------------------------------------------------------------------


@pytest.mark.parametrize("statement", [
    "UPDATE audit_event SET action = 'EDITED'",
    "DELETE FROM audit_event",
    "TRUNCATE audit_event",
])
def test_r15_ac5_the_api_database_user_cannot_change_audit_rows(conn, admin, client, statement):
    a = seed_lender(conn, "alpha", PASSWORD)
    conn.commit()
    sign_in(client, a["users"]["exec"][1])  # the API user can insert an event
    conn.commit()
    assert len(events(conn, a["lender"])) == 1  # and read it
    with pytest.raises(psycopg.errors.InsufficientPrivilege):
        conn.execute(statement)
    conn.rollback()
    assert len(events(conn, a["lender"])) == 1
    assert least_privilege_problem(conn) is None
    assert least_privilege_problem(admin) is not None  # the API refuses to start with the owner login


# R15-BR3 ------------------------------------------------------------------------------------------------


def test_r15_br3_parallel_writers_keep_one_gap_free_chain(conn, database):
    a = seed_lender(conn, "alpha", PASSWORD)
    conn.commit()
    errors = []

    def writer(n):
        try:
            with db.connect(database[1]) as c:
                for i in range(25):
                    audit.record(c, lender_id=a["lender"], actor_id=uuid.uuid4(), actor_role="SYSTEM", action="TEST",
                                 entity="test", entity_id=uuid.uuid4(), payload={"writer": n, "i": i})
                    c.commit()
        except Exception as e:  # noqa: BLE001  (a thread cannot fail the test; it reports the error below)
            errors.append(e)

    threads = [threading.Thread(target=writer, args=(n,)) for n in range(4)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    assert errors == []
    assert [e["seq"] for e in events(conn, a["lender"])] == list(range(1, 101))
    assert audit.verify(conn, a["lender"]) == {"ok": True, "checked": 100, "first_broken_seq": None}
