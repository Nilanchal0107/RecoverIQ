"""R21 Shared Case Record: TK-06 acceptance checks (Test Plan §2)."""

from datetime import UTC, date, datetime, timedelta
import json
import threading
import time
import uuid
from zoneinfo import ZoneInfo

import pytest

from app.core.errors import ApiError
from app.domain import case_state, classification
from app.seed import seed_lender
from tests.conftest import PASSWORD, events, sign_in
from tests.test_r01 import csv_bytes, make_row, post_import
from tests.test_r17 import api_routes

IST = ZoneInfo("Asia/Kolkata")


def test_r21_ac5_reimporting_paid_or_closed_case_reopens_same_case(conn, client):
    lender = seed_lender(conn, "r21-ac5", PASSWORD)
    conn.commit()
    l1 = sign_in(client, lender["users"]["l1.north"][1])

    first = post_import(
        client,
        l1,
        csv_bytes([
            make_row("LN-REOPEN-PAID", phone="+919800000601", oldest_unpaid_due_date="2026-11-20",
                     overdue_principal="250000", overdue_interest="0", missed_emis="1"),
            make_row("LN-REOPEN-CURE", phone="+919800000602", oldest_unpaid_due_date="2026-11-20",
                     overdue_principal="250000", overdue_interest="0", missed_emis="1"),
        ]),
    )
    assert first.status_code == 202, first.text

    rows = conn.execute(
        """SELECT l.loan_account_last4, c.*
           FROM collection_case c JOIN loan_account l ON l.id = c.loan_account_id
           WHERE c.lender_id = %s""",
        (lender["lender"],),
    ).fetchall()
    by_last4 = {row["loan_account_last4"]: row for row in rows}
    paid_case = by_last4["PAID"]
    cured_case = by_last4["CURE"]

    # Move paid_case through IN_PROGRESS -> PAID (at 2026-12-10 15:00 IST) and cure cured_case -> CLOSED.
    case_state.transition_case(
        conn, lender_id=lender["lender"], case_id=paid_case["id"], to_status="IN_PROGRESS", cause="FIRST_CONTACT",
        actor_id=case_state.SYSTEM_ACTOR_ID, actor_role="SYSTEM",
    )
    case_state.apply_confirmed_payment(
        conn,
        lender_id=lender["lender"],
        case_id=paid_case["id"],
        amount=250000,
        source="WEBHOOK",
        gateway_payment_id="pay_r21_ac5_1",
        confirmed_at=datetime(2026, 12, 10, 15, 0, tzinfo=IST),
    )
    conn.commit()

    cure_res = post_import(
        client,
        l1,
        csv_bytes([
            make_row("LN-REOPEN-CURE", phone="+919800000602", oldest_unpaid_due_date="2026-11-20",
                     overdue_principal="0", overdue_interest="0", missed_emis="0"),
        ]),
    )
    assert cure_res.status_code == 202 and cure_res.json()["closed_count"] == 1

    # Re-importing an older snapshot (as_of_date = 2026-12-09) must subtract the 2026-12-10 payment and keep PAID.
    stale_snapshot = client.post(
        "/api/imports",
        headers=l1,
        files={"file": ("stale.csv", csv_bytes([
            make_row("LN-REOPEN-PAID", phone="+919800000601", oldest_unpaid_due_date="2026-11-20",
                     overdue_principal="250000", overdue_interest="0", missed_emis="2"),
        ]), "text/csv")},
        data={"as_of_date": "2026-12-09", "is_synthetic": "true"},
    )
    assert stale_snapshot.status_code == 202, stale_snapshot.text
    still_paid = conn.execute("SELECT status, overdue_amount FROM collection_case WHERE id = %s",
                              (paid_case["id"],)).fetchone()
    assert (still_paid["status"], still_paid["overdue_amount"]) == ("PAID", 0)

    # A newer file (as_of_date = 2026-12-15) showing both accounts overdue again reopens the exact same cases.
    reopen_res = client.post(
        "/api/imports",
        headers=l1,
        files={"file": ("reopen.csv", csv_bytes([
            make_row("LN-REOPEN-PAID", phone="+919800000601", oldest_unpaid_due_date="2026-12-10",
                     overdue_principal="300000", overdue_interest="20000", missed_emis="1"),
            make_row("LN-REOPEN-CURE", phone="+919800000602", oldest_unpaid_due_date="2026-12-10",
                     overdue_principal="180000", overdue_interest="10000", missed_emis="1"),
        ]), "text/csv")},
        data={"as_of_date": "2026-12-15", "is_synthetic": "true"},
    )
    assert reopen_res.status_code == 202, reopen_res.text
    assert reopen_res.json()["created_count"] == 0
    assert reopen_res.json()["updated_count"] == 2
    assert conn.execute("SELECT count(*) AS n FROM collection_case WHERE lender_id = %s",
                        (lender["lender"],)).fetchone()["n"] == 2

    reopened_paid = conn.execute("SELECT * FROM collection_case WHERE id = %s", (paid_case["id"],)).fetchone()
    reopened_cured = conn.execute("SELECT * FROM collection_case WHERE id = %s", (cured_case["id"],)).fetchone()

    for reopened, expected_overdue in ((reopened_paid, 320000), (reopened_cured, 190000)):
        assert reopened["status"] == "OPEN"
        assert reopened["close_reason"] is None
        assert reopened["paid_at"] is None
        assert reopened["closed_at"] is None
        assert reopened["reopened_at"] is not None
        assert reopened["track"] == "DIGITAL"
        assert reopened["track_pinned_until"] is None
        assert reopened["dpd"] == 6
        assert reopened["asset_tag"] == "SMA_0"
        assert reopened["overdue_amount"] == expected_overdue

    # Payment history and CASE_REOPENED audit events remain on the same case.
    assert conn.execute("SELECT count(*) AS n FROM payment WHERE case_id = %s", (paid_case["id"],)).fetchone()["n"] == 1
    assert any(
        e["action"] == "CASE_REOPENED" and e["entity_id"] == paid_case["id"]
        and e["payload"].get("from") == "PAID" and e["payload"].get("to") == "OPEN"
        for e in events(conn, lender["lender"])
    )
    assert any(
        e["action"] == "CASE_REOPENED" and e["entity_id"] == cured_case["id"]
        and e["payload"].get("from") == "CLOSED" and e["payload"].get("to") == "OPEN"
        for e in events(conn, lender["lender"])
    )

    # Reopening a prior-NPA case settled at DPD 95 starts fresh (no sticky NPA carry-over across closed lives).
    npa_settled = post_import(
        client,
        l1,
        csv_bytes([
            make_row("LN-REOPEN-NPA", phone="+919800000603", oldest_unpaid_due_date="2026-09-07",
                     overdue_principal="250000", overdue_interest="0", missed_emis="4"),
        ]),
    )
    assert npa_settled.status_code == 202
    npa_row = conn.execute(
        """SELECT c.* FROM collection_case c JOIN loan_account l ON l.id = c.loan_account_id
           WHERE c.lender_id = %s AND l.loan_account_last4 = '-NPA'""",
        (lender["lender"],),
    ).fetchone()
    assert npa_row["asset_tag"] == "NPA"
    conn.execute("UPDATE collection_case SET branch_id = %s WHERE id = %s",
                 (lender["branches"]["Alpha"], npa_row["id"]))
    conn.commit()
    settled_resp = client.post(
        f"/api/cases/{npa_row['id']}/close",
        headers=l1,
        json={"version": npa_row["version"], "close_reason": "SETTLED", "reason": "Prior life settled"},
    )
    assert settled_resp.status_code == 200
    reopened_npa = post_import(
        client,
        l1,
        csv_bytes([
            make_row("LN-REOPEN-NPA", phone="+919800000603", oldest_unpaid_due_date="2026-12-05",
                     overdue_principal="120000", overdue_interest="0", missed_emis="1"),
        ]),
    )
    assert reopened_npa.status_code == 202 and reopened_npa.json()["updated_count"] == 1
    fresh_npa = conn.execute("SELECT status, dpd, asset_tag FROM collection_case WHERE id = %s",
                             (npa_row["id"],)).fetchone()
    assert (fresh_npa["status"], fresh_npa["dpd"], fresh_npa["asset_tag"]) == ("OPEN", 6, "SMA_0")


