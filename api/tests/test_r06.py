"""R06 Visit and Location Tracking & CR-20 (Test Plan §2–§3; R06-BR1 to R06-BR9, CR-20, R15-BR5)."""
from datetime import UTC, datetime, timedelta
import uuid

import pytest

from app.domain import agent_auth_service, sync_service
from app.domain.classification import IST
from app.seed import seed_lender
from tests.conftest import PASSWORD, events, sign_in
from tests.test_r01 import csv_bytes, make_row, post_import
from tests.test_r04 import CENTROIDS, add_agent, put_pins, reassign, set_time
from tests.test_r07 import pull as sync_pull, push as sync_push, row as sync_row


def _setup_field_agent(conn, client, admin, slug="r06"):
    """Seed one lender with PostGIS centroids, IST window time, two field cases, and one registered agent device."""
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

    agent_id = add_agent(conn, a, "Field Agent", home="411001", skills=("STANDARD", "SMA_0", "SMA_1", "SMA_2", "NPA"))
    conn.execute("UPDATE app_user SET phone = '+919800001616' WHERE id = %s", (agent_id,))
    conn.commit()

    r_imp = post_import(
        client,
        l1,
        csv_bytes([
            make_row("LN-R06-0001", phone="+919800006001", pincode="411001", oldest_unpaid_due_date="2026-08-12",
                     bounce_count="3", missed_emis="3", overdue_principal="500000", overdue_interest="50000", penal_charges="0"),
            make_row("LN-R06-0002", phone="+919800006002", pincode="411001", oldest_unpaid_due_date="2026-09-06",
                     bounce_count="3", missed_emis="3", overdue_principal="600000", overdue_interest="40000", penal_charges="0"),
        ]),
    )
    assert r_imp.status_code == 202, r_imp.text
    case_by_last4 = {
        row["last4"]: row["id"]
        for row in conn.execute(
            """SELECT l.loan_account_last4 AS last4, c.id FROM collection_case c
               JOIN loan_account l ON l.id = c.loan_account_id WHERE c.lender_id = %s""",
            (a["lender"],),
        ).fetchall()
    }
    conn.execute("UPDATE collection_case SET track = 'FIELD' WHERE lender_id = %s", (a["lender"],))
    conn.commit()

    # Reassign back on 2026-12-04 so visitable_from (+24h) is already in the past on 2026-12-14.
    set_time(client, l1, "11:00", "2026-12-04")
    for last4 in ("0001", "0002"):
        assert reassign(client, l2, conn, case_by_last4[last4], agent_id).status_code == 201
    set_time(client, l1, "11:00", "2026-12-14")

    from app.domain import agent_auth_service as auth_svc
    monkeypatch_otp = (auth_svc.secrets.randbelow, auth_svc._send_otp)
    auth_svc.secrets.randbelow = lambda _n: 123456
    auth_svc._send_otp = lambda _p, _o: None
    try:
        assert client.post("/api/auth/device/otp", json={"phone": "+919800001616"}).status_code == 202
        reg = client.post(
            "/api/auth/device/register",
            json={"phone": "+919800001616", "otp": "123456", "device_uid": f"dev-{slug}"},
        )
        assert reg.status_code == 201, reg.text
    finally:
        auth_svc.secrets.randbelow, auth_svc._send_otp = monkeypatch_otp

    agent_headers = {"Authorization": "Bearer " + reg.json()["access_token"]}
    return a, l1, l2, agent_id, case_by_last4, agent_headers


def _visit_row(
    case_id,
    *,
    lat=18.5204,
    lng=73.8567,
    accuracy_m=18.0,
    fix_source="FRESH",
    mocked=False,
    device_time="2026-12-14T05:35:00Z",  # 11:05 IST
    gps_time="2026-12-14T05:35:00Z",
    uptime_ms=42000,
    key=None,
):
    payload = {
        "lat": lat,
        "lng": lng,
        "accuracy_m": accuracy_m,
        "fix_source": fix_source,
        "mocked": mocked,
    }
    row = sync_row(case_id, "VISIT_CHECKIN", payload, key=key)
    row["device_time"] = device_time
    row["gps_time"] = gps_time
    row["uptime_ms"] = uptime_ms
    return row


