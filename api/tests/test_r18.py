"""R18 Default Classification: TK-06 acceptance checks (Test Plan §2)."""

import pytest

from app.core.errors import ApiError
from app.domain import case_state, classification
from app.seed import seed_lender
from tests.conftest import PASSWORD, events, sign_in
from tests.test_r01 import AS_OF, csv_bytes, make_row, post_import


def test_r18_ac1_rbi_march_31_example_matches_day_for_day(conn, client):
    """RBI circular RBI/2021-2022/125 example: due 31 Mar 2021 -> SMA-1 30 Apr, SMA-2 30 May, NPA 29 Jun."""
    lender = seed_lender(conn, "r18-ac1", PASSWORD)
    conn.commit()
    l1 = sign_in(client, lender["users"]["l1.north"][1])

    timeline = [
        ("2021-03-31", 1, "SMA_0", False),
        ("2021-04-29", 30, "SMA_0", False),
        ("2021-04-30", 31, "SMA_1", False),
        ("2021-05-29", 60, "SMA_1", False),
        ("2021-05-30", 61, "SMA_2", False),
        ("2021-06-28", 90, "SMA_2", False),
        ("2021-06-29", 91, "NPA", True),
    ]

    # Part A: direct intake at each RBI boundary date matches day for day.
    intake_rows = [
        make_row(
            f"LN-RBI-{idx}",
            phone=f"+9198000002{idx:02d}",
            oldest_unpaid_due_date="2021-03-31",
            missed_emis="1",
        )
        for idx in range(len(timeline))
    ]
    for idx, (as_of, exp_dpd, exp_tag, exp_default) in enumerate(timeline):
        r = client.post(
            "/api/imports",
            headers=l1,
            files={"file": ("rbi.csv", csv_bytes([intake_rows[idx]]), "text/csv")},
            data={"as_of_date": as_of, "is_synthetic": "true"},
        )
        assert r.status_code == 202, r.text
        case = conn.execute(
            """SELECT c.dpd, c.asset_tag, c.default_flag
               FROM collection_case c JOIN loan_account l ON l.id = c.loan_account_id
               WHERE c.lender_id = %s AND l.loan_account_last4 = %s""",
            (lender["lender"], intake_rows[idx]["loan_account_no"][-4:]),
        ).fetchone()
        assert (case["dpd"], case["asset_tag"], case["default_flag"]) == (exp_dpd, exp_tag, exp_default), as_of

    # Part B: nightly ageing under simulated time moves one imported case through the exact RBI dates.
    r = client.post(
        "/api/imports",
        headers=l1,
        files={
            "file": (
                "rbi-single.csv",
                csv_bytes([
                    make_row(
                        "LN-RBI-AGE",
                        phone="+919800000299",
                        oldest_unpaid_due_date="2021-03-31",
                        missed_emis="1",
                    )
                ]),
                "text/csv",
            )
        },
        data={"as_of_date": "2021-03-31", "is_synthetic": "true"},
    )
    assert r.status_code == 202, r.text
    aged_case = conn.execute(
        """SELECT c.id, c.version FROM collection_case c
           JOIN loan_account l ON l.id = c.loan_account_id
           WHERE c.lender_id = %s AND l.loan_account_last4 = '-AGE'""",
        (lender["lender"],),
    ).fetchone()
    prev_version = aged_case["version"]

    for as_of, exp_dpd, exp_tag, exp_default in timeline[1:]:
        sim = client.put(
            "/api/demo/simulated-time",
            headers=l1,
            json={"simulated_now": f"{as_of}T23:55:00+05:30"},
        )
        assert sim.status_code == 200, sim.text
        classification.age_open_cases(conn, lender_id=lender["lender"])
        conn.commit()
        current = conn.execute("SELECT * FROM collection_case WHERE id = %s", (aged_case["id"],)).fetchone()
        assert (current["dpd"], current["asset_tag"], current["default_flag"]) == (exp_dpd, exp_tag, exp_default), as_of
        assert current["version"] == prev_version + 1
        prev_version = current["version"]

    audit_actions = [e["action"] for e in events(conn, lender["lender"]) if e["entity_id"] == aged_case["id"]]
    assert "CASE_AGED" in audit_actions
    assert "CASE_DEFAULT_FLAG_CHANGED" in audit_actions


