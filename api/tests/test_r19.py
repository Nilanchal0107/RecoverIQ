"""R19 Sentiment View: AC1, AC2, AC4, AC5, AC6 and the API side of AC3 (Test Plan §2; R19-BR1 – BR6)."""

import inspect
import uuid
from datetime import datetime, timedelta

import pytest

from app.domain import (
    classification,
    guard,
    messages_service,
    notes_service,
    nudges_service,
    outbox,
    routing,
    scoring,
    sentiment_service,
    sync_service,
    worklist_query,
)
from app.domain.auth import principal_of
from app.domain.classification import IST
from app.domain.imports_service import run_import_batch
from app.domain.seed_generator import csv_bytes, scripted_row
from app.seed import seed_lender
from tests.conftest import PASSWORD, sign_in, token_for
from tests.test_r04 import add_agent
from tests.test_r07 import allocate, register

PUNE_N = 12  # at least 10: shown (R19-BR3)
LUCKNOW_N = 3  # fewer than 10: "too few to show"


def _who(conn, uid):
    return principal_of(conn, conn.execute("SELECT * FROM app_user WHERE id = %s", (uid,)).fetchone())


def _fixture(conn, admin):
    for pin, dist, state, lon, lat in (("411001", "Pune", "Maharashtra", 73.8567, 18.5204),
                                       ("226001", "Lucknow", "Uttar Pradesh", 80.9462, 26.8467)):
        admin.execute("INSERT INTO pincode (pincode, district, state, centroid) VALUES (%s, %s, %s,"
                      " ST_SetSRID(ST_MakePoint(%s, %s), 4326)::geography) ON CONFLICT DO NOTHING",
                      (pin, dist, state, lon, lat))
    admin.commit()
    a = seed_lender(conn, "r19", PASSWORD)
    lender = a["lender"]
    for branch, pin in (("Alpha", "411001"), ("Charlie", "226001")):
        conn.execute("INSERT INTO branch_pincode (lender_id, branch_id, pincode) VALUES (%s, %s, %s)",
                     (lender, a["branches"][branch], pin))
    today = classification.effective_today(conn, lender)
    rows = [scripted_row(today, f"SYN-R19-{i:03d}", dpd=40, bounces=1, missed=2, phone=f"+9198220{i:05d}",
                         name=f"Asha Patil {i}", pincode="411001", city="Pune", state="Maharashtra", lang="en")
            for i in range(PUNE_N)]
    rows += [scripted_row(today, f"SYN-R19-{100 + i:03d}", dpd=40, bounces=1, missed=2, phone=f"+9198221{i:05d}",
                          name=f"Ravi Verma {i}", pincode="226001", city="Lucknow", state="Uttar Pradesh", lang="hi")
             for i in range(LUCKNOW_N)]
    res = run_import_batch(conn, p=_who(conn, a["users"]["l1.north"][0]), filename="r19.csv", raw=csv_bytes(rows),
                           as_of_date=today, is_synthetic=True)
    assert not res["rejected"], res
    cases = conn.execute(
        "SELECT c.*, b.city FROM collection_case c JOIN borrower b ON b.id = c.borrower_id"
        " WHERE c.lender_id = %s ORDER BY b.city DESC, b.name", (lender,)).fetchall()
    conn.commit()
    return a, lender, [c for c in cases if c["city"] == "Pune"], [c for c in cases if c["city"] == "Lucknow"]


def _signal(conn, case, *, value, days_ago, reason="REFUSED", kind="OUTCOME", label_by="RULES", confidence=None):
    now = classification.effective_now(conn, case["lender_id"])
    conn.execute(
        """INSERT INTO sentiment_signal (lender_id, borrower_id, case_id, source_kind, source_id, value, confidence,
                                         label_by, model_version, reason, occurred_at)
           VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)""",
        (case["lender_id"], case["borrower_id"], case["id"], kind, uuid.uuid4(), value, confidence, label_by,
         "test-model-1" if label_by == "AI" else "rules-v1", reason, now - timedelta(days=days_ago)))


