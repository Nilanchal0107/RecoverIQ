"""TK-19: cash, its PROVISIONAL receipt, the cash limit, deposits and double payment
(R09-AC3, R09-AC4, R10-AC6, R21-BR5)."""

import threading
from datetime import UTC, datetime, timedelta
from uuid import UUID, uuid4

import pytest
from app.core import db
from app.core.errors import ApiError
from app.domain import cash_service, jobs_service, sync_service
from app.domain.auth import Principal
from app.domain.classification import IST

from tests.conftest import events, sign_in
from tests.test_r01 import make_row
from tests.test_r04 import add_agent
from tests.test_r07 import allocate, promise, pull, push, row
from tests.test_r08 import assert_blocked, inbox, nudge, set_time
from tests.test_r09 import OVERDUE, case_row, make_link, pay, with_agent

LIMIT = 20_000_000  # ₹2,00,000 in paise (CR-19)
LAKHS = {"emi_amount": "50000000", "overdue_principal": "50000000", "overdue_interest": "0", "outstanding_total": "90000000"}


def cash(case_id, amount, *, key=None, at=None, **payload):
    """A cash row as the phone sends it. The phone uses the real clock."""
    at = (at or datetime.now(UTC)).isoformat()
    return {**row(case_id, "CASH", {"amount": amount, "collected_at": at, **payload}, key), "device_time": at, "gps_time": None}


def take(client, phone, case_id, amount, **kw) -> dict:
    item = cash(case_id, amount, **kw)
    r = client.post("/api/sync/push", headers=phone, json={"rows": [item]})
    assert r.status_code == 200, r.text
    return {"id": item["client_uuid"], **r.json()["results"][0]}


def check(client, phone, case_id, amount):
    return client.post(f"/api/cases/{case_id}/cash-check", headers=phone, json={"amount": amount})


def payment(conn, payment_id) -> dict:
    return conn.execute("SELECT * FROM payment WHERE id = %s", (payment_id,)).fetchone()


def receipts(conn, payment_id) -> list[dict]:
    return conn.execute("SELECT * FROM receipt WHERE payment_id = %s ORDER BY created_at, kind DESC", (payment_id,)).fetchall()


def escalations(conn, case_id) -> list[dict]:
    return conn.execute("SELECT * FROM escalation WHERE case_id = %s ORDER BY created_at, id", (case_id,)).fetchall()


def confirm(client, headers, payment_id, ref="UTR-SYN-1"):
    return client.post(f"/api/payments/{payment_id}/deposit-confirmation", headers=headers, json={"bank_ref": ref})


def reject(client, headers, payment_id, reason="The bank got ₹100 less"):
    return client.post(f"/api/payments/{payment_id}/deposit-rejection", headers=headers, json={"reason": reason})


@pytest.fixture
def shop(conn, client, monkeypatch):
    a, l1, cases, agent, phone = with_agent(conn, client, monkeypatch, slug="cash")
    return {"a": a, "l1": l1, "l2": sign_in(client, a["users"]["l2.alpha"][1]), "case": cases[0], "agent": agent, "phone": phone}


@pytest.fixture
def rich(conn, client, monkeypatch):
    """One borrower with two loans of ₹5,00,000. The two cases have different agents."""
    rows = [make_row("LN-SYN-0001", **LAKHS), make_row("LN-SYN-0002", **LAKHS)]
    a, l1, cases, agent, phone = with_agent(conn, client, monkeypatch, rows, "cash")
    assert len({case_row(conn, c)["borrower_id"] for c in cases}) == 1
    other = add_agent(conn, a, "Other Agent")
    allocate(conn, a, cases[1], other)
    return {"a": a, "l1": l1, "l2": sign_in(client, a["users"]["l2.alpha"][1]), "cases": cases, "agent": agent,
            "other": other, "phone": phone}


# R09-AC3: the cash limit -----------------------------------------------------------------------------------