def test_r18_br4_default_flag_set_and_lifted_by_rule_on_import_and_reeval(conn, client):
    lender = seed_lender(conn, "r18-br4", PASSWORD)
    conn.commit()
    l1 = sign_in(client, lender["users"]["l1.north"][1])

    # 3 missed EMIs triggers default_flag even at DPD 10; boundary DPD 90 with missed_emis=1 does not.
    r1 = post_import(
        client,
        l1,
        csv_bytes([
            make_row("LN-DEF-1", phone="+919800000301", oldest_unpaid_due_date="2026-12-01",
                     missed_emis="3", overdue_principal="400000", overdue_interest="100000"),
            make_row("LN-DEF-2", phone="+919800000302", oldest_unpaid_due_date="2026-09-12",
                     missed_emis="1", overdue_principal="200000", overdue_interest="10000"),
        ]),
    )
    assert r1.status_code == 202, r1.text
    rows = conn.execute(
        """SELECT l.loan_account_last4, c.id, c.default_flag, c.default_rule_version_id, c.version
           FROM collection_case c JOIN loan_account l ON l.id = c.loan_account_id
           WHERE c.lender_id = %s""",
        (lender["lender"],),
    ).fetchall()
    by_last4 = {row["loan_account_last4"]: row for row in rows}
    assert by_last4["EF-1"]["default_flag"] is True
    assert by_last4["EF-2"]["default_flag"] is False
    v1_rule_id = by_last4["EF-1"]["default_rule_version_id"]
    assert v1_rule_id is not None

    # Re-importing LN-DEF-1 with missed_emis=2 clears default_flag automatically (R18-BR5).
    r2 = post_import(
        client,
        l1,
        csv_bytes([
            make_row("LN-DEF-1", phone="+919800000301", oldest_unpaid_due_date="2026-12-01",
                     missed_emis="2", overdue_principal="400000", overdue_interest="100000"),
        ]),
    )
    assert r2.status_code == 202, r2.text
    after_lift = conn.execute("SELECT default_flag, version FROM collection_case WHERE id = %s",
                              (by_last4["EF-1"]["id"],)).fetchone()
    assert after_lift["default_flag"] is False
    assert after_lift["version"] == by_last4["EF-1"]["version"] + 1
    assert any(
        e["action"] == "CASE_DEFAULT_FLAG_CHANGED" and e["entity_id"] == by_last4["EF-1"]["id"]
        for e in events(conn, lender["lender"])
    )

    # Updating the portfolio's active rule (overdue_amount_gte >= ₹5,000 = 500,000 paise) sets LN-DEF-1 and keeps LN-DEF-2 False.
    pl_id = conn.execute("SELECT id FROM portfolio WHERE lender_id = %s AND code = 'PL'", (lender["lender"],)).fetchone()["id"]
    v2_rule, changed = classification.apply_default_rule(
        conn,
        lender_id=lender["lender"],
        portfolio_id=pl_id,
        actor_id=lender["users"]["l1.north"][0],
        actor_role="L1",
        params={
            "missed_emis_gte": {"on": True, "value": 5},
            "dpd_gt": {"on": True, "value": 90},
            "overdue_amount_gte": {"on": True, "value": 500000},
        },
    )
    conn.commit()
    assert v2_rule["version"] == 2
    assert changed == 1
    final_1 = conn.execute("SELECT default_flag, default_rule_version_id FROM collection_case WHERE id = %s",
                           (by_last4["EF-1"]["id"],)).fetchone()
    final_2 = conn.execute("SELECT default_flag, default_rule_version_id FROM collection_case WHERE id = %s",
                           (by_last4["EF-2"]["id"],)).fetchone()
    assert (final_1["default_flag"], final_1["default_rule_version_id"]) == (True, v2_rule["id"])
    # Unchanged case retains the rule version that originally set/cleared its flag (Data Model E8).
    assert (final_2["default_flag"], final_2["default_rule_version_id"]) == (False, v1_rule_id)

    # Updating the rule to disable overdue_amount_gte clears LN-DEF-1 automatically (True -> False).
    v3_rule, cleared = classification.apply_default_rule(
        conn,
        lender_id=lender["lender"],
        portfolio_id=pl_id,
        actor_id=lender["users"]["l1.north"][0],
        actor_role="L1",
        params={
            "missed_emis_gte": {"on": True, "value": 5},
            "dpd_gt": {"on": True, "value": 90},
            "overdue_amount_gte": {"on": False, "value": None},
        },
    )
    conn.commit()
    assert v3_rule["version"] == 3 and cleared == 1
    cleared_1 = conn.execute("SELECT default_flag, default_rule_version_id FROM collection_case WHERE id = %s",
                             (by_last4["EF-1"]["id"],)).fetchone()
    assert (cleared_1["default_flag"], cleared_1["default_rule_version_id"]) == (False, v3_rule["id"])

    # Bounds enforcement (R18-BR4): missed_emis_gte 1..24, dpd_gt 1..720, overdue_amount_gte >= 100 paise.
    for bad_params in (
        {"missed_emis_gte": {"on": True, "value": 0}, "dpd_gt": {"on": True, "value": 90}, "overdue_amount_gte": {"on": False, "value": None}},
        {"missed_emis_gte": {"on": True, "value": 25}, "dpd_gt": {"on": True, "value": 90}, "overdue_amount_gte": {"on": False, "value": None}},
        {"missed_emis_gte": {"on": True, "value": 3}, "dpd_gt": {"on": True, "value": 0}, "overdue_amount_gte": {"on": False, "value": None}},
        {"missed_emis_gte": {"on": True, "value": 3}, "dpd_gt": {"on": True, "value": 721}, "overdue_amount_gte": {"on": False, "value": None}},
        {"missed_emis_gte": {"on": True, "value": 3}, "dpd_gt": {"on": True, "value": 90}, "overdue_amount_gte": {"on": True, "value": 99}},
    ):
        with pytest.raises(ApiError) as exc_info:
            classification.validate_default_rule_params(bad_params)
        assert (exc_info.value.status, exc_info.value.code) == (422, "OUT_OF_RANGE")
        assert exc_info.value.extra.get("rule_ids") == ["R18-BR4"]


