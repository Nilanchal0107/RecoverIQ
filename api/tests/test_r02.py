"""R02 Risk Scoring and Ranked Queue: AC1 to AC6 (Test Plan §2)."""

from datetime import UTC, date, datetime, timedelta
import re

from app.domain import case_state, classification, scoring
from app.seed import seed_lender
from tests.conftest import PASSWORD, sign_in
from tests.test_r01 import AS_OF, csv_bytes, make_row, post_import

PLACE_WORDS = ("pune", "maharashtra", "411001", "411002", "mumbai", "delhi", "nashik", "india")


def _case_by_last4(conn, lender_id, last4: str) -> dict:
    return conn.execute(
        """
        SELECT c.* FROM collection_case c
        JOIN loan_account l ON l.id = c.loan_account_id
        WHERE c.lender_id = %s AND l.loan_account_last4 = %s
        """,
        (lender_id, last4),
    ).fetchone()


def test_r02_ac1_every_open_case_has_score_band_and_1_to_3_placeless_reasons(conn, client):
    lender = seed_lender(conn, "r02-ac1", PASSWORD)
    conn.commit()
    l1 = sign_in(client, lender["users"]["l1.north"][1])

    # Worked example from Business Rules Catalogue §2.4 (DPD 67, 3 bounces, 2 missed, 1 broken, no answer)
    # plus a Medium case and a Low case.
    imported = post_import(
        client,
        l1,
        csv_bytes([
            make_row(
                "LN-R02-HIGH",
                phone="+919800001001",
                oldest_unpaid_due_date="2026-10-05",  # DPD 67 on 2026-12-10
                bounce_count="3",
                missed_emis="2",
                overdue_principal="500000",
                overdue_interest="50000",
                city="Pune",
                pincode="411001",
                state="Maharashtra",
            ),
            make_row(
                "LN-R02-MED1",
                phone="+919800001002",
                oldest_unpaid_due_date="2026-11-05",  # DPD 36 -> 20
                bounce_count="2",  # 10
                missed_emis="1",  # 5
                overdue_principal="200000",
                overdue_interest="10000",
            ),
            make_row(
                "LN-R02-LOW1",
                phone="+919800001003",
                oldest_unpaid_due_date="2026-12-01",  # DPD 10 -> 10
                bounce_count="0",
                missed_emis="1",  # 5
                overdue_principal="100000",
                overdue_interest="0",
            ),
        ]),
    )
    assert imported.status_code == 202, imported.text

    # Add 1 broken promise in last 90d on LN-R02-HIGH -> +10 -> 30+15+10+10+10 = 75 (HIGH).
    high_case = _case_by_last4(conn, lender["lender"], "HIGH")
    now = classification.effective_now(conn, lender["lender"])
    conn.execute(
        """
        INSERT INTO promise_to_pay (lender_id, case_id, amount, due_date, deadline_at, state, created_by, judged_at)
        VALUES (%s, %s, 500000, %s, %s, 'BROKEN', %s, %s)
        """,
        (lender["lender"], high_case["id"], date(2026, 12, 12), now - timedelta(days=1),
         lender["users"]["l2.alpha"][0], now - timedelta(days=1)),
    )
    scoring.score_case(conn, lender_id=lender["lender"], case_id=high_case["id"], trigger="PROMISE_BROKEN")
    conn.commit()

    queue = client.get("/api/cases", headers=l1)
    assert queue.status_code == 200, queue.text
    items = queue.json()["items"]
    assert len(items) == 3

    by_last4 = {item["loan_account_last4"]: item for item in items}
    assert by_last4["HIGH"]["score"]["value"] == 75
    assert by_last4["HIGH"]["score"]["band"] == "HIGH"
    assert by_last4["HIGH"]["score"]["source"] == "RULES"
    assert by_last4["HIGH"]["score"]["first_reason"] == "67 days overdue"

    assert by_last4["MED1"]["score"]["value"] == 45  # 20 + 10 + 5 + 0 + 10
    assert by_last4["MED1"]["score"]["band"] == "MEDIUM"

    assert by_last4["LOW1"]["score"]["value"] == 25  # 10 + 0 + 5 + 0 + 10
    assert by_last4["LOW1"]["score"]["band"] == "LOW"

    for item in items:
        s = item["score"]
        assert isinstance(s["value"], int) and 0 <= s["value"] <= 100
        assert s["band"] in ("HIGH", "MEDIUM", "LOW")
        assert s["first_reason"]
        assert re.search(r"\d", s["first_reason"])
        detail = client.get(f"/api/cases/{item['id']}", headers=l1)
        assert detail.status_code == 200, detail.text
        reasons = detail.json()["score"]["reasons"]
        assert 1 <= len(reasons) <= 3
        for r in reasons:
            assert re.search(r"\d", r["text"]), r
            lower = r["text"].lower()
            assert not any(place in lower for place in PLACE_WORDS), r

    high_detail = client.get(f"/api/cases/{high_case['id']}", headers=l1).json()
    assert [r["text"] for r in high_detail["score"]["reasons"]] == [
        "67 days overdue",
        "3 EMIs bounced in the last 6 months",
        "2 EMIs missed",
    ]


