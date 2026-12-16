"""TK-20: promises, judgement, escalations and disputes (R11-AC1 to AC6, R21-AC7).

The simulated clock starts at 11:00 India time on 2026-12-14. `set_time` is `O44`, which also runs the timed jobs."""

import asyncio
import uuid
from datetime import UTC, date, datetime, timedelta

import pytest
from app import main
from app.core import config, db
from app.domain import (
    case_state,
    classification,
    disputes_service,
    escalations_service,
    jobs_service,
    payments_service,
    promises_service,
)

from tests.conftest import events, sign_in
from tests.test_r04 import add_agent
from tests.test_r07 import allocate, pull, push, row
from tests.test_r07 import setup as phone_setup
from tests.test_r08 import assert_blocked, nudge, set_time
from tests.test_r09 import OVERDUE, case_row, links, make_link, pay

TODAY = date(2026, 12, 14)


class World:
    """One lender, one agent with a phone, and their cases on branch Alpha."""

    def __init__(self, conn, client, admin, monkeypatch, n=1):
        self.conn, self.client = conn, client
        self.a, self.agent, self.cases, self.phone = phone_setup(conn, client, admin, monkeypatch, slug="r11", n=n)
        self.case = self.cases[0]
        self.l1 = self.sign_in("l1.north")
        self.l2 = self.sign_in("l2.alpha")

    def sign_in(self, key):
        return sign_in(self.client, self.a["users"][key][1])

    def user(self, key):
        return self.a["users"][key][0]

    def at(self, day, hhmm="11:00"):
        set_time(self.client, self.l1, hhmm, day=f"2026-12-{day:02d}" if isinstance(day, int) else day)

    def promise(self, days=3, amount=100_000, case=None):
        """Record a promise on the web (O52)."""
        case = case or self.case
        today = classification.effective_today(self.conn, self.a["lender"])
        return self.client.post(f"/api/cases/{case}/promises", headers=self.l2, json={
            "version": case_row(self.conn, case)["version"], "amount": amount,
            "due_date": (today + timedelta(days=days)).isoformat()})

    def dispute(self, kind="AMOUNT_WRONG", case=None, headers=None, **body):
        case = case or self.case
        return self.client.post(f"/api/cases/{case}/disputes", headers=headers or self.l2, json={
            "version": case_row(self.conn, case)["version"], "type": kind, **body})

    def resolve(self, dispute_id, headers, outcome="RESOLVED_FOR_LENDER", note="Checked the ledger"):
        return self.client.post(f"/api/disputes/{dispute_id}/resolve", headers=headers,
                                json={"outcome": outcome, "resolution_note": note})

    def pay(self, amount, case=None):
        case = case or self.case
        assert make_link(self.client, self.l2, case, amount=amount).status_code == 201
        pay(self.client, links(self.conn, case)[-1])

    def cash(self, amount, collected_at=None):
        """Provisional cash. The phone command comes with TK-19."""
        case = case_row(self.conn, self.case)
        now = classification.effective_now(self.conn, self.a["lender"])
        pid = self.conn.execute(
            """INSERT INTO payment (lender_id, case_id, borrower_id, source, amount, state, collected_at, sync_result)
               VALUES (%s, %s, %s, 'CASH', %s, 'PROVISIONAL', %s, 'APPLIED') RETURNING id""",
            (self.a["lender"], self.case, case["borrower_id"], amount, collected_at or now),
        ).fetchone()["id"]
        self.conn.commit()
        return pid

    def rows(self, table, case=None):
        order = "due_at" if table in ("agent_task", "escalation", "dispute") else "created_at"
        return self.conn.execute(
            f"SELECT * FROM {table} WHERE case_id = %s ORDER BY {order}, id", (case or self.case,)).fetchall()

    def states(self, table, case=None):
        return [r["state"] for r in self.rows(table, case)]

    def status(self, case=None):
        return case_row(self.conn, case or self.case)["status"]

    def outbox(self, case=None):
        return [r["type"] for r in self.conn.execute(
            "SELECT type FROM event_outbox WHERE case_id = %s ORDER BY seq", (case or self.case,))]

    def escalations(self, headers, **params):
        r = self.client.get("/api/escalations", headers=headers, params=params)
        assert r.status_code == 200, r.text
        return r.json()

    def disputes(self, headers, **params):
        r = self.client.get("/api/disputes", headers=headers, params=params)
        assert r.status_code == 200, r.text
        return r.json()

    def outcome(self, who="NO_ANSWER", case=None):
        assert push(self.client, self.phone, [row(case or self.case, "OUTCOME", {
            "contact_attempt_id": str(uuid.uuid4()), "who_reached": who})]) == [("APPLIED", None)]


@pytest.fixture
def w(conn, client, admin, monkeypatch):
    return World(conn, client, admin, monkeypatch)


# R11-AC1 --------------------------------------------------------------------------------------------------

LIMITS = [
    (99, 3, False), (100, 3, True), (OVERDUE, 3, True), (OVERDUE + 1, 3, False), (0, 3, False),
    (10_000, -1, False), (10_000, 0, True), (10_000, 30, True), (10_000, 31, False),
]


