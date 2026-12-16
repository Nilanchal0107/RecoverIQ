"""TK-17 integration tests: guard on the phone, MFI M11 gate, mock call bridge, CR-18, R04-AC6, R15-AC2/AC7/AC8."""

import hashlib
import uuid
from datetime import UTC, date, datetime, timedelta
from zoneinfo import ZoneInfo

from app.core.security import make_agent_token
from app.domain import guard, sync_service, telephony_service
from app.seed import seed_demo, seed_lender
from tests.conftest import PASSWORD, events, sign_in
from tests.test_r23 import case_row, load_test_directory

IST = ZoneInfo("Asia/Kolkata")


def _register_agent_headers(conn, *, user_id, lender_id) -> dict:
    """Create one active agent_device row and return Bearer headers for sync/mobile routes."""
    dev_id = conn.execute(
        """
        INSERT INTO agent_device (user_id, device_uid, refresh_token_hash, expires_at)
        VALUES (%s, %s, %s, now() + interval '12 hours')
        RETURNING id
        """,
        (user_id, f"dev-{uuid.uuid4().hex[:8]}", f"rt-{uuid.uuid4().hex}"),
    ).fetchone()["id"]
    conn.commit()
    return {"Authorization": "Bearer " + make_agent_token(user_id, lender_id, "AGENT", str(dev_id))}


def _visit_row(
    case_id,
    *,
    device_time: str,
    gps_time: str | None,
    lat: float | None = 18.5005,
    lng: float | None = 73.8005,
    accuracy_m: float | None = 20.0,
    fix_source: str = "FRESH",
    mocked: bool = False,
    uptime_ms: int = 120000,
    client_uuid: str | None = None,
) -> dict:
    payload: dict = {"fix_source": fix_source, "mocked": mocked}
    if fix_source != "NONE":
        payload.update({"lat": lat, "lng": lng, "accuracy_m": accuracy_m})
    return {
        "client_uuid": client_uuid or str(uuid.uuid4()),
        "action_type": "VISIT_CHECKIN",
        "case_id": str(case_id),
        "device_time": device_time,
        "gps_time": gps_time,
        "uptime_ms": uptime_ms,
        "payload": payload,
    }


def _push(client, headers, rows: list[dict]) -> list[dict]:
    r = client.post("/api/sync/push", headers=headers, json={"rows": rows})
    assert r.status_code == 200, r.text
    return r.json()["results"]


def _setup_demo(conn, admin, slug: str, as_of: date = date(2026, 12, 16)):
    a = seed_lender(conn, slug, PASSWORD)
    load_test_directory(admin)
    out = seed_demo(conn, a, cases=25, as_of=as_of)
    conn.commit()
    return a, out


# --- R06-AC6 & R04-AC5 ------------------------------------------------------------------------------------


