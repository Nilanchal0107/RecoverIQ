"""R03 Channel Decision and track override: AC1 to AC5 (Test Plan §2)."""

from datetime import UTC, datetime, timedelta

from app.domain import case_state, classification, routing, scoring
from app.seed import seed_lender
from tests.conftest import PASSWORD, events, sign_in
from tests.test_r01 import AS_OF, csv_bytes, make_row, post_import


def _case_by_last4(conn, lender_id, last4: str) -> dict:
    return conn.execute(
        """
        SELECT c.* FROM collection_case c
        JOIN loan_account l ON l.id = c.loan_account_id
        WHERE c.lender_id = %s AND l.loan_account_last4 = %s
        """,
        (lender_id, last4),
    ).fetchone()


def _set_simulated_now(client, headers, iso_ts: str | None):
    resp = client.put("/api/demo/simulated-time", headers=headers, json={"simulated_now": iso_ts})
    assert resp.status_code == 200, resp.text
    return resp.json()


def test_r03_ac1_score_band_and_default_flag_decide_initial_track(conn, client):
    lender = seed_lender(conn, "r03-ac1", PASSWORD)
    conn.commit()
    l1 = sign_in(client, lender["users"]["l1.north"][1])
    _set_simulated_now(client, l1, "2026-12-10T10:00:00Z")

    # 1) HIGH band without default_flag (DPD 67 = 30 + 3 bounces = 15 + 2 missed = 10 + 1 broken = 10 + silence = 10 -> 75 >= 70)
    # 2) LOW score + default_flag True (DPD 15 = 10 + 3 missed = 15 + silence = 10 -> 35 LOW, missed_emis=3 -> default_flag=True)
    # 3) LOW score + default_flag False (DPD 15 = 10 + 1 missed = 5 + silence = 10 -> 25 LOW)
    imported = post_import(
        client,
        l1,
        csv_bytes([
            make_row(
                "LN-R03-HIGH",
                phone="+919800002001",
                oldest_unpaid_due_date="2026-10-05",
                bounce_count="3",
                missed_emis="2",
                overdue_principal="500000",
                overdue_interest="0",
            ),
            make_row(
                "LN-R03-DEFF",
                phone="+919800002002",
                oldest_unpaid_due_date="2026-11-26",
                bounce_count="0",
                missed_emis="3",
                overdue_principal="200000",
                overdue_interest="0",
            ),
            make_row(
                "LN-R03-DIGI",
                phone="+919800002003",
                oldest_unpaid_due_date="2026-11-26",
                bounce_count="0",
                missed_emis="1",
                overdue_principal="100000",
                overdue_interest="0",
            ),
        ]),
    )
    assert imported.status_code == 202, imported.text

    high_case = _case_by_last4(conn, lender["lender"], "HIGH")
    deff_case = _case_by_last4(conn, lender["lender"], "DEFF")
    digi_case = _case_by_last4(conn, lender["lender"], "DIGI")

    # Push HIGH over 70 via one broken promise (still default_flag=False).
    conn.execute(
        """
        INSERT INTO promise_to_pay
          (lender_id, case_id, amount, due_date, deadline_at, state, created_by, judged_at)
        VALUES (%s, %s, 100000, '2026-12-01', '2026-12-02T00:00:00Z', 'BROKEN', %s, '2026-12-03T10:00:00Z')
        """,
        (lender["lender"], high_case["id"], lender["users"]["l1.north"][0]),
    )
    scoring.score_case(conn, lender_id=lender["lender"], case_id=high_case["id"], trigger="PROMISE_BROKEN")
    conn.commit()

    # Check queue (W03 / O3) shows exact tracks and filters.
    queue = client.get("/api/cases", headers=l1).json()["items"]
    by_last4 = {item["loan_account_last4"]: item for item in queue}
    assert by_last4["HIGH"]["score"]["band"] == "HIGH"
    assert by_last4["HIGH"]["default_flag"] is False
    assert by_last4["HIGH"]["track"] == "FIELD"

    assert by_last4["DEFF"]["score"]["band"] == "LOW"
    assert by_last4["DEFF"]["default_flag"] is True
    assert by_last4["DEFF"]["track"] == "FIELD"

    assert by_last4["DIGI"]["score"]["band"] == "LOW"
    assert by_last4["DIGI"]["default_flag"] is False
    assert by_last4["DIGI"]["track"] == "DIGITAL"

    digital_only = client.get("/api/cases?track=DIGITAL", headers=l1).json()["items"]
    assert [row["loan_account_last4"] for row in digital_only] == ["DIGI"]