@pytest.mark.parametrize(("amount", "days", "ok"), LIMITS)
def test_r11_ac1_the_web_accepts_only_1_rupee_to_overdue_and_today_to_30_days(w, amount, days, ok):
    r = w.promise(days=days, amount=amount)
    if ok:
        assert r.status_code == 201, r.text
        assert (r.json()["state"], r.json()["amount"]) == ("CREATED", amount)
        assert w.status() == "PTP"
    else:
        assert (r.status_code, r.json()["code"], r.json()["rule_ids"]) == (422, "OUT_OF_RANGE", ["R11-BR1"])
        assert w.rows("promise_to_pay") == [] and w.status() != "PTP"


@pytest.mark.parametrize(("amount", "days", "ok"), LIMITS)
def test_r11_ac1_the_phone_gets_the_same_limits(w, amount, days, ok):
    due = (TODAY + timedelta(days=days)).isoformat()
    ((result, reason),) = push(w.client, w.phone, [row(w.case, "PROMISE", {"amount": amount, "due_date": due})])
    assert result == ("APPLIED" if ok else "REJECTED_INVALID"), reason
    assert len(w.rows("promise_to_pay")) == ok


def test_r11_ac1_a_new_promise_cancels_the_open_one_as_replaced(w):
    assert push(w.client, w.phone, [row(w.case, "PROMISE", {"amount": 50_000, "due_date": "2026-12-16"})])[0][0] == "APPLIED"
    second = w.promise(days=5)
    assert second.status_code == 201, second.text
    old, new = sorted(w.rows("promise_to_pay"), key=lambda p: p["due_date"])
    assert (old["state"], new["state"]) == ("CANCELLED", "CREATED")
    assert (str(old["replaced_by_id"]), str(new["id"])) == (second.json()["id"],) * 2
    (cancelled,) = [e for e in events(w.conn, w.a["lender"]) if e["action"] == "PROMISE_CANCELLED"]
    assert (cancelled["entity_id"], cancelled["reason"]) == (old["id"], "replaced")
    assert w.status() == "PTP"
    assert [t for t in w.outbox() if t.startswith("promise.")] == ["promise.created", "promise.cancelled", "promise.created"]


def test_r11_br1_the_web_checks_version_role_scope_and_a_paid_case(w):
    stale = w.client.post(f"/api/cases/{w.case}/promises", headers=w.l2,
                          json={"version": 0, "amount": 10_000, "due_date": "2026-12-16"})
    assert (stale.status_code, stale.json()["code"]) == (409, "STALE_VERSION")
    body = {"version": case_row(w.conn, w.case)["version"], "amount": 10_000, "due_date": "2026-12-16"}
    for key in ("l1.north", "exec", "l2.delta"):
        assert w.client.post(f"/api/cases/{w.case}/promises", headers=w.sign_in(key), json=body).status_code == 403
    w.pay(OVERDUE)
    for r in (w.promise(), w.dispute()):
        assert (r.status_code, r.json()["code"], r.json()["rule_ids"]) == (422, "STATUS_LOCKED", ["R21-BR5"])


def test_r11_br1_l2_cancels_a_promise_with_a_reason(w):
    made = w.promise().json()
    url, version = f"/api/promises/{made['id']}/cancel", case_row(w.conn, w.case)["version"]
    assert w.client.post(url, headers=w.l2, json={"version": version, "reason": " "}).status_code == 400
    assert w.client.post(url, headers=w.l2, json={"version": 0, "reason": "x"}).status_code == 409
    assert w.client.post(url, headers=w.sign_in("l2.delta"), json={"version": version, "reason": "x"}).status_code == 403
    r = w.client.post(url, headers=w.l2, json={"version": version, "reason": "Borrower asked for a new plan"})
    assert (r.status_code, r.json()["state"]) == (200, "CANCELLED")
    assert w.status() == "IN_PROGRESS" and w.rows("agent_task") == []
    again = w.client.post(url, headers=w.l2, json={"version": version + 1, "reason": "x"})
    assert (again.status_code, again.json()["code"]) == (409, "ALREADY_DONE")


# R11-AC2 --------------------------------------------------------------------------------------------------


def test_r11_ac2_an_unpaid_promise_breaks_after_the_grace_and_the_agent_gets_a_call_task(w):
    assert push(w.client, w.phone, [row(w.case, "PROMISE", {"amount": 50_000, "due_date": "2026-12-15"})])[0][0] == "APPLIED"
    cursor = pull(w.client, w.phone).json()["timestamp"]
    w.at(16, "23:58")  # the grace ends at 23:59 on the day after the due date
    assert (w.states("promise_to_pay"), w.status()) == (["CREATED"], "PTP")

    w.at(17, "00:00")
    (promise,) = w.rows("promise_to_pay")
    assert (promise["state"], promise["counted_amount"], w.status()) == ("BROKEN", 0, "IN_PROGRESS")
    (task,) = w.rows("agent_task")
    assert (task["kind"], task["state"], task["agent_id"], task["promise_id"]) == (
        "FOLLOW_UP_CALL", "OPEN", w.agent, promise["id"])
    assert task["due_at"] - promise["judged_at"] == timedelta(days=1)
    assert w.rows("escalation") == []

    # The audit event has the simulated time and the real time (R15-BR2).
    (broken,) = [e for e in events(w.conn, w.a["lender"]) if e["action"] == "PROMISE_BROKEN"]
    assert broken["actor_role"] == "SYSTEM"
    assert broken["simulated_time"].astimezone(classification.IST).date() == date(2026, 12, 17)
    assert abs(broken["real_time"] - datetime.now(UTC)) < timedelta(minutes=1)
    assert {"promise.broken", "case.status_changed", "task.created"} <= set(w.outbox())

    changes = pull(w.client, w.phone, cursor).json()["changes"]
    assert [(t["kind"], t["state"]) for t in changes["agent_tasks"]["updated"]] == [("FOLLOW_UP_CALL", "OPEN")]
    assert [p["state"] for p in changes["promises"]["updated"]] == ["BROKEN"]

    w.outcome()  # any call or visit outcome finishes the task (R11-BR5)
    assert w.states("agent_task") == ["DONE"]
    w.at(19)
    assert w.rows("escalation") == []


