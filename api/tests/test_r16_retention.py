"""TK-26: the retention purge (R16-AC5, R15-AC4 purge part; R16-BR2, R15-BR4).

The simulated clock starts at 11:00 India time on 2026-12-14. `World.at` is `O44`, which also runs the purge."""

import hashlib
import json
import uuid

import psycopg
import pytest

from app.core import config
from app.core.masking import ERASED
from app.domain import audit, classification, jobs_service, pii, retention_service, telephony_service
from tests.conftest import events
from tests.test_r01 import csv_bytes, make_row, post_import
from tests.test_r07 import pull, push
from tests.test_r09 import case_row
from tests.test_r11 import World
from tests.test_r20 import AUDIO, WORKER_TOKEN, claim, finish, text_note, upload, voice_note

SECRET = "Meena Patil"  # synthetic. Each free text holds this name, so a search finds a text that the purge missed


@pytest.fixture(autouse=True)
def file_store(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "FILE_STORE_DIR", str(tmp_path))
    monkeypatch.setattr(config, "WORKER_TOKEN", WORKER_TOKEN)
    return tmp_path


@pytest.fixture
def w(conn, client, admin, monkeypatch):
    return World(conn, client, admin, monkeypatch, n=2)


def one(conn, sql, *params):
    return conn.execute(sql, params).fetchone()


def call(w, case=None) -> dict:
    """A bridged call that ended, so it has a recording."""
    w.conn.execute("UPDATE allocation SET visitable_from = '2026-12-01T00:00:00Z' WHERE state = 'ACTIVE'")
    w.conn.commit()
    r = w.client.post("/api/calls", headers=w.phone, json={"case_id": str(case or w.case)})
    assert r.status_code == 201, r.text
    r = w.client.post(f"/api/calls/{r.json()['contact_attempt_id']}/end", headers=w.phone, json={"duration_s": 30})
    assert r.status_code == 200, r.text
    return r.json()


def transcribed_note(w, case=None) -> dict:
    note = voice_note(case or w.case)
    assert push(w.client, w.phone, [note]) == [("APPLIED", None)]
    assert upload(w.client, w.phone, note).status_code == 200
    assert finish(w.client, claim(w.client)["job_id"], text=f"{SECRET} pays on Friday").status_code == 204
    return note


def close(w, case=None):
    """Close the case as settled, through `O51`."""
    case = case or w.case
    r = w.client.post(f"/api/cases/{case}/close", headers=w.l1, json={
        "version": case_row(w.conn, case)["version"], "close_reason": "SETTLED", "reason": f"{SECRET} settled in full"})
    assert r.status_code == 200, r.text


def verify(w) -> dict:
    r = w.client.post("/api/audit-events/verify", headers=w.l1, json={})
    assert r.status_code == 200, r.text
    return r.json()


def purges(w) -> list[dict]:
    return [e for e in events(w.conn, w.a["lender"]) if e["action"] == "RETENTION_PURGED"]


def borrower_of(w, case=None) -> dict:
    return one(w.conn, "SELECT b.* FROM borrower b JOIN collection_case c ON c.borrower_id = b.id WHERE c.id = %s",
               case or w.case)


def loan_of(w, case=None) -> dict:
    return one(w.conn, "SELECT a.* FROM loan_account a JOIN collection_case c ON c.loan_account_id = a.id"
                       " WHERE c.id = %s", case or w.case)


# Recordings and voice notes: 6 months ------------------------------------------------------------------------


