"""R13 Fair Score, W13 Agent Leaderboard, and M13 My Progress: AC1–AC6 checks from Test Plan §2."""

import json
import uuid
from datetime import datetime, time, timedelta

from app.domain import cash_service, classification, disputes_service, pii
from app.domain.auth import principal_of
from app.domain.imports_service import run_import_batch
from app.domain.seed_generator import csv_bytes, scripted_row
from app.seed import ALL_SKILLS, seed_lender
from tests.conftest import PASSWORD, sign_in, token_for


def _add_pincodes(admin):
    for pin, dist, state, lon, lat in (
        ("411001", "Pune", "Maharashtra", 73.8567, 18.5204),
        ("226001", "Lucknow", "Uttar Pradesh", 80.9462, 26.8467),
    ):
        admin.execute(
            "INSERT INTO pincode (pincode, district, state, centroid) VALUES (%s, %s, %s,"
            " ST_SetSRID(ST_MakePoint(%s, %s), 4326)::geography) ON CONFLICT DO NOTHING",
            (pin, dist, state, lon, lat),
        )
    admin.commit()


def _create_agent(conn, *, lender_id, branch_id, email, name, pincode="411001"):
    uid = conn.execute(
        "INSERT INTO app_user (lender_id, role, org_unit_id, name, email, phone, password_hash)"
        " VALUES (%s, 'AGENT', %s, %s, %s, '+919800099101', 'hash') RETURNING id",
        (lender_id, branch_id, name, email),
    ).fetchone()["id"]
    today = classification.effective_today(conn, lender_id)
    conn.execute(
        """
        INSERT INTO agent_profile (
          user_id, lender_id, iibf_cert_no, iibf_valid_until, engaged_before_effective_date,
          capacity, home_pincode, skills, id_card_no, auth_letter_ref, authorised_from, authorised_until, photo_ref
        ) VALUES (%s, %s, 'IIBF-R13', %s, false, 25, %s, %s, 'ID-R13', 'AUTH-R13', %s, %s, 'photo.jpg')
        """,
        (uid, lender_id, today + timedelta(days=365), pincode, ALL_SKILLS, today - timedelta(days=30), today + timedelta(days=365)),
    )
    return uid


def _who(conn, uid):
    return principal_of(conn, conn.execute("SELECT * FROM app_user WHERE id = %s", (uid,)).fetchone())


def _import_cases(conn, l1_id, rows_spec):
    l1_p = _who(conn, l1_id)
    today = classification.effective_today(conn, l1_p.lender_id)
    rows = []
    for idx, spec in enumerate(rows_spec, start=1):
        r = scripted_row(
            today,
            spec["loan_account_no"],
            dpd=spec["dpd"],
            bounces=2,
            missed=3,
            phone=spec["phone"],
            name=spec.get("borrower_name", f"Borrower {idx}"),
            pincode=spec["pincode"],
            city="City",
            state=spec["state"],
            lang="en",
            portfolio=spec.get("portfolio_code", "PL"),
        )
        r["overdue_principal"] = spec["overdue_principal"]
        r["overdue_interest"] = 0
        rows.append(r)
    res = run_import_batch(conn, p=l1_p, filename="r13.csv", raw=csv_bytes(rows), as_of_date=today, is_synthetic=True)
    assert not res["rejected"], res
    out = {}
    for spec in rows_spec:
        loan = pii.find_loan_account(conn, l1_p.lender_id, spec["loan_account_no"])
        out[spec["loan_account_no"]] = conn.execute(
            "SELECT * FROM collection_case WHERE loan_account_id = %s",
            (loan["id"],),
        ).fetchone()
    return out


def _insert_active_alloc(conn, *, lender_id, case_row, agent_id, confirmed_at, actor_id, ended_at=None, end_reason=None):
    conn.execute("UPDATE collection_case SET track = 'FIELD' WHERE id = %s", (case_row["id"],))
    state = "ENDED" if ended_at else "ACTIVE"
    conn.execute(
        """
        INSERT INTO allocation (
          lender_id, case_id, agent_id, method, state, eligibility, reason, created_at, created_by,
          confirmed_by, confirmed_at, notice_channel, notice_sent_at, visitable_from,
          ended_at, end_reason, overdue_at_allocation, asset_tag_at_allocation
        ) VALUES (%s, %s, %s, 'MANUAL', %s, '{}'::jsonb, 'R13 fixture', %s, %s, %s, %s, 'SMS', %s, %s, %s, %s, %s, %s)
        """,
        (
            lender_id,
            case_row["id"],
            agent_id,
            state,
            confirmed_at,
            actor_id,
            actor_id,
            confirmed_at,
            confirmed_at,
            confirmed_at,
            ended_at,
            end_reason,
            case_row["overdue_amount"],
            case_row["asset_tag"],
        ),
    )