def test_r11_br5_a_task_not_done_in_one_day_goes_to_the_l2_manager(w):
    w.promise(days=0)
    w.at(16)
    assert w.states("agent_task") == ["OPEN"]
    w.at(17, "10:00")
    assert w.rows("escalation") == []
    w.at(17, "11:01")
    (esc,) = w.rows("escalation")
    assert (esc["cause"], esc["state"], esc["level"], esc["owner_user_id"]) == (
        "TASK_OVERDUE", "OPEN", "L2", w.user("l2.alpha"))
    assert w.states("agent_task") == ["ESCALATED"] and "task.escalated" in w.outbox()
    assert esc["due_at"] - esc["created_at"] == timedelta(days=3)


def test_r11_br5_a_broken_promise_with_no_agent_goes_to_the_l2_manager(w):
    w.conn.execute("UPDATE allocation SET state = 'ENDED', ended_at = now(), end_reason = 'REASSIGNED'")
    w.conn.commit()
    w.promise(days=0)
    w.at(16)
    (esc,) = w.rows("escalation")
    assert (esc["cause"], esc["source_entity"], esc["owner_user_id"]) == (
        "TASK_OVERDUE", "promise_to_pay", w.user("l2.alpha"))
    assert w.rows("agent_task") == [] and w.status() == "IN_PROGRESS"


def test_r11_br5_a_partly_kept_promise_with_no_agent_makes_no_escalation(w):
    """R11-BR5: "no escalation". Who follows up is an open question for the owner (OQ-26)."""
    w.promise(days=0, amount=100_000)
    w.pay(40_000)
    w.conn.execute("UPDATE allocation SET state = 'ENDED', ended_at = now(), end_reason = 'REASSIGNED'")
    w.conn.commit()
    w.at(16)
    assert w.states("promise_to_pay") == ["PARTIALLY_KEPT"]
    assert w.rows("agent_task") == [] and w.rows("escalation") == []


def test_w04_the_case_shows_its_agent_so_the_manager_knows_who_follows_up(w):
    """API Contracts, `CaseDetail`: "the active allocation"."""
    shown = lambda: w.client.get(f"/api/cases/{w.case}", headers=w.l2).json()["allocation"]  # noqa: E731
    name = w.conn.execute("SELECT name FROM app_user WHERE id = %s", (w.agent,)).fetchone()["name"]
    assert (shown()["agent_id"], shown()["agent_name"]) == (str(w.agent), name)
    w.conn.execute("UPDATE allocation SET state = 'ENDED', ended_at = now(), end_reason = 'REASSIGNED' WHERE case_id = %s", (w.case,))
    w.conn.commit()
    assert shown() is None


def test_r11_br5_an_open_task_moves_with_the_case_to_the_new_agent(w):
    w.promise(days=0)
    w.at(16)
    new = w.conn.execute(
        "INSERT INTO app_user (lender_id, role, org_unit_id, name, phone) VALUES (%s, 'AGENT', %s, 'New', '+919800007777')"
        " RETURNING id", (w.a["lender"], w.a["branches"]["Alpha"])).fetchone()["id"]
    w.conn.execute(
        """INSERT INTO agent_profile (user_id, lender_id, iibf_cert_no, iibf_valid_until, engaged_before_effective_date,
               capacity, home_pincode, skills, id_card_no, auth_letter_ref, authorised_from, authorised_until, photo_ref)
           VALUES (%s, %s, 'IIBF-SYN', '2027-12-31', false, 25, '411001', '{SMA_0}', 'ID-N', 'l', '2026-01-01',
                   '2027-12-31', 'p')""", (new, w.a["lender"]))
    w.conn.commit()
    r = w.client.post("/api/allocations/reassign", headers=w.l2, json={
        "case_id": str(w.case), "version": case_row(w.conn, w.case)["version"], "agent_id": str(new),
        "reason": "Workload", "notice_channel": "SMS"})
    assert r.status_code == 201, r.text
    (task,) = w.rows("agent_task")
    assert (task["agent_id"], task["state"]) == (new, "OPEN")


def test_r11_br4_the_hourly_job_judges_without_a_clock_change_and_is_safe_to_repeat(w):
    w.promise(days=0)
    w.conn.execute("UPDATE lender SET simulated_offset = simulated_offset + interval '2 days' WHERE id = %s", (w.a["lender"],))
    w.conn.commit()
    assert w.states("promise_to_pay") == ["CREATED"]
    jobs_service.run_once(w.conn)
    jobs_service.run_once(w.conn)
    assert (w.states("promise_to_pay"), w.states("agent_task")) == (["BROKEN"], ["OPEN"])


