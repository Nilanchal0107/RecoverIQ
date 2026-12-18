"""R23 demo clock: AC3 API checks from Test Plan §2."""

import csv
import io
from datetime import UTC, date, datetime, timedelta

import pytest

from app.core import config
from app.core.errors import ApiError
from app.domain import classification, evidence_service, jobs_service, payment_gateway, pii
from app.domain.auth import principal_of
from app.domain.imports_parser import parse_rows
from app.domain.seed_generator import build_rows
from app.seed import seed_demo, seed_lender
from tests.conftest import PASSWORD, sign_in


def test_r23_ac3_l1_sets_and_clears_demo_time_and_audit_keeps_both_times(conn, client):
    lender = seed_lender(conn, "r23-ac3", PASSWORD)
    conn.commit()
    l1 = sign_in(client, lender["users"]["l1.north"][1])
    target = datetime.now(UTC) + timedelta(days=5, hours=2)

    response = client.put(
        "/api/demo/simulated-time",
        headers=l1,
        json={"simulated_now": target.isoformat()},
    )
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["simulated_now"] is not None
    assert abs((datetime.fromisoformat(body["simulated_now"]) - target).total_seconds()) < 5
    assert body["offset"] > 0

    me = client.get("/api/me", headers=l1)
    assert me.status_code == 200
    assert me.json()["lender"]["demo_mode"] is True
    assert me.json()["lender"]["simulated_now"] is not None

    set_event = conn.execute(
        """SELECT real_time,simulated_time,payload FROM audit_event
           WHERE lender_id=%s AND action='SIMULATED_TIME_CHANGED' ORDER BY seq DESC LIMIT 1""",
        (lender["lender"],),
    ).fetchone()
    assert set_event["real_time"] is not None
    assert set_event["simulated_time"] is not None
    assert set_event["payload"]["offset_seconds"] == body["offset"]
    assert abs((set_event["simulated_time"] - target).total_seconds()) < 5

    cleared = client.put("/api/demo/simulated-time", headers=l1, json={"simulated_now": None})
    assert cleared.status_code == 200, cleared.text
    assert cleared.json() == {"simulated_now": None, "offset": None}

    l2 = sign_in(client, lender["users"]["l2.alpha"][1])
    forbidden = client.put(
        "/api/demo/simulated-time", headers=l2,
        json={"simulated_now": target.isoformat()},
    )
    assert (forbidden.status_code, forbidden.json()["code"]) == (403, "FORBIDDEN")


def test_r23_ac3_non_demo_l1_cannot_set_simulated_time(conn, client):
    lender = seed_lender(conn, "r23-nondemo", PASSWORD)
    conn.execute("UPDATE lender SET demo_mode=false,simulated_offset=NULL WHERE id=%s", (lender["lender"],))
    conn.commit()
    l1 = sign_in(client, lender["users"]["l1.north"][1])
    response = client.put(
        "/api/demo/simulated-time",
        headers=l1,
        json={"simulated_now": (datetime.now(UTC) + timedelta(days=1)).isoformat()},
    )
    assert (response.status_code, response.json()["code"]) == (403, "DEMO_MODE_ONLY")


# --- AC4: the seed generator (Seed Data Spec §1 rule 3, §5) ---------------------------------------------------------

def load_test_directory(admin):
    """A tiny synthetic pin-code directory with coordinates. The API login cannot write E31, so the owner does."""
    for state, lat, lon, districts in (("Maharashtra", 18.5, 73.8, 4), ("Uttar Pradesh", 26.8, 80.9, 1), ("Tamil Nadu", 13.0, 80.2, 1)):
        for d in range(districts):
            for k in range(3):
                admin.execute(
                    "INSERT INTO pincode (pincode, district, state, centroid) VALUES (%s, %s, %s,"
                    " ST_SetSRID(ST_MakePoint(%s, %s), 4326)::geography)",
                    (f"{ {'Maharashtra': 41, 'Uttar Pradesh': 22, 'Tamil Nadu': 60}[state] }{d}{k:03d}", f"{state} D{d}", state, lon + d * 0.1 + k * 0.01, lat),
                )
    admin.commit()