@pytest.mark.parametrize(("amount", "status"), [(LIMIT - 1, 200), (LIMIT, 422), (LIMIT + 1, 422)])
def test_r09_ac3_the_server_refuses_cash_at_the_limit(conn, client, rich, amount, status):
    r = check(client, rich["phone"], rich["cases"][0], amount)
    assert r.status_code == status, r.text
    blocked = [e for e in events(conn, rich["a"]["lender"]) if e["action"] == "CASH_REFUSED"]
    if status == 200:
        assert r.json() == {"allowed": True} and blocked == []
    else:
        assert_blocked(r, "CR-19")
        assert [(e["result"], e["rule_ids"]) for e in blocked] == [("BLOCKED", ["CR-19"])]
    assert conn.execute("SELECT count(*) AS n FROM payment").fetchone()["n"] == 0  # a check records no money


def test_r09_ac3_the_limit_counts_all_the_agents_of_a_borrower_in_one_day(conn, client, rich):
    """The second loan belongs to another agent, so the phone cannot know this cash."""
    lender = rich["a"]["lender"]
    colleague = Principal(user_id=rich["other"], lender_id=lender, role="AGENT", org_unit_id=None, rank=None)
    with conn.transaction():
        case = case_row(conn, rich["cases"][1])
        cash_service.record(conn, colleague, case=case, payment_id=uuid4(), amount=LIMIT - 5_000_000,
                            captured_at=datetime.now(UTC), gps_time=None)
    conn.commit()
    assert check(client, rich["phone"], rich["cases"][0], 4_999_999).status_code == 200
    r = check(client, rich["phone"], rich["cases"][0], 5_000_000)
    assert_blocked(r, "CR-19")
    assert "Other" not in r.text and "1,50,000" not in r.text  # the agent does not learn the business of a colleague

    late = take(client, rich["phone"], rich["cases"][0], 5_000_000)
    assert (late["result"], late["rule_ids"]) == ("FLAGGED_VIOLATION", ["CR-19"])


def test_r09_ac3_the_limit_starts_again_on_the_next_day_in_india(conn, client, rich):
    set_time(client, rich["l1"], "23:50")
    assert take(client, rich["phone"], rich["cases"][0], LIMIT - 1)["result"] == "APPLIED"
    assert_blocked(check(client, rich["phone"], rich["cases"][0], 100), "CR-19")
    set_time(client, rich["l1"], "00:05", day="2026-12-15")
    assert check(client, rich["phone"], rich["cases"][0], LIMIT - 1).status_code == 200


def test_r09_ac3_rejected_cash_does_not_count_so_the_agent_can_record_it_again(conn, client, rich):
    first = take(client, rich["phone"], rich["cases"][0], LIMIT - 1)
    assert reject(client, rich["l2"], first["id"]).status_code == 200
    assert take(client, rich["phone"], rich["cases"][0], LIMIT - 1)["result"] == "APPLIED"


def test_r09_ac3_cash_over_the_limit_by_sync_is_kept_flagged_and_escalated(conn, client, rich):
    case_id = rich["cases"][0]
    done = take(client, rich["phone"], case_id, LIMIT)
    assert (done["result"], done["entity_id"], done["rule_ids"]) == ("FLAGGED_VIOLATION", done["id"], ["CR-19"])
    row_ = payment(conn, done["id"])
    assert (row_["state"], row_["sync_result"], row_["amount"]) == ("PROVISIONAL", "FLAGGED_VIOLATION", LIMIT)
    assert case_row(conn, case_id)["pending_amount"] == LIMIT
    assert [r["kind"] for r in receipts(conn, done["id"])] == ["PROVISIONAL"]  # the borrower gave the money
    (esc,) = escalations(conn, case_id)
    assert (esc["cause"], esc["level"], esc["source_id"]) == ("LATE_VIOLATION", "L2", UUID(done["id"]))
    assert esc["owner_user_id"] == rich["a"]["users"]["l2.alpha"][0]
    (entry,) = [e for e in events(conn, rich["a"]["lender"]) if e["action"] == "CASH_RECORDED"]
    assert (entry["result"], entry["rule_ids"]) == ("FLAGGED", ["CR-19"])


