"""R12 W02 Executive, Regional, and Branch Dashboards: AC1–AC4 checks from Test Plan §2."""

import json
import threading
import uuid
from datetime import datetime, time, timedelta

from app.domain import agent_auth_service, allocation_service, case_state, classification, demo_service, pii
from app.domain.auth import principal_of
from app.domain.classification import IST
from app.domain.imports_service import run_import_batch
from app.domain.seed_generator import csv_bytes, scripted_row
from app.seed import ALL_SKILLS, seed_lender
from tests.conftest import PASSWORD, sign_in


def _add_pincodes(admin):
    rows = (
        ("411001", "Pune", "Maharashtra", 73.8567, 18.5204),
        ("411002", "Pune", "Maharashtra", 73.8610, 18.5150),
        ("226001", "Lucknow", "Uttar Pradesh", 80.9462, 26.8467),
    )
    for pin, dist, state, lon, lat in rows:
        admin.execute(
            "INSERT INTO pincode (pincode, district, state, centroid) VALUES (%s, %s, %s,"
            " ST_SetSRID(ST_MakePoint(%s, %s), 4326)::geography) ON CONFLICT DO NOTHING",
            (pin, dist, state, lon, lat),
        )
    admin.commit()


def _create_agent(conn, *, lender_id, branch_id, email, name, pincode):
    uid = conn.execute(
        "INSERT INTO app_user (lender_id, role, org_unit_id, name, email, phone, password_hash)"
        " VALUES (%s, 'AGENT', %s, %s, %s, '+919800099001', 'hash') RETURNING id",
        (lender_id, branch_id, name, email),
    ).fetchone()["id"]
    today = classification.effective_today(conn, lender_id)
    conn.execute(
        """
        INSERT INTO agent_profile (
          user_id, lender_id, iibf_cert_no, iibf_valid_until, engaged_before_effective_date,
          capacity, home_pincode, skills, id_card_no, auth_letter_ref, authorised_from, authorised_until, photo_ref
        ) VALUES (%s, %s, 'IIBF-R12', %s, false, 25, %s, %s, 'ID-R12', 'AUTH-R12', %s, %s, 'photo.jpg')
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
    res = run_import_batch(conn, p=l1_p, filename="r12.csv", raw=csv_bytes(rows), as_of_date=today, is_synthetic=True)
    assert not res["rejected"], res
    out = {}
    for spec in rows_spec:
        loan = pii.find_loan_account(conn, l1_p.lender_id, spec["loan_account_no"])
        out[spec["loan_account_no"]] = conn.execute(
            "SELECT * FROM collection_case WHERE loan_account_id = %s",
            (loan["id"],),
        ).fetchone()
    return out


def _allocate(conn, manager_id, *, case, agent_id):
    mgr = _who(conn, manager_id)
    prop = conn.execute(
        """
        INSERT INTO allocation (lender_id, case_id, agent_id, method, state, eligibility, reason, created_at, created_by)
        VALUES (%s, %s, %s, 'MANUAL', 'PROPOSED', '{}'::jsonb, 'R12 test assign', now(), %s) RETURNING id
        """,
        (mgr.lender_id, case["id"], agent_id, mgr.user_id),
    ).fetchone()
    conn.execute("UPDATE collection_case SET track = 'FIELD' WHERE id = %s", (case["id"],))
    res = allocation_service.confirm(
        conn, mgr, items=[{"allocation_id": prop["id"], "case_version": case["version"], "notice_channel": "SMS"}],
    )
    assert res["confirmed"], res["failed"]


def _setup_r12_fixture(conn, admin):
    _add_pincodes(admin)
    a = seed_lender(conn, "r12", PASSWORD)
    lender = a["lender"]
    alpha, bravo, charlie = a["branches"]["Alpha"], a["branches"]["Bravo"], a["branches"]["Charlie"]
    l1_north = a["users"]["l1.north"][0]
    l2_alpha = a["users"]["l2.alpha"][0]

    # Pin simulated clock to 11:00 IST so CR-07 contact-window checks pass at any wall-clock hour.
    today = classification.effective_today(conn, lender)
    demo_service.set_simulated_time(
        conn, _who(conn, l1_north), datetime.combine(today, time(11, 0), IST)
    )

    for bid, pin in ((alpha, "411001"), (bravo, "411002"), (charlie, "226001")):
        conn.execute("INSERT INTO branch_pincode (lender_id, branch_id, pincode) VALUES (%s, %s, %s)", (lender, bid, pin))

    ag_alpha = _create_agent(
        conn, lender_id=lender, branch_id=alpha, email="ag.a@r12.example", name="Agent Alpha (synthetic)", pincode="411001",
    )
    ag_charlie = _create_agent(
        conn, lender_id=lender, branch_id=charlie, email="ag.c@r12.example", name="Agent Charlie (synthetic)", pincode="226001",
    )

    cases = _import_cases(
        conn,
        l1_north,
        [
            {"loan_account_no": "SYN-R12-001", "borrower_name": "Asha Patil", "phone": "+919822000101", "pincode": "411001", "state": "Maharashtra", "dpd": 15, "overdue_principal": 100_000},
            {"loan_account_no": "SYN-R12-002", "borrower_name": "Bala More", "phone": "+919822000102", "pincode": "411001", "state": "Maharashtra", "dpd": 45, "overdue_principal": 200_000},
            {"loan_account_no": "SYN-R12-003", "borrower_name": "Chetan Rao", "phone": "+919822000103", "pincode": "411001", "state": "Maharashtra", "dpd": 95, "overdue_principal": 300_000},
            {"loan_account_no": "SYN-R12-004", "borrower_name": "Deepa Joshi", "phone": "+919822000104", "pincode": "411002", "state": "Maharashtra", "dpd": 70, "overdue_principal": 400_000},
            {"loan_account_no": "SYN-R12-005", "borrower_name": "Esha Verma", "phone": "+919822000105", "pincode": "226001", "state": "Uttar Pradesh", "dpd": 50, "overdue_principal": 500_000, "portfolio_code": "MFI"},
        ],
    )
    # Allocate R12-001/002 to Alpha agent and R12-005 to Charlie agent.
    _allocate(conn, l2_alpha, case=cases["SYN-R12-001"], agent_id=ag_alpha)
    _allocate(conn, l2_alpha, case=cases["SYN-R12-002"], agent_id=ag_alpha)
    conn.commit()
    return {
        "lender_data": a,
        "lender": lender,
        "alpha": alpha,
        "bravo": bravo,
        "charlie": charlie,
        "north": a["regions"]["North"],
        "south": a["regions"]["South"],
        "ag_alpha": ag_alpha,
        "ag_charlie": ag_charlie,
        "cases": {k: conn.execute("SELECT * FROM collection_case WHERE id = %s", (v["id"],)).fetchone() for k, v in cases.items()},
    }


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


def test_r12_ac1_confirmed_only_unit_cost_missing_and_hand_worked_metrics(conn, admin, client):
    fx = _setup_r12_fixture(conn, admin)
    a = fx["lender_data"]
    lender = fx["lender"]
    l2_headers = sign_in(client, a["users"]["l2.alpha"][1])
    l1_headers = sign_in(client, a["users"]["l1.north"][1])

    # Before unit_costs are configured: cost_per_recovery is null with missing="UNIT_COSTS" (OQ-09, R12-AC1).
    initial = client.get("/api/dashboards/summary", headers=l2_headers)
    assert initial.status_code == 200, initial.text
    assert initial.json()["cost_per_recovery"] is None
    assert initial.json()["missing"] == "UNIT_COSTS"

    # Confirmed payment of ₹1,000 on R12-001 (full PAID) + PROVISIONAL cash ₹500 on R12-002 (excluded!).
    now = classification.effective_now(conn, lender)
    c1, c2, c3 = fx["cases"]["SYN-R12-001"], fx["cases"]["SYN-R12-002"], fx["cases"]["SYN-R12-003"]
    case_state.apply_confirmed_payment(
        conn, lender_id=lender, case_id=c1["id"], amount=100_000, source="WEBHOOK",
        gateway_payment_id="pay_r12_1", credited_agent_id=fx["ag_alpha"], confirmed_at=now,
    )
    conn.execute(
        """
        INSERT INTO payment (lender_id, case_id, borrower_id, source, amount, state, credited_agent_id,
                             collected_at, sync_result, deposit_due_at)
        VALUES (%s, %s, %s, 'CASH', 50_000, 'PROVISIONAL', %s, %s, 'APPLIED', %s)
        """,
        (lender, c2["id"], c2["borrower_id"], fx["ag_alpha"], now, now + timedelta(days=1)),
    )
    # R12-003 rolled worse within last 30 days (SMA_2 -> NPA).
    from app.domain import audit
    audit.record(
        conn, lender_id=lender, actor_id=fx["ag_alpha"], actor_role="SYSTEM", action="CASE_AGED",
        entity="collection_case", entity_id=c3["id"], org_unit_id=fx["alpha"],
        payload={"from_asset_tag": "SMA_2", "to_asset_tag": "NPA", "from_dpd": 85, "to_dpd": 95},
    )
    # One SMS nudge (₹0.25), one COMPLETED 120s bridged call (2 min * ₹1.50 = ₹3.00), one visit (₹50) in Alpha.
    conn.execute(
        """
        INSERT INTO contact_attempt (lender_id, case_id, borrower_id, kind, channel, status, guard_result, sent_at, created_at)
        VALUES (%s, %s, %s, 'NUDGE', 'SMS', 'SENT', 'ALLOW', %s, %s)
        """,
        (lender, c2["id"], c2["borrower_id"], now, now),
    )
    conn.execute(
        """
        INSERT INTO contact_attempt (lender_id, case_id, borrower_id, kind, channel, status, guard_result,
                                     requested_by, call_duration_s, created_at)
        VALUES (%s, %s, %s, 'CALL', 'BRIDGE', 'COMPLETED', 'ALLOW', %s, 120, %s)
        """,
        (lender, c2["id"], c2["borrower_id"], fx["ag_alpha"], now),
    )
    conn.execute(
        """
        INSERT INTO visit (lender_id, case_id, agent_id, lat, lng, geog, accuracy_m, accuracy_band,
                           fix_source, mocked, gps_time, device_time, uptime_ms, distance_m, sync_result, review_state)
        VALUES (%s, %s, %s, 18.52, 73.85, ST_SetSRID(ST_MakePoint(73.85, 18.52), 4326)::geography,
                10, 'GOOD', 'FRESH', false, %s, %s, 1000, 120, 'APPLIED', 'NOT_FLAGGED')
        """,
        (lender, c2["id"], fx["ag_alpha"], now, now),
    )
    conn.commit()

    # Configure unit costs via L1 O18.
    put_costs = client.put(
        "/api/settings/unit_costs",
        headers=l1_headers,
        json={"value": {"sms": 0.25, "email": 0.1, "whatsapp": 0.5, "call_per_minute": 1.5, "visit": 50}},
    )
    assert put_costs.status_code == 200, put_costs.text

    summary = client.get("/api/dashboards/summary", headers=l2_headers)
    assert summary.status_code == 200, summary.text
    body = summary.json()

    # Alpha due = 100_000 + 200_000 + 300_000 = 600_000 paise; confirmed collected = 100_000 (provisional excluded!).
    assert body["collection_rate"]["collected_paise"] == 100_000
    assert body["collection_rate"]["due_paise"] == 600_000
    assert body["collection_rate"]["rate"] == round(100_000 / 600_000, 4)

    # 3 Alpha cases open in period; 1 reached PAID -> 1/3.
    assert body["resolution_rate"]["resolved_count"] == 1
    assert body["resolution_rate"]["open_count"] == 3
    assert body["resolution_rate"]["rate"] == round(1 / 3, 4)

    # Current open Alpha cases: R12-002 (dpd 45 -> SMA_1, 200k), R12-003 (dpd 95 -> NPA, 300k).
    ageing = {row["bucket"]: row for row in body["ageing"]}
    assert ageing["SMA_0"]["count"] == 0
    assert (ageing["SMA_1"]["count"], ageing["SMA_1"]["overdue_amount"]) == (1, 200_000)
    assert (ageing["NPA"]["count"], ageing["NPA"]["overdue_amount"]) == (1, 300_000)

    # 1 of 2 open cases rolled worse (R12-003).
    assert body["roll_rate"]["rolled_count"] == 1
    assert body["roll_rate"]["total_count"] == 2
    assert body["roll_rate"]["rate"] == 0.5

    # Cost = 3 SMS (2 allocation notices + 1 reminder: 0.75) + 2 min call (3.00) + 1 visit (50.00) = ₹53.75; recovered ₹1,000 -> ₹5.38 per ₹100.
    assert body["missing"] is None
    assert body["cost_per_recovery"]["total_cost_inr"] == 53.75
    assert body["cost_per_recovery"]["per_100_recovered_inr"] == 5.38
    assert body["cost_per_recovery"]["unit_costs_label"] == "demo value"

    # Today block counts verified check-in, call, confirmed payment (excludes provisional).
    assert body["today"]["visits_count"] == 1
    assert body["today"]["calls_count"] == 1
    assert body["today"]["payments_count"] == 1
    assert body["today"]["payments_amount_paise"] == 100_000


def test_r12_ac2_role_scopes_exec_hides_pins_and_out_of_scope_403(conn, admin, client):
    fx = _setup_r12_fixture(conn, admin)
    a = fx["lender_data"]
    lender = fx["lender"]
    now = classification.effective_now(conn, lender)

    # Also verify unmapped (branch_id IS NULL) case counts for EXEC, never leaks into L1 North (R12-BR2),
    # and flagged visit is excluded from verified pins (R12-BR1).
    unmapped = _import_cases(
        conn,
        a["users"]["l1.north"][0],
        [{"loan_account_no": "SYN-R12-UNM", "phone": "+919822000199", "pincode": "411099", "state": "Maharashtra", "dpd": 12, "overdue_principal": 900_000}],
    )["SYN-R12-UNM"]
    assert unmapped["branch_id"] is None

    c1 = fx["cases"]["SYN-R12-001"]
    c5 = fx["cases"]["SYN-R12-005"]
    for case, agent_id, lat, lng, rev_state, sync_res in (
        (c1, fx["ag_alpha"], 18.5204, 73.8567, "NOT_FLAGGED", "APPLIED"),
        (c1, fx["ag_alpha"], 18.5500, 73.8900, "FLAGGED", "APPLIED"),
        (c5, fx["ag_charlie"], 26.8467, 80.9462, "NOT_FLAGGED", "APPLIED"),
    ):
        conn.execute(
            """
            INSERT INTO visit (lender_id, case_id, agent_id, lat, lng, geog, accuracy_m, accuracy_band,
                               fix_source, mocked, gps_time, device_time, uptime_ms, distance_m, sync_result, review_state)
            VALUES (%s, %s, %s, %s, %s, ST_SetSRID(ST_MakePoint(%s, %s), 4326)::geography,
                    12, 'GOOD', 'FRESH', false, %s, %s, 1000, 100, %s, %s)
            """,
            (lender, case["id"], agent_id, lat, lng, lng, lat, now, now, sync_res, rev_state),
        )
    conn.commit()

    l2_headers = sign_in(client, a["users"]["l2.alpha"][1])
    l1_headers = sign_in(client, a["users"]["l1.north"][1])
    exec_headers = sign_in(client, a["users"]["exec"][1])
    ag_headers = sign_in(client, a["users"]["ag_alpha"][1]) if "ag_alpha" in a["users"] else None

    # L2 sees only Alpha pins (borrower masked) and gets 403 for Bravo/Charlie.
    l2_res = client.get("/api/dashboards/summary", headers=l2_headers).json()
    assert l2_res["today"]["mode"] == "PINS"
    assert len(l2_res["today"]["pins"]) == 1
    assert l2_res["today"]["pins"][0]["branch_id"] == str(fx["alpha"])
    assert l2_res["today"]["pins"][0]["borrower_masked"] != "Asha Patil"
    assert "phone" not in json.dumps(l2_res)
    assert client.get(f"/api/dashboards/summary?org_unit_id={fx['bravo']}", headers=l2_headers).status_code == 403
    assert client.get(f"/api/dashboards/summary?org_unit_id={fx['charlie']}", headers=l2_headers).status_code == 403

    # L1 North sees North branches (Alpha, Bravo) ONLY and North pins; South branch -> 403.
    l1_res = client.get("/api/dashboards/summary", headers=l1_headers).json()
    assert [b["branch_id"] for b in l1_res["by_branch"]] == sorted(
        [str(fx["alpha"]), str(fx["bravo"])],
        key=lambda bid: next(r["branch_name"] for r in l1_res["by_branch"] if r["branch_id"] == bid),
    )
    assert l1_res["collection_rate"]["due_paise"] == 1_000_000  # Alpha 600k + Bravo 400k; excludes 900k unmapped!
    assert len(l1_res["today"]["pins"]) == 1  # flagged visit omitted from verified pins
    assert client.get(f"/api/dashboards/summary?org_unit_id={fx['alpha']}", headers=l1_headers).status_code == 200
    assert client.get(f"/api/dashboards/summary?org_unit_id={fx['charlie']}", headers=l1_headers).status_code == 403
    assert client.get(f"/api/dashboards/summary?org_unit_id={fx['south']}", headers=l1_headers).status_code == 403

    # EXEC sees whole lender broken down by region + portfolio with branch counts ONLY (no individual pins!).
    ex_res = client.get("/api/dashboards/summary", headers=exec_headers).json()
    assert ex_res["collection_rate"]["due_paise"] == 2_400_000  # EXEC includes whole lender incl. unmapped 900k
    assert [r["region_name"] for r in ex_res["by_region"]] == ["North", "South"]
    assert [pf["portfolio_code"] for pf in ex_res["by_portfolio"]] == ["MFI", "PL"]
    assert ex_res["today"]["mode"] == "BRANCH_COUNTS"
    assert ex_res["today"]["pins"] == []
    by_b = {b["branch_id"]: b for b in ex_res["today"]["branch_counts"]}
    assert by_b[str(fx["alpha"])]["visits_today"] == 1
    assert by_b[str(fx["charlie"])]["visits_today"] == 1
    assert ex_res["today"]["visits_count"] == 2

    # Another lender's org unit -> 403.
    other = seed_lender(conn, "r12-other", PASSWORD)
    conn.commit()
    assert client.get(f"/api/dashboards/summary?org_unit_id={other['branches']['Alpha']}", headers=exec_headers).status_code == 403
    assert ag_headers is None  # AG user signed via /agent/login, covered in test_r17


def test_r12_ac3_sse_streams_checkin_pin_and_exec_gets_branch_count_only(conn, admin, client, monkeypatch):
    fx = _setup_r12_fixture(conn, admin)
    a = fx["lender_data"]
    lender = fx["lender"]
    c1, c2 = fx["cases"]["SYN-R12-001"], fx["cases"]["SYN-R12-002"]

    l1_headers = sign_in(client, a["users"]["l1.north"][1])
    exec_headers = sign_in(client, a["users"]["exec"][1])

    monkeypatch.setattr(agent_auth_service.secrets, "randbelow", lambda _n: 123456)
    monkeypatch.setattr(agent_auth_service, "_send_otp", lambda _p, _o: None)
    assert client.post("/api/auth/device/otp", json={"phone": "+919800099001"}).status_code == 202
    reg = client.post("/api/auth/device/register", json={"phone": "+919800099001", "otp": "123456", "device_uid": "r12-dev"})
    assert reg.status_code == 201, reg.text
    ag_headers = {"Authorization": "Bearer " + reg.json()["access_token"]}

    now = classification.effective_now(conn, lender)
    # Mark active allocations past their 24 h cooling-off window (CR-03) so check-ins record as APPLIED & NOT_FLAGGED.
    conn.execute("UPDATE allocation SET visitable_from = confirmed_at - interval '1 hour' WHERE lender_id = %s AND state = 'ACTIVE'", (lender,))
    conn.commit()

    def push_visit(case_id):
        res = client.post(
            "/api/sync/push",
            headers=ag_headers,
            json={
                "rows": [
                    {
                        "client_uuid": str(uuid.uuid4()),
                        "action_type": "VISIT_CHECKIN",
                        "case_id": str(case_id),
                        "device_time": now.isoformat(),
                        "gps_time": now.isoformat(),
                        "uptime_ms": 5000,
                        "payload": {
                            "lat": 18.5204,
                            "lng": 73.8567,
                            "accuracy_m": 12.0,
                            "fix_source": "FRESH",
                            "mocked": False,
                        },
                    }
                ]
            },
        )
        assert res.status_code == 200, res.text
        assert res.json()["results"][0]["result"] == "APPLIED", res.json()

    # 1. L1 SSE receives live check-in pin after sync push.
    l1_events: list[dict] = []
    l1_conn = threading.Event()
    def listen_l1():
        with client.stream("GET", "/api/dashboards/live", headers=l1_headers) as resp:
            assert resp.status_code == 200
            l1_events.extend(_read_sse_events(resp, 1, on_connected=l1_conn))

    t1 = threading.Thread(target=listen_l1, daemon=True)
    t1.start()
    assert l1_conn.wait(timeout=5)
    push_visit(c1["id"])
    t1.join(timeout=5)
    assert len(l1_events) == 1
    assert l1_events[0]["event"] == "visit.recorded"
    assert l1_events[0]["data"]["pin"]["lat"] == 18.5204
    assert l1_events[0]["data"]["pin"]["branch_id"] == str(fx["alpha"])

    # 2. EXEC SSE receives aggregate branch delta ONLY, never individual check-in pins (R12-AC2, R12-AC3).
    ex_events: list[dict] = []
    ex_conn = threading.Event()
    def listen_exec():
        with client.stream("GET", "/api/dashboards/live", headers=exec_headers) as resp:
            assert resp.status_code == 200
            ex_events.extend(_read_sse_events(resp, 1, on_connected=ex_conn))

    t2 = threading.Thread(target=listen_exec, daemon=True)
    t2.start()
    assert ex_conn.wait(timeout=5)
    push_visit(c2["id"])
    t2.join(timeout=5)
    assert len(ex_events) == 1
    assert ex_events[0]["event"] == "visit.recorded"
    assert ex_events[0]["data"]["pin"] is None
    assert ex_events[0]["data"]["count_delta"] == 1


def test_r12_ac4_drilldowns_and_synthetic_banner_flag(conn, admin, client):
    fx = _setup_r12_fixture(conn, admin)
    a = fx["lender_data"]
    lender = fx["lender"]
    now = classification.effective_now(conn, lender)
    c1 = fx["cases"]["SYN-R12-001"]
    case_state.apply_confirmed_payment(
        conn, lender_id=lender, case_id=c1["id"], amount=100_000, source="WEBHOOK",
        gateway_payment_id="pay_r12_drill", credited_agent_id=fx["ag_alpha"], confirmed_at=now,
    )
    conn.commit()

    exec_headers = sign_in(client, a["users"]["exec"][1])
    l1_headers = sign_in(client, a["users"]["l1.north"][1])
    res = client.get("/api/dashboards/summary", headers=exec_headers).json()
    assert res["is_synthetic"] is True

    # Verify call drilldown uses CALL_COMPLETED (telephony_service) and returns 200.
    assert res["today"]["drilldown"]["calls"]["params"]["action"] == "CALL_COMPLETED"

    # Every metric drilldown path is callable via O3 or O24 and returns matching records.
    for path in (
        res["collection_rate"]["drilldown"]["path"],
        res["resolution_rate"]["drilldown"]["path"],
        res["roll_rate"]["drilldown"]["path"],
        res["ageing"][1]["drilldown"]["path"],
        res["by_region"][0]["drilldown"]["path"],
        res["by_portfolio"][0]["drilldown"]["path"],
        res["today"]["drilldown"]["visits"]["path"],
        res["today"]["drilldown"]["calls"]["path"],
        res["today"]["drilldown"]["payments"]["path"],
    ):
        r = client.get(f"/api{path}", headers=exec_headers)
        assert r.status_code == 200, (path, r.text)
        assert "items" in r.json()

    l1_res = client.get("/api/dashboards/summary", headers=l1_headers).json()
    r_branch = client.get(f"/api{l1_res['by_branch'][0]['drilldown']['path']}", headers=l1_headers)
    assert r_branch.status_code == 200 and len(r_branch.json()["items"]) >= 1