def test_r21_ac3_every_transition_requires_listed_cause_and_actor(conn, client):
    lender = seed_lender(conn, "r21-ac3", PASSWORD)
    agent_id = conn.execute(
        "INSERT INTO app_user (lender_id, role, org_unit_id, name, phone) "
        "VALUES (%s, 'AGENT', %s, 'Agent (synthetic)', '+919800000777') RETURNING id",
        (lender["lender"], lender["branches"]["Alpha"]),
    ).fetchone()["id"]
    conn.commit()
    l1_headers = sign_in(client, lender["users"]["l1.north"][1])
    l2_headers = sign_in(client, lender["users"]["l2.alpha"][1])
    l1_id = lender["users"]["l1.north"][0]
    l2_id = lender["users"]["l2.alpha"][0]

    # Create two cases via intake ((new) -> OPEN by SYSTEM).
    imported = post_import(
        client,
        l1_headers,
        csv_bytes([
            make_row("LN-SM-1", phone="+919800000701"),
            make_row("LN-SM-2", phone="+919800000702"),
        ]),
    )
    assert imported.status_code == 202, imported.text
    rows = conn.execute(
        """SELECT l.loan_account_last4, c.*
           FROM collection_case c JOIN loan_account l ON l.id = c.loan_account_id
           WHERE c.lender_id = %s""",
        (lender["lender"],),
    ).fetchall()
    by_last4 = {row["loan_account_last4"]: row for row in rows}
    c1 = by_last4["SM-1"]
    c2 = by_last4["SM-2"]
    conn.execute("UPDATE collection_case SET branch_id = %s WHERE id IN (%s, %s)",
                 (lender["branches"]["Alpha"], c1["id"], c2["id"]))
    conn.commit()

    # Forbidden actor / invalid transition attempts must be refused.
    for kwargs, exp_status in (
        ({"case_id": c1["id"], "to_status": "PAID", "cause": "PAYMENT_CONFIRMED", "actor_id": l1_id, "actor_role": "L1"}, 403),
        ({"case_id": c1["id"], "to_status": "IN_PROGRESS", "cause": "FIRST_CONTACT", "actor_id": l2_id, "actor_role": "L2"}, 403),
        ({"case_id": c1["id"], "to_status": "PTP", "cause": "PROMISE_RECORDED", "actor_id": l1_id, "actor_role": "L1"}, 403),
        ({"case_id": c1["id"], "to_status": "CLOSED", "cause": "SETTLED", "actor_id": l2_id, "actor_role": "L2", "reason": "x"}, 403),
        ({"case_id": c1["id"], "to_status": "CLOSED", "cause": "SETTLED", "actor_id": l1_id, "actor_role": "L1", "reason": "   "}, 400),
        ({"case_id": c1["id"], "to_status": "IN_PROGRESS", "cause": "PROMISE_BROKEN", "actor_id": case_state.SYSTEM_ACTOR_ID, "actor_role": "SYSTEM"}, 422),
    ):
        with pytest.raises(ApiError) as exc_info:
            case_state.transition_case(conn, lender_id=lender["lender"], **kwargs)
        assert exc_info.value.status == exp_status, kwargs

    # Valid R21-BR2 lifecycle on c1:
    # OPEN -> IN_PROGRESS (SYSTEM FIRST_CONTACT) -> PTP (AGENT PROMISE_RECORDED) -> IN_PROGRESS (SYSTEM PROMISE_BROKEN)
    # -> DISPUTED (L2 DISPUTE_RAISED, legal_hold=True) -> IN_PROGRESS (dispute owner DISPUTE_RESOLVED, legal_hold=False)
    # -> DISPUTED (AGENT DISPUTE_RAISED) -> PTP (dispute owner DISPUTE_RESOLVED while open promise exists)
    # -> PAID (SYSTEM PAYMENT_CONFIRMED, open promise KEPT) -> OPEN (SYSTEM REIMPORT_OVERDUE)
    s1 = case_state.transition_case(
        conn, lender_id=lender["lender"], case_id=c1["id"], to_status="IN_PROGRESS", cause="FIRST_CONTACT",
        actor_id=case_state.SYSTEM_ACTOR_ID, actor_role="SYSTEM",
    )
    assert s1["status"] == "IN_PROGRESS"

    s2 = case_state.transition_case(
        conn, lender_id=lender["lender"], case_id=c1["id"], to_status="PTP", cause="PROMISE_RECORDED",
        actor_id=agent_id, actor_role="AGENT",
    )
    assert s2["status"] == "PTP"

    s3 = case_state.transition_case(
        conn, lender_id=lender["lender"], case_id=c1["id"], to_status="IN_PROGRESS", cause="PROMISE_BROKEN",
        actor_id=case_state.SYSTEM_ACTOR_ID, actor_role="SYSTEM",
    )
    assert s3["status"] == "IN_PROGRESS"

    s4 = case_state.transition_case(
        conn, lender_id=lender["lender"], case_id=c1["id"], to_status="DISPUTED", cause="DISPUTE_RAISED",
        actor_id=l2_id, actor_role="L2",
    )
    assert (s4["status"], s4["status_before_dispute"], s4["legal_hold"]) == ("DISPUTED", "IN_PROGRESS", True)

    now = datetime.now(UTC)
    d1 = conn.execute(
        """INSERT INTO dispute (lender_id, case_id, type, note, raised_by, owner_user_id, level, state, due_at)
           VALUES (%s, %s, 'AMOUNT_WRONG', 'Penal disputed', %s, %s, 'L2', 'OPEN', %s) RETURNING id""",
        (lender["lender"], c1["id"], l2_id, l2_id, now + timedelta(days=7)),
    ).fetchone()["id"]
    with pytest.raises(ApiError) as not_owner:
        case_state.transition_case(
            conn, lender_id=lender["lender"], case_id=c1["id"], to_status="IN_PROGRESS", cause="DISPUTE_RESOLVED",
            actor_id=l1_id, actor_role="L1", dispute_id=d1,
        )
    assert (not_owner.value.status, not_owner.value.code) == (403, "NOT_OWNER")

    s5 = case_state.transition_case(
        conn, lender_id=lender["lender"], case_id=c1["id"], to_status="IN_PROGRESS", cause="DISPUTE_RESOLVED",
        actor_id=l2_id, actor_role="L2", dispute_id=d1,
    )
    assert (s5["status"], s5["status_before_dispute"], s5["legal_hold"]) == ("IN_PROGRESS", None, False)
    conn.execute(
        "UPDATE dispute SET state = 'RESOLVED_FOR_LENDER', resolution_note = 'Verified', resolved_by = %s, resolved_at = %s WHERE id = %s",
        (l2_id, now, d1),
    )

    # Dispute raised by agent, open promise recorded during dispute -> resolving restores PTP (R21-BR2).
    s6 = case_state.transition_case(
        conn, lender_id=lender["lender"], case_id=c1["id"], to_status="DISPUTED", cause="DISPUTE_RAISED",
        actor_id=agent_id, actor_role="AGENT",
    )
    assert (s6["status"], s6["legal_hold"]) == ("DISPUTED", True)
    d2 = conn.execute(
        """INSERT INTO dispute (lender_id, case_id, type, note, raised_by, owner_user_id, level, state, due_at)
           VALUES (%s, %s, 'PAID_CLAIM', 'Claims paid', %s, %s, 'L2', 'OPEN', %s) RETURNING id""",
        (lender["lender"], c1["id"], agent_id, l2_id, now + timedelta(days=7)),
    ).fetchone()["id"]
    p_kept = conn.execute(
        """INSERT INTO promise_to_pay (lender_id, case_id, amount, due_date, deadline_at, state, created_by)
           VALUES (%s, %s, 50000, '2026-12-15', '2026-12-16T18:29:00Z', 'CREATED', %s) RETURNING id""",
        (lender["lender"], c1["id"], l2_id),
    ).fetchone()["id"]
    s7 = case_state.transition_case(
        conn, lender_id=lender["lender"], case_id=c1["id"], to_status="PTP", cause="DISPUTE_RESOLVED",
        actor_id=l2_id, actor_role="L2", dispute_id=d2,
    )
    assert (s7["status"], s7["legal_hold"]) == ("PTP", False)
    conn.execute(
        "UPDATE dispute SET state = 'RESOLVED_FOR_LENDER', resolution_note = 'Verified', resolved_by = %s, resolved_at = %s WHERE id = %s",
        (l2_id, now, d2),
    )

    # PTP -> IN_PROGRESS via PROMISE_PARTIALLY_KEPT, PROMISE_KEPT, and PROMISE_CANCELLED; then -> PAID (SYSTEM, marking promise KEPT).
    s8 = case_state.transition_case(
        conn, lender_id=lender["lender"], case_id=c1["id"], to_status="IN_PROGRESS", cause="PROMISE_PARTIALLY_KEPT",
        actor_id=case_state.SYSTEM_ACTOR_ID, actor_role="SYSTEM",
    )
    assert s8["status"] == "IN_PROGRESS"
    s8b = case_state.transition_case(
        conn, lender_id=lender["lender"], case_id=c1["id"], to_status="PTP", cause="PROMISE_RECORDED",
        actor_id=l2_id, actor_role="L2",
    )
    s8c = case_state.transition_case(
        conn, lender_id=lender["lender"], case_id=c1["id"], to_status="IN_PROGRESS", cause="PROMISE_KEPT",
        actor_id=case_state.SYSTEM_ACTOR_ID, actor_role="SYSTEM",
    )
    assert (s8b["status"], s8c["status"]) == ("PTP", "IN_PROGRESS")
    s8d = case_state.transition_case(
        conn, lender_id=lender["lender"], case_id=c1["id"], to_status="PTP", cause="PROMISE_RECORDED",
        actor_id=agent_id, actor_role="AGENT",
    )
    assert s8d["status"] == "PTP"
    with pytest.raises(ApiError) as missing_cancel_reason:
        case_state.transition_case(
            conn, lender_id=lender["lender"], case_id=c1["id"], to_status="IN_PROGRESS", cause="PROMISE_CANCELLED",
            actor_id=l2_id, actor_role="L2", reason="",
        )
    assert missing_cancel_reason.value.status == 400
    s8e = case_state.transition_case(
        conn, lender_id=lender["lender"], case_id=c1["id"], to_status="IN_PROGRESS", cause="PROMISE_CANCELLED",
        actor_id=l2_id, actor_role="L2", reason="Borrower renegotiating plan",
    )
    assert s8e["status"] == "IN_PROGRESS"
    s9 = case_state.transition_case(
        conn, lender_id=lender["lender"], case_id=c1["id"], to_status="PAID", cause="PAYMENT_CONFIRMED",
        actor_id=case_state.SYSTEM_ACTOR_ID, actor_role="SYSTEM",
    )
    assert s9["status"] == "PAID"
    kept_row = conn.execute("SELECT state, judged_at FROM promise_to_pay WHERE id = %s", (p_kept,)).fetchone()
    assert kept_row["state"] == "KEPT" and kept_row["judged_at"] is not None

    # c2 checks OPEN -> DISPUTED -> OPEN before L1 closes c2 via POST /api/cases/{id}/close (O51).
    c2_disp = case_state.transition_case(
        conn, lender_id=lender["lender"], case_id=c2["id"], to_status="DISPUTED", cause="DISPUTE_RAISED",
        actor_id=agent_id, actor_role="AGENT",
    )
    assert (c2_disp["status"], c2_disp["status_before_dispute"], c2_disp["legal_hold"]) == ("DISPUTED", "OPEN", True)
    d3 = conn.execute(
        """INSERT INTO dispute (lender_id, case_id, type, note, raised_by, owner_user_id, level, state, due_at)
           VALUES (%s, %s, 'OTHER', 'Billing query', %s, %s, 'L2', 'OPEN', %s) RETURNING id""",
        (lender["lender"], c2["id"], agent_id, l2_id, now + timedelta(days=7)),
    ).fetchone()["id"]
    c2_back = case_state.transition_case(
        conn, lender_id=lender["lender"], case_id=c2["id"], to_status="OPEN", cause="DISPUTE_RESOLVED",
        actor_id=l2_id, actor_role="L2", dispute_id=d3,
    )
    assert (c2_back["status"], c2_back["status_before_dispute"], c2_back["legal_hold"]) == ("OPEN", None, False)
    conn.execute(
        "UPDATE dispute SET state = 'RESOLVED_FOR_LENDER', resolution_note = 'Cleared', resolved_by = %s, resolved_at = %s WHERE id = %s",
        (l2_id, now, d3),
    )
    conn.commit()

    # L1 in scope closes c2 via O51; L2, out-of-region L1, and cross-lender L1 are refused (R17-BR3, R22-AC3).
    l1_south = sign_in(client, lender["users"]["l1.south"][1])
    other_lender = seed_lender(conn, "r21-other", PASSWORD)
    conn.commit()
    other_l1 = sign_in(client, other_lender["users"]["l1.north"][1])

    forbidden = client.post(
        f"/api/cases/{c2['id']}/close",
        headers=l2_headers,
        json={"version": c2_back["version"], "close_reason": "SETTLED", "reason": "L2 attempt"},
    )
    assert forbidden.status_code == 403
    out_of_region = client.post(
        f"/api/cases/{c2['id']}/close",
        headers=l1_south,
        json={"version": c2_back["version"], "close_reason": "SETTLED", "reason": "Wrong region L1"},
    )
    assert out_of_region.status_code == 403
    cross_tenant = client.post(
        f"/api/cases/{c2['id']}/close",
        headers=other_l1,
        json={"version": c2_back["version"], "close_reason": "SETTLED", "reason": "Other lender"},
    )
    assert cross_tenant.status_code == 404

    closed = client.post(
        f"/api/cases/{c2['id']}/close",
        headers=l1_headers,
        json={"version": c2_back["version"], "close_reason": "SETTLED", "reason": "OTS approved by L1"},
    )
    assert closed.status_code == 200, closed.text
    assert closed.json()["status"] == "CLOSED"
    assert closed.json()["close_reason"] == "SETTLED"
    assert closed.json()["version"] == c2_back["version"] + 1

    # No route directly accepts a status field or mark-paid path (R21-BR1).
    for route in api_routes():
        assert "mark-paid" not in route.path and "status" not in route.path
        if route.path.startswith("/api/cases") and route.body_field is not None:
            model = route.body_field.field_info.annotation
            if hasattr(model, "model_fields"):
                assert "status" not in model.model_fields