def test_r16_ac5_a_recording_is_deleted_after_6_months_with_a_tombstone_in_the_chain(w):
    ended = call(w)
    recording = lambda: one(w.conn, "SELECT * FROM recording WHERE id = %s", ended["recording_id"])  # noqa: E731
    play = lambda: w.client.get(f"/api/recordings/{ended['recording_id']}/audio", headers=w.l2)  # noqa: E731

    w.at("2027-06-14", "10:00")  # one hour before the 6 months end
    assert recording()["state"] == "KEPT" and play().status_code == 200
    w.at("2027-06-14", "12:00")
    assert recording()["state"] == "PURGED"
    assert (play().status_code, play().json()["code"]) == (410, "RECORDING_PURGED")
    assert telephony_service.RECORDING_ASSET.exists()  # the sample file of the mock bridge is not borrower data

    (event,) = purges(w)
    assert (event["entity"], str(event["entity_id"]), event["actor_role"]) == ("recording", ended["recording_id"], "SYSTEM")
    assert event["payload"] == {"case_id": str(w.case), "type": "RECORDING"}
    assert event["rule_ids"] == ["R16-BR2", "CR-02"]
    assert w.outbox().count("retention.purged") == 1
    assert verify(w)["ok"]
    (item,) = [t for t in w.client.get(f"/api/cases/{w.case}", headers=w.l2).json()["timeline"] if t["kind"] == "CALL"]
    assert item["recording_state"] == "PURGED" and "recording deleted" in item["summary"]


def test_r16_ac5_a_voice_note_loses_its_audio_and_transcript_after_6_months(w, file_store):
    note = transcribed_note(w)
    files = lambda: [p.read_bytes() for p in file_store.rglob("*") if p.is_file()]  # noqa: E731
    w.at("2027-06-14", "11:00")  # captured at 11:30
    assert files() == [AUDIO]
    w.at("2027-06-14", "12:00")
    assert files() == []
    assert one(w.conn, "SELECT purged_at FROM note WHERE id = %s", note["client_uuid"])["purged_at"] is not None
    assert [r["text"] for r in w.conn.execute("SELECT text FROM transcript_version").fetchall()] == [ERASED]
    assert w.client.get(f"/api/notes/{note['client_uuid']}/audio", headers=w.l2).status_code == 404
    (event,) = purges(w)
    assert (event["entity"], event["payload"]["type"]) == ("note", "VOICE_NOTE")
    assert verify(w)["ok"]
    w.at("2027-06-15")  # the next run finds nothing
    assert len(purges(w)) == 1


def test_r16_ac5_a_purged_note_takes_no_late_audio_and_no_late_transcript(w, file_store):
    waiting, late = voice_note(w.case), voice_note(w.cases[1], audio=AUDIO + b"2")
    assert push(w.client, w.phone, [waiting, late]) == [("APPLIED", None)] * 2
    assert upload(w.client, w.phone, waiting).status_code == 200
    job = claim(w.client)
    w.at("2027-07-01")
    assert finish(w.client, job["job_id"]).status_code == 409  # the job stopped with the note
    assert claim(w.client) == 204
    # The phone still gets the hash that lets it delete its own copy (R20-BR5). The server keeps no file.
    r = upload(w.client, w.phone, late, audio=AUDIO + b"2")
    assert (r.status_code, r.json()["audio_sha256"]) == (200, hashlib.sha256(AUDIO + b"2").hexdigest())
    assert [p for p in file_store.rglob("*") if p.is_file()] == []
    assert one(w.conn, "SELECT count(*) AS n FROM transcript_version")["n"] == 0


# Legal hold --------------------------------------------------------------------------------------------------


def test_r16_ac5_a_legal_hold_stops_every_deletion_of_the_case_until_it_ends(w, file_store):
    ended = call(w)
    note = transcribed_note(w)
    dispute = w.dispute()  # an open dispute sets the hold, and the hold stays when the case is paid
    assert dispute.status_code == 201, dispute.text
    w.pay(case_row(w.conn, w.case)["overdue_amount"])
    assert w.status() == "PAID"
    w.at("2028-06-01")
    assert one(w.conn, "SELECT state FROM recording WHERE id = %s", ended["recording_id"])["state"] == "HELD"
    assert one(w.conn, "SELECT purged_at FROM note WHERE id = %s", note["client_uuid"])["purged_at"] is None
    assert borrower_of(w)["erased_at"] is None and loan_of(w)["erased_at"] is None
    assert purges(w) == []

    assert w.resolve(dispute.json()["id"], w.l1).status_code == 200  # after 7 days the dispute moved up to L1
    w.at("2028-06-02")
    assert {e["payload"]["type"] for e in purges(w)} == {"RECORDING", "VOICE_NOTE", "BORROWER_FIELDS"}
    assert borrower_of(w)["erased_at"] is not None
    assert verify(w)["ok"]