def test_r18_ac2_partial_payment_keeps_npa_and_full_payment_lifts_it(conn, client):
    lender = seed_lender(conn, "r18-ac2", PASSWORD)
    conn.commit()
    l1 = sign_in(client, lender["users"]["l1.north"][1])

    # Import an NPA case (DPD 95, overdue 260,000 paise = ₹2,600).
    imported = post_import(
        client,
        l1,
        csv_bytes([
            make_row(
                "LN-NPA-1",
                phone="+919800000401",
                oldest_unpaid_due_date="2026-09-07",
                overdue_principal="200000",
                overdue_interest="50000",
                penal_charges="10000",
                penal_reason="Late fee",
                missed_emis="4",
            )
        ]),
    )
    assert imported.status_code == 202, imported.text
    case = conn.execute(
        """SELECT c.* FROM collection_case c
           JOIN loan_account l ON l.id = c.loan_account_id
           WHERE c.lender_id = %s AND l.loan_account_last4 = 'PA-1'""",
        (lender["lender"],),
    ).fetchone()
    assert (case["dpd"], case["asset_tag"], case["overdue_amount"]) == (95, "NPA", 260000)

    # Partial confirmed payment of 100,000 paise leaves overdue 160,000 and keeps asset_tag = 'NPA'.
    case_state.apply_confirmed_payment(
        conn,
        lender_id=lender["lender"],
        case_id=case["id"],
        amount=100000,
        source="WEBHOOK",
        gateway_payment_id="pay_r18_partial_1",
    )
    conn.commit()
    after_partial = conn.execute("SELECT * FROM collection_case WHERE id = %s", (case["id"],)).fetchone()
    assert after_partial["overdue_amount"] == 160000
    assert after_partial["status"] == "OPEN"
    assert after_partial["asset_tag"] == "NPA"
    assert after_partial["version"] == case["version"] + 1

    # Re-import with a newer oldest_unpaid_due_date (DPD 15) while overdue > 0 still keeps NPA sticky (R18-BR3).
    reimported = post_import(
        client,
        l1,
        csv_bytes([
            make_row(
                "LN-NPA-1",
                phone="+919800000401",
                oldest_unpaid_due_date="2026-11-26",
                overdue_principal="160000",
                overdue_interest="0",
                penal_charges="0",
                missed_emis="1",
            )
        ]),
    )
    assert reimported.status_code == 202, reimported.text
    after_reimport = conn.execute("SELECT * FROM collection_case WHERE id = %s", (case["id"],)).fetchone()
    assert (after_reimport["dpd"], after_reimport["asset_tag"]) == (15, "NPA")

    # Paying all remaining arrears (160,000 paise) lifts NPA -> STANDARD and sets PAID.
    case_state.apply_confirmed_payment(
        conn,
        lender_id=lender["lender"],
        case_id=case["id"],
        amount=160000,
        source="WEBHOOK",
        gateway_payment_id="pay_r18_full_2",
    )
    conn.commit()
    after_full = conn.execute("SELECT * FROM collection_case WHERE id = %s", (case["id"],)).fetchone()
    assert after_full["overdue_amount"] == 0
    assert after_full["status"] == "PAID"
    assert after_full["asset_tag"] == "STANDARD"
    assert after_full["dpd"] == 0
    assert after_full["default_flag"] is False
    assert after_full["paid_at"] is not None

    # Nightly aging on a CURE_HELD NPA case (overdue_amount=0, open dispute) must NOT lift sticky NPA (R18-BR3, R01-BR6).
    held_imp = post_import(
        client,
        l1,
        csv_bytes([
            make_row("LN-NPA-HELD", phone="+919800000402", oldest_unpaid_due_date="2026-09-07",
                     overdue_principal="100000", overdue_interest="0", missed_emis="4"),
        ]),
    )
    assert held_imp.status_code == 202
    held_case = conn.execute(
        """SELECT c.* FROM collection_case c JOIN loan_account l ON l.id = c.loan_account_id
           WHERE c.lender_id = %s AND l.loan_account_last4 = 'HELD'""",
        (lender["lender"],),
    ).fetchone()
    assert held_case["asset_tag"] == "NPA"
    conn.execute(
        """INSERT INTO dispute (lender_id, case_id, type, note, raised_by, owner_user_id, level, state, due_at)
           VALUES (%s, %s, 'PAID_CLAIM', 'Open dispute', %s, %s, 'L2', 'OPEN', now() + interval '7 days')""",
        (lender["lender"], held_case["id"], lender["users"]["l2.alpha"][0], lender["users"]["l2.alpha"][0]),
    )
    conn.commit()
    cured_held = post_import(
        client, l1,
        csv_bytes([make_row("LN-NPA-HELD", phone="+919800000402", oldest_unpaid_due_date="2026-09-07",
                            overdue_principal="0", overdue_interest="0", missed_emis="0")]),
    )
    assert cured_held.status_code == 202
    classification.age_open_cases(conn, lender_id=lender["lender"])
    conn.commit()
    aged_held = conn.execute("SELECT asset_tag, overdue_amount FROM collection_case WHERE id = %s",
                             (held_case["id"],)).fetchone()
    assert (aged_held["asset_tag"], aged_held["overdue_amount"]) == ("NPA", 0)


