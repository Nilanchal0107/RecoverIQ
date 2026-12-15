"""R07 Offline Capability: the server side of sync (Test Plan §4; Offline Sync Spec §6 T2–T5, T8, T9, T11, T12).

Also R17-AC5 (Sync T12: a second phone revokes the first). Phone-side steps are manual checks (Test Plan §1).
"""
from datetime import timedelta
import time
import uuid

from fastapi.testclient import TestClient

from app import main
from app.domain import agent_auth_service, case_state, classification, sync_service
from tests.conftest import token_for
from tests.test_r04 import add_agent, field_setup

AGENT_PHONE = "+919800009999"  # add_agent's synthetic phone


def setup(conn, client, admin, monkeypatch, slug="sync", n=1):
    a, _l1, _l2, ids = field_setup(conn, client, admin, slug, [(f"S{i:04d}", 80, "SMA_0", "411001") for i in range(n)])
    agent = add_agent(conn, a, "Sync Agent")
    cases = list(ids.values())
    for case_id in cases:
        allocate(conn, a, case_id, agent)
    return a, agent, cases, register(client, monkeypatch, "phone-one")


def allocate(conn, a, case_id, agent):
    conn.execute(
        """INSERT INTO allocation (lender_id, case_id, agent_id, method, state, eligibility, reason, created_at,
               created_by, confirmed_by, confirmed_at, notice_channel)
           VALUES (%s, %s, %s, 'MANUAL', 'ACTIVE', '{}', 'synthetic test', now(), %s, %s, now(), 'SMS')""",
        (a["lender"], case_id, agent, agent, agent),
    )
    conn.commit()


def register(client, monkeypatch, uid):
    monkeypatch.setattr(agent_auth_service.secrets, "randbelow", lambda _n: 123456)
    monkeypatch.setattr(agent_auth_service, "_send_otp", lambda _p, _o: None)
    assert client.post("/api/auth/device/otp", json={"phone": AGENT_PHONE}).status_code == 202
    r = client.post("/api/auth/device/register", json={"phone": AGENT_PHONE, "otp": "123456", "device_uid": uid})
    assert r.status_code == 201, r.text
    return {"Authorization": "Bearer " + r.json()["access_token"]}


def row(case_id, action_type, payload, key=None):
    return {
        "client_uuid": str(key or uuid.uuid4()), "action_type": action_type, "case_id": str(case_id),
        "device_time": "2026-12-14T06:00:00Z", "gps_time": "2026-12-14T06:00:00Z", "uptime_ms": 1000,
        "payload": payload,
    }


def promise(conn, a, case_id, days=3, amount=10000):
    due = classification.effective_today(conn, a["lender"]) + timedelta(days=days)
    return row(case_id, "PROMISE", {"amount": amount, "due_date": due.isoformat()})


def push(client, headers, rows):
    r = client.post("/api/sync/push", headers=headers, json={"rows": rows})
    assert r.status_code == 200, r.text
    return [(x["result"], x.get("reason")) for x in r.json()["results"]]


def pull(client, headers, cursor=None, schema_version=sync_service.SCHEMA_VERSION):
    params = {"schema_version": schema_version, **({"last_pulled_at": cursor} if cursor else {})}
    return client.get("/api/sync/pull", headers=headers, params=params)


def count(conn, table, case_id):
    return conn.execute(f"SELECT count(*) AS n FROM {table} WHERE case_id = %s", (case_id,)).fetchone()["n"]


def status(conn, case_id):
    return conn.execute("SELECT status FROM collection_case WHERE id = %s", (case_id,)).fetchone()["status"]


