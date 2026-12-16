"""R05 Agent Mobile App: sync pull worklist/detail payload, forbidden actions, and OUTCOME logging
(Test Plan §2–§3; R05-BR1 to R05-BR7, R02-BR5, R02-BR6, R04-BR4, R04-BR9, R11-BR5, R15-BR2, R16-BR1, R17-BR4, CR-01, CR-16, CR-17, CR-18, C2, R21-BR11).
"""
from datetime import datetime, timedelta
import uuid

import pytest

from app.domain import case_state, classification, pii, scoring, sync_service
from app.seed import seed_lender
from tests.conftest import PASSWORD, events, sign_in, token_for
from tests.test_r01 import csv_bytes, make_row, post_import
from tests.test_r04 import CENTROIDS, add_agent, put_pins, reassign, set_time
from tests.test_r07 import pull as sync_pull, push as sync_push, register as register_device, row as sync_row
from tests.test_r16 import RAW, make_case, raw_values_in


def _setup_agent_with_cases(conn, client, admin, slug="r05"):
    """Seed one lender, load PostGIS pin centroids, set IST window time, and return lender info + l1/l2 headers."""
    for pin, (lon, lat) in CENTROIDS.items():
        admin.execute(
            "INSERT INTO pincode (pincode, district, state, centroid) VALUES (%s, 'Pune', 'Maharashtra',"
            " ST_SetSRID(ST_MakePoint(%s, %s), 4326)::geography) ON CONFLICT DO NOTHING",
            (pin, lon, lat),
        )
    admin.commit()
    a = seed_lender(conn, slug, PASSWORD)
    conn.commit()
    l1 = sign_in(client, a["users"]["l1.north"][1])
    l2 = sign_in(client, a["users"]["l2.alpha"][1])
    assert put_pins(client, l1, a["branches"]["Alpha"], "pincode\n" + "\n".join(CENTROIDS) + "\n").status_code == 200
    set_time(client, l1, "11:00", "2026-12-14")
    return a, l1, l2


# R05-AC1 ------------------------------------------------------------------------------------------------