def test_r06_ac6_and_r04_ac5_visitable_from_and_gps_time_window_rechecked_on_sync(conn, client, admin):
    a, out = _setup_demo(conn, admin, "tk17-ac6")
    l1 = sign_in(client, a["users"]["l1.north"][1])
    l2_alpha = sign_in(client, a["users"]["l2.alpha"][1])
    ag01_id = out["agents"]["AG-01"]
    ag01_headers = _register_agent_headers(conn, user_id=ag01_id, lender_id=a["lender"])

    sc05 = case_row(conn, a["lender"], "SYN-DEMO-0003")
    detail = client.get(f"/api/cases/{sc05['id']}", headers=l2_alpha).json()
    assert detail["allocation"] is not None
    assert detail["allocation"]["visitable_from"] is not None

    # R06-AC6: force visitable_from into the future -> offline visit before visitable_from becomes FLAGGED_VIOLATION (CR-03).
    future_vf = datetime(2026, 12, 20, 11, 0, tzinfo=IST)
    conn.execute(
        "UPDATE allocation SET visitable_from = %s WHERE case_id = %s AND state = 'ACTIVE'",
        (future_vf, sc05["id"]),
    )
    conn.commit()
    early_visit = _visit_row(
        sc05["id"],
        device_time="2026-12-16T05:30:00Z",  # 11:00 IST
        gps_time="2026-12-16T05:30:00Z",
    )
    # R06-AC6 & R15-AC2 (Sync T7): device clock rolled back 3 h (17:00 IST) while GPS time is 20:00 IST (outside 08:00-19:00).
    rolled_back_visit = _visit_row(
        sc05["id"],
        device_time="2026-12-16T11:30:00Z",  # 17:00 IST (rolled back inside window)
        gps_time="2026-12-16T14:30:00Z",     # 20:00 IST (real time outside window)
    )
    res = _push(client, ag01_headers, [early_visit, rolled_back_visit])
    assert res[0]["result"] == "FLAGGED_VIOLATION"
    assert res[0]["rule_ids"] == ["CR-03"]
    assert res[1]["result"] == "FLAGGED_VIOLATION"
    assert set(res[1]["rule_ids"]) == {"CR-01", "CR-03"}

    # Verify W07 escalations list shows both LATE_VIOLATION escalations to L2 and enforces branch scope.
    esc_alpha = client.get("/api/escalations?state=OPEN", headers=l2_alpha)
    assert esc_alpha.status_code == 200, esc_alpha.text
    late_items = [e for e in esc_alpha.json()["items"] if e["cause"] == "LATE_VIOLATION"]
    assert len(late_items) == 2
    assert all(e["level"] == "L2" for e in late_items)
    # No raw phone leaks on W07 escalation response:
    assert "+919800010003" not in esc_alpha.text and "9800010003" not in esc_alpha.text
    # Other branch L2 sees none of Alpha's escalations; L1 North sees Alpha's; AGENT sees 403.
    assert client.get("/api/escalations?state=OPEN", headers=sign_in(client, a["users"]["l2.bravo"][1])).json()["items"] == []
    assert len(client.get("/api/escalations?state=OPEN", headers=l1).json()["items"]) >= 2
    assert client.get("/api/escalations", headers=ag01_headers).status_code == 403


# --- R04-AC6 (Sync T6: reassign while offline) --------------------------------------------------------------