def test_r09_ac3_two_agents_at_the_same_moment_cannot_pass_the_limit_together(conn, client, rich, database):
    """Each amount is below the limit, and the two together are above it. The borrower lock lets only one go first."""
    lender = rich["a"]["lender"]
    device = conn.execute("SELECT id FROM agent_device").fetchone()["id"]
    gate, results, errors = threading.Barrier(2), [], []

    def work(agent, case_id):
        p = Principal(user_id=agent, lender_id=lender, role="AGENT", org_unit_id=None, rank=None, device_id=device)
        item = {**cash(case_id, 15_000_000), "client_uuid": uuid4(), "device_time": datetime.now(UTC)}
        with db.connect(database[1]) as own:
            gate.wait()
            try:
                results.append(sync_service._apply_row(own, p, item)["result"])
                own.commit()
            except Exception as e:
                errors.append(e)

    threads = [threading.Thread(target=work, args=pair) for pair in
               ((rich["agent"], rich["cases"][0]), (rich["other"], rich["cases"][1]))]
    [t.start() for t in threads]
    [t.join(30) for t in threads]
    assert errors == [] and sorted(results) == ["APPLIED", "FLAGGED_VIOLATION"]


def test_cr19_a_lender_can_lower_the_limit_but_not_raise_it(conn, client, rich):
    def save(inr):
        return client.put("/api/settings/cash_limit", headers=rich["l1"], json={"value": {"inr": inr}})

    for bad in (0, 200_001, 1.5, True, "50000"):
        assert save(bad).status_code == 422, bad
    assert client.get("/api/settings", headers=rich["l1"]).json()["cash_limit"] == {"version": 0, "value": {"inr": 200_000}}
    assert pull(client, rich["phone"]).json()["cash_limit"] == LIMIT
    assert save(50_000).status_code == 200
    assert pull(client, rich["phone"]).json()["cash_limit"] == 5_000_000
    assert check(client, rich["phone"], rich["cases"][0], 4_999_999).status_code == 200
    assert_blocked(check(client, rich["phone"], rich["cases"][0], 5_000_000), "CR-19")
    assert take(client, rich["phone"], rich["cases"][0], 5_000_000)["result"] == "FLAGGED_VIOLATION"


def test_r09_br3_the_check_also_needs_an_amount_up_to_the_overdue_amount_and_an_open_case_of_the_agent(conn, client, shop):
    for amount, status in ((0, 422), (-1, 422), (OVERDUE + 1, 422), (1.5, 400), (OVERDUE, 200), (1, 200)):
        assert check(client, shop["phone"], shop["case"], amount).status_code == status, amount
    assert check(client, shop["phone"], uuid4(), 100).status_code == 404
    assert check(client, shop["l2"], shop["case"], 100).status_code == 403
    conn.execute("UPDATE allocation SET agent_id = %s", (add_agent(conn, shop["a"], "New Agent"),))
    conn.commit()
    assert check(client, shop["phone"], shop["case"], 100).status_code == 403
    conn.execute("UPDATE allocation SET agent_id = %s", (shop["agent"],))
    conn.commit()
    pay(client, make_link(client, shop["l1"], shop["case"]).json())
    assert check(client, shop["phone"], shop["case"], 100).status_code in (403, 422)  # the case is PAID


# R09-AC4: the PROVISIONAL receipt --------------------------------------------------------------------------