def test_r05_ac1_pull_returns_only_agents_active_cases_with_queue_order_and_distances(conn, client, admin, monkeypatch):
    """Pull contains only ACTIVE cases of the caller in one list (SMA + NPA), PostGIS distances, scores, rules, and agency info."""
    a, l1, l2 = _setup_agent_with_cases(conn, client, admin, "r05-ac1")

    agency_id = conn.execute(
        """INSERT INTO agency (lender_id, name, type, correspondence_address, engagement_start, purpose, changed_at)
           VALUES (%s, 'Apex Recovery (synthetic)', 'CORPORATE', 'Pune MG Road 10', DATE '2026-01-01', 'Field', now())
           RETURNING id""",
        (a["lender"],),
    ).fetchone()["id"]
    conn.commit()

    agent_one = add_agent(conn, a, "Agent One", home="411001", skills=("STANDARD", "SMA_0", "SMA_1", "SMA_2", "NPA"))
    agent_two = add_agent(conn, a, "Agent Two", home="411001", skills=("STANDARD", "SMA_0", "SMA_1", "SMA_2", "NPA"))
    conn.execute("UPDATE app_user SET phone = '+919800001111' WHERE id = %s", (agent_one,))
    conn.execute("UPDATE agent_profile SET agency_id = %s WHERE user_id = %s", (agency_id, agent_one))
    conn.commit()

    # Three field cases across different buckets (NPA, SMA_1, SMA_0) and pincodes (411001, 411002, 411003),
    # plus one case for Agent Two and one unassigned case that must stay invisible to Agent One.
    csv_rows = [
        make_row("LN-R05-HIGH", phone="+919800008101", pincode="411003", oldest_unpaid_due_date="2026-08-12",
                 bounce_count="3", missed_emis="3", overdue_principal="800000", overdue_interest="150000",
                 penal_charges="50000", penal_reason="Late fee (synthetic)"),
        make_row("LN-R05-MID1", phone="+919800008102", pincode="411002", oldest_unpaid_due_date="2026-10-26",
                 bounce_count="2", missed_emis="2", overdue_principal="400000", overdue_interest="50000", penal_charges="0"),
        make_row("LN-R05-LOW1", phone="+919800008103", pincode="411001", oldest_unpaid_due_date="2026-11-25",
                 bounce_count="0", missed_emis="1", overdue_principal="200000", overdue_interest="20000", penal_charges="0"),
        make_row("LN-R05-OTHR", phone="+919800008104", pincode="411002", oldest_unpaid_due_date="2026-09-06",
                 bounce_count="3", missed_emis="3", overdue_principal="900000", overdue_interest="0", penal_charges="0"),
        make_row("LN-R05-FREE", phone="+919800008105", pincode="411001", oldest_unpaid_due_date="2026-09-06",
                 bounce_count="3", missed_emis="3", overdue_principal="900000", overdue_interest="0", penal_charges="0"),
    ]
    r_imp = post_import(client, l1, csv_bytes(csv_rows))
    assert r_imp.status_code == 202, r_imp.text

    case_by_last4 = {
        row["last4"]: row["id"]
        for row in conn.execute(
            """SELECT l.loan_account_last4 AS last4, c.id FROM collection_case c
               JOIN loan_account l ON l.id = c.loan_account_id WHERE c.lender_id = %s""",
            (a["lender"],),
        ).fetchall()
    }
    # Force TRACK = FIELD on the lower-scored case so it can be allocated alongside NPA/SMA cases.
    conn.execute("UPDATE collection_case SET track = 'FIELD' WHERE lender_id = %s", (a["lender"],))
    conn.commit()

    for k in ("HIGH", "MID1", "LOW1"):
        assert reassign(client, l2, conn, case_by_last4[k], agent_one).status_code == 201
    assert reassign(client, l2, conn, case_by_last4["OTHR"], agent_two).status_code == 201

    # Register phone as Agent One (OTP helper reads app_user.phone).
    from app.domain import agent_auth_service
    monkeypatch.setattr(agent_auth_service.secrets, "randbelow", lambda _n: 123456)
    monkeypatch.setattr(agent_auth_service, "_send_otp", lambda _p, _o: None)
    assert client.post("/api/auth/device/otp", json={"phone": "+919800001111"}).status_code == 202
    reg = client.post("/api/auth/device/register", json={"phone": "+919800001111", "otp": "123456", "device_uid": "dev-r05-1"})
    assert reg.status_code == 201, reg.text
    headers = {"Authorization": "Bearer " + reg.json()["access_token"]}

    resp = sync_pull(client, headers)
    assert resp.status_code == 200, resp.text
    body = resp.json()
    assert sync_service.SCHEMA_VERSION >= 2
    assert "effective_now" in body and body["demo_mode"] is True

    changes = body["changes"]
    pulled_cases = {c["id"]: c for c in changes["cases"]["updated"]}
    expected_ids = {str(case_by_last4[k]) for k in ("HIGH", "MID1", "LOW1")}
    assert set(pulled_cases) == expected_ids

    # Matches W03 queue ordering when sorted by (latest_score_value DESC, dpd DESC, overdue_amount DESC, id DESC).
    w03_order = [
        item["id"] for item in client.get("/api/cases", headers=l2).json()["items"] if item["id"] in expected_ids
    ]
    phone_queue_order = [
        c["id"]
        for c in sorted(
            pulled_cases.values(),
            key=lambda c: (-(c["latest_score_value"] or -1), -c["dpd"], -c["overdue_amount"], c["id"]),
        )
    ]
    # Note: id DESC tie-breaker on exact ties; verify expected strictly distinct scores order cleanly.
    assert phone_queue_order == w03_order == [str(case_by_last4["HIGH"]), str(case_by_last4["MID1"]), str(case_by_last4["LOW1"])]

    # Distances computed from 411001 via PostGIS: 411001 = 0 km, 411002 ~ 5.0 km, 411003 ~ 30.9 km.
    assert pulled_cases[str(case_by_last4["LOW1"])]["distance_km"] == 0.0
    assert 4.0 <= pulled_cases[str(case_by_last4["MID1"])]["distance_km"] <= 6.0
    assert 29.0 <= pulled_cases[str(case_by_last4["HIGH"])]["distance_km"] <= 33.0
    assert pulled_cases[str(case_by_last4["HIGH"])]["default_flag"] is True

    # Scores, loans (with penal_reason), allocations (with visitable_from), rules, portfolios, and profile are all pulled.
    scores = {s["case_id"]: s for s in changes["scores"]["updated"]}
    assert set(scores) == expected_ids
    high_score = scores[str(case_by_last4["HIGH"])]
    assert high_score["band"] == "HIGH" and high_score["source"] == "RULES" and high_score["model_version"] == 1
    assert 1 <= len(high_score["reasons"]) <= 3

    loans = {la["case_id"]: la for la in changes["loan_accounts"]["updated"]}
    assert loans[str(case_by_last4["HIGH"])]["penal_charges"] == 50000
    assert loans[str(case_by_last4["HIGH"])]["penal_reason"] == "Late fee (synthetic)"
    assert loans[str(case_by_last4["HIGH"])]["loan_account_no"] == "XXXXHIGH"

    allocs = {al["case_id"]: al for al in changes["allocations"]["updated"]}
    assert all(al["visitable_from"] is not None for al in allocs.values())

    assert len(changes["portfolios"]["updated"]) >= 1
    rule_kinds = {pr["kind"] for pr in changes["portfolio_rules"]["updated"]}
    assert "CONTACT_WINDOW" in rule_kinds

    [profile] = changes["agent_profile"]["updated"]
    assert profile["agent_name"] == "Agent One (synthetic)"
    assert profile["agency_name"] == "Apex Recovery (synthetic)"
    assert profile["lender_name"] and profile["gro_name"] and profile["gro_phone"] and profile["gro_email"]
    assert "+919800001111" not in resp.text  # agent's own phone still never leaked on pull