def test_r03_ac2_time_triggers_and_signals_move_digital_to_field_and_field_never_drops(conn, client):
    lender = seed_lender(conn, "r03-ac2", PASSWORD)
    conn.commit()
    l1 = sign_in(client, lender["users"]["l1.north"][1])
    _set_simulated_now(client, l1, "2026-12-10T10:00:00Z")

    imported = post_import(
        client,
        l1,
        csv_bytes([
            make_row("LN-R03-D14A", phone="+919800002101", oldest_unpaid_due_date="2026-12-01", missed_emis="1"),
            make_row("LN-R03-D14P", phone="+919800002102", oldest_unpaid_due_date="2026-12-01", missed_emis="1"),
            make_row("LN-R03-D14C", phone="+919800002103", oldest_unpaid_due_date="2026-12-01", missed_emis="1"),
            make_row("LN-R03-PTP2", phone="+919800002104", oldest_unpaid_due_date="2026-12-01", missed_emis="1"),
            make_row("LN-R03-OPT1", phone="+919800002105", oldest_unpaid_due_date="2026-12-01", missed_emis="1"),
            make_row("LN-R03-STCK", phone="+919800002106", oldest_unpaid_due_date="2026-12-01", missed_emis="3",
                     overdue_principal="200000"),
        ]),
    )
    assert imported.status_code == 202, imported.text

    c_d14a = _case_by_last4(conn, lender["lender"], "D14A")
    c_d14p = _case_by_last4(conn, lender["lender"], "D14P")
    c_d14c = _case_by_last4(conn, lender["lender"], "D14C")
    c_ptp2 = _case_by_last4(conn, lender["lender"], "PTP2")
    c_opt = _case_by_last4(conn, lender["lender"], "OPT1")
    c_sticky = _case_by_last4(conn, lender["lender"], "STCK")
    assert all(c["track"] == "DIGITAL" for c in (c_d14a, c_d14p, c_d14c, c_ptp2, c_opt))
    assert c_sticky["track"] == "FIELD"

    # Give D14P an open promise, D14C a partial confirmed payment, and PTP2 one broken promise.
    conn.execute(
        """INSERT INTO promise_to_pay (lender_id, case_id, amount, due_date, deadline_at, state, created_by)
           VALUES (%s, %s, 50000, '2026-12-24', '2026-12-25T18:29:00Z', 'CREATED', %s)""",
        (lender["lender"], c_d14p["id"], lender["users"]["l1.north"][0]),
    )
    case_state.apply_confirmed_payment(
        conn,
        lender_id=lender["lender"],
        case_id=c_d14c["id"],
        amount=50000,
        source="WEBHOOK",
        gateway_payment_id="pay_r03_d14c_1",
        confirmed_at=datetime(2026, 12, 11, 10, 0, tzinfo=UTC),
    )
    # An older broken promise outside 60 days plus 1 recent broken promise stays DIGITAL (R11-BR5).
    conn.execute(
        """INSERT INTO promise_to_pay (lender_id, case_id, amount, due_date, deadline_at, state, created_by, judged_at)
           VALUES (%s, %s, 50000, '2026-09-01', '2026-09-02T00:00:00Z', 'BROKEN', %s, '2026-09-02T10:00:00Z'),
                  (%s, %s, 50000, '2026-12-08', '2026-12-09T00:00:00Z', 'BROKEN', %s, '2026-12-09T10:00:00Z')""",
        (lender["lender"], c_ptp2["id"], lender["users"]["l1.north"][0], lender["lender"], c_ptp2["id"], lender["users"]["l1.north"][0]),
    )
    scoring.score_case(conn, lender_id=lender["lender"], case_id=c_ptp2["id"], trigger="PROMISE_BROKEN")
    conn.commit()
    assert _case_by_last4(conn, lender["lender"], "PTP2")["track"] == "DIGITAL"  # only 1 broken promise in 60 d

    # 2nd broken promise moves DIGITAL -> FIELD even when score stays LOW (< 70).
    conn.execute(
        """INSERT INTO promise_to_pay (lender_id, case_id, amount, due_date, deadline_at, state, created_by, judged_at)
           VALUES (%s, %s, 50000, '2026-12-10', '2026-12-10T09:00:00Z', 'BROKEN', %s, '2026-12-10T10:00:00Z')""",
        (lender["lender"], c_ptp2["id"], lender["users"]["l1.north"][0]),
    )
    scoring.score_case(conn, lender_id=lender["lender"], case_id=c_ptp2["id"], trigger="PROMISE_BROKEN")
    conn.commit()
    ptp2_after = _case_by_last4(conn, lender["lender"], "PTP2")
    assert ptp2_after["latest_score_value"] < 70
    assert ptp2_after["track"] == "FIELD"

    # The demo tenant has WhatsApp switched on; a new lender starts with it off (CR-12).
    conn.execute(
        "INSERT INTO lender_setting (lender_id, key, version, value) VALUES (%s, 'channel_switches', 1, %s::jsonb)",
        (lender["lender"], '{"sms": true, "email": true, "whatsapp": true}'),
    )
    # Opt-out of partial enabled channels stays DIGITAL; opt-out of EVERY enabled channel moves DIGITAL -> FIELD.
    conn.execute(
        "UPDATE borrower SET sms_opt_out_at = now(), email_opt_out_at = now() WHERE id = %s",
        (c_opt["borrower_id"],),
    )
    scoring.score_case(conn, lender_id=lender["lender"], case_id=c_opt["id"], trigger="MANUAL")
    conn.commit()
    assert _case_by_last4(conn, lender["lender"], "OPT1")["track"] == "DIGITAL"  # whatsapp still enabled

    conn.execute("UPDATE borrower SET whatsapp_opt_out_at = now() WHERE id = %s", (c_opt["borrower_id"],))
    scoring.score_case(conn, lender_id=lender["lender"], case_id=c_opt["id"], trigger="MANUAL")
    conn.commit()
    assert _case_by_last4(conn, lender["lender"], "OPT1")["track"] == "FIELD"

    # 14 days simulated time: D14A moves to FIELD while D14P (open promise) & D14C (confirmed payment) stay DIGITAL.
    _set_simulated_now(client, l1, "2026-12-25T10:00:00Z")
    classification.age_open_cases(conn, lender_id=lender["lender"])
    conn.commit()
    assert _case_by_last4(conn, lender["lender"], "D14A")["track"] == "FIELD"
    assert _case_by_last4(conn, lender["lender"], "D14P")["track"] == "DIGITAL"
    assert _case_by_last4(conn, lender["lender"], "D14C")["track"] == "DIGITAL"

    # FIELD never moves back to DIGITAL automatically even when partial payment drops default_flag and score stays low.
    conn.execute(
        """UPDATE loan_account SET missed_emis = 1 WHERE id = %s""",
        (c_sticky["loan_account_id"],),
    )
    case_state.apply_confirmed_payment(
        conn,
        lender_id=lender["lender"],
        case_id=c_sticky["id"],
        amount=100000,
        source="WEBHOOK",
        gateway_payment_id="pay_r03_sticky_1",
        confirmed_at=datetime(2026, 12, 25, 11, 0, tzinfo=UTC),
    )
    conn.commit()
    sticky_after = _case_by_last4(conn, lender["lender"], "STCK")
    assert sticky_after["default_flag"] is False
    assert sticky_after["latest_score_value"] < 70
    assert sticky_after["track"] == "FIELD"