def test_r11_br4_one_failure_does_not_stop_the_other_promises(conn, client, admin, monkeypatch):
    w = World(conn, client, admin, monkeypatch, n=2)
    for case in w.cases:
        assert w.promise(days=0, case=case).status_code == 201
    real, calls = case_state.transition_case, []

    def flaky(*a, **k):
        calls.append(1)
        if len(calls) == 1:
            raise RuntimeError("synthetic")
        return real(*a, **k)

    monkeypatch.setattr(case_state, "transition_case", flaky)
    w.at(16)
    assert sorted(w.states("promise_to_pay", w.cases[0]) + w.states("promise_to_pay", w.cases[1])) == ["BROKEN", "CREATED"]
    jobs_service.run_once(conn)
    assert w.states("promise_to_pay", w.cases[0]) == w.states("promise_to_pay", w.cases[1]) == ["BROKEN"]


def test_r11_br4_only_one_api_process_runs_the_job(w, database):
    w.promise(days=0)
    w.conn.execute("UPDATE lender SET simulated_offset = simulated_offset + interval '2 days'")
    w.conn.commit()
    with db.connect(database[1]) as other:
        other.execute("SELECT pg_advisory_lock(%s)", (jobs_service.JOBS_LOCK,))
        jobs_service.run_once(w.conn)
        assert w.states("promise_to_pay") == ["CREATED"]
    jobs_service.run_once(w.conn)
    assert w.states("promise_to_pay") == ["BROKEN"]


def test_r11_br4_the_api_runs_the_job_at_start_and_every_hour(monkeypatch):
    assert config.HOURLY_JOBS_SECONDS == 3600
    monkeypatch.setattr(config, "HOURLY_JOBS_SECONDS", 0.01)
    monkeypatch.setattr(payments_service, "poll", lambda: None)
    monkeypatch.setattr(main, "least_privilege_problem", lambda _c: None)
    cycles = []

    def run():
        cycles.append(1)
        if len(cycles) == 1:
            raise RuntimeError("the database is down")

    monkeypatch.setattr(jobs_service, "run", run)

    async def live():
        async with main.lifespan(main.app):
            for _ in range(200):
                if len(cycles) >= 3:
                    return
                await asyncio.sleep(0.01)

    asyncio.run(live())
    assert len(cycles) >= 3


# R11-AC3 --------------------------------------------------------------------------------------------------


def test_r11_ac3_payments_of_99_percent_keep_the_promise_at_once(w):
    w.promise(amount=100_000)
    w.pay(98_999)
    (p,) = w.rows("promise_to_pay")
    assert (p["state"], p["counted_amount"], w.status()) == ("CREATED", 98_999, "PTP")
    w.pay(100)  # 99,099 of 100,000
    (p,) = w.rows("promise_to_pay")
    assert (p["state"], p["counted_amount"], w.status()) == ("KEPT", 99_099, "IN_PROGRESS")
    assert p["judged_at"] is not None and "promise.kept" in w.outbox()
    w.at(20)
    assert w.states("promise_to_pay") == ["KEPT"] and w.rows("agent_task") == []


def test_r11_ac3_exactly_99_percent_is_kept(w):
    w.promise(amount=100_000)
    w.pay(99_000)
    assert w.states("promise_to_pay") == ["KEPT"]


def test_r11_ac3_a_paid_case_keeps_the_promise_with_its_event(w):
    w.promise(amount=100_000)
    w.pay(OVERDUE)
    (p,) = w.rows("promise_to_pay")
    assert (p["state"], p["counted_amount"], w.status()) == ("KEPT", OVERDUE, "PAID")
    assert "PROMISE_KEPT" in [e["action"] for e in events(w.conn, w.a["lender"])] and "promise.kept" in w.outbox()


def test_r11_ac3_some_money_is_partially_kept_at_the_deadline_with_a_follow_up(w):
    w.promise(days=0, amount=100_000)
    w.pay(40_000)
    assert w.states("promise_to_pay") == ["CREATED"]
    w.at(16)
    (p,) = w.rows("promise_to_pay")
    assert (p["state"], p["counted_amount"], w.status()) == ("PARTIALLY_KEPT", 40_000, "IN_PROGRESS")
    assert [(t["kind"], t["state"]) for t in w.rows("agent_task")] == [("FOLLOW_UP_REST", "OPEN")]
    assert w.rows("escalation") == []


def test_r11_br2_money_before_the_promise_or_after_the_deadline_does_not_count(w):
    w.pay(50_000)
    w.promise(days=0, amount=50_000)
    assert w.states("promise_to_pay") == ["CREATED"]
    # The clock passes the deadline, the money comes, and only then the job runs.
    w.conn.execute("UPDATE lender SET simulated_offset = simulated_offset + interval '2 days'")
    w.conn.commit()
    w.pay(50_000)
    assert w.states("promise_to_pay") == ["CREATED"]
    jobs_service.run_once(w.conn)
    assert w.states("promise_to_pay") == ["BROKEN"]


def _confirm_cash(w, payment_id):
    case_state.apply_confirmed_payment(
        w.conn, lender_id=w.a["lender"], case_id=w.case, amount=1, source="CASH", payment_id=payment_id,
        bank_ref="SYN-REF", decided_by=w.user("l2.alpha"))
    w.conn.commit()


def test_r11_ac3_pending_cash_holds_the_judgement_until_the_deposit_is_decided(w):
    w.promise(days=0, amount=50_000)
    cash = w.cash(50_000)  # taken before the deadline
    w.at(17)
    assert (w.states("promise_to_pay"), w.status(), w.rows("escalation")) == (["CREATED"], "PTP", [])
    _confirm_cash(w, cash)  # confirmed after the deadline: the borrower paid on time
    assert (w.states("promise_to_pay"), w.status()) == (["KEPT"], "IN_PROGRESS")