def _setup_r21_cases(conn, client, prefix: str, specs: list[tuple[str, str]]):
    lender = seed_lender(conn, prefix, PASSWORD)
    agent_id = conn.execute(
        "INSERT INTO app_user (lender_id, role, org_unit_id, name, phone) "
        "VALUES (%s, 'AGENT', %s, 'Agent (synthetic)', '+919800000799') RETURNING id",
        (lender["lender"], lender["branches"]["Alpha"]),
    ).fetchone()["id"]
    conn.commit()
    l1_headers = sign_in(client, lender["users"]["l1.north"][1])
    res = post_import(
        client,
        l1_headers,
        csv_bytes([
            make_row(acct, phone=phone, oldest_unpaid_due_date="2026-11-20",
                     overdue_principal="250000", overdue_interest="0", missed_emis="1")
            for acct, phone in specs
        ]),
    )
    assert res.status_code == 202, res.text
    conn.execute(
        "UPDATE collection_case SET branch_id = %s WHERE lender_id = %s",
        (lender["branches"]["Alpha"], lender["lender"]),
    )
    rows = conn.execute(
        """SELECT l.loan_account_last4, c.*
           FROM collection_case c JOIN loan_account l ON l.id = c.loan_account_id
           WHERE c.lender_id = %s""",
        (lender["lender"],),
    ).fetchall()
    conn.commit()
    by_last4 = {row["loan_account_last4"]: row for row in rows}
    return lender, agent_id, l1_headers, by_last4