def test_r04_ac6_reassign_while_offline_preserves_prior_visit_and_sends_fresh_notice(conn, client, admin):
    a, out = _setup_demo(conn, admin, "tk17-ac6-reassign")
    l1 = sign_in(client, a["users"]["l1.north"][1])
    l2_alpha = sign_in(client, a["users"]["l2.alpha"][1])
    ag01_id, ag02_id = out["agents"]["AG-01"], out["agents"]["AG-02"]
    ag01_headers = _register_agent_headers(conn, user_id=ag01_id, lender_id=a["lender"])
    ag02_headers = _register_agent_headers(conn, user_id=ag02_id, lender_id=a["lender"])

    # Initial sync cursor for AG-01 so SC-05 is on A's phone.
    initial_pull = client.get(
        f"/api/sync/pull?schema_version={sync_service.SCHEMA_VERSION}",
        headers=ag01_headers,
    )
    assert initial_pull.status_code == 200, initial_pull.text
    cursor_before = initial_pull.json()["timestamp"]

    sc05 = case_row(conn, a["lender"], "SYN-DEMO-0003")
    notices_before = conn.execute(
        "SELECT count(*) AS n FROM contact_attempt WHERE case_id = %s AND template_key = 'AGENT_ASSIGNED'",
        (sc05["id"],),
    ).fetchone()["n"]

    # T0: Agent A captures a visit offline BEFORE reassignment at 2026-12-16 10:00 IST (04:30Z).
    t0 = "2026-12-16T04:30:00Z"
    before_visit = _visit_row(sc05["id"], device_time=t0, gps_time=t0)

    # T1: Manager reassigns SC-05 from AG-01 to AG-02 at 2026-12-16 12:00 IST (06:30Z).
    t1_reassign = datetime(2026, 12, 16, 6, 30, tzinfo=UTC)
    assert client.put("/api/demo/simulated-time", headers=l1, json={"simulated_now": t1_reassign.isoformat()}).status_code == 200
    r_reassign = client.post(
        "/api/allocations/reassign",
        headers=l2_alpha,
        json={
            "case_id": str(sc05["id"]),
            "version": sc05["version"],
            "agent_id": str(ag02_id),
            "reason": "Workload rebalance",
            "notice_channel": "SMS",
        },
    )
    assert r_reassign.status_code == 201, r_reassign.text
    new_alloc = r_reassign.json()
    assert new_alloc["visitable_from"] is not None
    # Borrower got a fresh AGENT_ASSIGNED notice (R04-BR12).
    notices_after = conn.execute(
        "SELECT count(*) AS n FROM contact_attempt WHERE case_id = %s AND template_key = 'AGENT_ASSIGNED'",
        (sc05["id"],),
    ).fetchone()["n"]
    assert notices_after == notices_before + 1

    # T2: Agent A ALSO captures an action AFTER reassignment (13:30 IST = 08:00Z).
    after_visit = _visit_row(sc05["id"], device_time="2026-12-16T08:00:00Z", gps_time="2026-12-16T08:00:00Z")
    res = _push(client, ag01_headers, [before_visit, after_visit])

    # Both push results return REJECTED_REASSIGNED with reassignment date in reason (R04-BR13, R04-AC6).
    assert res[0]["result"] == "REJECTED_REASSIGNED"
    assert res[0]["preserved"] is True
    assert "Reassigned by your manager on" in res[0]["reason"]
    assert res[0]["reassigned_at"] is not None

    assert res[1]["result"] == "REJECTED_REASSIGNED"
    assert "preserved" not in res[1]

    # Pre-reassignment visit IS saved and visible on CaseDetail + new owner AG-02 pull; post-reassignment visit is NOT saved.
    saved_visits = conn.execute("SELECT id FROM visit WHERE case_id = %s", (sc05["id"],)).fetchall()
    assert [str(v["id"]) for v in saved_visits] == [before_visit["client_uuid"]]

    w04 = client.get(f"/api/cases/{sc05['id']}", headers=l2_alpha).json()
    assert any(t["kind"] == "VISIT" and t["id"] == before_visit["client_uuid"] for t in w04["timeline"])

    ag02_pull = client.get(
        f"/api/sync/pull?schema_version={sync_service.SCHEMA_VERSION}",
        headers=ag02_headers,
    )
    assert ag02_pull.status_code == 200, ag02_pull.text
    assert any(v["id"] == before_visit["client_uuid"] and v["is_mine"] is False for v in ag02_pull.json()["changes"]["visits"]["updated"])

    # Losing agent A's incremental pull receives deletion + reassigned_dates banner date.
    ag01_pull = client.get(
        "/api/sync/pull",
        params={"schema_version": sync_service.SCHEMA_VERSION, "last_pulled_at": cursor_before},
        headers=ag01_headers,
    )
    assert ag01_pull.status_code == 200, ag01_pull.text
    assert str(sc05["id"]) in ag01_pull.json()["changes"]["cases"]["deleted"]
    assert str(sc05["id"]) in ag01_pull.json()["reassigned_dates"]


# --- R15-AC7 & R15-BR7 (MFI 2-missed-meetings gate + all non-blocking warnings) ---------------------------