# Borrower fields, free text and audit payloads: 1 year after PAID or CLOSED -----------------------------------


def fill_every_text(w, admin):
    """Give the case each kind of text and each table that can hold the name of the borrower."""
    case = case_row(w.conn, w.case)
    name = {"s": SECRET, "case": w.case, "lender": w.a["lender"], "agent": w.agent, "l2": w.user("l2.alpha"),
            "borrower": case["borrower_id"]}
    assert push(w.client, w.phone, [text_note(w.case, f"{SECRET} said the salary is late")]) == [("APPLIED", None)]
    call(w)
    assert w.client.post(f"/api/cases/{w.case}/nudges", headers=w.l1, json={"template_key": "REMINDER"}).status_code == 201
    w.pay(50_000)  # makes a link, a payment, a FINAL receipt and a webhook event
    for sql in (
        "UPDATE borrower SET name = %(s)s WHERE id = %(borrower)s",
        "UPDATE collection_case SET track_pin_text = %(s)s WHERE id = %(case)s",
        "UPDATE contact_attempt SET rendered_text = %(s)s WHERE case_id = %(case)s AND kind = 'NUDGE'",
        "UPDATE allocation SET reason = %(s)s WHERE case_id = %(case)s",
        "UPDATE receipt SET content = content || jsonb_build_object('borrower_name', %(s)s::text)",
        "INSERT INTO inbound_webhook_event (provider, dedupe_key, event_type, state, lender_id, case_id, payload)"
        " VALUES ('RAZORPAY', 'test-1', 'payment.captured', 'PROCESSED', %(lender)s, %(case)s,"
        " jsonb_build_object('contact', %(s)s::text))",
        "INSERT INTO inbound_message (lender_id, borrower_id, channel, text, is_opt_out, received_at)"
        " VALUES (%(lender)s, %(borrower)s, 'SMS', %(s)s, false, now())",
        "INSERT INTO contact_outcome (lender_id, case_id, agent_id, contact_attempt_id, who_reached, result, note)"
        " VALUES (%(lender)s, %(case)s, %(agent)s, gen_random_uuid(), 'BORROWER', 'HARDSHIP', %(s)s)",
        "INSERT INTO promise_to_pay (id, lender_id, case_id, amount, due_date, deadline_at, borrower_words, state,"
        " created_by) VALUES (gen_random_uuid(), %(lender)s, %(case)s, 100, '2026-12-20', '2026-12-21', %(s)s,"
        " 'CANCELLED', %(agent)s)",
        "INSERT INTO escalation (lender_id, case_id, cause, owner_user_id, level, next_action, due_at, state)"
        " VALUES (%(lender)s, %(case)s, 'TASK_OVERDUE', %(l2)s, 'L2', %(s)s, now(), 'CLOSED')",
        "INSERT INTO dispute (lender_id, case_id, type, note, raised_by, owner_user_id, level, state, due_at,"
        " resolution_note, resolved_by, resolved_at) VALUES (%(lender)s, %(case)s, 'OTHER', %(s)s, %(agent)s, %(l2)s,"
        " 'L2', 'RESOLVED_FOR_LENDER', now(), %(s)s, %(l2)s, now())",
        "INSERT INTO visit (lender_id, case_id, agent_id, accuracy_band, fix_source, mocked, device_time, uptime_ms,"
        " sync_result, review_state, reviewed_by, reviewed_at, review_note) VALUES (%(lender)s, %(case)s, %(agent)s,"
        " 'NONE', 'NONE', false, now(), 1, 'APPLIED', 'ACCEPTED', %(l2)s, now(), %(s)s)",
        "INSERT INTO payment (lender_id, case_id, borrower_id, source, amount, state, sync_result, reject_reason)"
        " VALUES (%(lender)s, %(case)s, %(borrower)s, 'CASH', 100, 'REJECTED', 'APPLIED', %(s)s)",
    ):
        w.conn.execute(sql, name)
    w.conn.commit()