def test_r21_ac4_paid_and_closed_cases_cannot_be_left_by_user_actions(conn, client):
    lender, agent_id, l1_headers, by_last4 = _setup_r21_cases(
        conn, client, "r21-ac4", [("LN-L4-PAID", "+919800000801"), ("LN-L4-CLSD", "+919800000802")],
    )
    l2_id = lender["users"]["l2.alpha"][0]
    paid_id = by_last4["PAID"]["id"]
    closed_row = by_last4["CLSD"]

    case_state.transition_case(
        conn, lender_id=lender["lender"], case_id=paid_id, to_status="IN_PROGRESS", cause="FIRST_CONTACT",
        actor_id=case_state.SYSTEM_ACTOR_ID, actor_role="SYSTEM",
    )
    case_state.apply_confirmed_payment(
        conn, lender_id=lender["lender"], case_id=paid_id, amount=250000,
        source="WEBHOOK", gateway_payment_id="pay_r21_ac4_initial",
    )
    conn.commit()

    closed_resp = client.post(
        f"/api/cases/{closed_row['id']}/close",
        headers=l1_headers,
        json={"version": closed_row["version"], "close_reason": "WRITTEN_OFF", "reason": "Write-off approved"},
    )
    assert closed_resp.status_code == 200, closed_resp.text
    closed_id = closed_row["id"]

    # Every user action (HTTP O51 and domain user transitions) on PAID or CLOSED gets 422 STATUS_LOCKED (R21-BR5).
    for case_id, expected_status in ((paid_id, "PAID"), (closed_id, "CLOSED")):
        current = conn.execute("SELECT version, status FROM collection_case WHERE id = %s", (case_id,)).fetchone()
        assert current["status"] == expected_status
        close_again = client.post(
            f"/api/cases/{case_id}/close",
            headers=l1_headers,
            json={"version": current["version"], "close_reason": "SETTLED", "reason": "Re-close attempt"},
        )
        assert close_again.status_code == 422
        assert close_again.json()["code"] == "STATUS_LOCKED"
        assert "R21-BR5" in close_again.json()["rule_ids"]

        for kwargs in (
            {"to_status": "PTP", "cause": "PROMISE_RECORDED", "actor_id": agent_id, "actor_role": "AGENT"},
            {"to_status": "IN_PROGRESS", "cause": "PROMISE_CANCELLED", "actor_id": l2_id, "actor_role": "L2", "reason": "x"},
            {"to_status": "DISPUTED", "cause": "DISPUTE_RAISED", "actor_id": l2_id, "actor_role": "L2"},
        ):
            with pytest.raises(ApiError) as exc_info:
                case_state.transition_case(
                    conn, lender_id=lender["lender"], case_id=case_id, expected_version=current["version"], **kwargs,
                )
            assert exc_info.value.status == 422
            assert exc_info.value.code == "STATUS_LOCKED"
            assert "R21-BR5" in (exc_info.value.extra.get("rule_ids") or [])

        # Unauthorized actor check precedes stale-version / terminal-lock checks even on terminal cases.
        with pytest.raises(ApiError) as wrong_actor:
            case_state.transition_case(
                conn, lender_id=lender["lender"], case_id=case_id, to_status="CLOSED", cause="SETTLED",
                actor_id=l2_id, actor_role="L2", expected_version=current["version"] + 99, reason="x",
            )
        assert wrong_actor.value.status == 403

        with pytest.raises(ApiError) as sys_blocked:
            case_state.transition_case(
                conn, lender_id=lender["lender"], case_id=case_id, to_status="CLOSED", cause="CURED_PER_LENDER_FILE",
                actor_id=case_state.SYSTEM_ACTOR_ID, actor_role="SYSTEM",
            )
        assert (sys_blocked.value.status, sys_blocked.value.code) == (422, "RULE_BLOCKED")

        # Late confirmed payment posts payment + FLAGGED audit without leaving PAID/CLOSED (R21-BR5).
        late = case_state.apply_confirmed_payment(
            conn, lender_id=lender["lender"], case_id=case_id, amount=10000,
            source="WEBHOOK", gateway_payment_id=f"pay_late_{case_id}",
        )
        conn.commit()
        assert late["case"]["status"] == expected_status
        assert late["payment"]["state"] == "CONFIRMED"

    flagged = [e for e in events(conn, lender["lender"]) if e["action"] == "PAYMENT_CONFIRMED" and e["result"] == "FLAGGED"]
    assert len(flagged) == 2
    assert all("R21-BR5" in e["rule_ids"] and e["payload"].get("flag") == "POST_TERMINAL_PAYMENT" for e in flagged)