def _setup_r13_lender(conn, admin, slug="r13"):
    _add_pincodes(admin)
    a = seed_lender(conn, slug, PASSWORD)
    lender = a["lender"]
    alpha, charlie = a["branches"]["Alpha"], a["branches"]["Charlie"]
    for bid, pin in ((alpha, "411001"), (charlie, "226001")):
        conn.execute("INSERT INTO branch_pincode (lender_id, branch_id, pincode) VALUES (%s, %s, %s)", (lender, bid, pin))
    return a


def test_r13_ac1_hand_worked_fair_score_weights_version_and_blocked_unpenalised(conn, admin, client):
    a = _setup_r13_lender(conn, admin, "r13-ac1")
    lender = a["lender"]
    alpha = a["branches"]["Alpha"]
    l1_north, l2_alpha = a["users"]["l1.north"][0], a["users"]["l2.alpha"][0]

    # Put clock cleanly at mid-month so 8-day allocations fit inside CURRENT month.
    l1_headers = sign_in(client, a["users"]["l1.north"][1])
    l2_headers = sign_in(client, a["users"]["l2.alpha"][1])
    exec_headers = sign_in(client, a["users"]["exec"][1])
    mid_month = classification.effective_today(conn, lender).replace(day=15)
    sim_target = datetime.combine(mid_month, time(11, 0), classification.IST)
    client.put("/api/demo/simulated-time", headers=l1_headers, json={"simulated_now": sim_target.isoformat()})

    ag1 = _create_agent(conn, lender_id=lender, branch_id=alpha, email="ag1@r13.example", name="Agent One (synthetic)")
    ag_headers = token_for(conn, ag1)
    now = classification.effective_now(conn, lender)

    cases = _import_cases(
        conn,
        l1_north,
        [
            {"loan_account_no": "SYN-R13-1", "phone": "+919822100001", "pincode": "411001", "state": "Maharashtra", "dpd": 15, "overdue_principal": 100_000},  # SMA_0 (w=1.0)
            {"loan_account_no": "SYN-R13-2", "phone": "+919822100002", "pincode": "411001", "state": "Maharashtra", "dpd": 45, "overdue_principal": 200_000},  # SMA_1 (w=1.3)
            {"loan_account_no": "SYN-R13-3", "phone": "+919822100003", "pincode": "411001", "state": "Maharashtra", "dpd": 95, "overdue_principal": 300_000},  # NPA (w=2.0)
            {"loan_account_no": "SYN-R13-4", "phone": "+919822100004", "pincode": "411001", "state": "Maharashtra", "dpd": 20, "overdue_principal": 150_000},  # Uncounted: 2d & unpaid!
        ],
    )
    eight_days_ago = now - timedelta(days=8)
    two_days_ago = now - timedelta(days=2)

    _insert_active_alloc(conn, lender_id=lender, case_row=cases["SYN-R13-1"], agent_id=ag1, confirmed_at=eight_days_ago, actor_id=l2_alpha)
    _insert_active_alloc(conn, lender_id=lender, case_row=cases["SYN-R13-2"], agent_id=ag1, confirmed_at=eight_days_ago, actor_id=l2_alpha)
    _insert_active_alloc(conn, lender_id=lender, case_row=cases["SYN-R13-3"], agent_id=ag1, confirmed_at=eight_days_ago, actor_id=l2_alpha)
    _insert_active_alloc(conn, lender_id=lender, case_row=cases["SYN-R13-4"], agent_id=ag1, confirmed_at=two_days_ago, actor_id=l2_alpha)

    # Full payment on R13-1 (r=1.0), half payment on R13-2 (r=0.5), zero on R13-3 (r=0.0).
    from app.domain import case_state
    case_state.apply_confirmed_payment(
        conn, lender_id=lender, case_id=cases["SYN-R13-1"]["id"], amount=100_000, source="WEBHOOK",
        gateway_payment_id="gw_r13_1", credited_agent_id=ag1, confirmed_at=now,
    )
    case_state.apply_confirmed_payment(
        conn, lender_id=lender, case_id=cases["SYN-R13-2"]["id"], amount=100_000, source="WEBHOOK",
        gateway_payment_id="gw_r13_2", credited_agent_id=ag1, confirmed_at=now,
    )
    # 1 FLAGGED_VIOLATION (-5), plus 1 APPLIED FAR GPS flag (unpenalised!), plus 1 BLOCKED cash check attempt (unpenalised!).
    conn.execute(
        """
        INSERT INTO visit (lender_id, case_id, agent_id, lat, lng, geog, accuracy_m, accuracy_band,
                           fix_source, mocked, gps_time, device_time, uptime_ms, distance_m, flags, sync_result, rule_ids, review_state)
        VALUES
          (%s, %s, %s, 18.52, 73.85, ST_SetSRID(ST_MakePoint(73.85, 18.52), 4326)::geography,
           10, 'GOOD', 'FRESH', false, %s, %s, 1000, 100, '{}', 'FLAGGED_VIOLATION', ARRAY['CR-03'], 'FLAGGED'),
          (%s, %s, %s, 18.60, 73.95, ST_SetSRID(ST_MakePoint(73.95, 18.60), 4326)::geography,
           12, 'GOOD', 'FRESH', false, %s, %s, 1000, 8000, ARRAY['FAR'], 'APPLIED', '{}', 'FLAGGED')
        """,
        (lender, cases["SYN-R13-3"]["id"], ag1, now, now, lender, cases["SYN-R13-3"]["id"], ag1, now, now),
    )
    conn.commit()
    # Trigger a BLOCKED cash check (CR-19: > 2,00,000) which writes CASH_REFUSED BLOCKED to audit_event.
    blocked_cash = client.post(
        f"/api/cases/{cases['SYN-R13-3']['id']}/cash-check",
        headers=ag_headers,
        json={"amount": 250_000_00},
    )
    assert blocked_cash.status_code == 422

    board = client.get("/api/leaderboard", headers=l2_headers).json()
    assert board["weights_version"] == 0
    row = board["rows"][0]
    expected_v0 = round(((1.0 * 1.0 + 1.3 * 0.5 + 2.0 * 0.0) / 3) * 100.0 - 5.0, 2)
    assert row["counted_cases"] == 3
    assert row["violation_count"] == 1
    assert row["fair_score"] == expected_v0

    # Add upheld AGENT_CONDUCT dispute -> extra -10 penalty.
    c3_latest = conn.execute("SELECT * FROM collection_case WHERE id = %s", (cases["SYN-R13-3"]["id"],)).fetchone()
    d = disputes_service.create(
        conn, _who(conn, l2_alpha), case_id=c3_latest["id"], version=c3_latest["version"],
        kind="AGENT_CONDUCT", note="Harsh tone claimed",
    )
    disputes_service.resolve(
        conn, _who(conn, l1_north), dispute_id=d["id"], outcome="RESOLVED_FOR_BORROWER", note="Verified in branch",
    )
    conn.commit()

    after_disp = client.get("/api/leaderboard", headers=l2_headers).json()["rows"][0]
    assert after_disp["dispute_count"] == 1
    assert after_disp["fair_score"] == round(expected_v0 - 10.0, 2)

    # L1 edits fair_score_weights (O18); non-L1 fails; invalid range returns 422; audit chain verifies!
    bad_role = client.put(
        "/api/settings/fair_score_weights",
        headers=l2_headers,
        json={"value": {"weights": {"STANDARD": 1, "SMA_0": 1, "SMA_1": 1, "SMA_2": 1, "NPA": 1}, "penalties": {"flagged_violation": 5, "agent_conduct_dispute": 10}}},
    )
    assert bad_role.status_code == 403
    bad_range = client.put(
        "/api/settings/fair_score_weights",
        headers=l1_headers,
        json={"value": {"weights": {"STANDARD": 6.0, "SMA_0": 1, "SMA_1": 1, "SMA_2": 1, "NPA": 1}, "penalties": {"flagged_violation": 5, "agent_conduct_dispute": 10}}},
    )
    assert bad_range.status_code == 422 and bad_range.json()["code"] == "OUT_OF_RANGE"

    save_v1 = client.put(
        "/api/settings/fair_score_weights",
        headers=l1_headers,
        json={
            "value": {
                "weights": {"STANDARD": 1.0, "SMA_0": 2.0, "SMA_1": 2.0, "SMA_2": 1.0, "NPA": 1.0},
                "penalties": {"flagged_violation": 2, "agent_conduct_dispute": 8},
            }
        },
    )
    assert save_v1.status_code == 200 and save_v1.json()["version"] == 1
    assert client.post("/api/audit-events/verify", headers=exec_headers, json={}).json()["ok"] is True

    v1_board = client.get("/api/leaderboard", headers=exec_headers).json()
    expected_v1 = round(((2.0 * 1.0 + 2.0 * 0.5 + 1.0 * 0.0) / 3) * 100.0 - 2.0 - 8.0, 2)
    assert v1_board["weights_version"] == 1
    assert v1_board["rows"][0]["fair_score"] == expected_v1
    # Re-reading same version produces exact same board; saving v0 weights reproduces original score.
    assert client.get("/api/leaderboard", headers=exec_headers).json() == v1_board
    client.put(
        "/api/settings/fair_score_weights",
        headers=l1_headers,
        json={"value": {"weights": {"STANDARD": 1.0, "SMA_0": 1.0, "SMA_1": 1.3, "SMA_2": 1.6, "NPA": 2.0}, "penalties": {"flagged_violation": 5, "agent_conduct_dispute": 10}}},
    )
    restored = client.get("/api/leaderboard", headers=exec_headers).json()
    assert restored["weights_version"] == 2
    assert restored["rows"][0]["fair_score"] == round(expected_v0 - 10.0, 2)