def test_r03_ac3_manager_override_pins_30_days_clear_resumes_and_409_stale_version(conn, client):
    lender = seed_lender(conn, "r03-ac3", PASSWORD)
    conn.commit()
    l1 = sign_in(client, lender["users"]["l1.north"][1])
    l2_alpha = sign_in(client, lender["users"]["l2.alpha"][1])
    l2_bravo = sign_in(client, lender["users"]["l2.bravo"][1])
    _set_simulated_now(client, l1, "2026-12-10T10:00:00Z")

    imported = post_import(
        client,
        l1,
        csv_bytes([
            make_row(
                "LN-R03-OVRD",
                phone="+919800002201",
                oldest_unpaid_due_date="2026-09-01",
                missed_emis="4",
                overdue_principal="400000",
            )
        ]),
    )
    assert imported.status_code == 202
    case = _case_by_last4(conn, lender["lender"], "OVRD")
    conn.execute("UPDATE collection_case SET branch_id = %s WHERE id = %s", (lender["branches"]["Alpha"], case["id"]))
    conn.commit()
    assert case["track"] == "FIELD"

    # Out-of-branch L2 is forbidden.
    forbidden = client.post(
        f"/api/cases/{case['id']}/track-override",
        headers=l2_bravo,
        json={"version": case["version"], "track": "DIGITAL", "reason_code": "HARDSHIP"},
    )
    assert forbidden.status_code == 403

    # OTHER requires reason_text.
    bad_other = client.post(
        f"/api/cases/{case['id']}/track-override",
        headers=l2_alpha,
        json={"version": case["version"], "track": "DIGITAL", "reason_code": "OTHER", "reason_text": "   "},
    )
    assert bad_other.status_code == 400

    # Valid override pins DIGITAL for 30 days.
    pinned_resp = client.post(
        f"/api/cases/{case['id']}/track-override",
        headers=l2_alpha,
        json={"version": case["version"], "track": "DIGITAL", "reason_code": "HARDSHIP", "reason_text": "Medical emergency"},
    )
    assert pinned_resp.status_code == 200, pinned_resp.text
    detail = pinned_resp.json()
    assert detail["track"] == "DIGITAL"
    assert detail["track_pin_reason"] == "HARDSHIP"
    assert detail["track_pin_text"] == "Medical emergency"
    assert detail["track_pinned_by"] is not None
    assert detail["track_pinned_until"] is not None
    assert any(item["kind"] == "TRACK" for item in detail["timeline"])

    pinned_until = datetime.fromisoformat(detail["track_pinned_until"])
    delta = pinned_until - datetime(2026, 12, 10, 10, 0, tzinfo=UTC)
    assert timedelta(days=29, hours=23) <= delta <= timedelta(days=30, minutes=2)

    # Stale version returns 409 STALE_VERSION.
    stale = client.post(
        f"/api/cases/{case['id']}/track-override",
        headers=l2_alpha,
        json={"version": case["version"], "track": "FIELD", "reason_code": "WRONG_SCORE"},
    )
    assert stale.status_code == 409
    assert stale.json()["code"] == "STALE_VERSION"

    # While pinned (+20 days + nightly ageing / rescore), automatic moves are suspended.
    _set_simulated_now(client, l1, "2026-12-30T10:00:00Z")
    classification.age_open_cases(conn, lender_id=lender["lender"])
    conn.commit()
    still_pinned = _case_by_last4(conn, lender["lender"], "OVRD")
    assert still_pinned["track"] == "DIGITAL"

    # Stale clear returns 409; valid O50 clears pin and immediately resumes auto-moves (moves back to FIELD).
    stale_clear = client.post(
        f"/api/cases/{case['id']}/track-override/clear",
        headers=l2_alpha,
        json={"version": still_pinned["version"] - 1},
    )
    assert stale_clear.status_code == 409

    cleared = client.post(
        f"/api/cases/{case['id']}/track-override/clear",
        headers=l2_alpha,
        json={"version": still_pinned["version"]},
    )
    assert cleared.status_code == 200, cleared.text
    cleared_detail = cleared.json()
    assert cleared_detail["track_pinned_until"] is None
    assert cleared_detail["track"] == "FIELD"

    # Override -> +31 days expiry hides pin badge on O4 and resumes auto-moves automatically without manual clear.
    re_pin = client.post(
        f"/api/cases/{case['id']}/track-override",
        headers=l2_alpha,
        json={"version": cleared_detail["version"], "track": "DIGITAL", "reason_code": "RELATIONSHIP"},
    )
    assert re_pin.status_code == 200
    _set_simulated_now(client, l1, "2027-02-01T10:00:00Z")
    expired_view = client.get(f"/api/cases/{case['id']}", headers=l1).json()
    assert expired_view["track_pinned_until"] is None
    classification.age_open_cases(conn, lender_id=lender["lender"])
    conn.commit()
    assert _case_by_last4(conn, lender["lender"], "OVRD")["track"] == "FIELD"

    audit_rows = [
        row for row in events(conn, lender["lender"])
        if row["entity"] == "collection_case" and row["entity_id"] == case["id"]
    ]
    actions = [row["action"] for row in audit_rows]
    assert "TRACK_OVERRIDE_SET" in actions
    assert "TRACK_OVERRIDE_CLEARED" in actions