def test_r18_ac3_default_rule_preview_and_confirm_reevaluates_portfolio_and_audits(conn, client):
    lender = seed_lender(conn, "r18-ac3", PASSWORD)
    conn.commit()
    l1 = sign_in(client, lender["users"]["l1.north"][1])
    client.put("/api/demo/simulated-time", headers=l1, json={"simulated_now": "2026-12-10T10:00:00Z"})

    imported = post_import(
        client,
        l1,
        csv_bytes([
            # DPD 45, 1 missed -> low score, initially DIGITAL, default_flag=False
            make_row("LN-R180HIT", phone="+919800003001", oldest_unpaid_due_date="2026-10-27",
                     overdue_principal="500000", overdue_interest="0", missed_emis="1"),
            # DPD 15, 1 missed -> stays False
            make_row("LN-R18SAFE", phone="+919800003002", oldest_unpaid_due_date="2026-11-26",
                     overdue_principal="50000", overdue_interest="0", missed_emis="1"),
        ]),
    )
    assert imported.status_code == 202
    tree = client.get("/api/org-units", headers=l1).json()
    pl_id = next(p for p in tree["portfolios"] if p["code"] == "PL")["id"]

    new_params = {
        "missed_emis_gte": {"on": True, "value": 3},
        "dpd_gt": {"on": True, "value": 30},
        "overdue_amount_gte": {"on": False, "value": None},
    }
    prev = client.post(f"/api/portfolios/{pl_id}/default-rule/preview", headers=l1, json={"params": new_params})
    assert prev.status_code == 200, prev.text
    pbody = prev.json()
    assert (pbody["would_set"], pbody["would_clear"], pbody["would_move_to_field"]) == (1, 0, 1)

    # Preview does not mutate cases before confirmation.
    hit_before = conn.execute(
        "SELECT c.* FROM collection_case c JOIN loan_account l ON l.id = c.loan_account_id WHERE l.loan_account_last4 = '0HIT' AND c.lender_id = %s",
        (lender["lender"],),
    ).fetchone()
    assert (hit_before["default_flag"], hit_before["track"]) == (False, "DIGITAL")

    # Mismatched params rejected with 409 STALE_VERSION.
    mismatch = client.put(
        f"/api/portfolios/{pl_id}/default-rule",
        headers=l1,
        json={
            "preview_id": pbody["preview_id"],
            "params": {
                "missed_emis_gte": {"on": True, "value": 3},
                "dpd_gt": {"on": True, "value": 25},
                "overdue_amount_gte": {"on": False, "value": None},
            },
        },
    )
    assert mismatch.status_code == 409

    confirmed = client.put(
        f"/api/portfolios/{pl_id}/default-rule",
        headers=l1,
        json={"preview_id": pbody["preview_id"], "params": new_params},
    )
    assert confirmed.status_code == 202, confirmed.text
    rule_out = confirmed.json()
    assert rule_out["version"] == 2
    assert rule_out["changed"] == 1

    hit_after = conn.execute("SELECT * FROM collection_case WHERE id = %s", (hit_before["id"],)).fetchone()
    safe_after = conn.execute(
        "SELECT c.* FROM collection_case c JOIN loan_account l ON l.id = c.loan_account_id WHERE l.loan_account_last4 = 'SAFE' AND c.lender_id = %s",
        (lender["lender"],),
    ).fetchone()
    assert hit_after["default_flag"] is True
    assert str(hit_after["default_rule_version_id"]) == rule_out["id"]
    assert hit_after["track"] == "FIELD"
    assert (safe_after["default_flag"], safe_after["track"]) == (False, "DIGITAL")

    # Reusing preview built against v1 fails 409 against active v2.
    stale_confirm = client.put(
        f"/api/portfolios/{pl_id}/default-rule",
        headers=l1,
        json={"preview_id": pbody["preview_id"], "params": new_params},
    )
    assert stale_confirm.status_code == 409

    rule_audit = [
        ev for ev in events(conn, lender["lender"])
        if ev["entity"] == "default_rule" and str(ev["entity_id"]) == rule_out["id"]
    ]
    assert any(ev["action"] == "DEFAULT_RULE_CHANGED" for ev in rule_audit)