# R05-AC2 & R05-AC3 -------------------------------------------------------------------------------------


def test_r05_ac2_pull_masks_phone_and_restricts_mgr_fields(conn, client, monkeypatch):
    """R05-AC2: Worklist/pull carries R05-BR2 fields, restricts mgr-only columns, and has NO raw phone anywhere."""
    a = seed_lender(conn, "r05-ac2", PASSWORD)
    made = make_case(conn, a["lender"], a["branches"]["Alpha"])
    case_id = made["case"]["id"]
    borrower_id = made["borrower"]["id"]

    conn.execute("UPDATE loan_account SET penal_charges = 50000, penal_reason = 'Late payment charge (synthetic)' WHERE id = %s",
                 (made["loan"]["id"],))
    scoring.score_case(conn, lender_id=a["lender"], case_id=case_id, trigger="INTAKE")
    agent = add_agent(conn, a, "Meera Agent", skills=("STANDARD", "SMA_0", "SMA_1", "SMA_2", "NPA"))
    other_agent = add_agent(conn, a, "Other Agent", skills=("STANDARD", "SMA_0", "SMA_1", "SMA_2", "NPA"))
    conn.execute(
        """INSERT INTO allocation (lender_id, case_id, agent_id, method, state, eligibility, reason, created_at, created_by,
               confirmed_by, confirmed_at, notice_channel, visitable_from)
           VALUES (%s, %s, %s, 'MANUAL', 'ACTIVE', '{}', 'synthetic', now(), %s, %s, now(), 'SMS', now() - interval '1 day')""",
        (a["lender"], case_id, agent, agent, agent),
    )
    conn.execute(
        """INSERT INTO contact_attempt (lender_id, case_id, borrower_id, kind, channel, template_key, language,
               status, guard_result, rendered_text, sent_at, created_at)
           VALUES (%s, %s, %s, 'NUDGE', 'SMS', 'REMINDER', 'en', 'SIMULATED', 'ALLOW', %s, now(), now())""",
        (a["lender"], case_id, borrower_id, f"Call {RAW['phone']} secret {RAW['email']}"),
    )
    conn.execute(
        """INSERT INTO promise_to_pay (lender_id, case_id, amount, due_date, deadline_at, borrower_words, state, created_by)
           VALUES (%s, %s, 100000, CURRENT_DATE + 3, now() + interval '4 days', 'Other agent words', 'CREATED', %s)""",
        (a["lender"], case_id, other_agent),
    )
    conn.commit()

    headers = register_device(client, monkeypatch, "dev-r05-ac2")
    r = sync_pull(client, headers)
    assert r.status_code == 200, r.text
    assert set(raw_values_in(r.text)) <= {"address"}
    for forbidden_secret in (RAW["phone"], RAW["phone"][3:], RAW["email"], RAW["loan_account_no"]):
        assert forbidden_secret not in r.text

    changes = r.json()["changes"]
    [b_view] = changes["borrowers"]["updated"]
    assert "phone" not in b_view and b_view["address"] == RAW["address"]
    assert "legal_hold" not in changes["cases"]["updated"][0]
    assert "trigger" not in changes["scores"]["updated"][0]
    [attempt] = changes["contact_attempts"]["updated"]
    assert "rendered_text" not in attempt
    [ptp] = changes["promises"]["updated"]
    assert ptp["borrower_words"] is None and "replaced_by_id" not in ptp

    # Previous schema version must return 410 CURSOR_EXPIRED (R07-BR7).
    old_schema = sync_pull(client, headers, schema_version=1)
    assert (old_schema.status_code, old_schema.json()["code"]) == (410, "CURSOR_EXPIRED")

    # Every agent-accessible HTTP route is also free of raw borrower PII.
    agent_web = token_for(conn, agent)
    for method, path in (("GET", "/api/me"), ("GET", "/api/insights/executive"), ("GET", "/api/demo/status")):
        res = client.request(method, path, headers=agent_web)
        assert raw_values_in(res.text) == []