# R06-AC1 & R06-AC5 (server idempotency) ---------------------------------------------------------------


def test_r06_ac1_ac5_visit_checkin_stores_fields_dedupes_and_syncs_in_v3(conn, client, admin):
    """R06-BR1/BR2/BR8/BR9: VISIT_CHECKIN stores GPS/device/uptime fields, computes distance, moves case, and pulls."""
    a, _l1, l2, agent_id, cases, headers = _setup_field_agent(conn, client, admin, "r06-ac1")
    case_id = cases["0001"]
    visit_uuid = uuid.uuid4()
    visit = _visit_row(case_id, accuracy_m=18.0, key=visit_uuid)

    # First push applies; immediate double-tap (same client_uuid) returns DUPLICATE with one visit stored (R06-AC5).
    assert sync_push(client, headers, [visit]) == [("APPLIED", None)]
    assert sync_push(client, headers, [visit]) == [("DUPLICATE", None)]

    stored = conn.execute("SELECT * FROM visit WHERE case_id = %s", (case_id,)).fetchall()
    assert len(stored) == 1
    row = stored[0]
    assert row["id"] == visit_uuid
    assert row["agent_id"] == agent_id
    assert float(row["lat"]) == pytest.approx(18.5204, abs=1e-5)
    assert float(row["lng"]) == pytest.approx(73.8567, abs=1e-5)
    assert float(row["accuracy_m"]) == 18.0
    assert row["accuracy_band"] == "GOOD"
    assert row["fix_source"] == "FRESH"
    assert row["mocked"] is False
    assert row["gps_time"] == datetime(2026, 12, 14, 5, 35, tzinfo=UTC)
    assert row["device_time"] == datetime(2026, 12, 14, 5, 35, tzinfo=UTC)
    assert row["uptime_ms"] == 42000
    assert row["received_at"] is not None
    assert row["distance_m"] == 0
    assert row["flags"] == []
    assert row["sync_result"] == "APPLIED"
    assert row["review_state"] == "NOT_FLAGGED"

    # Case transitions OPEN -> IN_PROGRESS and records audit + outbox + W04 timeline item.
    case_row = conn.execute("SELECT status FROM collection_case WHERE id = %s", (case_id,)).fetchone()
    assert case_row["status"] == "IN_PROGRESS"
    assert any(e["action"] == "VISIT_RECORDED" and e["device_id"] is not None for e in events(conn, a["lender"]))
    ev = conn.execute("SELECT type FROM event_outbox WHERE case_id = %s ORDER BY seq", (case_id,)).fetchall()
    assert "visit.recorded" in [e["type"] for e in ev]

    detail = client.get(f"/api/cases/{case_id}", headers=l2).json()
    assert any(item["kind"] == "VISIT" and item["id"] == str(visit_uuid) for item in detail["timeline"])

    # Schema v3 pull carries visits, borrower pincode centroid coords, and lender far_visit_km setting.
    pulled = sync_pull(client, headers, schema_version=sync_service.SCHEMA_VERSION)
    assert pulled.status_code == 200, pulled.text
    body = pulled.json()
    assert body["far_visit_km"] == 5.0
    pulled_case = next(c for c in body["changes"]["cases"]["updated"] if c["id"] == str(case_id))
    assert float(pulled_case["pin_lat"]) == pytest.approx(18.5204, abs=1e-4)
    assert float(pulled_case["pin_lng"]) == pytest.approx(73.8567, abs=1e-4)
    assert len(body["changes"]["visits"]["updated"]) == 1
    assert body["changes"]["visits"]["updated"][0]["accuracy_band"] == "GOOD"


# R06-AC2 ------------------------------------------------------------------------------------------------