def test_r11_ac3_rejected_cash_releases_the_judgement(w):
    w.promise(days=0, amount=50_000)
    cash = w.cash(50_000)
    w.at(17)
    w.conn.execute("UPDATE payment SET state = 'REJECTED' WHERE id = %s", (cash,))
    w.conn.commit()
    jobs_service.run_once(w.conn)
    assert w.states("promise_to_pay") == ["BROKEN"]


def test_r11_br2_a_payment_made_while_the_promise_waited_on_the_phone_counts(w):
    # The phone has the real clock and the server has the demo clock. Both are on the same day here.
    real = datetime.now(UTC)
    day = real.astimezone(classification.IST).date()
    w.at(day.isoformat())
    queued = row(w.case, "PROMISE", {"amount": 50_000, "due_date": (day + timedelta(days=2)).isoformat()})
    queued["device_time"] = queued["gps_time"] = (real - timedelta(minutes=30)).isoformat()
    w.pay(50_000)
    assert push(w.client, w.phone, [queued]) == [("APPLIED", None)]
    assert (w.states("promise_to_pay"), w.status()) == (["KEPT"], "IN_PROGRESS")


# R11-AC4 --------------------------------------------------------------------------------------------------


def _break(w, day_made, day_judged):
    w.at(day_made)
    assert w.promise(days=0).status_code == 201
    w.at(day_judged)


def test_r11_ac4_a_second_broken_promise_in_60_days_goes_to_l2_and_then_to_l1(w):
    _break(w, 14, 16)
    w.outcome()
    assert w.rows("escalation") == []
    _break(w, 17, 19)
    (esc,) = w.rows("escalation")
    assert (esc["cause"], esc["level"], esc["owner_user_id"], esc["state"]) == (
        "PTP_BROKEN_REPEAT", "L2", w.user("l2.alpha"), "OPEN")
    assert "review the case" in esc["next_action"].lower()
    assert w.states("agent_task").count("OPEN") == 1  # "also escalates": the agent still calls
    assert case_row(w.conn, w.case)["track"] == "FIELD"
    w.outcome()

    w.at(22, "10:59")
    assert w.rows("escalation")[0]["level"] == "L2"
    w.at(22, "11:01")
    (esc,) = w.rows("escalation")
    assert (esc["level"], esc["owner_user_id"], esc["state"]) == ("L1", w.user("l1.north"), "OPEN")
    assert "escalation.moved_up" in w.outbox()
    w.at(30)  # L1 is the highest manager level
    assert w.rows("escalation") == [esc]


def test_r11_ac4_a_broken_promise_older_than_60_days_does_not_count(w):
    _break(w, 14, 16)
    w.outcome()
    _break(w, "2027-02-13", "2027-02-15")  # 61 days later
    assert w.states("promise_to_pay") == ["BROKEN", "BROKEN"] and w.rows("escalation") == []


def test_r11_br6_only_the_owner_acts_and_an_actioned_escalation_does_not_age(w):
    _break(w, 14, 16)
    w.at(17, "12:00")  # the task is overdue
    (esc,) = w.rows("escalation")
    url = f"/api/escalations/{esc['id']}"
    body = {"next_action": "Give the case to another agent"}
    r = w.client.post(f"{url}/actions", headers=w.l1, json=body)
    assert (r.status_code, r.json()["code"]) == (403, "NOT_OWNER")
    assert w.client.post(f"{url}/actions", headers=w.sign_in("l2.delta"), json=body).status_code == 403
    assert w.client.post(f"{url}/actions", headers=w.l2, json={"next_action": "  "}).status_code == 400
    early = w.client.post(f"{url}/close", headers=w.l2, json={})
    assert (early.status_code, early.json()["code"]) == (422, "RULE_BLOCKED")  # no next action yet

    r = w.client.post(f"{url}/actions", headers=w.l2, json=body)
    assert (r.status_code, r.json()["state"], r.json()["next_action"]) == (200, "ACTIONED", body["next_action"])
    assert w.client.post(f"{url}/actions", headers=w.l2, json=body).status_code == 409
    w.at(25)
    assert (w.rows("escalation")[0]["level"], w.states("escalation")) == ("L2", ["ACTIONED"])


def test_r11_br4_the_job_reads_a_row_again_because_it_can_change_after_the_list(w):
    """The job makes its list first. A payment or a manager can change a row before the job gets to it."""
    lender = w.a["lender"]
    again = lambda work, row_id: (work(w.conn, lender, row_id), w.conn.commit())  # noqa: E731
    _break(w, 14, 16)
    (promise,), (task,) = w.rows("promise_to_pay"), w.rows("agent_task")
    again(promises_service.judge, promise["id"])  # judged before
    assert len(w.rows("agent_task")) == 1 and w.outbox().count("task.created") == 1

    w.at(17, "12:00")  # the task is late, so it is escalated
    (esc,) = w.rows("escalation")
    again(promises_service.escalate_task, task["id"])
    assert w.rows("escalation") == [esc] and w.outbox().count("task.escalated") == 1

    r = w.client.post(f"/api/escalations/{esc['id']}/actions", headers=w.l2, json={"next_action": "Call"})
    assert r.status_code == 200
    dispute = w.dispute().json()["id"]
    assert w.resolve(dispute, w.l2).status_code == 200
    w.at(29)
    again(escalations_service.move_up, esc["id"])  # the owner acted on it
    again(disputes_service.move_up, dispute)  # the owner resolved it
    assert (w.rows("escalation")[0]["level"], w.rows("dispute")[0]["level"]) == ("L2", "L2")