def test_r05_ac3_pull_carries_split_amounts_three_reasons_tn_sentiment_and_reassignment_timeline(conn, client, monkeypatch):
    """R05-AC3: Pull has principal/interest/penal split, 3 score reasons, language, TN state, sentiment, and full timeline incl. reassignments."""
    a = seed_lender(conn, "r05-ac3", PASSWORD)
    made = make_case(conn, a["lender"], a["branches"]["Alpha"])
    case_id = made["case"]["id"]
    borrower_id = made["borrower"]["id"]

    conn.execute(
        "UPDATE borrower SET state = 'Tamil Nadu', preferred_language = 'hi', sentiment_band = 'NEGATIVE', sentiment_score = -0.6 WHERE id = %s",
        (borrower_id,),
    )
    conn.execute(
        "UPDATE loan_account SET penal_charges = 50000, penal_reason = 'Late payment charge (synthetic)', bounce_count = 3, missed_emis = 3 WHERE id = %s",
        (made["loan"]["id"],),
    )
    conn.execute("UPDATE collection_case SET dpd = 74, overdue_amount = 1550000, status = 'IN_PROGRESS' WHERE id = %s", (case_id,))
    score_row = scoring.score_case(conn, lender_id=a["lender"], case_id=case_id, trigger="INTAKE")
    assert len(score_row["reasons"]) == 3

    agent = add_agent(conn, a, "Meera Agent", skills=("STANDARD", "SMA_0", "SMA_1", "SMA_2", "NPA"))
    other_agent = add_agent(conn, a, "Prev Agent", skills=("STANDARD", "SMA_0", "SMA_1", "SMA_2", "NPA"))
    # Prior reassigned allocation plus active allocation for current agent (`R05-BR4` timeline includes reassignments).
    conn.execute(
        """INSERT INTO allocation (lender_id, case_id, agent_id, method, state, eligibility, reason, created_at, created_by,
               confirmed_by, confirmed_at, notice_channel, ended_at, end_reason)
           VALUES (%s, %s, %s, 'MANUAL', 'ENDED', '{}', 'old', now() - interval '3 days', %s, %s, now() - interval '3 days', 'SMS',
                   now() - interval '2 days', 'REASSIGNED')""",
        (a["lender"], case_id, other_agent, other_agent, other_agent),
    )
    conn.execute(
        """INSERT INTO allocation (lender_id, case_id, agent_id, method, state, eligibility, reason, created_at, created_by,
               confirmed_by, confirmed_at, notice_channel, visitable_from)
           VALUES (%s, %s, %s, 'MANUAL', 'ACTIVE', '{}', 'synthetic', now(), %s, %s, now(), 'SMS', now() - interval '1 day')""",
        (a["lender"], case_id, agent, agent, agent),
    )
    conn.execute(
        """INSERT INTO contact_outcome (lender_id, case_id, agent_id, contact_attempt_id, who_reached, result, note, received_at)
           VALUES (%s, %s, %s, %s, 'BORROWER', 'HARDSHIP', 'Other agent private note', now() - interval '2 hours')""",
        (a["lender"], case_id, other_agent, uuid.uuid4()),
    )
    conn.execute(
        """INSERT INTO contact_outcome (lender_id, case_id, agent_id, visit_id, who_reached, result, note, received_at)
           VALUES (%s, %s, %s, %s, 'BORROWER', 'HARDSHIP', 'Own outcome note', now() - interval '1 hour')""",
        (a["lender"], case_id, agent, uuid.uuid4()),
    )
    conn.commit()

    headers = register_device(client, monkeypatch, "dev-r05-ac3")
    r = sync_pull(client, headers)
    assert r.status_code == 200, r.text
    changes = r.json()["changes"]

    [b_view] = changes["borrowers"]["updated"]
    assert (b_view["state"], b_view["preferred_language"], b_view["sentiment_band"]) == ("Tamil Nadu", "hi", "NEGATIVE")

    [loan_view] = changes["loan_accounts"]["updated"]
    assert (loan_view["overdue_principal"], loan_view["overdue_interest"], loan_view["penal_charges"]) == (900000, 100000, 50000)
    assert loan_view["penal_reason"] == "Late payment charge (synthetic)"
    assert loan_view["loan_account_no"] == "XXXX4821"

    [score_pulled] = changes["scores"]["updated"]
    assert len(score_pulled["reasons"]) == 3

    allocs = changes["allocations"]["updated"]
    assert any(al["state"] == "ENDED" and al["end_reason"] == "REASSIGNED" and "agent_id" not in al for al in allocs)
    assert any(al["state"] == "ACTIVE" and al["is_mine"] is True and al["visitable_from"] is not None for al in allocs)

    outcomes = {o["who_reached"] + (o["note"] or "NONE"): o for o in changes["contact_outcomes"]["updated"]}
    assert "BORROWEROwn outcome note" in outcomes
    assert "BORROWEROther agent private note" not in outcomes
    assert all("device_time" not in o and "gps_time" not in o for o in outcomes.values())