def test_r13_ac2_confirmed_payments_only_and_credit_on_reassignment_or_self_cure(conn, admin, client):
    a = _setup_r13_lender(conn, admin, "r13-ac2")
    lender = a["lender"]
    alpha = a["branches"]["Alpha"]
    l1_north, l2_alpha = a["users"]["l1.north"][0], a["users"]["l2.alpha"][0]
    l2_headers = sign_in(client, a["users"]["l2.alpha"][1])

    ag1 = _create_agent(conn, lender_id=lender, branch_id=alpha, email="ag1@r13b.example", name="Agent One (synthetic)")
    ag2 = _create_agent(conn, lender_id=lender, branch_id=alpha, email="ag2@r13b.example", name="Agent Two (synthetic)")

    cases = _import_cases(
        conn,
        l1_north,
        [
            {"loan_account_no": "SYN-R13-C1", "phone": "+919822100101", "pincode": "411001", "state": "Maharashtra", "dpd": 20, "overdue_principal": 100_000},
            {"loan_account_no": "SYN-R13-C2", "phone": "+919822100102", "pincode": "411001", "state": "Maharashtra", "dpd": 20, "overdue_principal": 100_000},
            {"loan_account_no": "SYN-R13-SC", "phone": "+919822100103", "pincode": "411001", "state": "Maharashtra", "dpd": 20, "overdue_principal": 100_000},
        ],
    )
    now = classification.effective_now(conn, lender)
    c_cash, c_re, c_sc = cases["SYN-R13-C1"], cases["SYN-R13-C2"], cases["SYN-R13-SC"]
    _insert_active_alloc(conn, lender_id=lender, case_row=c_cash, agent_id=ag1, confirmed_at=now, actor_id=l2_alpha)
    _insert_active_alloc(
        conn, lender_id=lender, case_row=c_re, agent_id=ag1, confirmed_at=now - timedelta(hours=2), actor_id=l2_alpha,
    )
    conn.commit()

    # 1. PROVISIONAL cash does NOT count on W13 until confirmed.
    prov_id, _res, _rules = cash_service.record(
        conn, _who(conn, ag1), case=c_cash, payment_id=uuid.uuid4(),
        amount=100_000, captured_at=now, gps_time=now, device_time=now,
    )
    conn.commit()
    before_confirm = {r["agent_id"]: r for r in client.get("/api/leaderboard", headers=l2_headers).json()["rows"]}
    assert before_confirm[str(ag1)]["confirmed_amount_paise"] == 0

    cash_service.confirm_deposit(
        conn, _who(conn, l2_alpha), payment_id=prov_id, bank_ref="UTR-R13-1",
    )
    conn.commit()
    after_confirm = {r["agent_id"]: r for r in client.get("/api/leaderboard", headers=l2_headers).json()["rows"]}
    assert after_confirm[str(ag1)]["confirmed_amount_paise"] == 100_000

    # 2. Payment link created while ag1 held ACTIVE allocation, THEN reassigned to ag2, THEN confirmed -> ag1 gets credit!
    link = conn.execute(
        """
        INSERT INTO payment_link (lender_id, case_id, reference_id, attempt_no, gateway_link_id,
                                  amount, short_url, purpose, status, expire_by, poll_until, credited_agent_id)
        VALUES (%s, %s, 'REF-R13-RE', 1, 'gw_link_re', 100_000, 'https://pay.test/re', 'QR', 'CREATED',
                now() + interval '1 day', now() + interval '1 day', %s)
        RETURNING *
        """,
        (lender, c_re["id"], ag1),
    ).fetchone()
    conn.execute(
        "UPDATE allocation SET state = 'ENDED', ended_at = %s, end_reason = 'REASSIGNED' WHERE case_id = %s AND state = 'ACTIVE'",
        (now - timedelta(minutes=30), c_re["id"]),
    )
    _insert_active_alloc(conn, lender_id=lender, case_row=c_re, agent_id=ag2, confirmed_at=now - timedelta(minutes=20), actor_id=l2_alpha)
    from app.domain import case_state
    case_state.apply_confirmed_payment(
        conn, lender_id=lender, case_id=c_re["id"], amount=100_000, source="WEBHOOK",
        gateway_payment_id="pay_re_1", credited_agent_id=link["credited_agent_id"],
        payment_link_id=link["id"], confirmed_at=now,
    )
    # 3. Self-cure payment on unassigned case -> credited_agent_id IS NULL -> credited to nobody!
    case_state.apply_confirmed_payment(
        conn, lender_id=lender, case_id=c_sc["id"], amount=100_000, source="WEBHOOK",
        gateway_payment_id="pay_sc_1", credited_agent_id=None, confirmed_at=now,
    )
    conn.commit()

    rows = {r["agent_id"]: r for r in client.get("/api/leaderboard", headers=l2_headers).json()["rows"]}
    assert rows[str(ag1)]["confirmed_amount_paise"] == 200_000
    assert rows[str(ag2)]["confirmed_amount_paise"] == 0