def test_r15_ac7_mfi_meeting_gate_and_all_r15_br7_warnings(conn, client, admin):
    a, out = _setup_demo(conn, admin, "tk17-mfi")
    l1 = sign_in(client, a["users"]["l1.north"][1])
    ag04_id = out["agents"]["AG-04"]
    ag04_headers = _register_agent_headers(conn, user_id=ag04_id, lender_id=a["lender"])

    sc11 = case_row(conn, a["lender"], "SYN-DEMO-0011")  # 2 consecutive missed meetings seeded -> allowed
    sc12 = case_row(conn, a["lender"], "SYN-DEMO-0012")  # 1 missed meeting seeded -> blocked

    # Initial pull includes mfi_meetings & agent_profile.engaged_before_effective_date
    pulled = client.get(f"/api/sync/pull?schema_version={sync_service.SCHEMA_VERSION}", headers=ag04_headers)
    assert pulled.status_code == 200, pulled.text
    mtgs = pulled.json()["changes"]["mfi_meetings"]["updated"]
    assert any(m["borrower_id"] == str(sc11["borrower_id"]) for m in mtgs)
    assert "engaged_before_effective_date" in pulled.json()["changes"]["agent_profile"]["updated"][0]

    # Inside MFI contact window (09:00-18:00 IST -> 11:00 IST = 05:30Z)
    v_sc11 = _visit_row(sc11["id"], device_time="2026-12-16T05:30:00Z", gps_time="2026-12-16T05:30:00Z")
    v_sc12_early = _visit_row(sc12["id"], device_time="2026-12-16T05:30:00Z", gps_time="2026-12-16T05:30:00Z")
    res = _push(client, ag04_headers, [v_sc11, v_sc12_early])
    assert res[0]["result"] == "APPLIED"
    assert res[1]["result"] == "FLAGGED_VIOLATION"
    assert set(res[1]["rule_ids"]) == {"R15-BR6", "CR-14"}

    # Record 2nd missed meeting via M11 (MFI_MEETING sync action) for SC-12 -> home visit now succeeds!
    mtg2 = {
        "client_uuid": str(uuid.uuid4()),
        "action_type": "MFI_MEETING",
        "case_id": str(sc12["id"]),
        "device_time": "2026-12-16T05:35:00Z",
        "gps_time": "2026-12-16T05:35:00Z",
        "uptime_ms": 150000,
        "payload": {"meeting_date": "2026-12-14", "attended": False},
    }
    assert _push(client, ag04_headers, [mtg2])[0]["result"] == "APPLIED"
    v_sc12_ok = _visit_row(sc12["id"], device_time="2026-12-16T06:00:00Z", gps_time="2026-12-16T06:00:00Z")
    assert _push(client, ag04_headers, [v_sc12_ok])[0]["result"] == "APPLIED"

    # Duplicate meeting_date for same borrower rejected cleanly; attending later resets consecutive miss streak!
    dup_mtg = {**mtg2, "client_uuid": str(uuid.uuid4())}
    assert _push(client, ag04_headers, [dup_mtg])[0]["result"] == "REJECTED_INVALID"

    attended_mtg = {
        "client_uuid": str(uuid.uuid4()),
        "action_type": "MFI_MEETING",
        "case_id": str(sc12["id"]),
        "device_time": "2026-12-16T06:05:00Z",
        "gps_time": "2026-12-16T06:05:00Z",
        "uptime_ms": 160000,
        "payload": {"meeting_date": "2026-12-15", "attended": True},
    }
    assert _push(client, ag04_headers, [attended_mtg])[0]["result"] == "APPLIED"
    v_sc12_reset = _visit_row(sc12["id"], device_time="2026-12-16T06:10:00Z", gps_time="2026-12-16T06:10:00Z")
    assert _push(client, ag04_headers, [v_sc12_reset])[0]["result"] == "FLAGGED_VIOLATION"

    # R15-BR7 non-blocking warnings: FAR + POOR accuracy + CLOCK_MISMATCH + CR-04 grace <= 30d + CR-18 TN!
    ag09_id = out["agents"]["AG-09"]  # AG-09 has engaged_before_effective_date=True (grace ends 2028-01-01)
    ag09_headers = _register_agent_headers(conn, user_id=ag09_id, lender_id=a["lender"])
    sc10 = case_row(conn, a["lender"], "SYN-DEMO-0008")  # Tamil Nadu borrower
    # Set simulated date to 2027-12-15 11:00 IST (17 days before GRACE_ENDS 2028-01-01 -> CR-04 warning)
    grace_dt = datetime(2027, 12, 15, 11, 0, tzinfo=IST)
    assert client.put("/api/demo/simulated-time", headers=l1, json={"simulated_now": grace_dt.isoformat()}).status_code == 200
    conn.execute("UPDATE allocation SET visitable_from = %s WHERE case_id = %s AND state = 'ACTIVE'", (grace_dt - timedelta(days=2), sc10["id"]))
    conn.commit()
    warn_visit = _visit_row(
        sc10["id"],
        device_time="2027-12-15T05:30:00Z",   # 11:00 IST
        gps_time="2027-12-15T05:45:00Z",      # 11:15 IST -> CLOCK_MISMATCH (> 5 min)
        lat=13.0,
        lng=80.45,                            # far from Chennai 600000 centroid -> FAR
        accuracy_m=250.0,                     # > 200m -> POOR accuracy
    )
    warn_res = _push(client, ag09_headers, [warn_visit])[0]
    assert warn_res["result"] == "APPLIED"  # R15-BR7: warnings do NOT block
    warn_rules = {w["rule_id"] for w in warn_res["warnings"]}
    assert {"CR-18", "CR-04", "R06-BR4", "R06-BR5", "R06-BR6"}.issubset(warn_rules)
    visit_ev = conn.execute(
        "SELECT payload, rule_ids FROM audit_event WHERE lender_id = %s AND entity_id = %s AND action = 'VISIT_RECORDED'",
        (a["lender"], warn_visit["client_uuid"]),
    ).fetchone()
    assert {"CR-18", "CR-04", "R06-BR4", "R06-BR5", "R06-BR6"}.issubset(set(visit_ev["rule_ids"]))
    assert len(visit_ev["payload"]["warnings"]) >= 5