# R05-AC4 ------------------------------------------------------------------------------------------------


def test_r05_ac4_forbidden_agent_actions_are_refused_by_server(conn, client, monkeypatch):
    """Every R05-BR6 forbidden action is refused with 403 FORBIDDEN (web) or REJECTED_* (sync push)."""
    a = seed_lender(conn, "r05-ac4", PASSWORD)
    made = make_case(conn, a["lender"], a["branches"]["Alpha"])
    case_id = made["case"]["id"]
    portfolio_id = made["case"]["portfolio_id"]
    agent = add_agent(conn, a, "Blocked Agent")
    other = add_agent(conn, a, "Other Agent")
    conn.execute(
        """INSERT INTO allocation (lender_id, case_id, agent_id, method, state, eligibility, reason, created_at, created_by,
               confirmed_by, confirmed_at, notice_channel)
           VALUES (%s, %s, %s, 'MANUAL', 'ACTIVE', '{}', 'synthetic', now(), %s, %s, now(), 'SMS')""",
        (a["lender"], case_id, agent, agent, agent),
    )
    conn.commit()

    agent_web = token_for(conn, agent)
    device_headers = register_device(client, monkeypatch, "dev-r05-ac4")

    forbidden_calls = [
        ("GET", "/api/cases", None),
        ("GET", f"/api/cases/{case_id}", None),
        ("GET", f"/api/cases/{case_id}/events", None),
        ("POST", f"/api/cases/{case_id}/close", {"version": 1, "close_reason": "SETTLED", "reason": "agent try"}),
        ("POST", f"/api/cases/{case_id}/track-override", {"version": 1, "track": "DIGITAL", "reason_code": "HARDSHIP"}),
        ("POST", f"/api/cases/{case_id}/track-override/clear", {"version": 1}),
        ("POST", f"/api/cases/{case_id}/unmask", {"field": "PHONE", "reason": "agent try"}),
        ("POST", f"/api/cases/{case_id}/nudges", {"template_key": "REMINDER"}),
        ("POST", "/api/allocations/run", {"branch_id": str(a["branches"]["Alpha"])}),
        ("POST", "/api/allocations/reassign", {
            "case_id": str(case_id), "version": 1, "agent_id": str(other), "reason": "x", "notice_channel": "SMS"
        }),
        ("POST", "/api/allocations/confirm", {"items": []}),
        ("POST", "/api/allocations/discard", {"items": []}),
        ("GET", "/api/agents", None),
        ("PATCH", f"/api/agents/{agent}", {"capacity": 99}),
        ("PUT", f"/api/portfolios/{portfolio_id}/rules/CONTACT_WINDOW", {"params": {"start": "08:00", "end": "20:00"}}),
        ("PUT", "/api/demo/simulated-time", {"simulated_now": None}),
        ("GET", "/api/audit-events", None),
        ("POST", "/api/users", {"role": "L2", "name": "x"}),
    ]
    for method, path, payload in forbidden_calls:
        for hdr in (agent_web, device_headers):
            res = client.request(method, path, headers=hdr, json=payload)
            assert (res.status_code, res.json()["code"]) == (403, "FORBIDDEN"), (method, path, res.text)

    # Extra server-owned case fields inside sync push payload are refused with REJECTED_INVALID.
    bad_payload = sync_row(case_id, "OUTCOME", {
        "visit_id": str(uuid.uuid4()), "who_reached": "NO_ANSWER", "status": "PAID", "overdue_amount": 0,
    })
    assert sync_push(client, device_headers, [bad_payload])[0][0] == "REJECTED_INVALID"

    # Open AGENT_CONDUCT dispute blocks contact outcomes from this agent (R11-BR7).
    assert sync_push(client, device_headers, [sync_row(case_id, "DISPUTE", {"type": "AGENT_CONDUCT"})])[0][0] == "APPLIED"
    blocked_conduct = sync_row(case_id, "OUTCOME", {"contact_attempt_id": str(uuid.uuid4()), "who_reached": "BORROWER", "result": "REFUSED"})
    conduct_res, conduct_reason = sync_push(client, device_headers, [blocked_conduct])[0]
    assert conduct_res == "REJECTED_INVALID" and "R11-BR7" in conduct_reason

    # Once reassigned (ENDED), phone push of OUTCOME gets REJECTED_REASSIGNED and stores nothing.
    conn.execute(
        "UPDATE allocation SET state = 'ENDED', ended_at = now(), end_reason = 'REASSIGNED' WHERE case_id = %s",
        (case_id,),
    )
    conn.commit()
    after_reassign = sync_row(case_id, "OUTCOME", {"visit_id": str(uuid.uuid4()), "who_reached": "NO_ANSWER"})
    assert sync_push(client, device_headers, [after_reassign])[0][0] == "REJECTED_REASSIGNED"
    assert conn.execute("SELECT count(*) AS n FROM contact_outcome WHERE case_id = %s", (case_id,)).fetchone()["n"] == 0