def _person(conn, case):
    return conn.execute("SELECT sentiment_score, sentiment_band FROM borrower WHERE id = %s",
                        (case["borrower_id"],)).fetchone()


def test_r19_ac1_each_signal_scored_per_table_low_confidence_counts_zero_reason_and_version(conn, admin):
    a, lender, pune, _ = _fixture(conn, admin)
    agent = a["users"]["l2.alpha"][0]  # any user of the lender writes the rows; the batch reads them
    case = pune[0]
    outcomes = {}
    for code in ("PROMISED", "PAID_NOW", "CALLBACK", "REFUSED", "HARDSHIP", "DISPUTE"):
        outcomes[code] = conn.execute(
            "INSERT INTO contact_outcome (lender_id, case_id, agent_id, contact_attempt_id, who_reached, result, note,"
            " callback_at) VALUES (%s, %s, %s, gen_random_uuid(), 'BORROWER', %s, 'n', now()) RETURNING id",
            (lender, case["id"], agent, code)).fetchone()["id"]
    no_contact = conn.execute(
        "INSERT INTO contact_outcome (lender_id, case_id, agent_id, contact_attempt_id, who_reached)"
        " VALUES (%s, %s, %s, gen_random_uuid(), 'NO_ANSWER') RETURNING id", (lender, case["id"], agent)).fetchone()["id"]
    promises = {}
    for state in ("KEPT", "PARTIALLY_KEPT", "BROKEN", "CANCELLED"):
        promises[state] = conn.execute(
            "INSERT INTO promise_to_pay (lender_id, case_id, amount, due_date, deadline_at, state, created_by, judged_at)"
            " VALUES (%s, %s, 100, current_date, now(), %s, %s, now()) RETURNING id",
            (lender, case["id"], state, agent)).fetchone()["id"]
    note = conn.execute(
        "INSERT INTO note (id, lender_id, case_id, agent_id, kind, language, text, state, captured_at) VALUES"
        " (gen_random_uuid(), %s, %s, %s, 'TEXT', 'en', 'Asha Patil 0 says she lost her job, call 9822012345 or"
        " asha@example.com', 'SYNCED', now()) RETURNING id", (lender, case["id"], agent)).fetchone()["id"]
    reply = conn.execute(
        "INSERT INTO inbound_message (lender_id, borrower_id, channel, text, is_opt_out, received_at)"
        " VALUES (%s, %s, 'WHATSAPP', 'Thank you, I will pay tomorrow', false, now()) RETURNING id",
        (lender, case["borrower_id"])).fetchone()["id"]
    conn.commit()

    result = sentiment_service.run_batch(conn, lender)
    assert result["ran"] and result["label_by"] == "RULES"
    got = {r["source_id"]: r for r in conn.execute("SELECT * FROM sentiment_signal WHERE lender_id = %s", (lender,))}

    expected = {"PROMISED": 1, "PAID_NOW": 1, "CALLBACK": 0, "REFUSED": -1, "HARDSHIP": -1}
    for code, value in expected.items():
        s = got[outcomes[code]]
        assert (s["source_kind"], s["value"], s["reason"]) == ("OUTCOME", value, code)
    assert outcomes["DISPUTE"] not in got and no_contact not in got  # not a signal (R19-BR1)
    for state, value in {"KEPT": 1, "PARTIALLY_KEPT": 0, "BROKEN": -1}.items():
        assert (got[promises[state]]["value"], got[promises[state]]["reason"]) == (value, f"PROMISE_{state}")
    assert promises["CANCELLED"] not in got

    n = got[note]
    assert (n["source_kind"], n["value"], n["label_by"]) == ("NOTE", -1, "RULES")
    assert "Patil" not in n["reason"] and "9822012345" not in n["reason"] and "asha@" not in n["reason"]
    assert len(n["reason"]) <= 80 and n["reason"].startswith("A. P. 0 says she lost her job")
    assert (got[reply]["source_kind"], got[reply]["value"], got[reply]["case_id"]) == ("REPLY", 1, case["id"])
    assert all(s["model_version"] for s in got.values())

    # New signals only: a second run adds nothing.
    assert sentiment_service.run_batch(conn, lender)["new_signals"] == 0

    # A model label below 0.6 confidence counts as 0; at 0.6 or more it counts.
    low, high = pune[1], pune[2]
    _signal(conn, low, value=-1, days_ago=0, kind="NOTE", label_by="AI", confidence=0.59, reason="x")
    _signal(conn, high, value=-1, days_ago=0, kind="NOTE", label_by="AI", confidence=0.6, reason="x")
    sentiment_service.run_batch(conn, lender)
    assert (float(_person(conn, low)["sentiment_score"]), _person(conn, low)["sentiment_band"]) == (0.0, "NEUTRAL")
    assert (float(_person(conn, high)["sentiment_score"]), _person(conn, high)["sentiment_band"]) == (-1.0, "NEGATIVE")