def test_r11_s4_close_is_refused_while_the_cause_remains(w):
    _break(w, 14, 16)
    w.at(17, "12:00")
    url = f"/api/escalations/{w.rows('escalation')[0]['id']}"
    assert w.client.post(f"{url}/actions", headers=w.l2, json={"next_action": "Call"}).status_code == 200
    r = w.client.post(f"{url}/close", headers=w.l2, json={})
    assert (r.status_code, r.json()["code"], r.json()["rule_ids"]) == (422, "RULE_BLOCKED", ["R11-BR6"])
    w.outcome()
    assert w.client.post(f"{url}/close", headers=w.l1, json={}).status_code == 403
    r = w.client.post(f"{url}/close", headers=w.l2, json={"note": "The agent spoke to the borrower"})
    assert (r.status_code, r.json()["state"]) == (200, "CLOSED")
    again = w.client.post(f"{url}/close", headers=w.l2, json={})
    assert (again.status_code, again.json()["code"]) == (409, "ALREADY_DONE")
    assert "escalation.closed" in w.outbox()


def _escalate(w, cause, source_entity=None, source_id=None):
    eid = w.conn.execute(
        """INSERT INTO escalation (lender_id, case_id, cause, source_entity, source_id, owner_user_id, level, next_action,
               due_at, state) VALUES (%s, %s, %s, %s, %s, %s, 'L2', 'x', now() + interval '3 days', 'ACTIONED') RETURNING id""",
        (w.a["lender"], w.case, cause, source_entity, source_id, w.user("l2.alpha"))).fetchone()["id"]
    w.conn.commit()
    return lambda: w.client.post(f"/api/escalations/{eid}/close", headers=w.l2, json={}).status_code


def test_r11_s4_close_checks_the_visit_the_deposit_and_the_held_cure(w):
    visit = row(w.case, "VISIT_CHECKIN", {"fix_source": "NONE", "mocked": True})
    visit["gps_time"] = None
    assert push(w.client, w.phone, [visit])[0][0] in ("APPLIED", "FLAGGED_VIOLATION")
    close = _escalate(w, "FLAGGED_VISIT", "visit", visit["client_uuid"])
    assert close() == 422
    assert w.client.post(f"/api/visits/{visit['client_uuid']}/review", headers=w.l2,
                         json={"result": "QUERIED", "note": "Ask the agent"}).status_code == 200
    assert close() == 200

    cash = w.cash(10_000)
    deposit, cure = _escalate(w, "DEPOSIT_OVERDUE", "payment", cash), _escalate(w, "CURE_HELD")
    assert (deposit(), cure()) == (422, 422)
    _confirm_cash(w, cash)
    assert (deposit(), cure()) == (200, 200)
    assert _escalate(w, "LATE_VIOLATION")() == 200  # nothing to check: the manager decides


def test_r11_s4_a_paid_case_closes_its_escalations_and_drops_its_tasks(w):
    _break(w, 14, 16)
    w.at(17, "12:00")
    w.promise(days=0)
    w.at(19)
    assert w.states("agent_task") == ["ESCALATED", "OPEN"]
    w.pay(OVERDUE)
    assert set(w.states("escalation")) == {"CLOSED"}
    assert w.outbox().count("escalation.closed") == len(w.rows("escalation"))
    w.at(28)
    assert set(w.states("escalation")) == {"CLOSED"} and "OPEN" not in [
        t["state"] for t in w.rows("agent_task") if t["deleted_at"] is None]


# R11-AC5 --------------------------------------------------------------------------------------------------


@pytest.mark.parametrize(("kind", "level", "owner"), [
    ("PAID_CLAIM", "L2", "l2.alpha"), ("AMOUNT_WRONG", "L2", "l2.alpha"), ("NOT_MY_LOAN", "L1", "l1.north"),
    ("AGENT_CONDUCT", "L1", "l1.north"), ("OTHER", "L2", "l2.alpha"),
])
def test_r11_ac5_a_dispute_goes_to_the_owner_of_its_type(w, kind, level, owner):
    before = w.status()
    assert w.client.post(f"/api/cases/{w.case}/disputes", headers=w.l2, json={"version": 0, "type": kind, "note": "n"}).status_code == 409
    r = w.dispute(kind, note="Synthetic note")
    assert r.status_code == 201, r.text
    d = r.json()
    assert (d["level"], d["owner"]["id"], d["state"]) == (level, str(w.user(owner)), "OPEN")
    case = case_row(w.conn, w.case)
    assert (case["status"], case["legal_hold"]) == ("DISPUTED", True)
    assert_blocked(nudge(w.client, w.l1, w.case), "CR-07")

    other = w.l1 if owner == "l2.alpha" else w.l2
    refused = w.resolve(d["id"], other)
    assert (refused.status_code, refused.json()["code"]) == (403, "NOT_OWNER")
    assert w.resolve(d["id"], w.sign_in(owner), note=" ").status_code == 400
    done = w.resolve(d["id"], w.sign_in(owner), outcome="RESOLVED_FOR_BORROWER")
    assert (done.status_code, done.json()["state"], done.json()["resolution_note"]) == (
        200, "RESOLVED_FOR_BORROWER", "Checked the ledger")
    case = case_row(w.conn, w.case)
    assert (case["status"], case["legal_hold"], case["status_before_dispute"]) == (before, False, None)
    again = w.resolve(d["id"], w.sign_in(owner))
    assert (again.status_code, again.json()["code"]) == (409, "ALREADY_DONE")
    assert w.outbox().count("legal_hold.changed") == 2 and "dispute.resolved" in w.outbox()
    assert nudge(w.client, w.l1, w.case).status_code == 201