# R05-AC5 ------------------------------------------------------------------------------------------------


def test_r05_ac5_outcome_validation_compliance_window_and_side_effects(conn, client, admin, monkeypatch):
    """Only R05-BR7 codes accepted; callback inside window; HARDSHIP needs note; C2/task/score/audit without PII."""
    a, l1, l2 = _setup_agent_with_cases(conn, client, admin, "r05-ac5")
    r_imp = post_import(client, l1, csv_bytes([
        make_row("LN-R05-PL01", portfolio_code="PL", phone="+919800008201", pincode="411001",
                 oldest_unpaid_due_date="2026-09-26"),
        make_row("LN-R05-MFI1", portfolio_code="MFI", phone="+919800008202", pincode="411001",
                 oldest_unpaid_due_date="2026-10-26"),
    ]))
    assert r_imp.status_code == 202, r_imp.text
    rows = {
        row["last4"]: row["id"]
        for row in conn.execute(
            """SELECT l.loan_account_last4 AS last4, c.id FROM collection_case c
               JOIN loan_account l ON l.id = c.loan_account_id WHERE c.lender_id = %s""",
            (a["lender"],),
        ).fetchall()
    }
    pl_case, mfi_case = rows["PL01"], rows["MFI1"]
    conn.execute("UPDATE collection_case SET track = 'FIELD' WHERE lender_id = %s", (a["lender"],))
    conn.commit()

    agent = add_agent(conn, a, "Outcome Agent", skills=("STANDARD", "SMA_0", "SMA_1", "SMA_2", "NPA"))
    assert reassign(client, l2, conn, pl_case, agent).status_code == 201
    assert reassign(client, l2, conn, mfi_case, agent).status_code == 201

    headers = register_device(client, monkeypatch, "dev-r05-ac5")

    # Seed open follow-up task + open reminder on pl_case so outcome completes them (R11-BR5).
    p_id = uuid.uuid4()
    conn.execute(
        """INSERT INTO promise_to_pay (id, lender_id, case_id, amount, due_date, deadline_at, state, created_by, judged_at)
           VALUES (%s, %s, %s, 100000, DATE '2026-12-10', TIMESTAMPTZ '2026-12-11T23:59:00+05:30', 'BROKEN', %s, now())""",
        (p_id, a["lender"], pl_case, agent),
    )
    conn.execute(
        """INSERT INTO agent_task (lender_id, case_id, agent_id, kind, promise_id, due_at, state)
           VALUES (%s, %s, %s, 'FOLLOW_UP_CALL', %s, now() + interval '1 day', 'OPEN')""",
        (a["lender"], pl_case, agent, p_id),
    )
    conn.execute(
        """INSERT INTO agent_task (lender_id, case_id, agent_id, kind, due_at, state)
           VALUES (%s, %s, %s, 'CALL_REMINDER', now() + interval '4 hours', 'OPEN')""",
        (a["lender"], pl_case, agent),
    )
    conn.commit()

    # Invalid outcomes rejected without inserting rows:
    invalid_payloads = [
        {"who_reached": "NO_ANSWER"},  # missing contact_attempt_id / visit_id
        {"visit_id": str(uuid.uuid4()), "contact_attempt_id": str(uuid.uuid4()), "who_reached": "NO_ANSWER"},  # both set
        {"visit_id": str(uuid.uuid4()), "who_reached": "UNKNOWN_WHO"},  # bad who_reached
        {"visit_id": str(uuid.uuid4()), "who_reached": "OTHER_PERSON", "result": "PROMISED"},  # result only for borrower/guarantor
        {"contact_attempt_id": str(uuid.uuid4()), "who_reached": "NO_ANSWER", "result": "REFUSED"},
        {"contact_attempt_id": str(uuid.uuid4()), "who_reached": "BORROWER"},  # borrower reached needs result
        {"contact_attempt_id": str(uuid.uuid4()), "who_reached": "BORROWER", "result": "BAD_RES"},
        {"contact_attempt_id": str(uuid.uuid4()), "who_reached": "BORROWER", "result": "HARDSHIP"},  # missing note
        {"contact_attempt_id": str(uuid.uuid4()), "who_reached": "BORROWER", "result": "HARDSHIP", "note": "   "},
        {"contact_attempt_id": str(uuid.uuid4()), "who_reached": "BORROWER", "result": "CALLBACK"},  # missing callback_at
        {"contact_attempt_id": str(uuid.uuid4()), "who_reached": "BORROWER", "result": "CALLBACK",
         "callback_at": "2026-12-15T20:00:00+05:30"},  # outside PL window 08:00-19:00 IST
        {"contact_attempt_id": str(uuid.uuid4()), "who_reached": "BORROWER", "result": "REFUSED",
         "callback_at": "2026-12-15T10:00:00+05:30"},  # callback_at not allowed unless CALLBACK
    ]
    res_invalid = sync_push(client, headers, [sync_row(pl_case, "OUTCOME", p) for p in invalid_payloads])
    assert all(res == "REJECTED_INVALID" and bool(reason) for res, reason in res_invalid)
    # MFI window is 09:00-18:00 IST: 18:30 IST is outside MFI window even though it fits PL!
    mfi_out = sync_row(mfi_case, "OUTCOME", {
        "contact_attempt_id": str(uuid.uuid4()), "who_reached": "BORROWER", "result": "CALLBACK",
        "callback_at": "2026-12-15T18:30:00+05:30",
    })
    assert sync_push(client, headers, [mfi_out])[0][0] == "REJECTED_INVALID"
    assert conn.execute("SELECT count(*) AS n FROM contact_outcome").fetchone()["n"] == 0

    # Call with OTHER_PERSON leaves OPEN status OPEN (not an answered call), while completing open agent_tasks (State Machines §3).
    other_person = sync_row(pl_case, "OUTCOME", {"contact_attempt_id": str(uuid.uuid4()), "who_reached": "OTHER_PERSON"})
    assert sync_push(client, headers, [other_person])[0][0] == "APPLIED"
    assert conn.execute("SELECT status FROM collection_case WHERE id = %s", (pl_case,)).fetchone()["status"] == "OPEN"
    tasks = conn.execute("SELECT state, done_by_outcome_id FROM agent_task WHERE case_id = %s", (pl_case,)).fetchall()
    other_id = uuid.UUID(other_person["client_uuid"])
    assert len(tasks) == 2 and all(t["state"] == "DONE" and t["done_by_outcome_id"] == other_id for t in tasks)

    # A visit outcome (even NOBODY_HOME) counts as a visit logged and transitions OPEN -> IN_PROGRESS via FIRST_CONTACT (State Machines §1 C2).
    mfi_visit_open = sync_row(mfi_case, "OUTCOME", {"visit_id": str(uuid.uuid4()), "who_reached": "NOBODY_HOME"})
    assert sync_push(client, headers, [mfi_visit_open])[0][0] == "APPLIED"
    assert conn.execute("SELECT status FROM collection_case WHERE id = %s", (mfi_case,)).fetchone()["status"] == "IN_PROGRESS"

    scores_before = conn.execute("SELECT count(*) AS n FROM score WHERE case_id = %s", (pl_case,)).fetchone()["n"]

    # Valid answered outcome with HARDSHIP note -> OPEN -> IN_PROGRESS, score updated, audit/outbox clean of note!
    hardship_id = uuid.uuid4()
    hardship = sync_row(pl_case, "OUTCOME", {
        "contact_attempt_id": str(uuid.uuid4()),
        "who_reached": "BORROWER",
        "result": "HARDSHIP",
        "note": "Hospital bill for Ravi Kumar Sharma",
    }, key=hardship_id)
    assert sync_push(client, headers, [hardship])[0] == ("APPLIED", None)

    assert conn.execute("SELECT status FROM collection_case WHERE id = %s", (pl_case,)).fetchone()["status"] == "IN_PROGRESS"

    scores_after = conn.execute(
        "SELECT trigger FROM score WHERE case_id = %s ORDER BY computed_at DESC, created_at DESC", (pl_case,)
    ).fetchall()
    assert len(scores_after) == scores_before + 1 and scores_after[0]["trigger"] == "CONTACT_OUTCOME"

    audit_row = conn.execute(
        "SELECT * FROM audit_event WHERE entity = 'contact_outcome' AND entity_id = %s", (hardship_id,)
    ).fetchone()
    assert audit_row["action"] == "OUTCOME_LOGGED"
    assert audit_row["device_id"] is not None and audit_row["device_time"] is not None
    assert "Hospital bill" not in str(audit_row["payload"])

    outbox_row = conn.execute(
        "SELECT type, payload FROM event_outbox WHERE entity = 'contact_outcome' AND entity_id = %s", (hardship_id,)
    ).fetchone()
    assert outbox_row["type"] == "outcome.logged" and "Hospital bill" not in str(outbox_row["payload"])
    assert conn.execute("SELECT count(*) AS n FROM event_outbox WHERE case_id = %s AND type = 'task.done'", (pl_case,)).fetchone()["n"] == 2

    # Valid unreached codes + all 7 results + paired PROMISED->PROMISE / DISPUTE->DISPUTE apply cleanly.
    valid_batch = [
        sync_row(pl_case, "OUTCOME", {"contact_attempt_id": str(uuid.uuid4()), "who_reached": "NO_ANSWER"}),
        sync_row(pl_case, "OUTCOME", {"contact_attempt_id": str(uuid.uuid4()), "who_reached": "UNREACHABLE"}),
        sync_row(pl_case, "OUTCOME", {"contact_attempt_id": str(uuid.uuid4()), "who_reached": "WRONG_NUMBER"}),
        sync_row(pl_case, "OUTCOME", {"visit_id": str(uuid.uuid4()), "who_reached": "NOBODY_HOME"}),
        sync_row(pl_case, "OUTCOME", {"visit_id": str(uuid.uuid4()), "who_reached": "ADDRESS_NOT_FOUND"}),
        sync_row(pl_case, "OUTCOME", {"visit_id": str(uuid.uuid4()), "who_reached": "SHIFTED"}),
        sync_row(pl_case, "OUTCOME", {
            "contact_attempt_id": str(uuid.uuid4()), "who_reached": "GUARANTOR", "result": "CALLBACK",
            "callback_at": "2026-12-15T10:30:00+05:30",
        }),
        sync_row(pl_case, "OUTCOME", {"visit_id": str(uuid.uuid4()), "who_reached": "BORROWER", "result": "PAID_NOW"}),
        sync_row(pl_case, "OUTCOME", {"contact_attempt_id": str(uuid.uuid4()), "who_reached": "BORROWER", "result": "REFUSED"}),
        sync_row(pl_case, "OUTCOME", {"visit_id": str(uuid.uuid4()), "who_reached": "BORROWER", "result": "PROMISED"}),
        sync_row(pl_case, "PROMISE", {
            "amount": 50000,
            "due_date": (classification.effective_today(conn, a["lender"]) + timedelta(days=2)).isoformat(),
        }),
        sync_row(pl_case, "OUTCOME", {"visit_id": str(uuid.uuid4()), "who_reached": "BORROWER", "result": "CLAIMS_PAID"}),
        sync_row(pl_case, "DISPUTE", {"type": "PAID_CLAIM", "note": "Paid at branch"}),
        sync_row(pl_case, "OUTCOME", {"visit_id": str(uuid.uuid4()), "who_reached": "BORROWER", "result": "DISPUTE"}),
        sync_row(pl_case, "DISPUTE", {"type": "AMOUNT_WRONG", "note": "Penal dispute"}),
    ]
    assert sync_push(client, headers, valid_batch) == [("APPLIED", None)] * len(valid_batch)

    # R21-BR11: outcome arriving after case becomes PAID goes to timeline without altering terminal status.
    case_state.transition_case(
        conn, lender_id=a["lender"], case_id=mfi_case, to_status="PAID", cause="PAYMENT_CONFIRMED",
        actor_id=case_state.SYSTEM_ACTOR_ID, actor_role="SYSTEM",
    )
    conn.commit()
    late_outcome = sync_row(mfi_case, "OUTCOME", {"visit_id": str(uuid.uuid4()), "who_reached": "BORROWER", "result": "REFUSED"})
    assert sync_push(client, headers, [late_outcome])[0] == ("APPLIED", None)
    assert conn.execute("SELECT status FROM collection_case WHERE id = %s", (mfi_case,)).fetchone()["status"] == "PAID"
    assert conn.execute("SELECT count(*) AS n FROM contact_outcome WHERE case_id = %s", (mfi_case,)).fetchone()["n"] == 2