def tables_with(admin, text: str) -> set[str]:
    """Search each row of each table for the text. A new column cannot hide from this search."""
    tables = [r["t"] for r in admin.execute(
        "SELECT table_name AS t FROM information_schema.tables WHERE table_schema = 'public'"
        " AND table_type = 'BASE TABLE' AND table_name NOT IN ('spatial_ref_sys', 'pincode')").fetchall()]
    return {t for t in tables if admin.execute(
        f'SELECT 1 FROM "{t}" x WHERE to_jsonb(x)::text ILIKE %s LIMIT 1', (f"%{text}%",)).fetchone()}


def test_r16_ac5_one_year_after_closing_no_table_holds_the_name_the_phone_or_the_loan_number(w, admin):
    fill_every_text(w, admin)
    loan = loan_of(w)
    number = pii.plain(loan, "loan_account_no", w.a["lender"])
    case_before = case_row(w.conn, w.case)
    close(w)
    w.conn.commit()
    before = tables_with(admin, SECRET)
    assert before >= {"borrower", "note", "contact_attempt", "receipt", "inbound_message", "inbound_webhook_event",
                      "contact_outcome", "promise_to_pay", "escalation", "dispute", "visit", "payment", "allocation",
                      "audit_event"}  # audit_event: the typed reason of the closing. Closing itself clears the track note
    chain = {e["seq"]: e for e in events(w.conn, w.a["lender"])}

    w.at("2027-12-14", "10:00")  # one hour before the year ends
    assert borrower_of(w)["erased_at"] is None
    assert not [e for e in purges(w) if e["payload"]["type"] == "BORROWER_FIELDS"]
    w.at("2027-12-14", "12:00")
    w.conn.commit()
    admin.rollback()
    assert tables_with(admin, SECRET) == set()

    b, a = borrower_of(w), loan_of(w)
    assert (b["name"], b["phone_enc"], b["phone_bidx"], b["email_enc"], b["address_enc"]) == (ERASED, None, None, None, None)
    assert b["erased_at"] is not None and a["erased_at"] is not None
    assert (a["loan_account_no_enc"], a["loan_account_no_bidx"], a["loan_account_last4"]) == (None, None, "XXXX")
    assert tables_with(admin, number) == set()
    receipt = one(w.conn, "SELECT content, number FROM receipt")
    assert (receipt["content"]["borrower_name"], receipt["content"]["loan_last4"]) == (ERASED, "XXXX")
    # IDs, amounts and history stay.
    after = case_row(w.conn, w.case)
    assert {k: after[k] for k in ("id", "status", "overdue_amount", "closed_at", "borrower_id")} == {
        **{k: case_before[k] for k in ("id", "overdue_amount", "borrower_id")}, "status": "CLOSED", "closed_at": after["closed_at"]}
    assert receipt["content"]["amount"] == 50_000
    assert one(w.conn, "SELECT count(*) AS n FROM payment WHERE case_id = %s AND state = 'CONFIRMED'", w.case)["n"] == 1

    # Each audit payload of the case is a tombstone. The hashes did not change, and the chain is valid.
    now = {e["seq"]: e for e in events(w.conn, w.a["lender"])}
    erased = [e for s, e in now.items() if e["payload"].get("tombstone")]
    of_case = [s for s, e in chain.items() if str(w.case) in (e["payload"].get("case_id"), str(e["entity_id"]))]
    assert sorted(e["seq"] for e in erased) == sorted(of_case) and len(erased) > 8
    for e in erased:
        old = chain[e["seq"]]
        assert all(bytes(e[k]) == bytes(old[k]) for k in ("payload_hash", "prev_hash", "hash"))
        assert set(e["payload"]) == {"tombstone", "case_id", "rule"} and e["payload"]["case_id"] == str(w.case)
        assert e["reason"] in (None, ERASED) and (e["reason"] is None) == (old["reason"] is None)
        assert {k: e[k] for k in ("action", "real_time", "actor_id", "result")} == {
            k: old[k] for k in ("action", "real_time", "actor_id", "result")}
    assert verify(w)["ok"]
    # The other case did not change.
    assert loan_of(w, w.cases[1])["erased_at"] is None

    # The screens still open.
    detail = w.client.get(f"/api/cases/{w.case}", headers=w.l2)
    assert detail.status_code == 200, detail.text
    assert detail.json()["borrower"]["name"] == ERASED and "None" not in json.dumps(
        [t["summary"] for t in detail.json()["timeline"]])
    token = one(w.conn, "SELECT public_token FROM receipt")["public_token"]
    page = w.client.get(f"/api/receipts/{token}")
    assert page.status_code == 200 and SECRET not in page.text