def test_r11_ac5_other_needs_a_note_and_the_lender_setting_routes(w):
    assert w.dispute("OTHER").status_code == 400
    owners = {"PAID_CLAIM": "L1", "AMOUNT_WRONG": "L2", "NOT_MY_LOAN": "L1", "AGENT_CONDUCT": "L1", "OTHER": "L2"}
    assert w.client.put("/api/settings/dispute_owners", headers=w.l1, json={"value": owners}).status_code == 200
    assert w.dispute("PAID_CLAIM").json()["level"] == "L1"


def test_r11_ac5_agent_conduct_stops_the_agent_until_it_is_resolved(w):
    d = w.dispute("AGENT_CONDUCT").json()
    call = lambda: push(w.client, w.phone, [row(w.case, "OUTCOME", {  # noqa: E731
        "contact_attempt_id": str(uuid.uuid4()), "who_reached": "NO_ANSWER"})])[0]
    result, reason = call()
    assert result == "REJECTED_INVALID" and "R11-BR7" in reason
    assert [x["type"] for x in pull(w.client, w.phone).json()["changes"]["disputes"]["updated"]] == ["AGENT_CONDUCT"]
    assert w.resolve(d["id"], w.l1).status_code == 200
    assert call() == ("APPLIED", None)


def test_r11_br7_a_broken_promise_under_a_conduct_dispute_goes_to_l2_not_to_the_agent(w):
    w.promise(days=0)
    w.dispute("AGENT_CONDUCT")
    w.at(16)
    assert w.states("promise_to_pay") == ["BROKEN"] and w.rows("agent_task") == []
    assert [e["cause"] for e in w.rows("escalation")] == ["TASK_OVERDUE"]


def test_r11_ac5_the_case_stays_disputed_until_the_last_dispute_is_resolved(w):
    first, second = w.dispute("AMOUNT_WRONG").json(), w.dispute("PAID_CLAIM").json()
    assert w.resolve(first["id"], w.l2).status_code == 200
    case = case_row(w.conn, w.case)
    assert (case["status"], case["legal_hold"]) == ("DISPUTED", True)
    assert w.resolve(second["id"], w.l2).status_code == 200
    case = case_row(w.conn, w.case)
    assert case["status"] != "DISPUTED" and case["legal_hold"] is False


def test_r16_br2_a_dispute_holds_the_call_recordings_of_the_case(w):
    """State Machines, Recording: KEPT to HELD while the legal hold is set, then back to KEPT."""
    w.conn.execute("UPDATE allocation SET visitable_from = now() - interval '30 days' WHERE case_id = %s", (w.case,))
    w.conn.commit()

    def call():
        r = w.client.post("/api/calls", headers=w.phone, json={"case_id": str(w.case)})
        assert r.status_code in (200, 201), r.text
        r = w.client.post(f"/api/calls/{r.json()['call_session_id']}/end", headers=w.phone, json={})
        assert r.status_code == 200, r.text

    def recordings():
        return [r["state"] for r in w.conn.execute("SELECT state FROM recording ORDER BY created_at, id")]

    call()
    assert recordings() == ["KEPT"]
    dispute = w.dispute().json()["id"]
    assert recordings() == ["HELD"]
    call()  # made while the dispute is open
    assert recordings() == ["HELD", "HELD"]
    assert w.resolve(dispute, w.l2).status_code == 200
    assert recordings() == ["KEPT", "KEPT"]


def test_r11_ac5_an_open_promise_brings_the_case_back_to_ptp_and_a_judged_one_does_not(w):
    w.promise(days=5)
    d = w.dispute().json()
    w.resolve(d["id"], w.l2)
    assert w.status() == "PTP"
    d = w.dispute().json()
    w.at(21)  # the promise breaks while the dispute is open
    assert (w.states("promise_to_pay"), w.status()) == (["BROKEN"], "DISPUTED")
    owner = w.conn.execute("SELECT level FROM dispute WHERE id = %s", (d["id"],)).fetchone()["level"]
    assert w.resolve(d["id"], w.l2 if owner == "L2" else w.l1).status_code == 200
    assert w.status() == "IN_PROGRESS"


# R11-AC6 --------------------------------------------------------------------------------------------------


def test_r11_ac6_a_dispute_open_more_than_7_days_moves_up_one_level(w):
    d = w.dispute("AMOUNT_WRONG").json()
    w.at(21, "10:59")
    assert w.rows("dispute")[0]["level"] == "L2"
    w.at(21, "11:01")
    (moved,) = w.rows("dispute")
    assert (moved["level"], moved["owner_user_id"], moved["state"]) == ("L1", w.user("l1.north"), "OPEN")
    assert "dispute.moved_up" in w.outbox()
    assert w.resolve(d["id"], w.l2).status_code == 403
    w.at(30)
    assert w.rows("dispute") == [moved]
    assert w.resolve(d["id"], w.l1).status_code == 200