def test_r06_ac2_last_known_poor_and_no_fix_are_never_blocked(conn, client, admin):
    """R06-BR2/BR3: LAST_KNOWN and POOR fixes save cleanly; NONE fix is never blocked and flags NO_FIX without escalation."""
    a, _l1, _l2, _agent_id, cases, headers = _setup_field_agent(conn, client, admin, "r06-ac2")
    c1, c2 = cases["0001"], cases["0002"]

    v_last = _visit_row(c1, accuracy_m=120.0, fix_source="LAST_KNOWN", device_time="2026-12-14T05:35:00Z", gps_time="2026-12-14T05:33:00Z")
    v_poor = _visit_row(c2, accuracy_m=350.0, fix_source="FRESH", device_time="2026-12-14T05:55:00Z", gps_time="2026-12-14T05:55:00Z")
    v_none_id = uuid.uuid4()
    v_none = sync_row(c1, "VISIT_CHECKIN", {"fix_source": "NONE", "mocked": False}, key=v_none_id)
    v_none["device_time"] = "2026-12-14T06:20:00Z"
    v_none["gps_time"] = None
    v_none["uptime_ms"] = 99000

    assert sync_push(client, headers, [v_last, v_poor, v_none]) == [
        ("APPLIED", None),
        ("APPLIED", None),
        ("APPLIED", None),
    ]

    rows = {r["id"]: r for r in conn.execute("SELECT * FROM visit WHERE lender_id = %s", (a["lender"],)).fetchall()}
    r_last = rows[uuid.UUID(v_last["client_uuid"])]
    assert (r_last["fix_source"], r_last["accuracy_band"], r_last["flags"], r_last["review_state"]) == (
        "LAST_KNOWN", "WEAK", [], "NOT_FLAGGED",
    )
    r_poor = rows[uuid.UUID(v_poor["client_uuid"])]
    assert (r_poor["fix_source"], r_poor["accuracy_band"], r_poor["flags"], r_poor["review_state"]) == (
        "FRESH", "POOR", [], "NOT_FLAGGED",
    )
    r_none = rows[v_none_id]
    assert (r_none["fix_source"], r_none["accuracy_band"], r_none["distance_m"], r_none["flags"], r_none["review_state"]) == (
        "NONE", "NONE", None, ["NO_FIX"], "FLAGGED",
    )
    assert r_none["lat"] is None and r_none["lng"] is None and r_none["accuracy_m"] is None and r_none["gps_time"] is None
    assert conn.execute("SELECT count(*) AS n FROM escalation WHERE case_id = %s", (c1,)).fetchone()["n"] == 0
    flagged_out = conn.execute(
        "SELECT entity_id, payload FROM event_outbox WHERE case_id = %s AND type = 'visit.flagged'", (c1,)
    ).fetchall()
    assert len(flagged_out) == 1 and flagged_out[0]["entity_id"] == v_none_id


# R06-AC3 ------------------------------------------------------------------------------------------------