def test_r02_ac2_location_and_identity_changes_do_not_change_score(conn, client):
    lender = seed_lender(conn, "r02-ac2", PASSWORD)
    conn.commit()
    l1 = sign_in(client, lender["users"]["l1.north"][1])

    base_row = make_row(
        "LN-R02-BIAS",
        phone="+919800001101",
        borrower_name="Asha Kulkarni",
        pincode="411001",
        city="Pune",
        state="Maharashtra",
        preferred_language="en",
        oldest_unpaid_due_date="2026-10-15",
        bounce_count="2",
        missed_emis="2",
    )
    assert post_import(client, l1, csv_bytes([base_row])).status_code == 202
    case = _case_by_last4(conn, lender["lender"], "BIAS")
    baseline = client.get(f"/api/cases/{case['id']}", headers=l1).json()["score"]

    # Change pin code, city, state, name, and language one at a time via re-import.
    mutations = [
        {"pincode": "400001"},
        {"city": "Mumbai"},
        {"state": "Tamil Nadu"},
        {"borrower_name": "Zoya Khan"},
        {"preferred_language": "mr"},
    ]
    current_row = dict(base_row)
    for patch in mutations:
        current_row.update(patch)
        r = post_import(client, l1, csv_bytes([current_row]))
        assert r.status_code == 202, r.text
        after = client.get(f"/api/cases/{case['id']}", headers=l1).json()["score"]
        assert (after["value"], after["band"], after["reasons"]) == (
            baseline["value"],
            baseline["band"],
            baseline["reasons"],
        ), patch