def test_r07_ac2_rows_apply_in_capture_order_once_and_a_replay_is_all_duplicate(conn, client, admin, monkeypatch):
    a, _agent, (case_id,), headers = setup(conn, client, admin, monkeypatch)
    rows = [promise(conn, a, case_id), row(case_id, "DISPUTE", {"type": "PAID_CLAIM"})]
    assert push(client, headers, rows) == [("APPLIED", None), ("APPLIED", None)]
    # In order: the promise made it PTP, then the dispute made it DISPUTED and remembered PTP.
    case = conn.execute("SELECT status, status_before_dispute FROM collection_case WHERE id = %s", (case_id,)).fetchone()
    assert (case["status"], case["status_before_dispute"]) == ("DISPUTED", "PTP")

    assert push(client, headers, rows) == [("DUPLICATE", None), ("DUPLICATE", None)]  # Sync T3
    assert (count(conn, "promise_to_pay", case_id), count(conn, "dispute", case_id)) == (1, 1)
    assert count(conn, "sync_change", case_id) == 2
    # Each phone record keeps its client UUID as its ID (Data Model E14, E19).
    assert conn.execute("SELECT 1 FROM promise_to_pay WHERE id = %s", (rows[0]["client_uuid"],)).fetchone()


def test_r07_ac2_ac3_a_5xx_mid_push_keeps_earlier_rows_and_the_resend_applies_the_rest_once(
        conn, client, admin, monkeypatch):
    a, _agent, (case_id,), headers = setup(conn, client, admin, monkeypatch)
    rows = [promise(conn, a, case_id), row(case_id, "CALL_REMINDER", {"due_at": "2026-12-15T05:00:00Z"})]

    def boom(*_args):
        raise RuntimeError("synthetic server failure")

    monkeypatch.setitem(sync_service.HANDLERS, "CALL_REMINDER", boom)
    failing = TestClient(main.app, raise_server_exceptions=False)
    assert failing.post("/api/sync/push", headers=headers, json={"rows": rows}).status_code == 500  # Sync T4/T5
    assert (count(conn, "promise_to_pay", case_id), count(conn, "agent_task", case_id)) == (1, 0)

    monkeypatch.undo()
    assert push(client, headers, rows) == [("DUPLICATE", None), ("APPLIED", None)]  # same rows, same UUIDs
    assert (count(conn, "promise_to_pay", case_id), count(conn, "agent_task", case_id)) == (1, 1)


def test_r07_ac3_a_rejected_row_gets_its_reason_and_no_row_is_dropped(conn, client, admin, monkeypatch):
    a, _agent, (case_id,), headers = setup(conn, client, admin, monkeypatch)
    rows = [
        promise(conn, a, case_id, days=45),  # R11-BR1: more than 30 days ahead
        row(case_id, "DISPUTE", {"type": "OTHER"}),  # OTHER needs a note
        row(case_id, "VISIT_CHECKIN", {"fix_source": "NONE", "mocked": False}),  # its ticket is not built yet
        row(case_id, "CALL_REMINDER", {"due_at": "2026-12-15T05:00:00Z"}),
    ]
    results = push(client, headers, rows)
    assert [r for r, _ in results] == ["REJECTED_INVALID", "REJECTED_INVALID", "REJECTED_INVALID", "APPLIED"]
    assert all(reason for _, reason in results[:3])
    stored = conn.execute("SELECT result, reason FROM sync_change WHERE case_id = %s", (case_id,)).fetchall()
    assert len(stored) == 4 and all(s["reason"] for s in stored if s["result"] != "APPLIED")
    assert status(conn, case_id) == "OPEN"  # the rejected rows left nothing behind
    # A rejected row is final: its replay is DUPLICATE, not a second attempt.
    assert push(client, headers, rows[:1]) == [("DUPLICATE", None)]


def test_r07_ac3_more_than_50_rows_is_413_and_nothing_applies(conn, client, admin, monkeypatch):
    a, _agent, (case_id,), headers = setup(conn, client, admin, monkeypatch)
    rows = [row(case_id, "CALL_REMINDER", {"due_at": "2026-12-15T05:00:00Z"}) for _ in range(51)]
    r = client.post("/api/sync/push", headers=headers, json={"rows": rows})
    assert r.status_code == 413 and count(conn, "agent_task", case_id) == 0