def test_r09_ac4_cash_gives_a_provisional_receipt_and_the_status_does_not_change(conn, client, shop):
    case_id, before = shop["case"], case_row(conn, shop["case"])
    done = take(client, shop["phone"], case_id, 50_000, lat=18.52, lng=73.85, accuracy_m=12.5)
    assert (done["result"], done["entity_id"]) == ("APPLIED", done["id"])

    row_ = payment(conn, done["id"])
    assert (row_["source"], row_["state"], row_["amount"], row_["credited_agent_id"]) == ("CASH", "PROVISIONAL", 50_000, shop["agent"])
    assert (float(row_["lat"]), float(row_["lng"]), float(row_["accuracy_m"])) == (18.52, 73.85, 12.5)
    # The simulated day is Monday 14 December, so the deposit is due on Tuesday at 12:00.
    assert row_["collected_at"].astimezone(IST).date().isoformat() == "2026-12-14"
    assert row_["deposit_due_at"].astimezone(IST).isoformat() == "2026-12-15T12:00:00+05:30"
    after = case_row(conn, case_id)
    assert (after["status"], after["overdue_amount"], after["pending_amount"]) == (before["status"], OVERDUE, 50_000)
    assert after["version"] == before["version"] + 1
    assert_blocked(nudge(client, shop["l1"], case_id), "R08-BR6")  # the reminders pause (R21-BR4)

    (receipt,) = receipts(conn, done["id"])
    assert (receipt["kind"], receipt["number"]) == ("PROVISIONAL", "PROV-" + done["id"].replace("-", "")[:12].upper())
    content = receipt["content"]
    assert (content["mode"], content["amount"], content["agent_id_card"]) == ("CASH", 50_000, "ID-Pay Agent")
    assert content["dues_before"]["total"] == OVERDUE
    page = client.get(f"/api/receipts/{receipt['public_token']}").text
    for text in ("PROVISIONAL", "₹500", "Cash", "Pay Agent", "Final receipt follows when the lender confirms the deposit.",
                 "SYNTHETIC DEMO DATA", "Grievance Officer"):
        assert text in page, text
    assert "Simulated payment" not in page  # that label is for the online gateway

    (message,) = [m for m in inbox(client, shop["l1"]) if m["template_key"] == "CASH_RECEIVED"]
    assert message["text"].startswith(
        "Dear Synthetic, our agent collected ₹500 in cash for your loan ending 0001 on 14 Dec 2026. Provisional receipt: ")
    assert receipt["public_token"] in message["text"]
    assert "Final receipt follows when the lender confirms the deposit." in message["text"]
    assert receipts(conn, done["id"])[0]["sent_via"] == ["SMS"]

    synced = pull(client, shop["phone"]).json()["changes"]
    assert [x["state"] for x in synced["payments"]["updated"]] == ["PROVISIONAL"]
    assert [x["number"] for x in synced["receipts"]["updated"]] == [receipt["number"]]
    detail = client.get(f"/api/cases/{case_id}", headers=shop["l1"]).json()
    assert any(receipt["number"] in x["summary"] for x in detail["timeline"])
    assert (detail["pending_amount"], detail["overdue_amount"], detail["excess_amount"]) == (50_000, OVERDUE, 0)


def test_r09_br5_the_receipt_goes_at_night_over_the_cap_and_during_a_dispute(conn, client, shop):
    """The borrower gave the money, so no rule stops the receipt (CR-05)."""
    set_time(client, shop["l1"], "21:30")
    conn.execute(
        "INSERT INTO dispute (lender_id, case_id, type, state, raised_by, owner_user_id, level, due_at)"
        " SELECT lender_id, id, 'AGENT_CONDUCT', 'OPEN', %s, %s, 'L1', now() + interval '3 days' FROM collection_case",
        (shop["agent"], shop["a"]["users"]["l1.north"][0]))
    conn.commit()
    assert take(client, shop["phone"], shop["case"], 50_000)["result"] == "APPLIED"
    assert inbox(client, shop["l1"])[0]["template_key"] == "CASH_RECEIVED"


def test_r07_br5_the_same_cash_row_two_times_is_one_payment(conn, client, shop):
    item = cash(shop["case"], 50_000)
    assert [x[0] for x in push(client, shop["phone"], [item]) + push(client, shop["phone"], [item])] == ["APPLIED", "DUPLICATE"]
    assert conn.execute("SELECT count(*) AS n FROM payment").fetchone()["n"] == 1
    assert case_row(conn, shop["case"])["pending_amount"] == 50_000


@pytest.mark.parametrize("change", [{"amount": 0}, {"amount": -5}, {"amount": None}, {"state": "CONFIRMED"}, {"lat": 91, "lng": 1},
                                    {"lat": 18.5}, {"collected_at": "yesterday"}])
def test_a_cash_row_with_a_bad_payload_stays_under_failed(conn, client, shop, change):
    item = cash(shop["case"], 50_000)
    item["payload"] |= change
    ((result, reason),) = push(client, shop["phone"], [item])
    assert result == "REJECTED_INVALID" and reason
    assert conn.execute("SELECT count(*) AS n FROM payment").fetchone()["n"] == 0


def test_no_personal_data_and_no_position_go_into_the_audit_chain_or_the_events(conn, client, shop):
    done = take(client, shop["phone"], shop["case"], 50_000, lat=18.52, lng=73.85, accuracy_m=12.5)
    reject(client, shop["l2"], done["id"], reason="Synthetic Borrower says 18.52")
    stored = str(conn.execute("SELECT payload FROM event_outbox").fetchall()) + str(
        [e["payload"] for e in events(conn, shop["a"]["lender"])])
    assert "18.52" not in stored and "Synthetic Borrower" not in stored