def test_r21_ac6_stale_version_returns_409_including_after_system_transition(conn, client):
    lender, _agent_id, l1_headers, by_last4 = _setup_r21_cases(
        conn, client, "r21-ac6",
        [("LN-V6-USER", "+919800000901"), ("LN-V6-AGE", "+919800000902"), ("LN-V6-PAID", "+919800000903")],
    )
    user_case = by_last4["USER"]
    age_case = by_last4["-AGE"]
    paid_case = by_last4["PAID"]

    # Wrong version fails with 409 STALE_VERSION; matching version succeeds and bumps version.
    bad_ver = client.post(
        f"/api/cases/{user_case['id']}/close",
        headers=l1_headers,
        json={"version": user_case["version"] + 99, "close_reason": "SETTLED", "reason": "Stale client"},
    )
    assert bad_ver.status_code == 409 and bad_ver.json()["code"] == "STALE_VERSION"

    closed = client.post(
        f"/api/cases/{user_case['id']}/close",
        headers=l1_headers,
        json={"version": user_case["version"], "close_reason": "SETTLED", "reason": "First close"},
    )
    assert closed.status_code == 200
    assert closed.json()["version"] == user_case["version"] + 1

    # Re-sending the pre-close version gets 409 STALE_VERSION before STATUS_LOCKED (R21-BR9).
    stale_after_close = client.post(
        f"/api/cases/{user_case['id']}/close",
        headers=l1_headers,
        json={"version": user_case["version"], "close_reason": "SETTLED", "reason": "Duplicate close"},
    )
    assert stale_after_close.status_code == 409 and stale_after_close.json()["code"] == "STALE_VERSION"

    # System aging bumps version -> pending manager edit with old version gets 409; fresh version works (R21-BR10).
    pre_age_version = age_case["version"]
    changed = classification.age_open_cases(conn, lender_id=lender["lender"], as_of_date=date(2026, 12, 22))
    conn.commit()
    assert changed >= 1

    stale_after_age = client.post(
        f"/api/cases/{age_case['id']}/close",
        headers=l1_headers,
        json={"version": pre_age_version, "close_reason": "SETTLED", "reason": "Stale after nightly age"},
    )
    assert stale_after_age.status_code == 409 and stale_after_age.json()["code"] == "STALE_VERSION"

    aged_row = conn.execute("SELECT version FROM collection_case WHERE id = %s", (age_case["id"],)).fetchone()
    assert aged_row["version"] > pre_age_version
    fresh_after_age = client.post(
        f"/api/cases/{age_case['id']}/close",
        headers=l1_headers,
        json={"version": aged_row["version"], "close_reason": "SETTLED", "reason": "Reloaded and settled"},
    )
    assert fresh_after_age.status_code == 200 and fresh_after_age.json()["status"] == "CLOSED"

    # System PAYMENT_CONFIRMED -> PAID bumps version; pending manager write gets 409 STALE_VERSION.
    pre_pay_version = paid_case["version"]
    case_state.apply_confirmed_payment(
        conn, lender_id=lender["lender"], case_id=paid_case["id"], amount=250000,
        source="WEBHOOK", gateway_payment_id="pay_r21_ac6_full",
    )
    conn.commit()
    stale_after_pay = client.post(
        f"/api/cases/{paid_case['id']}/close",
        headers=l1_headers,
        json={"version": pre_pay_version, "close_reason": "WRITTEN_OFF", "reason": "Stale after payment"},
    )
    assert stale_after_pay.status_code == 409 and stale_after_pay.json()["code"] == "STALE_VERSION"

    # System REIMPORT_OVERDUE bumps version on reopened case -> pre-reopen version gets 409.
    reopen = post_import(
        client,
        l1_headers,
        csv_bytes([
            make_row("LN-V6-USER", phone="+919800000901", oldest_unpaid_due_date="2026-12-10",
                     overdue_principal="150000", overdue_interest="0", missed_emis="1"),
        ]),
    )
    assert reopen.status_code == 202 and reopen.json()["updated_count"] == 1
    stale_after_reopen = client.post(
        f"/api/cases/{user_case['id']}/close",
        headers=l1_headers,
        json={"version": closed.json()["version"], "close_reason": "SETTLED", "reason": "Stale after reimport"},
    )
    assert stale_after_reopen.status_code == 409 and stale_after_reopen.json()["code"] == "STALE_VERSION"