def test_r02_ac3_queue_ordered_by_score_dpd_overdue_and_excludes_paid_closed(conn, client):
    lender = seed_lender(conn, "r02-ac3", PASSWORD)
    conn.commit()
    l1 = sign_in(client, lender["users"]["l1.north"][1])
    l2_alpha = sign_in(client, lender["users"]["l2.alpha"][1])
    exec_headers = sign_in(client, lender["users"]["exec"][1])

    # Craft 5 open cases + 2 terminal cases:
    # A: DPD 65 (30) + 1 bounce (5) + 0 missed + 10 no-answer = 45, dpd 65, overdue 200k
    # B: DPD 50 (20) + 2 bounce (10) + 1 missed (5) + 10 = 45, dpd 50, overdue 900k (lower DPD than A!)
    # C: DPD 50 (20) + 2 bounce (10) + 1 missed (5) + 10 = 45, dpd 50, overdue 500k (same score & DPD as B, lower overdue)
    # D: DPD 95 (40) + 3 bounce (15) + 3 missed (15) + 10 = 80 (highest score)
    # E: DPD 10 (10) + 0 + 0 + 10 = 20 (lowest score)
    # PAID_ROW & CLOSED_ROW: must leave queue.
    res = post_import(
        client,
        l1,
        csv_bytes([
            make_row("LN-Q-E", phone="+919800001201", oldest_unpaid_due_date="2026-12-01",
                     bounce_count="0", missed_emis="0", overdue_principal="100000", overdue_interest="0"),
            make_row("LN-Q-C", phone="+919800001202", oldest_unpaid_due_date="2026-10-22",
                     bounce_count="2", missed_emis="1", overdue_principal="500000", overdue_interest="0"),
            make_row("LN-Q-B", phone="+919800001203", oldest_unpaid_due_date="2026-10-22",
                     bounce_count="2", missed_emis="1", overdue_principal="900000", overdue_interest="0"),
            make_row("LN-Q-A", phone="+919800001204", oldest_unpaid_due_date="2026-10-07",
                     bounce_count="1", missed_emis="0", overdue_principal="200000", overdue_interest="0"),
            make_row("LN-Q-D", phone="+919800001205", oldest_unpaid_due_date="2026-09-07",
                     bounce_count="3", missed_emis="3", overdue_principal="300000", overdue_interest="0"),
            make_row("LN-Q-PAID", phone="+919800001206", oldest_unpaid_due_date="2026-09-07",
                     bounce_count="3", missed_emis="3", overdue_principal="400000", overdue_interest="0"),
            make_row("LN-Q-CLSD", phone="+919800001207", oldest_unpaid_due_date="2026-09-07",
                     bounce_count="3", missed_emis="3", overdue_principal="400000", overdue_interest="0"),
        ]),
    )
    assert res.status_code == 202, res.text

    # Assign branches so L2 sees Alpha and L1/EXEC see all.
    alpha_id = lender["branches"]["Alpha"]
    bravo_id = lender["branches"]["Bravo"]
    conn.execute("UPDATE collection_case SET branch_id = %s WHERE lender_id = %s", (alpha_id, lender["lender"]))
    c_case = _case_by_last4(conn, lender["lender"], "-Q-C")
    conn.execute("UPDATE collection_case SET branch_id = %s WHERE id = %s", (bravo_id, c_case["id"]))

    paid_case = _case_by_last4(conn, lender["lender"], "PAID")
    closed_case = _case_by_last4(conn, lender["lender"], "CLSD")
    case_state.apply_confirmed_payment(
        conn, lender_id=lender["lender"], case_id=paid_case["id"], amount=400000,
        source="WEBHOOK", gateway_payment_id="pay_r02_ac3_1",
    )
    conn.commit()

    close_resp = client.post(
        f"/api/cases/{closed_case['id']}/close",
        headers=l1,
        json={"version": closed_case["version"], "close_reason": "SETTLED", "reason": "Settled"},
    )
    assert close_resp.status_code == 200

    # Keyset pagination in pages of 2 must preserve exact order: D, A, B, C, E.
    page1 = client.get("/api/cases?limit=2", headers=l1).json()
    page2 = client.get(f"/api/cases?limit=2&cursor={page1['next_cursor']}", headers=l1).json()
    page3 = client.get(f"/api/cases?limit=2&cursor={page2['next_cursor']}", headers=l1).json()
    assert page3["next_cursor"] is None
    ordered = [item["loan_account_last4"] for item in page1["items"] + page2["items"] + page3["items"]]
    assert ordered == ["-Q-D", "-Q-A", "-Q-B", "-Q-C", "-Q-E"]

    # PAID/CLOSED filter or rows never appear.
    assert client.get("/api/cases?status=PAID", headers=l1).json()["items"] == []
    assert client.get("/api/cases?status=CLOSED", headers=l1).json()["items"] == []

    # L2 sees only Alpha (not C in Bravo), unmapped=true is L1-only, and EXEC gets masked initials.
    l2_items = client.get("/api/cases", headers=l2_alpha).json()["items"]
    assert [i["loan_account_last4"] for i in l2_items] == ["-Q-D", "-Q-A", "-Q-B", "-Q-E"]
    assert client.get(f"/api/cases?branch_id={bravo_id}", headers=l2_alpha).status_code == 403
    assert client.get("/api/cases?unmapped=true", headers=l2_alpha).status_code == 403
    assert client.get("/api/cases?unmapped=true", headers=exec_headers).status_code == 403
    assert client.get("/api/cases?unmapped=true", headers=l1).json()["items"] == []
    exec_items = client.get("/api/cases", headers=exec_headers).json()["items"]
    assert len(exec_items) == 5 and exec_items[0]["borrower"]["name"] == "S. B."