@pytest.mark.parametrize(("taken", "due"), [
    ("2026-12-14T09:00", "2026-12-15"),  # Monday
    ("2026-12-14T23:59", "2026-12-15"),
    ("2026-12-18T10:00", "2026-12-19"),  # Friday: Saturday is a working day
    ("2026-12-19T10:00", "2026-12-21"),  # Saturday: the next one is Monday
    ("2026-12-20T10:00", "2026-12-21"),  # Sunday
])
def test_r10_br5_the_deposit_is_due_at_12_on_the_next_working_day(taken, due):
    at = datetime.fromisoformat(taken).replace(tzinfo=IST)
    assert cash_service.deposit_due(at.astimezone(UTC)) == datetime.fromisoformat(f"{due}T12:00").replace(tzinfo=IST)


def test_r21_br11_cash_that_comes_late_is_kept_on_a_paid_case(conn, client, shop):
    pay(client, make_link(client, shop["l1"], shop["case"]).json())
    done = take(client, shop["phone"], shop["case"], 50_000)
    assert done["result"] == "APPLIED"
    assert (case_row(conn, shop["case"])["status"], payment(conn, done["id"])["state"]) == ("PAID", "PROVISIONAL")


def test_r04_br13_cash_taken_before_a_reassignment_is_kept(conn, client, shop):
    """The borrower has a receipt, so the server must know the money (Decision Log 2026-12-16)."""
    conn.execute("UPDATE allocation SET state = 'ENDED', end_reason = 'REASSIGNED', ended_at = now()")
    conn.commit()
    before = take(client, shop["phone"], shop["case"], 50_000, at=datetime.now(UTC) - timedelta(hours=1))
    assert (before["result"], before["preserved"], before["entity_id"]) == ("REJECTED_REASSIGNED", True, before["id"])
    row_ = payment(conn, before["id"])
    assert (row_["state"], row_["credited_agent_id"]) == ("PROVISIONAL", shop["agent"])
    assert len(receipts(conn, before["id"])) == 1 and case_row(conn, shop["case"])["pending_amount"] == 50_000

    after = take(client, shop["phone"], shop["case"], 50_000, at=datetime.now(UTC) + timedelta(minutes=1))
    assert after["result"] == "REJECTED_REASSIGNED" and "preserved" not in after
    assert payment(conn, after["id"]) is None


# R10-AC6: the deposit --------------------------------------------------------------------------------------


def test_r10_ac6_the_l2_manager_confirms_a_deposit_once(conn, client, shop):
    done = take(client, shop["phone"], shop["case"], 50_000)
    set_time(client, shop["l1"], "11:30", day="2026-12-15")
    r = confirm(client, shop["l2"], done["id"], ref="  UTR-SYN-1  ")
    assert r.status_code == 200, r.text
    assert (r.json()["payment"]["state"], r.json()["payment"]["bank_ref"]) == ("CONFIRMED", "UTR-SYN-1")
    assert r.json()["receipt"]["kind"] == "FINAL" and "public_token" not in r.json()["receipt"]
    row_ = payment(conn, done["id"])
    assert row_["decided_by"] == shop["a"]["users"]["l2.alpha"][0] and row_["confirmed_at"] is not None
    case = case_row(conn, shop["case"])
    assert (case["status"], case["overdue_amount"], case["pending_amount"]) == ("OPEN", OVERDUE - 50_000, 0)

    first, final = receipts(conn, done["id"])
    assert (first["kind"], final["kind"], final["number"]) == ("PROVISIONAL", "FINAL", "PL-202612-000001")
    paid_at = datetime.fromisoformat(final["content"]["paid_at"]).astimezone(IST)
    assert paid_at.date().isoformat() == "2026-12-14"  # the day when the borrower gave the cash
    page = client.get(f"/api/receipts/{final['public_token']}").text
    assert "FINAL ✓" in page and "Final receipt follows" not in page
    assert inbox(client, shop["l1"])[0]["template_key"] == "PAYMENT_RECEIVED"
    assert nudge(client, shop["l1"], shop["case"]).status_code == 201  # the reminders start again

    again = confirm(client, shop["l2"], done["id"], ref="UTR-SYN-2")
    assert (again.status_code, again.json()["code"]) == (409, "ALREADY_DONE")
    assert reject(client, shop["l2"], done["id"]).status_code == 409
    assert len(receipts(conn, done["id"])) == 2 and payment(conn, done["id"])["bank_ref"] == "UTR-SYN-1"