def case_row(conn, lender, account):
    loan = pii.find_loan_account(conn, lender, account)
    return conn.execute("SELECT * FROM collection_case WHERE loan_account_id = %s", (loan["id"],)).fetchone()


def test_r23_ac4_seed_writes_through_the_import_path_and_places_the_scripted_cases(conn, admin, tmp_path):
    a = seed_lender(conn, "r23-ac4", PASSWORD)
    load_test_directory(admin)
    out = seed_demo(conn, a, cases=100, as_of=date.today(), files_dir=tmp_path)
    conn.commit()
    lender = a["lender"]

    # Through the import path: two batches, every row synthetic, and the audit chain has the import events.
    batches = conn.execute("SELECT is_synthetic FROM import_batch WHERE lender_id = %s", (lender,)).fetchall()
    assert len(batches) == 2 and all(b["is_synthetic"] for b in batches)
    cases = conn.execute("SELECT is_synthetic FROM collection_case WHERE lender_id = %s", (lender,)).fetchall()
    assert len(cases) == 100 + 17 and all(c["is_synthetic"] for c in cases)
    assert len(out["agents"]) == 11

    sc03, sc04 = case_row(conn, lender, "SYN-DEMO-0001"), case_row(conn, lender, "SYN-DEMO-0002")
    assert (sc03["track"], sc04["track"], sc04["track_pinned_until"]) == ("DIGITAL", "DIGITAL", None)
    for account, agent in (
        ("SYN-DEMO-0003", "AG-01"),
        ("SYN-DEMO-0008", "AG-09"),
        ("SYN-DEMO-0011", "AG-04"),
        ("SYN-DEMO-0012", "AG-04"),
        ("SYN-DEMO-0017", "AG-01"),
    ):  # SC-05, SC-10, SC-11, SC-12, SC-17
        case = case_row(conn, lender, account)
        alloc = conn.execute("SELECT * FROM allocation WHERE case_id = %s AND state = 'ACTIVE'", (case["id"],)).fetchone()
        assert case["track"] == "FIELD" and alloc["agent_id"] == out["agents"][agent]
        assert alloc["visitable_from"] < datetime.now(UTC)  # already passed
    sc11 = case_row(conn, lender, "SYN-DEMO-0011")
    sc12 = case_row(conn, lender, "SYN-DEMO-0012")
    assert conn.execute("SELECT count(*) AS n FROM mfi_meeting WHERE borrower_id = %s AND NOT attended", (sc11["borrower_id"],)).fetchone()["n"] == 2
    assert conn.execute("SELECT count(*) AS n FROM mfi_meeting WHERE borrower_id = %s AND NOT attended", (sc12["borrower_id"],)).fetchone()["n"] == 1
    sc17 = case_row(conn, lender, "SYN-DEMO-0017")
    flagged = conn.execute("SELECT flags, review_state FROM visit WHERE case_id = %s", (sc17["id"],)).fetchall()
    assert len(flagged) == 3 and all(v["review_state"] == "FLAGGED" for v in flagged)
    assert {flag for v in flagged for flag in v["flags"]} == {"FAR", "MOCK_LOCATION", "CLOCK_MISMATCH"}
    assert case_row(conn, lender, "SYN-DEMO-0014")["branch_id"] is None  # SC-14
    sc06 = case_row(conn, lender, "SYN-DEMO-0004")
    links = conn.execute("SELECT status, amount FROM payment_link WHERE case_id = %s", (sc06["id"],)).fetchall()
    assert [(x["status"], x["amount"]) for x in links] == [("CREATED", sc06["overdue_amount"])]
    sc13 = case_row(conn, lender, "SYN-DEMO-0013-1")
    assert conn.execute("SELECT count(*) AS n FROM collection_case WHERE borrower_id = %s", (sc13["borrower_id"],)).fetchone()["n"] == 3
    sent = conn.execute("SELECT (sent_at AT TIME ZONE 'Asia/Kolkata')::date AS day FROM contact_attempt WHERE borrower_id = %s",
                        (sc13["borrower_id"],)).fetchall()
    assert [s["day"] for s in sent] == [date.today()] * 2  # "2 messages already sent today" (Seed Data Spec, SC-13)
    assert conn.execute("SELECT simulated_offset FROM lender WHERE id = %s", (lender,)).fetchone()["simulated_offset"] is None

    # SC-09: the case with a full history. Demo step 9 exports its evidence pack (R15-BR8).
    sc09 = case_row(conn, lender, "SYN-DEMO-0007")
    l2 = principal_of(conn, conn.execute("SELECT * FROM app_user WHERE id = %s", (a["users"]["l2.alpha"][0],)).fetchone())
    pack = evidence_service.build(conn, l2, sc09["id"])
    assert (sc09["status"], sc09["legal_hold"]) == ("IN_PROGRESS", False)
    assert [(x["agent"], x["state"]) for x in pack["allocations"]] == [("AG-01 (synthetic)", "ACTIVE")]
    assert pack["pre_visit_notices"][0]["sent_at"] and [c["recording"]["state"] for c in pack["calls"]] == ["KEPT", "KEPT"]
    assert [(v["review_state"], v["flags"]) for v in pack["visits"]] == [("NOT_FLAGGED", []), ("NOT_FLAGGED", [])]
    assert [n["language"] for n in pack["notes"]] == ["hi", "mr"] and all(n["text"] for n in pack["notes"])
    assert [x["state"] for x in pack["promises"]] == ["KEPT"]
    (paid,) = pack["payments"]
    assert (paid["state"], paid["amount"], paid["receipts"][0]["kind"]) == ("CONFIRMED", 200_000, "FINAL")
    assert [d["state"] for d in pack["disputes"]] == ["RESOLVED_FOR_LENDER"]
    assert pack["audit_chain"]["check"]["ok"] and pack["pack"]["label"] == "SYNTHETIC DEMO DATA"

    # SC-07, SC-08, SC-15: the promises and the dispute of demo step 6 (R11).
    tomorrow = classification.effective_today(conn, lender) + timedelta(days=1)
    sc07, sc08, sc15 = (case_row(conn, lender, f"SYN-DEMO-{n}") for n in ("0005", "0006", "0015"))
    promises = lambda case: conn.execute(  # noqa: E731
        "SELECT state, due_date, judged_at FROM promise_to_pay WHERE case_id = %s ORDER BY created_at", (case["id"],)).fetchall()
    assert (sc07["status"], [(p["state"], p["due_date"]) for p in promises(sc07)]) == ("PTP", [("CREATED", tomorrow)])
    broken, still_open = promises(sc08)
    assert (sc08["status"], broken["state"], still_open["state"]) == ("PTP", "BROKEN", "CREATED")
    assert broken["judged_at"].astimezone(classification.IST).date() == date.today() - timedelta(days=20)
    assert [t["state"] for t in conn.execute("SELECT state FROM agent_task WHERE case_id = %s", (sc08["id"],))] == ["DONE"]
    disputes = conn.execute("SELECT type, state FROM dispute WHERE case_id = %s", (sc15["id"],)).fetchall()
    assert (sc15["status"], disputes) == ("DISPUTED", [{"type": "AMOUNT_WRONG", "state": "OPEN"}])
    # SC-16: cash of ₹4,000 with a deposit that is too late, whatever the day and the hour of the seed (R10-BR5).
    sc16 = case_row(conn, lender, "SYN-DEMO-0016")
    (cash,) = conn.execute("SELECT * FROM payment WHERE case_id = %s", (sc16["id"],)).fetchall()
    assert (cash["state"], cash["amount"], sc16["pending_amount"]) == ("PROVISIONAL", 400_000, 400_000)
    assert cash["collected_at"] < cash["deposit_due_at"] < datetime.now(UTC)
    assert cash["credited_agent_id"] == out["agents"]["AG-01"]
    assert [e["cause"] for e in conn.execute("SELECT cause FROM escalation WHERE case_id = %s", (sc16["id"],))] == ["DEPOSIT_OVERDUE"]
    # Demo step 6: three days later both promises break. SC-08 is the second one in 60 days, so it goes to L2.
    conn.execute("UPDATE lender SET simulated_offset = interval '3 days' WHERE id = %s", (lender,))
    jobs_service.run_for_lender(conn, lender)
    causes = lambda case: [e["cause"] for e in conn.execute(  # noqa: E731
        "SELECT cause FROM escalation WHERE case_id = %s", (case["id"],))]
    assert (promises(sc07)[0]["state"], causes(sc07)) == ("BROKEN", [])
    assert causes(sc08) == ["PTP_BROKEN_REPEAT"]

    # SC-01, SC-02: the files the demo uploads are written, and are not loaded.
    assert len(parse_rows("f.csv", (tmp_path / "import-demo.csv").read_bytes())[1]) == 50
    assert pii.find_loan_account(conn, lender, "SYN-IMPORT-0001") is None
    header = next(csv.reader(io.StringIO((tmp_path / "import-bad-header.csv").read_text())))
    assert "phone" not in header