def test_r13_ac3_o79_returns_confirmed_payments_and_penalties_with_audit_hashes(conn, admin, client):
    a = _setup_r13_lender(conn, admin, "r13-ac3")
    lender = a["lender"]
    alpha = a["branches"]["Alpha"]
    l1_north, l2_alpha = a["users"]["l1.north"][0], a["users"]["l2.alpha"][0]
    ag1 = _create_agent(conn, lender_id=lender, branch_id=alpha, email="ag1@r13c.example", name="Agent One (synthetic)")
    cases = _import_cases(
        conn,
        l1_north,
        [{"loan_account_no": "SYN-R13-E1", "phone": "+919822100201", "pincode": "411001", "state": "Maharashtra", "dpd": 25, "overdue_principal": 100_000}],
    )
    now = classification.effective_now(conn, lender)
    c1 = cases["SYN-R13-E1"]
    _insert_active_alloc(conn, lender_id=lender, case_row=c1, agent_id=ag1, confirmed_at=now - timedelta(days=8), actor_id=l2_alpha)
    from app.domain import case_state
    case_state.apply_confirmed_payment(
        conn, lender_id=lender, case_id=c1["id"], amount=50_000, source="WEBHOOK",
        gateway_payment_id="gw_ev_1", credited_agent_id=ag1, confirmed_at=now,
    )
    c1_fresh = conn.execute("SELECT * FROM collection_case WHERE id = %s", (c1["id"],)).fetchone()
    d = disputes_service.create(
        conn, _who(conn, l2_alpha), case_id=c1_fresh["id"], version=c1_fresh["version"],
        kind="AGENT_CONDUCT", note="Conduct check",
    )
    disputes_service.resolve(
        conn, _who(conn, l1_north), dispute_id=d["id"], outcome="RESOLVED_FOR_BORROWER", note="Upheld",
    )
    conn.commit()

    l2_headers = sign_in(client, a["users"]["l2.alpha"][1])
    ev = client.get(f"/api/leaderboard/agents/{ag1}/events", headers=l2_headers)
    assert ev.status_code == 200, ev.text
    body = ev.json()
    assert body["weights_version"] == 0
    assert len(body["payments"]) == 1
    assert len(body["penalties"]) == 1
    assert len(body["payments"][0]["audit_hash"]) == 64
    assert len(body["penalties"][0]["audit_hash"]) == 64