def test_r07_ac4_a_pull_overwrites_server_owned_fields_and_a_phone_event_never_writes_them(
        conn, client, admin, monkeypatch):
    a, _agent, (case_id,), headers = setup(conn, client, admin, monkeypatch)
    first = pull(client, headers)
    assert first.status_code == 200, first.text
    [case] = first.json()["changes"]["cases"]["updated"]
    assert case["status"] == "OPEN"
    conn.execute("UPDATE collection_case SET dpd = dpd + 7 WHERE id = %s", (case_id,))  # a server-owned field
    conn.commit()
    [again] = pull(client, headers, first.json()["timestamp"]).json()["changes"]["cases"]["updated"]
    assert again["dpd"] == case["dpd"] + 7  # the server wins

    # The server pays the case while the phone is offline (Sync T8); the phone pushed a promise meanwhile.
    case_state.transition_case(conn, lender_id=a["lender"], case_id=case_id, to_status="PAID",
                               cause="PAYMENT_CONFIRMED", actor_id=case_state.SYSTEM_ACTOR_ID, actor_role="SYSTEM")
    conn.commit()  # this also ends the agent's allocation, as a real payment does
    assert push(client, headers, [promise(conn, a, case_id)]) == [("APPLIED", None)]
    assert status(conn, case_id) == "PAID"  # R21-BR11: stored in the timeline, the status stays
    assert conn.execute("SELECT state FROM promise_to_pay WHERE case_id = %s", (case_id,)).fetchone()["state"] == "CANCELLED"

    # A phone payload cannot carry a case field. (Still accepted after PAID: the event goes to the timeline.)
    bad = row(case_id, "CALL_REMINDER", {"due_at": "2026-12-15T05:00:00Z", "status": "OPEN"})
    assert push(client, headers, [bad])[0][0] == "REJECTED_INVALID"

    later = pull(client, headers, first.json()["timestamp"]).json()["changes"]
    assert later["cases"]["deleted"] == [str(case_id)]  # paid: out of scope, so the phone drops its copy


def test_r07_ac4_r17_ac5_a_second_phone_revokes_the_first_and_l2_is_warned_of_unsent_rows(
        conn, client, admin, monkeypatch):
    a, agent, (case_id,), first = setup(conn, client, admin, monkeypatch)
    # The first phone's last push had 3 rows it never finished sending (Sync T12).
    conn.execute("UPDATE agent_device SET unsent_rows_at_last_contact = 3 WHERE user_id = %s", (agent,))
    conn.commit()
    second = register(client, monkeypatch, "phone-two")

    for r in (pull(client, first), client.post("/api/sync/push", headers=first, json={"rows": []})):
        assert (r.status_code, r.json()["code"]) == (401, "DEVICE_REVOKED")
    assert pull(client, second).status_code == 200
    event = conn.execute(
        "SELECT payload FROM event_outbox WHERE lender_id = %s AND type = 'device.revoked'", (a["lender"],)
    ).fetchone()
    assert event["payload"]["warn_l2"] is True and event["payload"]["unsent_rows_at_last_contact"] == 3


def test_r07_ac4_a_case_reassigned_while_offline_is_rejected_and_leaves_the_phone(conn, client, admin, monkeypatch):
    a, agent, (case_id,), headers = setup(conn, client, admin, monkeypatch)
    cursor = pull(client, headers).json()["timestamp"]
    conn.execute(
        "UPDATE allocation SET state = 'ENDED', ended_at = now(), end_reason = 'REASSIGNED' WHERE case_id = %s",
        (case_id,),
    )
    conn.commit()
    assert push(client, headers, [promise(conn, a, case_id)])[0][0] == "REJECTED_REASSIGNED"
    assert count(conn, "promise_to_pay", case_id) == 0
    assert pull(client, headers, cursor).json()["changes"]["cases"]["deleted"] == [str(case_id)]