# --- R15-AC8 & CR-18 (Mock Call Bridge M05 + Tamil Nadu Banner / Nudges Unblocked) ------------------------


def test_r15_ac8_and_cr18_mock_bridge_notice_retention_no_raw_number_and_tn_banner(conn, client, admin):
    a, out = _setup_demo(conn, admin, "tk17-calls")
    l1 = sign_in(client, a["users"]["l1.north"][1])
    l2_alpha = sign_in(client, a["users"]["l2.alpha"][1])
    l2_delta = sign_in(client, a["users"]["l2.delta"][1])
    ag01_id, ag09_id = out["agents"]["AG-01"], out["agents"]["AG-09"]
    ag01_headers = _register_agent_headers(conn, user_id=ag01_id, lender_id=a["lender"])
    ag09_headers = _register_agent_headers(conn, user_id=ag09_id, lender_id=a["lender"])

    sc05 = case_row(conn, a["lender"], "SYN-DEMO-0003")  # Maharashtra, phone +919800010003
    sc10 = case_row(conn, a["lender"], "SYN-DEMO-0008")  # Tamil Nadu, phone +919800010008

    # CR-18: SC-10 shows Tamil Nadu state banner on CaseDetail; nudges are NOT blocked by state.
    sc10_detail = client.get(f"/api/cases/{sc10['id']}", headers=l2_delta)
    assert sc10_detail.status_code == 200
    assert sc10_detail.json()["state_warning"]["rule_id"] == "CR-18"
    l1_south = sign_in(client, a["users"]["l1.south"][1])

    def set_time(dt):
        return client.put("/api/demo/simulated-time", headers=l1, json={"simulated_now": dt.isoformat()}).status_code == 200

    assert set_time(datetime(2026, 12, 16, 11, 0, tzinfo=IST))
    tn_nudge = client.post(f"/api/cases/{sc10['id']}/nudges", headers=l1_south, json={"template_key": "REMINDER"})
    assert tn_nudge.status_code == 201, tn_nudge.text
    assert tn_nudge.json()["status"] == "SIMULATED"
    assert any(w["rule_id"] == "CR-18" for w in tn_nudge.json()["warnings"])

    # R15-AC8: Wrong agent/role cannot start call on SC-05.
    assert client.post("/api/calls", headers=ag09_headers, json={"case_id": str(sc05["id"])}).status_code == 403
    assert client.post("/api/calls", headers=l2_alpha, json={"case_id": str(sc05["id"])}).status_code == 403

    # Before visitable_from -> refused (CR-03) and logged as BLOCKED without counting toward caps.
    orig_vf = conn.execute("SELECT visitable_from FROM allocation WHERE case_id = %s AND state = 'ACTIVE'", (sc05["id"],)).fetchone()["visitable_from"]
    conn.execute("UPDATE allocation SET visitable_from = timestamptz '2026-12-25T11:00:00+05:30' WHERE case_id = %s AND state = 'ACTIVE'", (sc05["id"],))
    conn.commit()
    r_vf = client.post("/api/calls", headers=ag01_headers, json={"case_id": str(sc05["id"])})
    assert r_vf.status_code == 422 and "CR-03" in r_vf.json()["rule_ids"]
    conn.execute("UPDATE allocation SET visitable_from = %s WHERE case_id = %s AND state = 'ACTIVE'", (orig_vf, sc05["id"]))
    conn.commit()

    # Outside window (20:00 IST) -> blocked (CR-01), audited as BLOCKED, NOT counted in caps.
    assert set_time(datetime(2026, 12, 16, 20, 0, tzinfo=IST))
    r_win = client.post("/api/calls", headers=ag01_headers, json={"case_id": str(sc05["id"])})
    assert r_win.status_code == 422 and "CR-01" in r_win.json()["rule_ids"]

    # Back inside window (11:00 IST), verify cap-approaching warning & successful call + recording + retention!
    assert set_time(datetime(2026, 12, 16, 11, 0, tzinfo=IST))
    # Send 2 nudges on SC-05 (daily cap is 3), so 3rd contact (this call!) reaches cap -> non-blocking CR-06 warning!
    assert client.post(f"/api/cases/{sc05['id']}/nudges", headers=l1, json={"template_key": "REMINDER"}).status_code == 201
    assert client.post(f"/api/cases/{sc05['id']}/nudges", headers=l1, json={"template_key": "REMINDER"}).status_code == 201

    r_start = client.post("/api/calls", headers=ag01_headers, json={"case_id": str(sc05["id"])})
    assert r_start.status_code == 201, r_start.text
    started = r_start.json()
    assert started["recording_notice"] is True
    assert "6 months" in started["recording_notice_text"]
    assert started["masked_number"] == "98XXXXXX03"
    assert "+919800010003" not in r_start.text and "9800010003" not in r_start.text
    assert any(w["rule_id"] == "CR-06" for w in started["warnings"])

    # Verify next outbound contact after 3 contacts is blocked by CR-06.
    r_cap = client.post("/api/calls", headers=ag01_headers, json={"case_id": str(sc05["id"])})
    assert r_cap.status_code == 422 and "CR-06" in r_cap.json()["rule_ids"]

    # End call -> stores E27 Recording with retain_until = call_time + 6 months & valid SHA-256.
    r_end = client.post(
        f"/api/calls/{started['call_session_id']}/end",
        headers=ag01_headers,
        json={"duration_s": 42},
    )
    assert r_end.status_code == 200, r_end.text
    ended = r_end.json()
    assert ended["call_duration_s"] == 42
    rec_row = conn.execute("SELECT * FROM recording WHERE id = %s", (ended["recording_id"],)).fetchone()
    expected_sha = hashlib.sha256(telephony_service.RECORDING_ASSET.read_bytes()).hexdigest()
    assert rec_row["sha256"] == expected_sha and rec_row["state"] == "KEPT"
    attempt_row = conn.execute("SELECT * FROM contact_attempt WHERE id = %s", (started["contact_attempt_id"],)).fetchone()
    assert attempt_row["status"] == "COMPLETED" and attempt_row["call_duration_s"] == 42
    expected_retain = guard.add_months(attempt_row["sent_at"], 6)
    assert rec_row["retain_until"] == expected_retain

    # Audio playback (O56) allowed for owning AGENT & branch L2, forbidden for other agent & EXEC; playback audited.
    r_audio = client.get(f"/api/recordings/{ended['recording_id']}/audio", headers=ag01_headers)
    assert r_audio.status_code == 200 and r_audio.headers["content-type"] == "audio/wav"
    assert client.get(f"/api/recordings/{ended['recording_id']}/audio", headers=l2_alpha).status_code == 200
    assert client.get(f"/api/recordings/{ended['recording_id']}/audio", headers=ag09_headers).status_code == 403
    assert client.get(f"/api/recordings/{ended['recording_id']}/audio", headers=sign_in(client, a["users"]["exec"][1])).status_code == 403
    assert any(e["action"] == "RECORDING_PLAYED" for e in events(conn, a["lender"]))

    # Phone sync pull & W04 timeline include the call + retain_until and NEVER expose raw phone number.
    pull_res = client.get(f"/api/sync/pull?schema_version={sync_service.SCHEMA_VERSION}", headers=ag01_headers)
    assert "+919800010003" not in pull_res.text and "9800010003" not in pull_res.text
    assert any(ca["id"] == started["contact_attempt_id"] and ca["call_duration_s"] == 42 for ca in pull_res.json()["changes"]["contact_attempts"]["updated"])
    w04 = client.get(f"/api/cases/{sc05['id']}", headers=l2_alpha).json()
    assert any(t["kind"] == "CALL" and t.get("recording_id") == ended["recording_id"] for t in w04["timeline"])

    # LEGAL_HOLD sets E27 recording state = 'HELD' (Data Model §5, R16-BR2).
    assert set_time(datetime(2026, 12, 17, 11, 0, tzinfo=IST))  # next day clears daily cap
    conn.execute("UPDATE collection_case SET legal_hold = true WHERE id = %s", (sc10["id"],))
    conn.execute("UPDATE allocation SET visitable_from = timestamptz '2026-12-01T11:00:00+05:30' WHERE case_id = %s AND state = 'ACTIVE'", (sc10["id"],))
    conn.commit()
    r_held_start = client.post("/api/calls", headers=ag09_headers, json={"case_id": str(sc10["id"])})
    assert r_held_start.status_code == 201, r_held_start.text
    assert any(w["rule_id"] == "CR-18" for w in r_held_start.json()["warnings"])
    r_held_end = client.post(f"/api/calls/{r_held_start.json()['contact_attempt_id']}/end", headers=ag09_headers)
    assert r_held_end.status_code == 200 and r_held_end.json()["state"] == "HELD"

    # AGENT_CONDUCT open dispute blocks M05 bridged call (R11-BR7).
    conn.execute(
        "INSERT INTO dispute (lender_id, case_id, type, raised_by, owner_user_id, level, state, due_at)"
        " VALUES (%s, %s, 'AGENT_CONDUCT', %s, %s, 'L1', 'OPEN', now() + interval '7 days')",
        (a["lender"], sc05["id"], ag01_id, a["users"]["l1.north"][0]),
    )
    conn.commit()
    r_cond = client.post("/api/calls", headers=ag01_headers, json={"case_id": str(sc05["id"])})
    assert r_cond.status_code == 422 and "R11-BR7" in r_cond.json()["rule_ids"]
