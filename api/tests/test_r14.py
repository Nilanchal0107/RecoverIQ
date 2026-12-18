"""TK-24: the learning loop. R14-AC1, R14-AC2, R14-AC4 and R14-AC5 (R14-BR1 – BR5).

The clock is simulated time from 11:00 India time on Monday 2026-12-14. All data is synthetic."""

import uuid
from datetime import date

import pytest

from app.domain import imports_service, jobs_service, learning_service
from app.seed import _pay_online, _seed_learning_history, _who
from tests.conftest import sign_in
from tests.test_r01 import make_row
from tests.test_r04 import add_agent, field_setup, reassign
from tests.test_r08 import set_time
from tests.test_r08 import setup as plain_setup
from tests.test_r08_nudges import at, attempts, case_of, loop, promise, setup

EMI = 500_000


def decide(client, headers, proposal_id, decision="APPROVE", reason="Checked the evidence (synthetic)"):
    return client.post(f"/api/learning/proposals/{proposal_id}/decision", headers=headers,
                       json={"decision": decision, "reason": reason})


def labels(conn) -> dict:
    """The label of each case's intake score row, by case id."""
    rows = conn.execute(
        """SELECT c.id, o.label FROM score s JOIN collection_case c ON c.id = s.case_id
           LEFT JOIN outcome_label o ON o.score_id = s.id WHERE s.trigger = 'INTAKE' ORDER BY c.opened_at, c.id""").fetchall()
    return {str(r["id"]): r["label"] for r in rows}


def actions(conn) -> list[str]:
    return [r["action"] for r in conn.execute("SELECT action FROM audit_event WHERE action LIKE 'LEARNING%%'"
                                               " OR action = 'MODEL_ACTIVATED' ORDER BY seq")]


# R14-AC1: the 30-day label ------------------------------------------------------------------------------------------