def test_r07_ac5_an_expired_session_is_not_a_revoke(conn, client, admin, monkeypatch):
    _a, agent, _cases, headers = setup(conn, client, admin, monkeypatch)
    conn.execute("UPDATE agent_device SET expires_at = now() - interval '1 minute' WHERE user_id = %s", (agent,))
    conn.commit()
    assert pull(client, headers).json()["code"] == "SESSION_EXPIRED"  # the phone keeps its unsent rows


def test_r07_ac5_a_revoked_device_gets_device_revoked_and_nothing_is_applied(conn, client, admin, monkeypatch):
    a, agent, (case_id,), headers = setup(conn, client, admin, monkeypatch)
    conn.execute("UPDATE agent_device SET revoked_at = now(), revoke_reason = 'DEVICE_REVOKED' WHERE user_id = %s", (agent,))
    conn.commit()
    r = client.post("/api/sync/push", headers=headers, json={"rows": [promise(conn, a, case_id)]})
    assert (r.status_code, r.json()["code"]) == (401, "DEVICE_REVOKED")  # Sync T11: the phone wipes on this code
    assert count(conn, "sync_change", case_id) == 0


def test_r07_ac5_the_pull_holds_no_raw_phone_and_only_the_agents_cases(conn, client, admin, monkeypatch):
    a, agent, cases, headers = setup(conn, client, admin, monkeypatch, n=2)
    conn.execute("UPDATE allocation SET agent_id = %s WHERE case_id = %s",
                 (add_agent(conn, a, "Other Agent"), cases[1]))
    conn.commit()
    r = pull(client, headers)
    assert r.status_code == 200, r.text
    changes = r.json()["changes"]
    assert [c["id"] for c in changes["cases"]["updated"]] == [str(cases[0])]
    assert all("phone" not in b for b in changes["borrowers"]["updated"])
    assert "+91980000" not in r.text  # no borrower or agent phone anywhere in the payload
    assert changes["loan_accounts"]["updated"][0]["loan_account_no"].startswith("XXXX")
    assert changes["agent_profile"]["updated"][0]["id"] == str(agent)


def test_r07_ac6_a_cursor_older_than_30_days_or_a_new_schema_is_410_and_an_empty_cursor_resyncs(
        conn, client, admin, monkeypatch):
    _a, _agent, (case_id,), headers = setup(conn, client, admin, monkeypatch)
    now = conn.execute("SELECT now() AS t").fetchone()["t"]
    for r in (pull(client, headers, (now - timedelta(days=31)).isoformat()), pull(client, headers, schema_version=99)):
        assert (r.status_code, r.json()["code"]) == (410, "CURSOR_EXPIRED")  # Sync T9
    full = pull(client, headers)
    assert [c["id"] for c in full.json()["changes"]["cases"]["updated"]] == [str(case_id)]
    # Inside 30 days an unchanged case is not sent again.
    assert pull(client, headers, (now + timedelta(minutes=5)).isoformat()).json()["changes"]["cases"]["updated"] == []


def test_r07_ac8_twenty_queued_changes_are_applied_in_under_5_seconds(conn, client, admin, monkeypatch):
    a, _agent, cases, headers = setup(conn, client, admin, monkeypatch, n=2)
    rows = [promise(conn, a, cases[i % 2], days=1 + i % 20) for i in range(10)]
    rows += [row(cases[i % 2], "CALL_REMINDER", {"due_at": "2026-12-15T05:00:00Z"}) for i in range(10)]
    start = time.perf_counter()
    results = push(client, headers, rows)
    elapsed = time.perf_counter() - start
    assert [r for r, _ in results] == ["APPLIED"] * 20
    assert elapsed < 5, elapsed  # NFR-P16, server side; the 4G leg is the phone check


def test_r07_sync_needs_a_device_token(conn, client, admin, monkeypatch):
    _a, agent, _cases, _headers = setup(conn, client, admin, monkeypatch)
    web = token_for(conn, agent)
    assert pull(client, web).status_code == 401