def test_r02_ac4_each_trigger_writes_new_score_row_and_keeps_history(conn, client):
    lender = seed_lender(conn, "r02-ac4", PASSWORD)
    agent_id = conn.execute(
        "INSERT INTO app_user (lender_id, role, org_unit_id, name, phone) "
        "VALUES (%s, 'AGENT', %s, 'Agent (synthetic)', '+919800001399') RETURNING id",
        (lender["lender"], lender["branches"]["Alpha"]),
    ).fetchone()["id"]
    conn.commit()
    l1 = sign_in(client, lender["users"]["l1.north"][1])

    # 1. INTAKE (create)
    r1 = post_import(
        client, l1,
        csv_bytes([make_row("LN-TRG-1", phone="+919800001301", oldest_unpaid_due_date="2026-11-15",
                            overdue_principal="300000", overdue_interest="0", missed_emis="1", bounce_count="1")]),
    )
    assert r1.status_code == 202
    case = _case_by_last4(conn, lender["lender"], "RG-1")
    first_score_id = case["latest_score_id"]

    # 2. INTAKE (update)
    r2 = post_import(
        client, l1,
        csv_bytes([make_row("LN-TRG-1", phone="+919800001301", oldest_unpaid_due_date="2026-11-15",
                            overdue_principal="300000", overdue_interest="0", missed_emis="2", bounce_count="2")]),
    )
    assert r2.status_code == 202

    # 3. PAYMENT_CONFIRMED (partial)
    case_state.apply_confirmed_payment(
        conn, lender_id=lender["lender"], case_id=case["id"], amount=50000,
        source="WEBHOOK", gateway_payment_id="pay_r02_ac4_1",
    )

    # 4. PROMISE_CREATED
    now = classification.effective_now(conn, lender["lender"])
    ptp_id = conn.execute(
        """
        INSERT INTO promise_to_pay (lender_id, case_id, amount, due_date, deadline_at, state, created_by)
        VALUES (%s, %s, 100000, '2026-12-15', %s, 'CREATED', %s) RETURNING id
        """,
        (lender["lender"], case["id"], now + timedelta(days=5), lender["users"]["l2.alpha"][0]),
    ).fetchone()["id"]
    case_state.transition_case(
        conn, lender_id=lender["lender"], case_id=case["id"], to_status="PTP", cause="PROMISE_RECORDED",
        actor_id=agent_id, actor_role="AGENT",
    )

    # 5. PROMISE_BROKEN
    conn.execute("UPDATE promise_to_pay SET state = 'BROKEN', judged_at = %s WHERE id = %s", (now, ptp_id))
    case_state.transition_case(
        conn, lender_id=lender["lender"], case_id=case["id"], to_status="IN_PROGRESS", cause="PROMISE_BROKEN",
        actor_id=case_state.SYSTEM_ACTOR_ID, actor_role="SYSTEM",
    )

    # 6. PROMISE_KEPT (takes 10 off ptp_points)
    ptp2_id = conn.execute(
        """
        INSERT INTO promise_to_pay (lender_id, case_id, amount, due_date, deadline_at, state, created_by)
        VALUES (%s, %s, 100000, '2026-12-18', %s, 'CREATED', %s) RETURNING id
        """,
        (lender["lender"], case["id"], now + timedelta(days=8), lender["users"]["l2.alpha"][0]),
    ).fetchone()["id"]
    case_state.transition_case(
        conn, lender_id=lender["lender"], case_id=case["id"], to_status="PTP", cause="PROMISE_RECORDED",
        actor_id=agent_id, actor_role="AGENT",
    )
    conn.execute("UPDATE promise_to_pay SET state = 'KEPT', judged_at = %s WHERE id = %s", (now, ptp2_id))
    case_state.transition_case(
        conn, lender_id=lender["lender"], case_id=case["id"], to_status="IN_PROGRESS", cause="PROMISE_KEPT",
        actor_id=case_state.SYSTEM_ACTOR_ID, actor_role="SYSTEM",
    )

    # 7. CONTACT_OUTCOME (answered by BORROWER drops silence_points from 10 to 0)
    pre_contact = conn.execute("SELECT latest_score_value FROM collection_case WHERE id = %s", (case["id"],)).fetchone()
    conn.execute(
        """
        INSERT INTO contact_outcome (lender_id, case_id, agent_id, contact_attempt_id, who_reached, result, callback_at, received_at)
        VALUES (%s, %s, %s, gen_random_uuid(), 'BORROWER', 'CALLBACK', %s, %s)
        """,
        (lender["lender"], case["id"], agent_id, now + timedelta(hours=2), now),
    )
    scoring.score_case(conn, lender_id=lender["lender"], case_id=case["id"], trigger="CONTACT_OUTCOME")
    post_contact = conn.execute("SELECT latest_score_value FROM collection_case WHERE id = %s", (case["id"],)).fetchone()
    assert post_contact["latest_score_value"] == pre_contact["latest_score_value"] - 10

    # 8. VISIT_LOGGED
    scoring.score_case(conn, lender_id=lender["lender"], case_id=case["id"], trigger="VISIT_LOGGED")

    # 9. NIGHTLY_AGEING
    classification.age_open_cases(conn, lender_id=lender["lender"], as_of_date=date(2026, 12, 20))
    conn.commit()

    history = conn.execute(
        "SELECT * FROM score WHERE case_id = %s ORDER BY created_at, computed_at",
        (case["id"],),
    ).fetchall()
    triggers = [row["trigger"] for row in history]
    for expected in (
        "INTAKE", "PAYMENT_CONFIRMED", "PROMISE_CREATED", "PROMISE_BROKEN",
        "PROMISE_KEPT", "CONTACT_OUTCOME", "VISIT_LOGGED", "NIGHTLY_AGEING",
    ):
        assert expected in triggers, triggers
    assert triggers.count("INTAKE") == 2
    assert all(row["model_version_id"] is not None for row in history)
    assert history[0]["id"] == first_score_id
    latest_case = conn.execute("SELECT latest_score_id, latest_score_value FROM collection_case WHERE id = %s",
                               (case["id"],)).fetchone()
    # The rows of one transaction share their timestamps, so the last call (NIGHTLY_AGEING) names the latest row.
    (last,) = [row for row in history if row["trigger"] == "NIGHTLY_AGEING"]
    assert latest_case["latest_score_id"] == last["id"]
    assert latest_case["latest_score_value"] == last["value"]