def test_r03_ac4_l2_gets_403_and_l1_versions_track_threshold_with_audit(conn, client):
    lender = seed_lender(conn, "r03-ac4", PASSWORD)
    conn.commit()
    l1 = sign_in(client, lender["users"]["l1.north"][1])
    l2 = sign_in(client, lender["users"]["l2.alpha"][1])
    ex = sign_in(client, lender["users"]["exec"][1])
    _set_simulated_now(client, l1, "2026-12-10T10:00:00Z")

    tree = client.get("/api/org-units", headers=l1).json()
    pl = next(p for p in tree["portfolios"] if p["code"] == "PL")

    # Seed one medium-high case (~55 pts: DPD 65 -> 30 + 3 bounces -> 15 + 1 missed -> 5 + silence -> 10 = 60).
    imported = post_import(
        client,
        l1,
        csv_bytes([
            make_row(
                "LN-R03-THRES",
                phone="+919800002301",
                oldest_unpaid_due_date="2026-10-07",
                bounce_count="3",
                missed_emis="1",
                overdue_principal="200000",
            )
        ]),
    )
    assert imported.status_code == 202
    case = _case_by_last4(conn, lender["lender"], "HRES")
    assert case["latest_score_value"] == 60
    assert case["track"] == "DIGITAL"

    # O94 allowed for L2, L1, EXEC.
    assert client.get(f"/api/portfolios/{pl['id']}/rules", headers=l2).status_code == 200
    assert client.get(f"/api/portfolios/{pl['id']}/rules", headers=ex).status_code == 200

    # L2 and EXEC get 403 on O17.
    assert client.put(f"/api/portfolios/{pl['id']}/rules/TRACK_THRESHOLD", headers=l2, json={"params": {"threshold": 55}}).status_code == 403
    assert client.put(f"/api/portfolios/{pl['id']}/rules/TRACK_THRESHOLD", headers=ex, json={"params": {"threshold": 55}}).status_code == 403

    # Bounds check: -1, 101, float rejected with 422 OUT_OF_RANGE.
    for bad in (-1, 101, 55.5):
        r_bad = client.put(f"/api/portfolios/{pl['id']}/rules/TRACK_THRESHOLD", headers=l1, json={"params": {"threshold": bad}})
        assert r_bad.status_code == 422
        assert r_bad.json()["code"] == "OUT_OF_RANGE"

    # L1 creates v2 TRACK_THRESHOLD = 55 -> writes version=2, audit event, and moves score-60 case to FIELD.
    upd = client.put(
        f"/api/portfolios/{pl['id']}/rules/TRACK_THRESHOLD",
        headers=l1,
        json={"params": {"threshold": 55}},
    )
    assert upd.status_code == 200, upd.text
    rule = upd.json()
    assert rule["version"] == 2
    assert rule["params"] == {"threshold": 55}
    assert rule["active"] is True
    moved_hres = _case_by_last4(conn, lender["lender"], "HRES")
    assert moved_hres["track"] == "FIELD"
    assert moved_hres["version"] == case["version"] + 1

    rule_events = [
        ev for ev in events(conn, lender["lender"])
        if ev["entity"] == "portfolio_rule" and str(ev["entity_id"]) == rule["id"]
    ]
    assert any(ev["action"] == "PORTFOLIO_RULE_CHANGED" for ev in rule_events)