def test_r06_ac3_flags_far_mocked_and_clock_mismatch(conn, client, admin):
    """R06-BR4/BR5/BR6: FAR subtracts accuracy & uses far_visit_km; MOCK_LOCATION escalates to L2; CLOCK_MISMATCH > 5 min."""
    a, l1, _l2, _agent_id, cases, headers = _setup_field_agent(conn, client, admin, "r06-ac3")
    c1, c2 = cases["0001"], cases["0002"]

    # 1. Poor accuracy ~6 km away: 6,000 m - 1,500 m <= 5,000 m -> NOT FAR (R06-BR5).
    v_fuzzy = _visit_row(c1, lat=18.5204, lng=73.9135, accuracy_m=1500.0, device_time="2026-12-14T05:35:00Z", gps_time="2026-12-14T05:35:00Z")
    # 2. ~31 km away (411003 centroid) with 20 m accuracy -> FAR, goes to W09 without escalation.
    v_far = _visit_row(c1, lat=18.5204, lng=74.15, accuracy_m=20.0, device_time="2026-12-14T06:00:00Z", gps_time="2026-12-14T06:00:00Z")
    # 3. Mocked near pin -> MOCK_LOCATION + FLAGGED_VISIT escalation to branch L2 (R06-BR4).
    v_mock = _visit_row(c2, mocked=True, device_time="2026-12-14T06:05:00Z", gps_time="2026-12-14T06:05:00Z")
    # 4. Exact 5 min diff -> NOT CLOCK_MISMATCH; 5 min 1 sec diff -> CLOCK_MISMATCH (R06-BR6).
    v_edge = _visit_row(c2, device_time="2026-12-14T06:35:00Z", gps_time="2026-12-14T06:30:00Z")
    v_clk = _visit_row(c2, device_time="2026-12-14T07:05:01Z", gps_time="2026-12-14T07:00:00Z")

    assert sync_push(client, headers, [v_fuzzy, v_far, v_mock, v_edge, v_clk]) == [("APPLIED", None)] * 5
    visits = {r["id"]: r for r in conn.execute("SELECT * FROM visit WHERE lender_id = %s", (a["lender"],)).fetchall()}

    assert visits[uuid.UUID(v_fuzzy["client_uuid"])]["flags"] == []
    assert visits[uuid.UUID(v_far["client_uuid"])]["flags"] == ["FAR"]
    assert visits[uuid.UUID(v_far["client_uuid"])]["review_state"] == "FLAGGED"
    assert visits[uuid.UUID(v_edge["client_uuid"])]["flags"] == []
    assert visits[uuid.UUID(v_clk["client_uuid"])]["flags"] == ["CLOCK_MISMATCH"]

    mock_row = visits[uuid.UUID(v_mock["client_uuid"])]
    assert mock_row["flags"] == ["MOCK_LOCATION"] and mock_row["review_state"] == "FLAGGED"
    esc = conn.execute("SELECT * FROM escalation WHERE lender_id = %s", (a["lender"],)).fetchall()
    assert len(esc) == 1
    assert (esc[0]["cause"], esc[0]["source_entity"], esc[0]["source_id"], esc[0]["level"], esc[0]["state"]) == (
        "FLAGGED_VISIT", "visit", uuid.UUID(v_mock["client_uuid"]), "L2", "OPEN",
    )

    # Custom per-lender far_visit_km=2 makes 411002 (~5 km away) count as FAR, and sync pull carries 2.0.
    assert client.put("/api/settings/far_visit_km", headers=l1, json={"value": {"km": 2}}).status_code == 200
    v_custom = _visit_row(c1, lat=18.5204, lng=73.9041, accuracy_m=20.0, device_time="2026-12-14T07:30:00Z", gps_time="2026-12-14T07:30:00Z")
    assert sync_push(client, headers, [v_custom]) == [("APPLIED", None)]
    assert conn.execute("SELECT flags FROM visit WHERE id = %s", (v_custom["client_uuid"],)).fetchone()["flags"] == ["FAR"]
    assert sync_pull(client, headers, schema_version=sync_service.SCHEMA_VERSION).json()["far_visit_km"] == 2.0


def test_r06_sync_rechecks_contact_window_visitable_from_and_conduct_block(conn, client, admin):
    """R06-BR6/BR7, R11-BR7: offline CR-01/CR-03 breaches apply as FLAGGED_VIOLATION + LATE_VIOLATION; conduct blocks."""
    a, _l1, _l2, _agent_id, cases, headers = _setup_field_agent(conn, client, admin, "r06-guard")
    c1, c2 = cases["0001"], cases["0002"]

    # Outside window on gps_time (21:00 IST = 15:30Z) even though device clock claims 11:00 IST (05:30Z).
    v_late = _visit_row(c1, device_time="2026-12-14T05:30:00Z", gps_time="2026-12-14T15:30:00Z")
    # Before visitable_from on c2.
    conn.execute("UPDATE allocation SET visitable_from = timestamptz '2026-12-20T05:30:00Z' WHERE case_id = %s AND state = 'ACTIVE'", (c2,))
    conn.commit()
    v_early = _visit_row(c2, device_time="2026-12-14T06:00:00Z", gps_time="2026-12-14T06:00:00Z")

    res = sync_push(client, headers, [v_late, v_early])
    assert [r for r, _ in res] == ["FLAGGED_VIOLATION", "FLAGGED_VIOLATION"]
    late_row = conn.execute("SELECT sync_result, rule_ids, flags FROM visit WHERE id = %s", (v_late["client_uuid"],)).fetchone()
    assert late_row["sync_result"] == "FLAGGED_VIOLATION"
    assert set(late_row["rule_ids"]) == {"CR-01"}
    assert "CLOCK_MISMATCH" in late_row["flags"]
    early_row = conn.execute("SELECT sync_result, rule_ids FROM visit WHERE id = %s", (v_early["client_uuid"],)).fetchone()
    assert (early_row["sync_result"], early_row["rule_ids"]) == ("FLAGGED_VIOLATION", ["CR-03"])
    assert conn.execute("SELECT count(*) AS n FROM escalation WHERE lender_id = %s AND cause = 'LATE_VIOLATION'", (a["lender"],)).fetchone()["n"] == 2

    # Open AGENT_CONDUCT dispute refuses new VISIT_CHECKIN cleanly.
    assert sync_push(client, headers, [sync_row(c1, "DISPUTE", {"type": "AGENT_CONDUCT"})]) == [("APPLIED", None)]
    assert sync_push(client, headers, [_visit_row(c1, device_time="2026-12-14T06:30:00Z", gps_time="2026-12-14T06:30:00Z")])[0][0] == "REJECTED_INVALID"