def _read_sse_events(resp, count: int, *, on_connected=None) -> list[dict]:
    events_out: list[dict] = []
    current: dict = {}
    for line in resp.iter_lines():
        if line == ": connected":
            if on_connected is not None:
                on_connected.set()
            continue
        if line.startswith(": "):
            continue
        if line == "":
            if current.get("data"):
                events_out.append(current)
                if len(events_out) >= count:
                    break
            current = {}
        elif line.startswith("event: "):
            current["event"] = line[7:]
        elif line.startswith("id: "):
            current["id"] = line[4:]
        elif line.startswith("data: "):
            current["data"] = json.loads(line[6:])
    return events_out


def test_r21_ac1_sse_streams_committed_case_changes_and_resumes_from_last_event_id(conn, admin, client):
    lender, _agent_id, l1_headers, by_last4 = _setup_r21_cases(
        conn, client, "r21-ac1", [("LN-SSE-1", "+919800000951")],
    )
    case = by_last4["SE-1"]
    case_id = case["id"]

    # Scope & existence checks run before streaming starts (O10, R17-BR3).
    l2_bravo = sign_in(client, lender["users"]["l2.bravo"][1])
    assert client.get(f"/api/cases/{case_id}/events", headers=l2_bravo).status_code == 403
    assert client.get(f"/api/cases/{uuid.uuid4()}/events", headers=l1_headers).status_code == 404

    connected = threading.Event()
    received: list[dict] = []

    def consume():
        with client.stream("GET", f"/api/cases/{case_id}/events", headers=l1_headers) as resp:
            assert resp.status_code == 200
            received.extend(_read_sse_events(resp, 3, on_connected=connected))

    t = threading.Thread(target=consume, daemon=True)
    t.start()
    assert connected.wait(timeout=5), "SSE stream did not connect in time"

    # Commit a full confirmed payment in a separate connection and measure delivery latency (< 2 s, R21-BR7).
    started = time.monotonic()
    case_state.apply_confirmed_payment(
        admin,
        lender_id=lender["lender"],
        case_id=case_id,
        amount=250000,
        source="WEBHOOK",
        gateway_payment_id="pay_r21_ac1_sse",
    )
    admin.commit()
    t.join(timeout=5)
    elapsed = time.monotonic() - started
    assert elapsed < 2.0, f"SSE delivery took {elapsed:.2f}s"
    assert [item["event"] for item in received] == [
        "case.status_changed",
        "payment.confirmed",
        "score.calculated",
    ]
    assert received[0]["data"]["payload"]["to"] == "PAID"
    assert received[0]["id"] == received[0]["data"]["event_id"]

    # Last-Event-ID resume delivers missed events after the first event without re-sending the first.
    with client.stream(
        "GET",
        f"/api/cases/{case_id}/events",
        headers={**l1_headers, "Last-Event-ID": received[0]["id"]},
    ) as resp:
        assert resp.status_code == 200
        resumed = _read_sse_events(resp, 2)
    assert [item["event"] for item in resumed] == ["payment.confirmed", "score.calculated"]