def test_r18_ac4_default_rule_validation_bounds_and_l1_only_permissions(conn, client):
    lender = seed_lender(conn, "r18-ac4", PASSWORD)
    conn.commit()
    l1 = sign_in(client, lender["users"]["l1.north"][1])
    l2 = sign_in(client, lender["users"]["l2.alpha"][1])
    ex = sign_in(client, lender["users"]["exec"][1])
    tree = client.get("/api/org-units", headers=l1).json()
    pl_id = next(p for p in tree["portfolios"] if p["code"] == "PL")["id"]

    invalid_payloads = [
        {"missed_emis_gte": {"on": True, "value": 0}, "dpd_gt": {"on": False, "value": None}, "overdue_amount_gte": {"on": False, "value": None}},
        {"missed_emis_gte": {"on": True, "value": 25}, "dpd_gt": {"on": False, "value": None}, "overdue_amount_gte": {"on": False, "value": None}},
        {"missed_emis_gte": {"on": False, "value": None}, "dpd_gt": {"on": True, "value": 0}, "overdue_amount_gte": {"on": False, "value": None}},
        {"missed_emis_gte": {"on": False, "value": None}, "dpd_gt": {"on": True, "value": 721}, "overdue_amount_gte": {"on": False, "value": None}},
        {"missed_emis_gte": {"on": False, "value": None}, "dpd_gt": {"on": False, "value": None}, "overdue_amount_gte": {"on": True, "value": 99}},
    ]
    for bad in invalid_payloads:
        res = client.post(f"/api/portfolios/{pl_id}/default-rule/preview", headers=l1, json={"params": bad})
        assert res.status_code == 422, res.text
        assert res.json()["code"] == "OUT_OF_RANGE"
        assert "R18-BR4" in (res.json().get("rule_ids") or [])

    valid_params = {
        "missed_emis_gte": {"on": True, "value": 2},
        "dpd_gt": {"on": True, "value": 60},
        "overdue_amount_gte": {"on": False, "value": None},
    }
    for headers in (l2, ex):
        assert client.post(f"/api/portfolios/{pl_id}/default-rule/preview", headers=headers, json={"params": valid_params}).status_code == 403
        assert client.put(f"/api/portfolios/{pl_id}/default-rule", headers=headers, json={"params": valid_params, "preview_id": "00000000-0000-0000-0000-000000000000"}).status_code == 403