# R06-AC4 & W09 Review Queue ---------------------------------------------------------------------------


def test_r06_ac4_l2_lists_flagged_visits_and_reviews_accepted_or_queried(conn, client, admin):
    """O69, O70, R06-BR9: branch-scoped W09 review queue shows pin/centroid/distance/times; L2 marks ACCEPTED/QUERIED."""
    a, l1, l2_alpha, agent_id, cases, headers = _setup_field_agent(conn, client, admin, "r06-ac4")
    c1, c2 = cases["0001"], cases["0002"]
    l2_bravo = sign_in(client, a["users"]["l2.bravo"][1])
    exe = sign_in(client, a["users"]["exec"][1])

    v_clean = _visit_row(c1, accuracy_m=15.0, device_time="2026-12-14T05:35:00Z", gps_time="2026-12-14T05:35:00Z")
    v_far = _visit_row(c1, lat=18.5204, lng=74.15, accuracy_m=20.0, device_time="2026-12-14T06:00:00Z", gps_time="2026-12-14T06:00:00Z")
    v_mock = _visit_row(c2, mocked=True, device_time="2026-12-14T06:20:00Z", gps_time="2026-12-14T06:20:00Z")
    assert sync_push(client, headers, [v_clean, v_far, v_mock]) == [("APPLIED", None)] * 3

    # Log outcome linked to v_far so W09 shows outcome (R06-BR9).
    assert sync_push(client, headers, [
        sync_row(c1, "OUTCOME", {"visit_id": v_far["client_uuid"], "who_reached": "BORROWER", "result": "PROMISED"}),
    ]) == [("APPLIED", None)]

    # Default GET /api/visits returns FLAGGED visits in L2's branch only (excludes NOT_FLAGGED clean visit).
    r = client.get("/api/visits", headers=l2_alpha)
    assert r.status_code == 200, r.text
    items = r.json()["items"]
    assert {item["id"] for item in items} == {v_far["client_uuid"], v_mock["client_uuid"]}
    far_item = next(i for i in items if i["id"] == v_far["client_uuid"])
    assert far_item["accuracy_band"] == "GOOD"
    assert far_item["fix_source"] == "FRESH"
    assert far_item["flags"] == ["FAR"]
    assert far_item["distance_m"] > 30000
    assert far_item["centroid"]["lat"] == pytest.approx(18.5204, abs=1e-4)
    assert far_item["centroid"]["lng"] == pytest.approx(73.8567, abs=1e-4)
    assert far_item["gps_time"] is not None and far_item["received_at"] is not None
    assert far_item["sync_delay_s"] >= 0
    assert far_item["agent"]["id"] == str(agent_id)
    assert far_item["outcome"] == {"who_reached": "BORROWER", "result": "PROMISED"}

    # Date / agent / cursor / review_state filters work.
    by_agent = client.get(f"/api/visits?agent_id={agent_id}&review_state=ALL&limit=2", headers=l2_alpha)
    assert by_agent.status_code == 200 and len(by_agent.json()["items"]) == 2
    assert by_agent.json()["next_cursor"] is not None
    page2 = client.get(f"/api/visits?agent_id={agent_id}&review_state=ALL&limit=2&cursor={by_agent.json()['next_cursor']}", headers=l2_alpha)
    assert page2.status_code == 200 and len(page2.json()["items"]) == 1

    # Other branch L2 sees empty queue and cannot review Alpha's visit; L1 & EXEC get 403.
    assert client.get("/api/visits", headers=l2_bravo).json()["items"] == []
    assert client.get("/api/visits", headers=l1).status_code == 403
    assert client.get("/api/visits", headers=exe).status_code == 403
    assert client.post(
        f"/api/visits/{v_far['client_uuid']}/review", headers=l2_bravo, json={"result": "ACCEPTED", "note": "No access"},
    ).status_code == 403

    # Note required; L2 marks one ACCEPTED and one QUERIED with notes -> audit + visit.reviewed + 409 on replay.
    assert client.post(
        f"/api/visits/{v_far['client_uuid']}/review", headers=l2_alpha, json={"result": "ACCEPTED", "note": "   "},
    ).status_code == 400

    r_acc = client.post(
        f"/api/visits/{v_far['client_uuid']}/review",
        headers=l2_alpha,
        json={"result": "ACCEPTED", "note": "Rural pin centroid offset confirmed"},
    )
    assert r_acc.status_code == 200, r_acc.text
    assert r_acc.json()["review_state"] == "ACCEPTED"
    assert r_acc.json()["review_note"] == "Rural pin centroid offset confirmed"

    r_qry = client.post(
        f"/api/visits/{v_mock['client_uuid']}/review",
        headers=l2_alpha,
        json={"result": "QUERIED", "note": "Explain developer mock GPS active"},
    )
    assert r_qry.status_code == 200, r_qry.text
    assert r_qry.json()["review_state"] == "QUERIED"

    # Re-reviewing or reviewing an unflagged visit returns 409 ALREADY_DONE (API Contracts §3.3 O70).
    r_dup = client.post(
        f"/api/visits/{v_far['client_uuid']}/review", headers=l2_alpha, json={"result": "QUERIED", "note": "Second edit"},
    )
    assert (r_dup.status_code, r_dup.json()["code"]) == (409, "ALREADY_DONE")
    assert client.post(
        f"/api/visits/{v_clean['client_uuid']}/review", headers=l2_alpha, json={"result": "ACCEPTED", "note": "Clean"},
    ).status_code == 409

    # W09 flagged queue is now empty; W04 case timeline carries review state.
    assert client.get("/api/visits", headers=l2_alpha).json()["items"] == []
    assert any(e["action"] == "VISIT_REVIEWED" for e in events(conn, a["lender"]))
    rev_out = conn.execute("SELECT type FROM event_outbox WHERE case_id = %s ORDER BY seq", (c1,)).fetchall()
    assert "visit.reviewed" in [e["type"] for e in rev_out]
    w04 = client.get(f"/api/cases/{c1}", headers=l2_alpha).json()
    assert any(t["kind"] == "VISIT" and "ACCEPTED" in t["summary"] for t in w04["timeline"])