def test_r03_ac5_paid_closed_leave_both_tracks_and_disputed_keeps_track(conn, client):
    lender = seed_lender(conn, "r03-ac5", PASSWORD)
    conn.commit()
    l1 = sign_in(client, lender["users"]["l1.north"][1])
    _set_simulated_now(client, l1, "2026-12-10T10:00:00Z")

    imported = post_import(
        client,
        l1,
        csv_bytes([
            make_row("LN-R03-PAID", phone="+919800002401", oldest_unpaid_due_date="2026-09-01", missed_emis="4", overdue_principal="200000", overdue_interest="0"),
            make_row("LN-R03-CLOS", phone="+919800002402", oldest_unpaid_due_date="2026-11-26", missed_emis="1", overdue_principal="200000", overdue_interest="0"),
            make_row("LN-R03-DISP", phone="+919800002403", oldest_unpaid_due_date="2026-11-26", missed_emis="1", overdue_principal="200000", overdue_interest="0"),
        ]),
    )
    assert imported.status_code == 202

    c_paid = _case_by_last4(conn, lender["lender"], "PAID")
    c_closed = _case_by_last4(conn, lender["lender"], "CLOS")
    c_disp = _case_by_last4(conn, lender["lender"], "DISP")
    assert c_paid["track"] == "FIELD"
    assert c_closed["track"] == "DIGITAL"
    assert c_disp["track"] == "DIGITAL"

    # Move DISPUTED via transition_case -> keeps DIGITAL track (R03-BR5).
    case_state.transition_case(
        conn,
        lender_id=lender["lender"],
        case_id=c_disp["id"],
        to_status="DISPUTED",
        cause="DISPUTE_RAISED",
        actor_id=lender["users"]["l2.alpha"][0],
        actor_role="L2",
    )
    # Full confirmed payment makes PAID case UNROUTED.
    case_state.apply_confirmed_payment(
        conn,
        lender_id=lender["lender"],
        case_id=c_paid["id"],
        amount=200000,
        source="WEBHOOK",
        gateway_payment_id="pay_r03_ac5_paid",
    )
    conn.commit()
    assert _case_by_last4(conn, lender["lender"], "PAID")["track"] == "UNROUTED"

    # Closing via O51 leaves track UNROUTED and rejects subsequent track override with 422 STATUS_LOCKED.
    close_res = client.post(
        f"/api/cases/{c_closed['id']}/close",
        headers=l1,
        json={"version": c_closed["version"], "close_reason": "SETTLED", "reason": "Settled in full"},
    )
    assert close_res.status_code == 200
    assert close_res.json()["track"] == "UNROUTED"
    assert close_res.json()["status"] == "CLOSED"

    locked = client.post(
        f"/api/cases/{c_closed['id']}/track-override",
        headers=l1,
        json={"version": close_res.json()["version"], "track": "FIELD", "reason_code": "HARDSHIP"},
    )
    assert locked.status_code == 422
    assert locked.json()["code"] == "STATUS_LOCKED"

    # DISPUTED keeps its track even after simulated 16 days and nightly ageing.
    _set_simulated_now(client, l1, "2026-12-26T10:00:00Z")
    classification.age_open_cases(conn, lender_id=lender["lender"])
    conn.commit()
    disp_after = _case_by_last4(conn, lender["lender"], "DISP")
    assert disp_after["status"] == "DISPUTED"
    assert disp_after["track"] == "DIGITAL"