def test_r19_ac2_recency_weighted_90_day_mean_and_bands_match_hand_calculation(conn, admin):
    _, lender, pune, _ = _fixture(conn, admin)
    a_case, b_case, c_case = pune[0], pune[1], pune[2]
    # A: +1 today (w 1), −1 at 30 days (w 0.5), −1 at 60 days (w 0.25), +1 at 100 days (outside 90).
    for value, days in ((1, 0), (-1, 30), (-1, 60), (1, 100)):
        _signal(conn, a_case, value=value, days_ago=days)
    # B: −1 today, +1 at 60 days: (−1 + 0.25) / 1.25 = −0.6.
    for value, days in ((-1, 0), (1, 60)):
        _signal(conn, b_case, value=value, days_ago=days)
    # C: only a signal older than 90 days: no score.
    _signal(conn, c_case, value=-1, days_ago=91)
    sentiment_service.run_batch(conn, lender)

    assert float(_person(conn, a_case)["sentiment_score"]) == pytest.approx((1 - 0.5 - 0.25) / 1.75, abs=1e-3)
    assert _person(conn, a_case)["sentiment_band"] == "NEUTRAL"
    assert float(_person(conn, b_case)["sentiment_score"]) == pytest.approx(-0.6, abs=1e-3)
    assert _person(conn, b_case)["sentiment_band"] == "NEGATIVE"
    assert _person(conn, c_case)["sentiment_band"] is None
    assert [sentiment_service.band(x) for x in (-0.331, -0.33, 0.33, 0.331)] == ["NEGATIVE", "NEUTRAL", "NEUTRAL",
                                                                                   "POSITIVE"]


def test_r19_ac3_api_shares_with_n_too_few_top_reasons_and_watch_list(conn, admin, client):
    a, lender, pune, lucknow = _fixture(conn, admin)
    for i, case in enumerate(pune):
        _signal(conn, case, value=1, days_ago=35, reason="PROMISE_KEPT", kind="PROMISE")
        if i < 6:  # half turn Negative in the last 30 days: a rise of 50 points (R19-BR4)
            _signal(conn, case, value=-1, days_ago=1, reason="REFUSED" if i < 4 else "HARDSHIP")
        if i < 2:
            _signal(conn, case, value=-1, days_ago=2, reason="PROMISE_BROKEN", kind="PROMISE")
    for case in lucknow:
        _signal(conn, case, value=-1, days_ago=1)
    conn.commit()

    body = client.get("/api/sentiment?level=CITY", headers=sign_in(client, a["users"]["exec"][1])).json()
    areas = {x["key"]: x for x in body["areas"]}
    assert areas["Pune"]["n"] == PUNE_N and not areas["Pune"]["too_few"]
    assert (areas["Pune"]["share_negative"], areas["Pune"]["share_positive"]) == (0.5, 0.5)
    assert areas["Pune"]["top_reasons"] == ["REFUSED", "HARDSHIP", "PROMISE_BROKEN"]  # negative codes only
    assert (areas["Pune"]["band"], areas["Lucknow"]["band"]) == ("NEUTRAL", None)
    assert areas["Lucknow"] == {**areas["Lucknow"], "n": LUCKNOW_N, "too_few": True, "share_negative": None,
                                "mean": None, "top_reasons": []}
    assert areas["Pune"]["lat"] == pytest.approx(18.5204)
    assert body["watch_list"] == [{"key": "Pune", "level": "CITY", "share_negative": 0.5,
                                   "previous_share_negative": 0.0, "rise": 0.5}]
    assert body["is_synthetic"] is True  # the "demo data" badge

    states = client.get("/api/sentiment?level=STATE", headers=sign_in(client, a["users"]["exec"][1])).json()
    assert {x["key"]: x["n"] for x in states["areas"]} == {"Maharashtra": PUNE_N, "Uttar Pradesh": LUCKNOW_N}