def test_r13_ac4_ac5_ac6_ties_agent_anonymity_and_under_five_cases_unranked(conn, admin, client):
    a = _setup_r13_lender(conn, admin, "r13-ac456")
    lender = a["lender"]
    alpha, bravo = a["branches"]["Alpha"], a["branches"]["Bravo"]
    l1_north, l2_alpha = a["users"]["l1.north"][0], a["users"]["l2.alpha"][0]
    l1_headers = sign_in(client, a["users"]["l1.north"][1])
    mid_month = classification.effective_today(conn, lender).replace(day=15)
    sim_target = datetime.combine(mid_month, time(10, 0), classification.IST)
    client.put("/api/demo/simulated-time", headers=l1_headers, json={"simulated_now": sim_target.isoformat()})
    now = classification.effective_now(conn, lender)

    # 3 agents in Alpha (ag1=100, ag2=100 tie, ag3=60), plus unranked ag4 (<5 cases), plus ag_bravo in Bravo.
    ag1 = _create_agent(conn, lender_id=lender, branch_id=alpha, email="ag1@r13d.example", name="Meera TieOne (synthetic)")
    ag2 = _create_agent(conn, lender_id=lender, branch_id=alpha, email="ag2@r13d.example", name="Kiran TieTwo (synthetic)")
    ag3 = _create_agent(conn, lender_id=lender, branch_id=alpha, email="ag3@r13d.example", name="Suresh Third (synthetic)")
    ag4 = _create_agent(conn, lender_id=lender, branch_id=alpha, email="ag4@r13d.example", name="Fresh Unranked (synthetic)")
    ag_bravo = _create_agent(conn, lender_id=lender, branch_id=bravo, email="agb@r13d.example", name="Bravo Peer (synthetic)")

    specs = []
    for idx in range(21):
        specs.append({
            "loan_account_no": f"SYN-R13-B{idx:02d}",
            "phone": f"+91982290{idx:04d}",
            "pincode": "411001",
            "state": "Maharashtra",
            "dpd": 20,
            "overdue_principal": 100_000,
        })
    cases = _import_cases(conn, l1_north, specs)
    keys = [f"SYN-R13-B{i:02d}" for i in range(21)]
    eight_days_ago = now - timedelta(days=8)

    from app.domain import case_state
    # ag1 & ag2: 5 cases each, all paid -> fair_score = 100.0 (tie for rank 1!)
    for i, ag in enumerate((ag1, ag2)):
        for k in keys[i * 5 : (i + 1) * 5]:
            _insert_active_alloc(conn, lender_id=lender, case_row=cases[k], agent_id=ag, confirmed_at=eight_days_ago, actor_id=l2_alpha)
            case_state.apply_confirmed_payment(
                conn, lender_id=lender, case_id=cases[k]["id"], amount=100_000, source="WEBHOOK",
                gateway_payment_id=f"gw_tie_{k}", credited_agent_id=ag, confirmed_at=now,
            )
    # ag3: 5 cases, 3 paid -> fair_score = 60.0 -> rank 3 ("3 of 3")
    for idx, k in enumerate(keys[10:15]):
        _insert_active_alloc(conn, lender_id=lender, case_row=cases[k], agent_id=ag3, confirmed_at=eight_days_ago, actor_id=l2_alpha)
        if idx < 3:
            case_state.apply_confirmed_payment(
                conn, lender_id=lender, case_id=cases[k]["id"], amount=100_000, source="WEBHOOK",
                gateway_payment_id=f"gw_third_{k}", credited_agent_id=ag3, confirmed_at=now,
            )
    # ag4: only 4 counted cases (>= 7d) + 1 fresh 2-day unpaid allocation -> unranked!
    for idx, k in enumerate(keys[15:19]):
        _insert_active_alloc(conn, lender_id=lender, case_row=cases[k], agent_id=ag4, confirmed_at=eight_days_ago, actor_id=l2_alpha)
        if idx == 0:
            case_state.apply_confirmed_payment(
                conn, lender_id=lender, case_id=cases[k]["id"], amount=100_000, source="WEBHOOK",
                gateway_payment_id=f"gw_unr_{k}", credited_agent_id=ag4, confirmed_at=now,
            )
    _insert_active_alloc(conn, lender_id=lender, case_row=cases[keys[19]], agent_id=ag4, confirmed_at=now - timedelta(days=2), actor_id=l2_alpha)
    _insert_active_alloc(conn, lender_id=lender, case_row=cases[keys[20]], agent_id=ag_bravo, confirmed_at=eight_days_ago, actor_id=l1_north)
    conn.commit()

    l2_headers = sign_in(client, a["users"]["l2.alpha"][1])
    max_seq_before = conn.execute("SELECT COALESCE(MAX(seq), 0) AS s FROM audit_event WHERE lender_id = %s", (lender,)).fetchone()["s"]

    board1 = client.get("/api/leaderboard", headers=l2_headers).json()
    board2 = client.get("/api/leaderboard", headers=l2_headers).json()
    # Read-only and deterministic (R13-AC4).
    assert board1 == board2
    max_seq_after = conn.execute("SELECT COALESCE(MAX(seq), 0) AS s FROM audit_event WHERE lender_id = %s", (lender,)).fetchone()["s"]
    assert max_seq_before == max_seq_after

    assert board1["total_ranked"] == 3
    by_id = {r["agent_id"]: r for r in board1["rows"]}
    assert by_id[str(ag1)]["rank"] == 1 and by_id[str(ag2)]["rank"] == 1
    assert by_id[str(ag3)]["rank"] == 3 and by_id[str(ag3)]["rank_label"] == "3 of 3"
    # Fewer than 5 cases -> unranked + required R13-BR6 columns present (R13-AC6).
    assert by_id[str(ag4)]["counted_cases"] == 4
    assert by_id[str(ag4)]["ranked"] is False and by_id[str(ag4)]["rank"] is None
    assert by_id[str(ag4)]["rank_label"] == "not ranked (fewer than 5 cases)"
    assert by_id[str(ag4)]["confirmed_amount_paise"] == 100_000
    assert "promise_kept_rate" in by_id[str(ag4)]
    assert "verified_visits" in by_id[str(ag4)]
    assert "contacts_per_case" in by_id[str(ag4)]

    # AGENT view M13: own rank ("3 of 3"), trend, spread, zero peer names or IDs (R13-AC5).
    ag3_headers = token_for(conn, ag3)
    ag3_res = client.get("/api/leaderboard", headers=ag3_headers)
    assert ag3_res.status_code == 200
    ag3_body = ag3_res.json()
    assert ag3_body["view"] == "AGENT"
    assert ag3_body["me"]["rank_label"] == "3 of 3"
    assert len(ag3_body["weekly_trend"]) >= 1
    assert len(ag3_body["score_spread"]) == 4
    dumped = json.dumps(ag3_body)
    for secret_peer in ("Meera", "Kiran", "Fresh", str(ag1), str(ag2), str(ag4)):
        assert secret_peer not in dumped
    assert client.get(f"/api/leaderboard/agents/{ag1}/events", headers=ag3_headers).status_code == 403
    assert client.get(f"/api/leaderboard/agents/{ag3}/events", headers=ag3_headers).status_code == 200

    # L1 North sees both Alpha & Bravo agents, never South; South branch filter -> 403.
    l1_board = client.get("/api/leaderboard", headers=l1_headers).json()
    l1_ids = {r["agent_id"] for r in l1_board["rows"]}
    assert {str(ag1), str(ag_bravo)}.issubset(l1_ids)
    assert client.get(f"/api/leaderboard?branch_id={a['branches']['Charlie']}", headers=l1_headers).status_code == 403