def test_r10_ac6_a_deposit_of_the_full_overdue_amount_makes_the_case_paid(conn, client, shop):
    (result,) = push(client, shop["phone"], [promise(conn, shop["a"], shop["case"], amount=OVERDUE)])
    assert result[0] == "APPLIED"
    done = take(client, shop["phone"], shop["case"], OVERDUE)
    assert case_row(conn, shop["case"])["status"] == "PTP"
    assert confirm(client, shop["l2"], done["id"]).status_code == 200
    assert case_row(conn, shop["case"])["status"] == "PAID"
    assert conn.execute("SELECT state FROM promise_to_pay").fetchone()["state"] == "KEPT"


def test_r10_ac6_a_rejected_deposit_is_final_resumes_the_nudges_and_goes_to_l1(conn, client, shop):
    done = take(client, shop["phone"], shop["case"], 50_000)
    assert reject(client, shop["l2"], done["id"], reason="   ").status_code == 400
    r = reject(client, shop["l2"], done["id"])
    assert (r.status_code, r.json()["state"], r.json()["reject_reason"]) == (200, "REJECTED", "The bank got ₹100 less")
    case = case_row(conn, shop["case"])
    assert (case["status"], case["overdue_amount"], case["pending_amount"]) == ("OPEN", OVERDUE, 0)
    assert nudge(client, shop["l1"], shop["case"]).status_code == 201
    (esc,) = escalations(conn, shop["case"])
    assert (esc["cause"], esc["level"], esc["owner_user_id"]) == ("DEPOSIT_REJECTED", "L1", shop["a"]["users"]["l1.north"][0])
    types = [x["type"] for x in conn.execute("SELECT type FROM event_outbox ORDER BY seq")]
    assert "payment.provisional_recorded" in types and "payment.rejected" in types
    (entry,) = [e for e in events(conn, shop["a"]["lender"]) if e["action"] == "PAYMENT_REJECTED"]
    assert (entry["actor_role"], entry["payload"]["amount"]) == ("L2", 50_000)
    for late in (confirm, reject):
        r = late(client, shop["l2"], done["id"])
        assert (r.status_code, r.json()["code"]) == (409, "ALREADY_DONE")
    assert [x["kind"] for x in receipts(conn, done["id"])] == ["PROVISIONAL"]


def test_r10_br5_only_the_l2_manager_of_the_branch_decides(conn, client, shop):
    done = take(client, shop["phone"], shop["case"], 50_000)
    for user in ("l1.north", "exec", "l2.delta", "l2.bravo"):
        headers = sign_in(client, shop["a"]["users"][user][1])
        assert confirm(client, headers, done["id"]).status_code == reject(client, headers, done["id"]).status_code == 403, user
    assert confirm(client, shop["phone"], done["id"]).status_code == 403
    assert confirm(client, shop["l2"], uuid4()).status_code == 404
    assert confirm(client, shop["l2"], done["id"], ref="  ").status_code == 400
    assert payment(conn, done["id"])["state"] == "PROVISIONAL"


def test_r10_br1_an_online_payment_has_no_deposit(conn, client, shop):
    pay(client, make_link(client, shop["l1"], shop["case"], amount=50_000).json())
    online = conn.execute("SELECT id FROM payment").fetchone()["id"]
    for r in (confirm(client, shop["l2"], online), reject(client, shop["l2"], online)):
        assert r.status_code in (409, 422)
    assert payment(conn, online)["state"] == "CONFIRMED"


def test_r10_ac6_two_managers_at_the_same_moment_confirm_once(conn, client, shop, database):
    done = take(client, shop["phone"], shop["case"], 50_000)
    uid, _ = shop["a"]["users"]["l2.alpha"]
    unit = shop["a"]["branches"]["Alpha"]
    p = Principal(user_id=uid, lender_id=shop["a"]["lender"], role="L2", org_unit_id=unit, rank=2)
    gate, results = threading.Barrier(2), []

    def work(ref):
        with db.connect(database[1]) as own:
            gate.wait()
            try:
                cash_service.confirm_deposit(own, p, payment_id=UUID(done["id"]), bank_ref=ref)
                own.commit()
                results.append("ok")
            except ApiError as e:
                own.rollback()
                results.append(e.code)

    threads = [threading.Thread(target=work, args=(f"UTR-{i}",)) for i in range(2)]
    [t.start() for t in threads]
    [t.join(30) for t in threads]
    assert sorted(results) == ["ALREADY_DONE", "ok"]
    assert case_row(conn, shop["case"])["overdue_amount"] == OVERDUE - 50_000