def test_r23_ac4_seed_returns_409_when_the_lender_holds_real_data(conn, admin):
    a = seed_lender(conn, "r23-real", PASSWORD)
    load_test_directory(admin)
    borrower = pii.insert_borrower(
        conn, lender_id=a["lender"], name="Real Person", phone="+919811111111", pincode="411001", state="Maharashtra",
        preferred_language="en", is_synthetic=False, email=None, address=None, city="Pune",
    )
    conn.commit()
    with pytest.raises(ApiError) as e:
        seed_demo(conn, a, cases=10)
    assert (e.value.status, e.value.code) == (409, "REAL_DATA_PRESENT")
    conn.rollback()
    assert conn.execute("SELECT count(*) AS n FROM import_batch WHERE lender_id = %s", (a["lender"],)).fetchone()["n"] == 0
    assert borrower["is_synthetic"] is False


def test_r23_seed_rows_repeat_for_the_same_seed_and_match_the_volumes():
    pins = {"Maharashtra": [("411001", "Pune")], "Uttar Pradesh": [("226001", "Lucknow")], "Tamil Nadu": [("600001", "Chennai")]}
    first = build_rows(7, date(2026, 12, 20), 2000, pins, mfi_pins=[("411001", "Pune")])
    assert first == build_rows(7, date(2026, 12, 20), 2000, pins, mfi_pins=[("411001", "Pune")])
    assert sum(r["state"] == "Maharashtra" for r in first) == 1200 and sum(r["portfolio_code"] == "MFI" for r in first) == 400
    assert len({r["phone"] for r in first}) == 1860  # 120 borrowers with two loans, 10 with three