def test_r16_ac5_a_paid_case_is_erased_one_year_after_the_payment(w):
    w.pay(case_row(w.conn, w.case)["overdue_amount"])
    assert w.status() == "PAID"
    w.at("2027-12-13")
    assert loan_of(w)["erased_at"] is None
    w.at("2027-12-15")
    assert loan_of(w)["erased_at"] is not None and verify(w)["ok"]


def test_r16_br2_the_borrower_stays_until_the_last_case_is_erased(w):
    w.conn.execute("UPDATE collection_case SET borrower_id = %s WHERE id = %s", (borrower_of(w)["id"], w.cases[1]))
    w.conn.execute("UPDATE loan_account SET borrower_id = %s WHERE id = (SELECT loan_account_id FROM collection_case"
                   " WHERE id = %s)", (borrower_of(w)["id"], w.cases[1]))
    w.conn.commit()
    close(w)
    w.at("2027-01-20")
    close(w, w.cases[1])
    w.at("2027-12-20")  # more than a year for the first case, less for the second
    assert loan_of(w)["erased_at"] is not None and loan_of(w, w.cases[1])["erased_at"] is None
    assert borrower_of(w)["erased_at"] is None and borrower_of(w)["phone_enc"] is not None
    w.at("2028-01-21")
    assert loan_of(w, w.cases[1])["erased_at"] is not None and borrower_of(w)["erased_at"] is not None


def test_r16_br2_a_reopened_case_stops_the_clock(w):
    close(w)
    w.conn.execute("UPDATE collection_case SET status = 'OPEN', close_reason = NULL, closed_at = NULL,"
                   " reopened_at = now() WHERE id = %s", (w.case,))
    w.conn.commit()
    w.at("2029-01-01")
    assert borrower_of(w)["erased_at"] is None and loan_of(w)["erased_at"] is None


def test_r16_br2_the_loan_number_of_an_erased_case_starts_a_new_case_on_import(conn, client):
    from tests.test_r08 import set_time, setup

    a, l1, (old,) = setup(conn, client)
    r = client.post(f"/api/cases/{old}/close", headers=l1, json={
        "version": case_row(conn, old)["version"], "close_reason": "SETTLED", "reason": "settled"})
    assert r.status_code == 200, r.text
    set_time(client, l1, "11:00", day="2028-01-05")
    r = post_import(client, l1, csv_bytes([make_row()]))
    assert r.status_code == 202 and not r.json()["rejected"], r.text
    rows = conn.execute("SELECT id, status FROM collection_case WHERE lender_id = %s", (a["lender"],)).fetchall()
    assert len(rows) == 2 and {str(x["id"]): x["status"] for x in rows}[old] == "CLOSED"


# The audit chain (R15-AC4, R15-BR4) ---------------------------------------------------------------------------


def erased_case(w):
    close(w)
    w.at("2027-12-20")
    (event,) = [e for e in purges(w) if e["payload"]["type"] == "BORROWER_FIELDS"]
    return event