def test_r02_ac5_fallback_to_v1_rules_and_unapproved_v2_never_scores(conn, client):
    lender = seed_lender(conn, "r02-ac5", PASSWORD)
    pl_id = conn.execute(
        "SELECT id FROM portfolio WHERE lender_id = %s AND code = 'PL'", (lender["lender"],),
    ).fetchone()["id"]
    # Insert a PROPOSED (unapproved) V2_MODEL for PL.
    unapproved_v2 = conn.execute(
        """
        INSERT INTO model_version (lender_id, portfolio_id, kind, version, params, origin, state, expires_at)
        VALUES (%s, %s, 'V2_MODEL', 1, '{"artifact": "lgbm_v2.pkl"}'::jsonb, 'LEARNING_JOB', 'PROPOSED', now() + interval '14 days')
        RETURNING id
        """,
        (lender["lender"], pl_id),
    ).fetchone()["id"]
    conn.commit()

    l1 = sign_in(client, lender["users"]["l1.north"][1])
    imp = post_import(client, l1, csv_bytes([make_row("LN-R02-V2", phone="+919800001401")]))
    assert imp.status_code == 202

    case = _case_by_last4(conn, lender["lender"], "2-V2")
    detail = client.get(f"/api/cases/{case['id']}", headers=l1).json()
    assert detail["score"]["source"] == "RULES"
    assert detail["score"]["model_version_id"] != str(unapproved_v2)

    # Even if a V2_MODEL were ACTIVE, with the AI worker stopped (ai_worker_available=False), rules fallback runs.
    conn.execute("UPDATE model_version SET state = 'ACTIVE' WHERE id = %s", (unapproved_v2,))
    fallback = scoring.score_case(
        conn, lender_id=lender["lender"], case_id=case["id"], trigger="MANUAL", ai_worker_available=False,
    )
    assert fallback["source"] == "RULES"
    assert fallback["model_version_id"] != unapproved_v2