def test_r14_ac1_each_score_row_is_labelled_30_days_after_it_was_written_and_disputed_cases_are_left_out(conn, client):
    rows = [make_row(f"LN-SYN-{i:04d}", phone=f"+9198000001{i:02d}", overdue_principal="2000000") for i in range(8)]
    a, l1, ids = setup(conn, client, rows)
    paid_emi, paid_little, disputed, nothing, kept, paid_all, paid_late, paid_halves = ids
    manager = _who(conn, a, "l1.north")

    at(client, l1, 20)
    _pay_online(conn, manager, case_id=paid_emi, amount=EMI)  # one EMI: good
    _pay_online(conn, manager, case_id=paid_little, amount=EMI // 5)  # less than one EMI: bad
    for _ in range(2):  # one EMI in two payments: good
        _pay_online(conn, manager, case_id=paid_halves, amount=EMI // 2)
    _pay_online(conn, manager, case_id=paid_all, amount=case_of(conn, paid_all)["overdue_amount"])  # PAID: good
    l2 = sign_in(client, a["users"]["l2.alpha"][1])  # only an L2 raises a dispute (O54)
    r = client.post(f"/api/cases/{disputed}/disputes", headers=l2, json={
        "version": case_of(conn, disputed)["version"], "type": "AMOUNT_WRONG", "note": "Synthetic dispute"})
    assert r.status_code == 201, r.text
    p = promise(client, l2, conn, kept)
    conn.execute("UPDATE promise_to_pay SET state = 'KEPT', judged_at = now() + (SELECT simulated_offset FROM lender"
                 " WHERE id = %s) WHERE id = %s", (a["lender"], p["id"]))
    conn.commit()
    assert case_of(conn, paid_all)["status"] == "PAID"

    set_time(client, l1, "11:00", day="2027-01-12")  # 29 days: too early
    assert learning_service.write_labels(conn, a["lender"]) == 0
    _pay_online(conn, manager, case_id=paid_late, amount=EMI)  # day 29, inside the window
    set_time(client, l1, "11:30", day="2027-01-13")  # 30 days and a half hour
    _pay_online(conn, manager, case_id=nothing, amount=EMI)  # after the window: does not count
    conn.commit()
    jobs_service.run_for_lender(conn, a["lender"])  # the nightly step writes them

    assert labels(conn) == {paid_emi: "GOOD", paid_little: "BAD", disputed: "EXCLUDED", nothing: "BAD", kept: "GOOD",
                            paid_all: "GOOD", paid_late: "GOOD", paid_halves: "GOOD"}
    # Each nightly run marks itself with this event; the clock moves run the jobs too, so earlier nights wrote none.
    written = conn.execute("SELECT payload FROM event_outbox WHERE type = 'learning.labels_written' ORDER BY seq").fetchall()
    assert [w["payload"]["count"] for w in written][:-1] == [0] * (len(written) - 1) and written[-1]["payload"]["count"] >= 8
    # The rows of day 20 and later are not 30 days old yet, and a second run labels nothing twice.
    assert learning_service.write_labels(conn, a["lender"]) == 0


# R14-AC2: proposals only ----------------------------------------------------------------------------------------------


@pytest.fixture
def labelled(conn, client):
    """210 cases, each with a 45-day-old score row and a simulated label (the SC-20 generator)."""
    rows = [make_row(f"LN-SYN-{i:04d}", phone=f"+91980{i:07d}", bounce_count=str(i % 4), missed_emis=str(1 + i % 3),
                     oldest_unpaid_due_date=f"2026-{8 + i % 4:02d}-{1 + i % 28:02d}", overdue_principal="2000000")
            for i in range(210)]
    a, l1, ids = setup(conn, client, rows)
    _seed_learning_history(conn, lender_id=a["lender"], as_of=date(2026, 12, 14), seed=7, scripted_ids=set())
    conn.commit()
    return a, l1, ids


def live_state(conn) -> dict:
    return {
        "scorecard": conn.execute("SELECT id, params FROM model_version WHERE kind = 'SCORECARD' AND state = 'ACTIVE'"
                                  " ORDER BY portfolio_id").fetchall(),
        "rules": conn.execute("SELECT id FROM portfolio_rule WHERE active ORDER BY id").fetchall(),
        "scores": conn.execute("SELECT count(*) AS n FROM score").fetchone()["n"],
        "cases": conn.execute("SELECT id, latest_score_id, track, version FROM collection_case ORDER BY id").fetchall(),
    }


def test_r14_ac2_the_job_only_proposes_and_nothing_changes_until_an_l1_approves(conn, client, labelled):
    a, l1, ids = labelled
    before = live_state(conn)
    r = client.post("/api/learning/run", headers=l1)
    assert r.status_code == 202, r.text
    made = r.json()["proposals"]
    assert made, r.json()
    conn.commit()
    assert live_state(conn) == before  # no weight, threshold, score or route changed

    listed = client.get("/api/learning/proposals?state=PROPOSED", headers=l1).json()
    card = next(x for x in listed if x["kind"] == "SCORECARD")
    assert {x["id"] for x in listed} == set(made)
    # R14-BR4: current and proposed values, a sentence per change, validation, impact and fairness.
    assert card["current_params"] == before["scorecard"][0]["params"] != card["proposed_params"]
    assert card["change_sentences"] and all("bad vs" in s for s in card["change_sentences"])
    v = card["validation"]
    assert v["n"] > 0 and v["current"]["auc"] is not None and v["proposed"]["auc"] is not None
    assert set(v["current"]["bands"]) == {"HIGH", "MEDIUM", "LOW"}
    assert set(card["impact"]) == {"open_cases", "band_changes", "track_changes"} and card["impact"]["open_cases"] == 210
    assert card["fairness"]["limit_points"] == 10 and card["fairness"]["states"][0]["state"] == "Maharashtra"

    r = decide(client, l1, card["id"])
    assert r.status_code == 200 and r.json()["state"] == "ACTIVE", r.text
    states = {m["version"]: m["state"] for m in conn.execute(
        "SELECT version, state FROM model_version WHERE kind = 'SCORECARD'")}
    assert states == {1: "RETIRED", card["version"]: "ACTIVE"}
    # The next scoring run: every open case has a new score from the approved version.
    latest = conn.execute("SELECT s.trigger, s.model_version_id FROM collection_case c JOIN score s"
                          " ON s.id = c.latest_score_id").fetchall()
    assert {(x["trigger"], str(x["model_version_id"])) for x in latest} == {("MODEL_ACTIVATED", str(card["id"]))}


def test_r14_br2_the_nightly_job_proposes_once_a_week_with_200_new_labelled_cases(conn, client, labelled,
                                                                                  monkeypatch):
    a, l1, _ = labelled
    weeks = []
    real = learning_service.make_proposals
    monkeypatch.setattr(learning_service, "make_proposals",
                        lambda c, lender: weeks.append(learning_service.classification.effective_today(c, lender))
                        or real(c, lender))
    # The clock moves of setup() ran Monday's job; forget it, as if the Monday 14 Dec run was missed. Tuesday's run
    # catches up; then nothing until Monday 21 Dec 03:00.
    conn.execute("DELETE FROM event_outbox WHERE type = 'learning.labels_written'")
    conn.commit()
    for day, hhmm in ((15, "04:00"), (16, "04:00"), (20, "04:00"), (21, "02:00"), (21, "04:00"), (22, "04:00")):
        at(client, l1, day, hhmm)
        jobs_service.run_for_lender(conn, a["lender"])
    assert [d.day for d in weeks] == [15, 21]
    made = conn.execute("SELECT count(*) AS n FROM model_version WHERE origin = 'LEARNING_JOB'").fetchone()["n"]
    assert made >= 1  # only on the 15th: on the 21st there were no new labelled cases
    assert conn.execute("SELECT count(*) AS n FROM model_version WHERE state = 'ACTIVE' AND origin <> 'SEED'"
                        ).fetchone()["n"] == 0


def test_r14_br2_fewer_than_200_labelled_cases_make_no_proposal(conn, client):
    a, l1, _ = setup(conn, client)
    _seed_learning_history(conn, lender_id=a["lender"], as_of=date(2026, 12, 14), seed=7, scripted_ids=set())
    conn.commit()
    r = client.post("/api/learning/run", headers=l1)
    assert r.status_code == 202 and r.json()["proposals"] == [], r.text
    assert r.json()["skipped"][0]["reason"] == "fewer than 200 new labelled cases"


# R14-AC4: who approves, maker-checker, expiry, audit ----------------------------------------------------------------


def draft(client, headers, portfolio_id, kind="SCORECARD", **params):
    if kind == "SCORECARD":
        params = {**learning_service.scoring.DEFAULT_SCORECARD_PARAMS, **params}
    return client.post("/api/learning/proposals", headers=headers,
                       json={"portfolio_id": str(portfolio_id), "kind": kind, "params": params})


def test_r14_ac4_below_l1_is_403_hand_drafts_need_another_approver_expiry_and_every_step_is_audited(conn, client):
    a, north, (case_id,) = setup(conn, client)
    south, l2, exec_ = (sign_in(client, a["users"][k][1]) for k in ("l1.south", "l2.alpha", "exec"))
    portfolio = case_of(conn, case_id)["portfolio_id"]

    # A job proposal: L2 and the Executive may not decide it.
    p = _who(conn, a, "l1.north")
    current = learning_service.scoring.DEFAULT_SCORECARD_PARAMS
    job = learning_service._insert(
        conn, lender_id=a["lender"], portfolio_id=portfolio, kind="SCORECARD", origin="LEARNING_JOB", current=current,
        base=None, proposed={**current, "bounce_per_item": 7}, sentences=["synthetic"], fit=[], rows=[],
        drafted_by=None, actor_id=p.user_id, actor_role="SYSTEM")
    conn.commit()
    assert decide(client, l2, job["id"]).status_code == 403
    assert decide(client, exec_, job["id"]).status_code == 403
    assert decide(client, north, job["id"], reason="").status_code == 400  # a reason is needed
    r = decide(client, north, job["id"], "REJECT", "Too few months of data (synthetic)")
    assert r.status_code == 200 and r.json()["state"] == "REJECTED", r.text
    assert decide(client, south, job["id"]).json()["code"] == "ALREADY_DONE"

    # A hand draft: not by its maker; by a different L1, or by the Executive.
    assert draft(client, l2, portfolio).status_code == 403
    assert draft(client, north, portfolio, bounce_per_item=-1).status_code == 422
    r = draft(client, north, portfolio, bounce_per_item=6)
    assert r.status_code == 201 and r.json()["needs_second_approver"], r.text
    mine = r.json()["id"]
    r = decide(client, north, mine)
    assert (r.status_code, r.json()["code"]) == (403, "MAKER_CHECKER")
    r = decide(client, exec_, mine)
    assert r.status_code == 200 and r.json()["state"] == "ACTIVE", r.text
    assert conn.execute("SELECT params FROM model_version WHERE kind = 'SCORECARD' AND state = 'ACTIVE'"
                        " AND portfolio_id = %s", (portfolio,)).fetchone()["params"]["bounce_per_item"] == 6

    withdrawn = draft(client, north, portfolio, bounce_per_item=9).json()["id"]
    r = decide(client, north, withdrawn, "REJECT", "Drafted by mistake (synthetic)")  # maker-checker is for approval
    assert r.status_code == 200 and r.json()["state"] == "REJECTED", r.text

    r = draft(client, north, portfolio, "TRACK_THRESHOLD", threshold=65)
    assert r.status_code == 201, r.text
    assert decide(client, south, r.json()["id"]).json()["state"] == "ACTIVE"
    rule = conn.execute("SELECT params, version FROM portfolio_rule WHERE kind = 'TRACK_THRESHOLD' AND active"
                        " AND portfolio_id = %s", (portfolio,)).fetchone()
    assert (rule["params"], rule["version"]) == ({"threshold": 65}, 2)

    # Undecided for 14 days: expired. Deciding it is 409 even before the hourly job marks it.
    stale = draft(client, north, portfolio, bounce_per_item=4).json()["id"]
    at(client, north, 28, "11:01")
    r = decide(client, south, stale)
    assert (r.status_code, r.json()["code"]) == (409, "PROPOSAL_EXPIRED")
    jobs_service.run_for_lender(conn, a["lender"])
    assert conn.execute("SELECT state FROM model_version WHERE id = %s", (stale,)).fetchone()["state"] == "EXPIRED"

    assert actions(conn) == [
        "LEARNING_PROPOSAL_CREATED", "LEARNING_PROPOSAL_REJECTED",
        "LEARNING_PROPOSAL_CREATED", "LEARNING_PROPOSAL_APPROVED", "MODEL_ACTIVATED",
        "LEARNING_PROPOSAL_CREATED", "LEARNING_PROPOSAL_REJECTED",
        "LEARNING_PROPOSAL_CREATED", "LEARNING_PROPOSAL_APPROVED", "MODEL_ACTIVATED",
        "LEARNING_PROPOSAL_CREATED", "LEARNING_PROPOSAL_EXPIRED",
    ]


def test_r14_br6_run_now_is_for_demo_mode_only(conn, client):
    a, l1, _ = setup(conn, client)
    conn.execute("UPDATE lender SET demo_mode = false, simulated_offset = NULL WHERE id = %s", (a["lender"],))
    conn.commit()
    r = client.post("/api/learning/run", headers=l1)
    assert (r.status_code, r.json()["code"]) == (403, "DEMO_MODE_ONLY")


# R14-AC5: the hold-out -------------------------------------------------------------------------------------------


def keys(conn) -> list[str]:
    return sorted({x["template_key"] for x in attempts(conn) if x["status"] not in ("CANCELLED", "BLOCKED")})


def test_r14_ac5_the_hold_out_gets_every_message_but_the_reminder(conn, client):
    a, l1, (case_id,) = setup(conn, client)
    conn.execute("UPDATE collection_case SET holdout = true")
    conn.commit()
    loop(conn)  # day 0: the notice
    promise(client, sign_in(client, a["users"]["l2.alpha"][1]), conn, case_id, days=4)  # O52 is L2
    for day in (17, 18, 21):  # the day before the promise falls due, and days 3 and 7 of the cadence
        at(client, l1, day)
        loop(conn)
    _pay_online(conn, _who(conn, a, "l1.north"), case_id=case_id, amount=EMI // 5)
    conn.commit()
    loop(conn)
    assert keys(conn) == ["OVERDUE_NOTICE", "PAYMENT_RECEIVED", "PTP_DUE"]
    assert "REMINDER" not in {x["template_key"] for x in attempts(conn)}


def test_r14_ac5_a_hold_out_case_still_gets_the_agent_notice(conn, client, admin):
    a, l1, l2, ids = field_setup(conn, client, admin, "tk24", [("0001", 90, "SMA_0", "411001")])
    conn.execute("UPDATE collection_case SET holdout = true")
    conn.commit()
    assert reassign(client, l2, conn, ids["0001"], add_agent(conn, a, "one")).status_code == 201
    loop(conn)
    assert "AGENT_ASSIGNED" in keys(conn)


def test_r14_ac5_the_hold_out_is_hash_mod_100_below_5_and_about_5_percent(conn, client):
    share = sum(imports_service.in_holdout(uuid.uuid4()) for _ in range(20_000)) / 20_000
    assert 0.045 < share < 0.055
    rows = [make_row(f"LN-SYN-{i:04d}", phone=f"+91980{i:07d}") for i in range(60)]
    a, l1, _ = plain_setup(conn, client, rows)  # the nudge tests' setup() clears the flag; this keeps the import's
    cases = conn.execute("SELECT id, holdout FROM collection_case").fetchall()
    assert all(c["holdout"] == imports_service.in_holdout(c["id"]) for c in cases)
    portfolio = conn.execute("SELECT portfolio_id FROM collection_case LIMIT 1").fetchone()["portfolio_id"]
    counts = client.get(f"/api/portfolios/{portfolio}/rules", headers=l1).json()["holdout"]
    assert counts["total"] == 60 and counts["cases"] == sum(c["holdout"] for c in cases)
    assert counts["outcomes_simulated"] is True


def test_r14_ac5_and_sc20_the_seed_follows_the_hold_out_rule_and_labels_history_per_portfolio(conn, admin, tmp_path):
    from app.seed import seed_demo, seed_lender
    from tests.conftest import PASSWORD
    from tests.test_r23 import load_test_directory

    a = seed_lender(conn, "r14-seed", PASSWORD)
    load_test_directory(admin)
    seed_demo(conn, a, cases=100, as_of=date.today(), files_dir=tmp_path)
    conn.commit()
    cases = conn.execute("SELECT id, holdout FROM collection_case WHERE lender_id = %s", (a["lender"],)).fetchall()
    assert all(c["holdout"] == imports_service.in_holdout(c["id"]) for c in cases)  # the share: see the test above
    per_portfolio = conn.execute(
        """SELECT c.portfolio_id, count(*) AS n FROM outcome_label o JOIN score s ON s.id = o.score_id
           JOIN collection_case c ON c.id = s.case_id WHERE o.lender_id = %s GROUP BY c.portfolio_id""",
        (a["lender"],)).fetchall()
    open_cases = conn.execute(
        """SELECT portfolio_id, count(*) AS n FROM collection_case WHERE lender_id = %s
           AND status IN ('OPEN', 'IN_PROGRESS', 'PTP') GROUP BY portfolio_id""", (a["lender"],)).fetchall()
    # Every portfolio with open cases gets labelled history, up to 400 each (SC-20); 100 cases here, 2,000 in the demo.
    assert {r["portfolio_id"] for r in per_portfolio} == {r["portfolio_id"] for r in open_cases}
    assert all(r["n"] <= 400 for r in per_portfolio)