def test_r21_ac1_a_webhook_shows_paid_on_the_open_case_screen_within_2_seconds(conn, client):
    """The part of R21-AC1 that TK-18 completes: webhook in, PAID out on the live stream of W04."""
    lender, _agent_id, l1_headers, by_last4 = _setup_r21_cases(
        conn, client, "r21-pay", [("LN-PAY-1", "+919800000952")],
    )
    case_id = by_last4["AY-1"]["id"]
    r = client.post(f"/api/cases/{case_id}/payment-links", headers=l1_headers, json={"purpose": "MANAGER"})
    assert r.status_code == 201, r.text
    link = r.json()["short_url"].rsplit("/", 1)[1]
    connected, received = threading.Event(), []

    def consume():
        with client.stream("GET", f"/api/cases/{case_id}/events", headers=l1_headers) as resp:
            received.extend(_read_sse_events(resp, 2, on_connected=connected))

    t = threading.Thread(target=consume, daemon=True)
    t.start()
    assert connected.wait(timeout=5)
    started = time.monotonic()
    assert client.post(f"/api/mock-pay/{link}").status_code == 200  # it goes through the webhook code
    t.join(timeout=5)
    assert time.monotonic() - started < 2.0
    assert received[0]["event"] == "case.status_changed" and received[0]["data"]["payload"]["to"] == "PAID"
    assert client.get(f"/api/cases/{case_id}", headers=l1_headers).json()["status"] == "PAID"