def test_r19_ac4_sentiment_changes_neither_score_nor_contact_frequency(conn, admin):
    _, lender, pune, _ = _fixture(conn, admin)
    case = pune[0]
    now = classification.effective_now(conn, lender)
    conn.execute("UPDATE collection_case SET track = 'DIGITAL', track_since = %s WHERE id = %s",
                 (now - timedelta(days=4), case["id"]))

    def snapshot():
        score = scoring.score_case(conn, lender_id=lender, case_id=case["id"], trigger="INTAKE")
        due = conn.execute(nudges_service._CADENCE_DUE, {"lender": lender, "now": now, "batch": 1000}).fetchall()
        return score["value"], score["reasons"], [(d["id"], d["step"]) for d in due]

    before = snapshot()
    for days in range(5):
        _signal(conn, case, value=-1, days_ago=days, reason="HARDSHIP")
    sentiment_service.run_batch(conn, lender)
    assert _person(conn, case)["sentiment_band"] == "NEGATIVE"
    assert snapshot() == before
    conn.execute("UPDATE borrower SET sentiment_score = 1, sentiment_band = 'POSITIVE' WHERE id = %s",
                 (case["borrower_id"],))
    assert snapshot() == before
    # The modules that decide the score, the cadence and who is contacted never read sentiment (R02-BR3, CR-06).
    for module in (scoring, nudges_service, messages_service, guard, routing, worklist_query):
        assert "sentiment" not in inspect.getsource(module).lower(), module.__name__


def test_r19_ac5_each_role_sees_its_level_and_exec_aggregates_only(conn, admin, client):
    a, lender, pune, lucknow = _fixture(conn, admin)
    for case in pune + lucknow:
        _signal(conn, case, value=-1, days_ago=1)
    sentiment_service.run_batch(conn, lender)
    conn.commit()

    def keys(user, **q):
        r = client.get("/api/sentiment", params={"level": "CITY", **q}, headers=sign_in(client, a["users"][user][1]))
        assert r.status_code == 200, r.text
        return r.json()

    assert {x["key"] for x in keys("l2.alpha")["areas"]} == {"Pune"}  # branch
    assert keys("l2.alpha")["watch_list"] == []  # the watch-list is for L1 and the Executive (R19-BR4)
    assert {x["key"] for x in keys("l1.north")["areas"]} == {"Pune"}  # region
    assert {x["key"] for x in keys("l1.south")["areas"]} == {"Lucknow"}
    exec_body = keys("exec")
    assert {x["key"] for x in exec_body["areas"]} == {"Pune", "Lucknow"}  # lender
    flat = repr(exec_body)
    assert "Asha" not in flat and str(pune[0]["borrower_id"]) not in flat  # aggregates only
    assert all(set(x) == {"key", "n", "too_few", "band", "share_negative", "share_neutral", "share_positive", "mean",
                          "top_reasons", "lat", "lng"} for x in exec_body["areas"])

    r = client.get("/api/sentiment", params={"org_unit_id": str(a["branches"]["Charlie"])},
                   headers=sign_in(client, a["users"]["l2.alpha"][1]))
    assert r.status_code == 403
    agent = conn.execute("INSERT INTO app_user (lender_id, role, org_unit_id, name, email, phone, password_hash)"
                         " VALUES (%s, 'AGENT', %s, 'Agent (synthetic)', 'ag@r19.example', '+919800099001', 'h')"
                         " RETURNING id", (lender, a["branches"]["Alpha"])).fetchone()["id"]
    assert client.get("/api/sentiment", headers=token_for(conn, agent)).status_code == 403

    # The person's band is on the case for managers (and in the agent's pull, R05-AC3), never for the Executive.
    l2_cases = client.get("/api/cases", headers=sign_in(client, a["users"]["l2.alpha"][1])).json()
    exec_cases = client.get("/api/cases", headers=sign_in(client, a["users"]["exec"][1])).json()
    assert {c["sentiment_band"] for c in l2_cases["items"]} == {"NEGATIVE"}
    assert {c["sentiment_band"] for c in exec_cases["items"]} == {None}