def test_r18_ac5_default_flag_routes_to_field_without_changing_score_and_clears_when_unmatched(conn, client):
    lender = seed_lender(conn, "r18-ac5", PASSWORD)
    conn.commit()
    l1 = sign_in(client, lender["users"]["l1.north"][1])
    client.put("/api/demo/simulated-time", headers=l1, json={"simulated_now": "2026-12-10T10:00:00Z"})

    imported = post_import(
        client,
        l1,
        csv_bytes([
            make_row("LN-R180FLG", phone="+919800003101", oldest_unpaid_due_date="2026-11-21",
                     overdue_principal="200000", overdue_interest="0", missed_emis="1"),
        ]),
    )
    assert imported.status_code == 202
    case = conn.execute(
        "SELECT c.* FROM collection_case c JOIN loan_account l ON l.id = c.loan_account_id WHERE l.loan_account_last4 = '0FLG' AND c.lender_id = %s",
        (lender["lender"],),
    ).fetchone()
    assert (case["asset_tag"], case["default_flag"], case["track"]) == ("SMA_0", False, "DIGITAL")
    initial_score_id = case["latest_score_id"]
    initial_score_val = case["latest_score_value"]
    tree = client.get("/api/org-units", headers=l1).json()
    pl_id = next(p for p in tree["portfolios"] if p["code"] == "PL")["id"]

    # Turn default flag ON via dpd_gt=15 -> moves to FIELD while keeping asset_tag='SMA_0' and exact same score.
    p_set = {"missed_emis_gte": {"on": True, "value": 3}, "dpd_gt": {"on": True, "value": 15}, "overdue_amount_gte": {"on": False, "value": None}}
    prev1 = client.post(f"/api/portfolios/{pl_id}/default-rule/preview", headers=l1, json={"params": p_set}).json()
    c1 = client.put(f"/api/portfolios/{pl_id}/default-rule", headers=l1, json={"preview_id": prev1["preview_id"], "params": p_set})
    assert c1.status_code == 202

    detail = client.get(f"/api/cases/{case['id']}", headers=l1).json()
    assert detail["default_flag"] is True
    assert detail["asset_tag"] == "SMA_0"
    assert detail["track"] == "FIELD"
    assert detail["score"]["id"] == str(initial_score_id)
    assert detail["score"]["value"] == initial_score_val

    # Raise threshold back to 90 -> default_flag clears itself and logs audit event.
    p_clr = {"missed_emis_gte": {"on": True, "value": 3}, "dpd_gt": {"on": True, "value": 90}, "overdue_amount_gte": {"on": False, "value": None}}
    prev2 = client.post(f"/api/portfolios/{pl_id}/default-rule/preview", headers=l1, json={"params": p_clr}).json()
    c2 = client.put(f"/api/portfolios/{pl_id}/default-rule", headers=l1, json={"preview_id": prev2["preview_id"], "params": p_clr})
    assert c2.status_code == 202

    after_clear = client.get(f"/api/cases/{case['id']}", headers=l1).json()
    assert after_clear["default_flag"] is False
    flag_events = [
        ev for ev in events(conn, lender["lender"])
        if ev["entity"] == "collection_case" and ev["entity_id"] == case["id"] and ev["action"] == "CASE_DEFAULT_FLAG_CHANGED"
    ]
    assert len(flag_events) == 2