# W07 lists ------------------------------------------------------------------------------------------------


def test_w07_lists_show_the_scope_with_overdue_first_and_pages(conn, client, admin, monkeypatch):
    w = World(conn, client, admin, monkeypatch, n=3)
    for day, case in zip((14, 15, 16), w.cases):
        w.at(day)
        assert w.dispute("AMOUNT_WRONG" if day != 15 else "AGENT_CONDUCT", case=case).status_code == 201
    w.at(22, "12:00")  # the first is now with L1 and its new due time is later; the second is past its due time
    items = w.disputes(w.l1)["items"]
    assert [i["case_id"] for i in items] == [str(w.cases[1]), str(w.cases[2]), str(w.cases[0])]
    assert [i["overdue"] for i in items] == [True, False, False]
    assert items[0]["borrower_name"] and items[0]["loan_account_last4"] and items[0]["raised_by"]["id"]
    assert [i["case_id"] for i in w.disputes(w.l1, owner="me")["items"]] == [str(w.cases[1]), str(w.cases[0])]
    assert [i["type"] for i in w.disputes(w.l1, type="AGENT_CONDUCT")["items"]] == ["AGENT_CONDUCT"]
    assert w.disputes(w.l1, state="RESOLVED_FOR_LENDER")["items"] == []
    assert len(w.disputes(w.l2)["items"]) == 3 and w.disputes(w.sign_in("l2.delta"))["items"] == []

    seen, cursor = [], None
    while True:
        page = w.disputes(w.l1, limit=1, **({"cursor": cursor} if cursor else {}))
        seen += [i["id"] for i in page["items"]]
        cursor = page["next_cursor"]
        if cursor is None:
            break
    assert seen == [i["id"] for i in items]
    assert client.get("/api/disputes", headers=w.l1, params={"cursor": "bad"}).status_code == 400


def test_w07_escalations_filter_by_case(conn, client, admin, monkeypatch):
    w = World(conn, client, admin, monkeypatch, n=2)
    for case in w.cases:
        assert w.promise(days=0, case=case).status_code == 201
    w.at(16)
    w.at(17, "12:00")  # the agent did no follow-up on the two cases
    assert len(w.escalations(w.l2)["items"]) == 2
    (only,) = w.escalations(w.l2, case_id=str(w.cases[1]))["items"]
    assert only["case_id"] == str(w.cases[1])


def test_w07_escalations_filter_by_state_owner_and_cause(w):
    _break(w, 14, 16)
    w.at(17, "12:00")
    (item,) = w.escalations(w.l2, state="OPEN", owner="me", cause="TASK_OVERDUE")["items"]
    assert (item["case_id"], item["level"], item["overdue"]) == (str(w.case), "L2", False)
    assert item["owner"]["id"] == str(w.user("l2.alpha")) and item["next_action"] and item["due_at"]
    assert w.escalations(w.l1, owner="me")["items"] == [] and len(w.escalations(w.l1)["items"]) == 1
    assert w.escalations(w.l2, cause="CURE_HELD")["items"] == w.escalations(w.l2, state="CLOSED")["items"] == []
    assert w.escalations(w.sign_in("l2.delta"))["items"] == []


# R21-AC7 --------------------------------------------------------------------------------------------------


def test_r21_ac7_a_promise_pushed_after_the_payment_is_kept_and_the_case_stays_paid(w):
    """Sync T8: the promise waits on the phone while the case becomes PAID."""
    queued = [row(w.case, "PROMISE", {"amount": 50_000, "due_date": "2026-12-16"}),
              row(w.case, "DISPUTE", {"type": "PAID_CLAIM"})]
    w.pay(OVERDUE)
    assert w.status() == "PAID"
    assert push(w.client, w.phone, queued) == [("APPLIED", None)] * 2
    assert w.status() == "PAID"
    detail = w.client.get(f"/api/cases/{w.case}", headers=w.l1).json()
    assert {"PROMISE", "DISPUTE"} <= {t["kind"] for t in detail["timeline"]}
    assert detail["open_promise"] is None
    w.at(18)
    assert w.status() == "PAID" and w.rows("agent_task") == []

    # The late dispute holds the data of the case until its owner resolves it. The status does not move.
    assert case_row(w.conn, w.case)["legal_hold"] is True
    (d,) = w.rows("dispute")
    assert w.resolve(d["id"], w.l2).status_code == 200
    case = case_row(w.conn, w.case)
    assert (case["status"], case["legal_hold"]) == ("PAID", False)


# Two actions at the same moment -----------------------------------------------------------------------------


def test_r11_s5_a_payment_and_the_job_at_the_same_moment_judge_one_time(w, database):
    """The job selects the promise, then the payment keeps it. The job must look again after it has the lock."""
    w.promise(days=0, amount=50_000)
    cash = w.cash(50_000)
    w.conn.execute("UPDATE lender SET simulated_offset = simulated_offset + interval '3 days'")
    w.conn.commit()
    _confirm_cash(w, cash)
    (p,) = w.rows("promise_to_pay")
    assert p["state"] == "KEPT"
    from app.domain import promises_service

    promises_service.judge(w.conn, w.a["lender"], p["id"])
    w.conn.commit()
    assert w.states("promise_to_pay") == ["KEPT"] and w.rows("agent_task") == []


_ = (add_agent, allocate)  # shared helpers that `phone_setup` uses