def test_r19_ac5_l2_and_agent_see_the_persons_reasons_on_the_case_exec_does_not(conn, admin, client, monkeypatch):
    a, lender, pune, _ = _fixture(conn, admin)
    case = pune[0]
    name = conn.execute("SELECT name FROM borrower WHERE id = %s", (case["borrower_id"],)).fetchone()["name"]
    note = sentiment_service.excerpt(f"{name} lost job, call 9876543210", name)  # masked when stored (R19-BR1)
    assert "9876543210" not in note and "Patil" not in note
    _signal(conn, case, value=-1, days_ago=1, reason="REFUSED")
    _signal(conn, case, value=-1, days_ago=5, reason=note, kind="NOTE")
    _signal(conn, case, value=1, days_ago=100, reason="PROMISED")  # outside the 90 days (R19-BR2)
    sentiment_service.run_batch(conn, lender)
    conn.commit()
    want = [("REFUSED", -1, "RULES"), (note, -1, "RULES")]  # newest first

    def detail(user):
        r = client.get(f"/api/cases/{case['id']}", headers=sign_in(client, a["users"][user][1]))
        assert r.status_code == 200, r.text
        return r.json()

    b = detail("l2.alpha")["borrower"]  # L2: the band and its reasons, to choose the approach (R19-BR4)
    assert b["sentiment_band"] == "NEGATIVE"
    assert [(s["reason"], s["value"], s["label_by"]) for s in b["sentiment_signals"]] == want
    assert all(set(s) == {"reason", "value", "label_by", "occurred_at"} for s in b["sentiment_signals"])

    exec_body = detail("exec")  # the Executive: aggregates only (R19-BR5)
    assert "sentiment_band" not in exec_body["borrower"] and "sentiment_signals" not in exec_body["borrower"]
    assert "REFUSED" not in repr(exec_body) and note not in repr(exec_body)

    agent = add_agent(conn, a, "Sentiment Agent")
    allocate(conn, a, case["id"], agent)
    headers = register(client, monkeypatch, "phone-r19")
    r = client.get("/api/sync/pull", headers=headers, params={"schema_version": sync_service.SCHEMA_VERSION})
    assert r.status_code == 200, r.text
    (row,) = [x for x in r.json()["changes"]["borrowers"]["updated"] if x["case_id"] == str(case["id"])]
    assert row["sentiment_band"] == "NEGATIVE"
    assert [(s["reason"], s["value"], s["label_by"]) for s in row["sentiment_signals"]] == want