def test_r10_br1_a_seed_with_real_payment_keys_makes_no_links_for_old_payments_at_razorpay(conn, admin, monkeypatch):
    """The history uses the mock. Only the active link of SC-06 goes to the gateway of the settings."""
    made = []

    class Live(payment_gateway.MockGateway):
        name = "live"

        def create(self, **kw):
            made.append(kw["case_id"])
            return super().create(**kw)

    monkeypatch.setattr(payment_gateway, "RazorpayGateway", lambda live=Live(): live)
    monkeypatch.setattr(config, "RAZORPAY_MODE", "live")
    a = seed_lender(admin, "keys", PASSWORD)
    load_test_directory(admin)
    seed_demo(admin, a, cases=100)
    assert made == [case_row(admin, a["lender"], "SYN-DEMO-0004")["id"]]
    assert config.RAZORPAY_MODE == "live"


def test_o108_demo_accounts_listed_only_for_the_demo_lender_in_demo_mode(conn, client, monkeypatch):
    from app.seed import seed_lender

    monkeypatch.delenv("SEED_PASSWORD", raising=False)
    assert client.get("/api/demo/accounts").json() == {"accounts": [], "judge_agent_phone": None}
    a = seed_lender(conn, "demo", PASSWORD)
    conn.commit()
    monkeypatch.setenv("SEED_PASSWORD", PASSWORD)
    body = client.get("/api/demo/accounts").json()
    assert [x["email"] for x in body["accounts"]] == ["l2.alpha@demo.example", "l1.north@demo.example", "exec@demo.example"]
    assert client.post("/api/auth/login", json={"email": "exec@demo.example", "password": PASSWORD}).status_code == 200
    conn.execute("UPDATE lender SET demo_mode = false WHERE id = %s", (a["lender"],))
    conn.commit()
    assert client.get("/api/demo/accounts").json()["accounts"] == []