@pytest.mark.parametrize("change", [
    "action = 'LOGOUT'", "reason = 'a new reason'", "payload = payload || '{\"note\": \"added\"}'",
    "payload_hash = sha256(payload_hash)", "real_time = real_time - interval '1 day'",
])
def test_r15_ac4_an_edit_of_an_erased_event_still_breaks_the_chain(w, admin, change):
    event = erased_case(w)
    seq = min(int(s) for s in event["payload"]["tombstones"])
    assert verify(w)["ok"]
    w.conn.commit()
    admin.execute(f"UPDATE audit_event SET {change} WHERE lender_id = %s AND seq = %s", (w.a["lender"], seq))
    admin.commit()
    assert verify(w)["first_broken_seq"] == seq


def test_r15_ac4_a_false_tombstone_breaks_the_chain(w, admin):
    """An attacker with psql cannot hide an edit behind the words of a tombstone."""
    erased_case(w)
    seq = one(w.conn, "SELECT min(seq) AS s FROM audit_event WHERE lender_id = %s AND action = 'LOGIN'", w.a["lender"])["s"]
    w.conn.commit()
    admin.execute("""UPDATE audit_event SET payload = '{"tombstone": true, "rule": "R16-BR2"}', action = 'LOGOUT'
                     WHERE lender_id = %s AND seq = %s""", (w.a["lender"], seq))
    admin.commit()
    assert verify(w)["first_broken_seq"] == seq


def test_r15_br4_the_api_user_can_make_tombstones_only_for_a_case_that_the_purge_erased(w):
    """The database function checks the rules again, so a fault in the API cannot erase other events."""
    attempt = "SELECT * FROM tombstone_case_audit(%s)"
    with pytest.raises(psycopg.errors.RaiseException):  # an open case
        w.conn.execute(attempt, (w.case,))
    w.conn.rollback()
    close(w)
    w.conn.execute("UPDATE loan_account SET erased_at = now() WHERE id = %s", (loan_of(w)["id"],))
    with pytest.raises(psycopg.errors.RaiseException):  # closed today, not one year ago
        w.conn.execute(attempt, (w.case,))
    w.conn.rollback()
    with pytest.raises(psycopg.errors.InsufficientPrivilege):
        w.conn.execute("UPDATE audit_event SET payload = '{}' WHERE lender_id = %s", (w.a["lender"],))
    w.conn.rollback()
    public = one(w.conn, "SELECT has_function_privilege('public', 'tombstone_case_audit(uuid)', 'EXECUTE') AS ok")
    assert public["ok"] is False


def test_r16_br2_a_hold_that_starts_after_the_job_made_its_list_still_stops_each_deletion(w, file_store):
    """The job makes its list first. Each deletion reads the hold again, and so does the database function."""
    ended = call(w)
    note = transcribed_note(w)
    close(w)
    w.conn.execute("UPDATE collection_case SET legal_hold = true WHERE id = %s", (w.case,))
    w.at("2028-06-01")
    lender = w.a["lender"]
    for purge, item in ((retention_service.purge_recording, ended["recording_id"]),
                        (retention_service.purge_voice_note, note["client_uuid"]), (retention_service.purge_case, w.case)):
        purge(w.conn, lender, item)
    assert purges(w) == [] and loan_of(w)["erased_at"] is None
    w.conn.commit()

    w.conn.execute("UPDATE loan_account SET erased_at = now() WHERE id = %s", (loan_of(w)["id"],))
    w.conn.commit()
    attempt = "SELECT * FROM tombstone_case_audit(%s)"
    with pytest.raises(psycopg.errors.RaiseException):
        w.conn.execute(attempt, (w.case,))
    w.conn.rollback()
    w.conn.execute("UPDATE collection_case SET legal_hold = false WHERE id = %s", (w.case,))
    assert w.conn.execute(attempt, (w.case,)).fetchall()  # only the hold stopped it


# Longer periods (R16-BR2) -------------------------------------------------------------------------------------


def put_periods(w, **months):
    value = {"recording_months": 6, "voice_note_months": 6, "borrower_months": 12, **months}
    return w.client.put("/api/settings/retention_overrides", headers=w.l1, json={"value": value})