def test_r19_ac6_rules_label_without_model_and_no_batch_while_stt_runs(conn, admin, client):
    a, lender, pune, _ = _fixture(conn, admin)
    agent = a["users"]["l2.alpha"][0]
    assert sentiment_service.rules_value("Paisa nahi hai, naukri chali gayi") == -1
    assert sentiment_service.rules_value("मैं कल दे दूंगा, धन्यवाद") == 1
    assert sentiment_service.rules_value("मी उद्या पैसे भरतो") == 1
    assert sentiment_service.rules_value("पैसे नाहीत, आजारी आहे") == -1
    assert sentiment_service.rules_value("nahi dunga") == -1
    assert sentiment_service.rules_value("Met at the shop") == 0

    conn.execute("INSERT INTO note (id, lender_id, case_id, agent_id, kind, language, text, state, captured_at) VALUES"
                 " (gen_random_uuid(), %s, %s, %s, 'TEXT', 'hi', 'paise nahi hai', 'SYNCED', now())",
                 (lender, pune[0]["id"], agent))
    job = conn.execute("INSERT INTO worker_job (lender_id, kind, entity_id, input, state, max_attempts, lease_until)"
                       " VALUES (%s, 'TRANSCRIBE', gen_random_uuid(), '{}', 'RUNNING', 3, now() + interval '5 minutes')"
                       " RETURNING id", (lender,)).fetchone()["id"]
    conn.commit()
    assert sentiment_service.run_batch(conn, lender) == {"ran": False, "reason": "STT_RUNNING"}
    assert conn.execute("SELECT count(*) AS n FROM sentiment_signal").fetchone()["n"] == 0
    r = client.post("/api/sentiment/run", headers=sign_in(client, a["users"]["l1.north"][1]))
    assert r.status_code == 202 and r.json()["ran"] is False

    # The other way round: while a batch holds its transaction, a TRANSCRIBE job is not claimed (R19-BR6).
    conn.execute("UPDATE worker_job SET state = 'QUEUED', lease_until = NULL WHERE id = %s", (job,))
    conn.commit()
    conn.execute("SELECT pg_advisory_xact_lock(%s)", (notes_service.STT_LOCK,))
    assert notes_service.claim(admin, ["TRANSCRIBE"]) is None
    admin.rollback()
    conn.rollback()
    assert notes_service.claim(admin, ["TRANSCRIBE"])["job_id"] == job
    admin.commit()

    conn.execute("UPDATE worker_job SET state = 'DONE' WHERE id = %s", (job,))
    conn.commit()
    r = client.post("/api/sentiment/run", headers=sign_in(client, a["users"]["l1.north"][1]))
    assert r.status_code == 202 and r.json() == {"ran": True, "new_signals": 1, "label_by": "RULES"}
    s = conn.execute("SELECT * FROM sentiment_signal").fetchone()
    assert (s["label_by"], s["model_version"], s["value"]) == ("RULES", "rules-v1", -1)
    view = client.get("/api/sentiment", headers=sign_in(client, a["users"]["exec"][1])).json()
    assert view["scored_by_rules"] is True  # the map says "rules"

    assert client.post("/api/sentiment/run", headers=sign_in(client, a["users"]["l2.alpha"][1])).status_code == 403
    conn.execute("UPDATE lender SET demo_mode = false WHERE id = %s", (lender,))
    conn.commit()
    r = client.post("/api/sentiment/run", headers=sign_in(client, a["users"]["l1.north"][1]))
    assert (r.status_code, r.json()["code"]) == (403, "DEMO_MODE_ONLY")


def test_r19_ac6_nightly_batch_runs_once_after_two_am(conn, admin):
    _, lender, _, _ = _fixture(conn, admin)
    tomorrow = classification.effective_today(conn, lender) + timedelta(days=1)

    def due(hour, minute=0):
        at = datetime(tomorrow.year, tomorrow.month, tomorrow.day, hour, minute, tzinfo=IST)
        return bool(conn.execute(sentiment_service.NIGHTLY_DUE, {"lender": lender, "now": at}).fetchall())

    assert not due(1, 59) and due(2, 0)
    event = outbox.emit(conn, lender_id=lender, event_type="sentiment.batch_completed", entity="lender",
                        entity_id=lender, payload={})
    conn.execute("UPDATE event_outbox SET simulated_time = %s WHERE seq = %s",
                 (datetime(tomorrow.year, tomorrow.month, tomorrow.day, 2, 5, tzinfo=IST), event["seq"]))
    assert not due(3) and not due(23, 59)