def test_r02_ac6_reasons_render_in_en_hi_and_mr_from_fixed_templates(conn, client):
    lender = seed_lender(conn, "r02-ac6", PASSWORD)
    conn.commit()
    l1 = sign_in(client, lender["users"]["l1.north"][1])

    # Render all 5 templates in en, hi, and mr from the same {code, params} inputs.
    all_reasons = [
        {"code": "DPD", "params": {"dpd": 67}},
        {"code": "BOUNCES", "params": {"n": 3}},
        {"code": "MISSED", "params": {"n": 2}},
        {"code": "BROKEN_PTP", "params": {"amount": 500000, "due_date": "2026-12-12"}},
        {"code": "NO_ANSWER", "params": {"days": 14}},
    ]
    for reason in all_reasons:
        rendered = {lang: scoring.render_reason(reason, lang) for lang in ("en", "hi", "mr")}
        assert len(set(rendered.values())) == 3, rendered
        for lang, text in rendered.items():
            assert re.search(r"\d", text), (lang, text)
            assert not any(place in text.lower() for place in PLACE_WORDS), (lang, text)
        assert not re.search(r"[A-Za-z]", rendered["hi"]), rendered["hi"]
        assert not re.search(r"[A-Za-z]", rendered["mr"]), rendered["mr"]

    assert scoring.render_reason(all_reasons[3], "en") == "Promise of ₹5,000 due 12 Dec 2026 was broken"

    # End-to-end HTTP Accept-Language check on O3 and O4.
    assert post_import(
        client, l1,
        csv_bytes([make_row("LN-LANG-1", phone="+919800001501", oldest_unpaid_due_date="2026-10-05",
                            bounce_count="3", missed_emis="2")]),
    ).status_code == 202
    case = _case_by_last4(conn, lender["lender"], "NG-1")

    en_res = client.get(f"/api/cases/{case['id']}", headers={**l1, "Accept-Language": "en"}).json()
    hi_res = client.get(f"/api/cases/{case['id']}", headers={**l1, "Accept-Language": "hi-IN,en;q=0.8"}).json()
    mr_res = client.get(f"/api/cases/{case['id']}", headers={**l1, "Accept-Language": "mr"}).json()

    assert en_res["score"]["reasons"][0]["text"] == "67 days overdue"
    assert hi_res["score"]["reasons"][0]["text"] == "67 दिन से बकाया"
    assert mr_res["score"]["reasons"][0]["text"] == "67 दिवस थकीत"

    q_mr = client.get("/api/cases", headers={**l1, "Accept-Language": "mr"}).json()["items"][0]
    assert q_mr["score"]["first_reason"] == "67 दिवस थकीत"