@pytest.mark.parametrize("bad", [
    {"recording_months": 5}, {"voice_note_months": 5}, {"borrower_months": 11}, {"recording_months": 6.5},
    {"recording_months": True}, {"recording_months": "12"}, {"recording_months": 1201}, {"other": 12},
])
def test_r16_br2_a_lender_cannot_set_a_period_shorter_than_the_table(w, bad):
    r = put_periods(w, **bad)
    assert (r.status_code, r.json()["code"], r.json()["rule_ids"]) == (422, "OUT_OF_RANGE", ["R16-BR2"])


def test_r16_br2_longer_periods_move_each_end_date_and_the_purge_follows_them(w):
    assert w.client.get("/api/settings", headers=w.l1).json()["retention_overrides"] == {
        "version": 0, "value": {"recording_months": 6, "voice_note_months": 6, "borrower_months": 12}}
    old = call(w)
    note = transcribed_note(w)
    assert put_periods(w, recording_months=24, voice_note_months=12, borrower_months=36).status_code == 200
    keep = lambda: one(w.conn, "SELECT retain_until FROM recording WHERE id = %s", old["recording_id"])["retain_until"]  # noqa: E731
    assert keep().astimezone(classification.IST).date().isoformat() == "2028-12-14"  # the date that W04 shows
    w.at(15)
    new = call(w, w.cases[1])
    assert new["retain_until"].startswith("2028-12-15")
    close(w)
    w.at("2027-12-01")
    assert purges(w) == []
    w.at("2027-12-20")
    assert [(e["entity"], str(e["entity_id"])) for e in purges(w)] == [("note", note["client_uuid"])]
    w.at("2029-12-20")
    assert borrower_of(w)["erased_at"] is not None
    assert one(w.conn, "SELECT count(*) AS n FROM recording WHERE state = 'PURGED'")["n"] == 2


# The job ------------------------------------------------------------------------------------------------------


def test_r16_br2_the_hourly_jobs_run_the_purge_without_a_request(w):
    ended = call(w)
    w.conn.execute("UPDATE recording SET retain_until = '2026-12-01T00:00:00Z' WHERE id = %s", (ended["recording_id"],))
    w.conn.commit()
    jobs_service.run_once(w.conn)
    assert one(w.conn, "SELECT state FROM recording WHERE id = %s", ended["recording_id"])["state"] == "PURGED"


def test_r16_br2_one_failed_deletion_does_not_stop_the_others(w, monkeypatch, caplog):
    bad, good = call(w), call(w, w.cases[1])
    real = telephony_service.delete_recording
    bad_ref = one(w.conn, "SELECT storage_ref FROM recording WHERE id = %s", bad["recording_id"])["storage_ref"]

    def flaky(ref):
        if ref == bad_ref:
            raise OSError(SECRET)
        real(ref)

    monkeypatch.setattr(telephony_service, "delete_recording", flaky)
    w.at("2027-07-01")
    state = lambda r: one(w.conn, "SELECT state FROM recording WHERE id = %s", r["recording_id"])["state"]  # noqa: E731
    assert (state(bad), state(good)) == ("KEPT", "PURGED")
    assert SECRET not in caplog.text and verify(w)["ok"]


def test_r16_ac5_the_phone_gets_the_erased_text(w):
    push(w.client, w.phone, [text_note(w.case, f"{SECRET} said the salary is late")])
    note = transcribed_note(w)
    w.at("2027-07-01")
    r = pull(w.client, w.phone)
    assert r.status_code == 200, r.text
    row = {n["id"]: n for n in r.json()["changes"]["notes"]["updated"]}.get(note["client_uuid"])
    assert row is not None and SECRET not in json.dumps(row)


def test_r15_br4_the_digest_rule_of_a_tombstone(w):
    event = erased_case(w)
    rows = {str(e["seq"]): e for e in events(w.conn, w.a["lender"])}
    for seq, digest in event["payload"]["tombstones"].items():
        assert audit.record_hash(rows[seq]).hex() == digest
    assert uuid.UUID(event["payload"]["case_id"]) == uuid.UUID(str(w.case))