def test_r06_settings_far_visit_km_range_and_rbac(conn, client):
    """Business Rules Catalogue §6.1: far_visit_km default 5, allowed 1–50 km, audited L1 setting."""
    a = seed_lender(conn, "r06-km", PASSWORD)
    conn.commit()
    l1 = sign_in(client, a["users"]["l1.north"][1])
    l2 = sign_in(client, a["users"]["l2.alpha"][1])

    assert client.get("/api/settings", headers=l2).json()["far_visit_km"] == {"version": 0, "value": {"km": 5}}
    assert client.put("/api/settings/far_visit_km", headers=l2, json={"value": {"km": 10}}).status_code == 403
    assert client.put("/api/settings/far_visit_km", headers=l1, json={"value": {"km": 0}}).status_code == 422
    assert client.put("/api/settings/far_visit_km", headers=l1, json={"value": {"km": 51}}).status_code == 422
    assert client.put("/api/settings/far_visit_km", headers=l1, json={"value": {"km": True}}).status_code == 422
    ok = client.put("/api/settings/far_visit_km", headers=l1, json={"value": {"km": 12}})
    assert (ok.status_code, ok.json()["version"]) == (200, 1)
    assert client.get("/api/settings", headers=l2).json()["far_visit_km"]["value"] == {"km": 12}