def test_r10_br5_a_late_deposit_goes_to_the_l2_manager_once(conn, client, shop):
    done = take(client, shop["phone"], shop["case"], 50_000)

    def overdue():
        return [e for e in escalations(conn, shop["case"]) if e["cause"] == "DEPOSIT_OVERDUE"]

    set_time(client, shop["l1"], "11:59", day="2026-12-15")
    assert overdue() == []
    set_time(client, shop["l1"], "12:01", day="2026-12-15")  # a change of the demo clock runs the hourly jobs
    (esc,) = overdue()
    assert (esc["level"], esc["source_id"]) == ("L2", UUID(done["id"]))
    assert payment(conn, done["id"])["state"] == "PROVISIONAL"  # the state does not change (P5)
    jobs_service.run_for_lender(conn, shop["a"]["lender"])
    assert len(overdue()) == 1
    types = [x["type"] for x in conn.execute("SELECT type FROM event_outbox")]
    assert types.count("deposit.overdue") == 1
    (item,) = client.get("/api/payments/pending", headers=shop["l2"]).json()["cash_awaiting_deposit"]
    assert item["overdue"] is True


def test_r10_br5_the_job_does_not_escalate_a_deposit_that_is_confirmed_after_the_list(conn, client, shop):
    done = take(client, shop["phone"], shop["case"], 50_000)
    assert confirm(client, shop["l2"], done["id"]).status_code == 200
    set_time(client, shop["l1"], "13:00", day="2026-12-15")
    cash_service.escalate_deposit(conn, shop["a"]["lender"], UUID(done["id"]))
    assert escalations(conn, shop["case"]) == []


# R21-BR5: double payment -----------------------------------------------------------------------------------


def test_r21_br5_link_and_cash_above_the_overdue_amount_are_posted_in_full_and_the_excess_is_flagged(conn, client, shop):
    done = take(client, shop["phone"], shop["case"], OVERDUE)
    pay(client, make_link(client, shop["l1"], shop["case"], amount=50_000).json())  # the borrower also pays online
    assert case_row(conn, shop["case"])["overdue_amount"] == OVERDUE - 50_000
    assert confirm(client, shop["l2"], done["id"]).status_code == 200

    row_ = payment(conn, done["id"])
    assert (row_["state"], row_["amount"], row_["excess_amount"]) == ("CONFIRMED", OVERDUE, 50_000)
    case = case_row(conn, shop["case"])
    assert (case["status"], case["overdue_amount"], case["pending_amount"]) == ("PAID", 0, 0)
    assert client.get(f"/api/cases/{shop['case']}", headers=shop["l2"]).json()["excess_amount"] == 50_000
    (item,) = client.get("/api/payments/pending", headers=shop["l2"]).json()["paid_too_much"]
    assert (item["case_id"], item["amount"], item["excess_amount"], item["source"]) == (shop["case"], OVERDUE, 50_000, "CASH")
    other = sign_in(client, shop["a"]["users"]["l2.bravo"][1])
    assert client.get("/api/payments/pending", headers=other).json()["paid_too_much"] == []
    totals = client.get("/api/payments/pending", headers=sign_in(client, shop["a"]["users"]["exec"][1])).json()["totals"]
    assert totals["paid_too_much"] == {"count": 1, "amount": 50_000}


def test_r21_br5_money_on_a_paid_case_is_all_excess(conn, client, shop):
    done = take(client, shop["phone"], shop["case"], 50_000)
    pay(client, make_link(client, shop["l1"], shop["case"]).json())
    assert case_row(conn, shop["case"])["status"] == "PAID"
    assert confirm(client, shop["l2"], done["id"]).status_code == 200
    assert payment(conn, done["id"])["excess_amount"] == 50_000
    assert case_row(conn, shop["case"])["status"] == "PAID"
    assert [r["kind"] for r in receipts(conn, done["id"])] == ["PROVISIONAL", "FINAL"]
