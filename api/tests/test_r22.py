"""R22 Mobile-First Auditable Scalable, TK-10 part: the empty second lender, and W19 lender settings (Test Plan §2)."""

import re
import uuid

import pytest
from fastapi.sse import EventSourceResponse

from app.seed import seed_lender
from tests.conftest import PASSWORD, events, sign_in
from tests.test_r01 import csv_bytes, make_row, post_import
from tests.test_r04 import put_pins
from tests.test_r17 import api_routes

UNIT_COSTS = {"sms": 0.25, "email": 0, "whatsapp": 0.115, "call_per_minute": 1, "visit": 150}


def test_r22_ac3_an_empty_second_lender_sees_none_of_the_first_lenders_data(conn, client):
    """SC-21: every read endpoint, signed in to the empty lender, returns none of the first lender's data."""
    a = seed_lender(conn, "alpha", PASSWORD)
    b = seed_lender(conn, "beta", PASSWORD)  # the second lender: users and branches only, no data
    conn.commit()
    a_l1 = sign_in(client, a["users"]["l1.north"][1])
    assert put_pins(client, a_l1, a["branches"]["Alpha"], "pincode\n411001\n").status_code == 200
    assert post_import(
        client, a_l1,
        csv_bytes([make_row("LN-R22-0001", phone="+919800022001", name="Alpha Borrower One"),
                   make_row("LN-R22-0002", phone="+919800022002", name="Alpha Borrower Two", pincode="400001")]),
    ).status_code == 202
    agency = client.post("/api/agencies", headers=a_l1, json={
        "name": "Alpha Recovery Agency", "type": "CORPORATE", "correspondence_address": "1 Alpha Road",
        "engagement_start": "2026-01-01", "purpose": "Field recovery"}).json()
    assert client.put("/api/settings/unit_costs", headers=a_l1, json={"value": UNIT_COSTS}).status_code == 200

    case = conn.execute("SELECT * FROM collection_case WHERE lender_id = %s", (a["lender"],)).fetchone()
    batch = conn.execute("SELECT id FROM import_batch WHERE lender_id = %s", (a["lender"],)).fetchone()
    portfolio = conn.execute("SELECT id FROM portfolio WHERE lender_id = %s", (a["lender"],)).fetchone()
    assert agency["id"] and case and batch and portfolio
    known = {"case_id": case["id"], "batch_id": batch["id"], "portfolio_id": portfolio["id"],
             "branch_id": a["branches"]["Alpha"], "agency_id": agency["id"]}

    # What belongs to the first lender: every id of its tree and data, its names, and its e-mail domain.
    markers = {str(a["lender"]), *map(str, a["branches"].values()), *map(str, a["regions"].values()),
               *(str(i) for i, _ in a["users"].values()), *map(str, known.values()),
               "Alpha Borrower", "Alpha Recovery Agency", "alpha.example", "LN-R22", "411001", "400001"}
    # Sanity: the first lender does see these, so the markers prove something.
    own = client.get("/api/agencies", headers=a_l1).text + client.get("/api/cases", headers=a_l1).text
    assert "Alpha Recovery Agency" in own and "411001" in own

    gets = [r for r in api_routes() if "GET" in r.methods]
    assert {r.operation_id for r in gets} >= {"O3", "O4", "O10", "O42", "O47", "O49", "O80", "O85", "O88", "O93", "O94", "O90", "O24"}
    for who in ("exec", "l1.north", "l1.south", "l2.alpha"):
        headers = sign_in(client, b["users"][who][1])
        for route in gets:
            path = re.sub(r"\{(\w+)\}", lambda m: str(known.get(m[1], uuid.uuid4())), route.path)
            if route.response_class is EventSourceResponse:
                with client.stream("GET", path, headers=headers) as stream_resp:
                    assert stream_resp.status_code < 500, (who, path)
                    body_text = next(stream_resp.iter_lines(), "")
            else:
                r = client.get(path, headers=headers)
                assert r.status_code < 500, (who, path, r.text)
                body_text = r.text
            leaked = [m for m in markers if m in body_text]
            assert not leaked, (who, route.operation_id, path, leaked)

    # The lists of the empty lender are empty, not just free of the first lender's names.
    b_l1 = sign_in(client, b["users"]["l1.north"][1])
    assert client.get("/api/cases", headers=b_l1).json()["items"] == []
    assert client.get("/api/cases?unmapped=true", headers=b_l1).json()["items"] == []
    assert client.get("/api/agencies", headers=b_l1).json() == []
    assert "unit_costs" not in client.get("/api/settings", headers=b_l1).json()
    # An id of the first lender is not found, or refused, and never answered.
    for path in (f"/api/cases/{case['id']}", f"/api/imports/{batch['id']}", f"/api/portfolios/{portfolio['id']}/rules"):
        assert client.get(path, headers=b_l1).status_code in (403, 404), path
    assert client.patch(f"/api/agencies/{agency['id']}", headers=b_l1, json={"name": "x"}).status_code == 404
    assert client.put(f"/api/org-units/{a['branches']['Alpha']}/pincodes", headers=b_l1,
                      files={"file": ("p.csv", b"pincode\n411001\n", "text/csv")}).status_code == 404


def test_w19_unit_costs_and_dispute_owners_are_versioned_audited_lender_wide_settings(conn, client):
    a = seed_lender(conn, "w19", PASSWORD)
    b = seed_lender(conn, "w19-other", PASSWORD)
    conn.commit()
    north, south = (sign_in(client, a["users"][k][1]) for k in ("l1.north", "l1.south"))
    l2, exe = (sign_in(client, a["users"][k][1]) for k in ("l2.alpha", "exec"))

    first = client.get("/api/settings", headers=l2).json()
    assert "unit_costs" not in first  # the metric shows "Set unit costs" until a value exists (R12-BR1)
    assert first["dispute_owners"]["version"] == 0  # R11-BR8 default owners, until an L1 saves them
    assert first["dispute_owners"]["value"]["AGENT_CONDUCT"] == "L1"

    r = client.put("/api/settings/unit_costs", headers=north, json={"value": UNIT_COSTS})
    assert (r.status_code, r.json()["version"]) == (200, 1), r.text
    r = client.put("/api/settings/unit_costs", headers=south, json={"value": {**UNIT_COSTS, "visit": 200}})
    assert r.json()["version"] == 2  # lender-wide: any L1 changes it
    seen = client.get("/api/settings", headers=exe).json()["unit_costs"]
    assert (seen["version"], seen["value"]["visit"]) == (2, 200)
    rows = conn.execute("SELECT version, active FROM lender_setting WHERE lender_id = %s AND key = 'unit_costs' ORDER BY version",
                        (a["lender"],)).fetchall()
    assert [(r["version"], r["active"]) for r in rows] == [(1, False), (2, True)]

    owners = {"PAID_CLAIM": "L1", "AMOUNT_WRONG": "L2", "NOT_MY_LOAN": "L1", "AGENT_CONDUCT": "L1", "OTHER": "L2"}
    assert client.put("/api/settings/dispute_owners", headers=north, json={"value": owners}).json()["version"] == 1
    assert client.get("/api/settings", headers=l2).json()["dispute_owners"]["value"] == owners

    changes = [e for e in events(conn, a["lender"]) if e["action"] == "SETTING_CHANGED"]
    assert [(e["payload"]["key"], e["payload"]["version"]) for e in changes] == [
        ("unit_costs", 1), ("unit_costs", 2), ("dispute_owners", 1)]
    assert changes[1]["payload"]["from"]["visit"] == 150 and changes[1]["branch_id"] is None  # lender-wide event

    # The other lender keeps its own settings.
    assert "unit_costs" not in client.get("/api/settings", headers=sign_in(client, b["users"]["l1.north"][1])).json()


@pytest.mark.parametrize(("key", "value"), [
    ("unit_costs", {**UNIT_COSTS, "sms": -1}),
    ("unit_costs", {**UNIT_COSTS, "sms": True}),
    ("unit_costs", {**UNIT_COSTS, "sms": "0.25"}),
    ("unit_costs", {"sms": 1}),
    ("unit_costs", {**UNIT_COSTS, "fax": 1}),
    ("dispute_owners", {"PAID_CLAIM": "L2"}),
    ("dispute_owners", {"PAID_CLAIM": "EXEC", "AMOUNT_WRONG": "L2", "NOT_MY_LOAN": "L1", "AGENT_CONDUCT": "L1", "OTHER": "L2"}),
])
def test_w19_a_setting_outside_its_range_is_refused(conn, client, key, value):
    a = seed_lender(conn, "w19-bad", PASSWORD)
    conn.commit()
    r = client.put(f"/api/settings/{key}", headers=sign_in(client, a["users"]["l1.north"][1]), json={"value": value})
    assert (r.status_code, r.json()["code"]) == (422, "OUT_OF_RANGE")
    assert conn.execute("SELECT count(*) AS n FROM lender_setting WHERE lender_id = %s", (a["lender"],)).fetchone()["n"] == 0


def test_w19_only_an_l1_changes_a_setting(conn, client):
    a = seed_lender(conn, "w19-who", PASSWORD)
    conn.commit()
    for key in ("l2.alpha", "exec"):
        r = client.put("/api/settings/unit_costs", headers=sign_in(client, a["users"][key][1]), json={"value": UNIT_COSTS})
        assert (r.status_code, r.json()["code"]) == (403, "FORBIDDEN")


def test_r22_ac2_a_portfolio_added_by_configuration_follows_its_own_contact_window(conn, client):
    a = seed_lender(conn, "r22-ac2", PASSWORD)
    conn.commit()
    l1 = sign_in(client, a["users"]["l1.north"][1])
    body = {"code": "TW", "name": "Two-wheeler", "product": "TW"}

    for who in ("l2.alpha", "exec"):
        assert client.post("/api/portfolios", headers=sign_in(client, a["users"][who][1]), json=body).status_code == 403
    r = client.post("/api/portfolios", headers=l1, json=body)
    assert r.status_code == 201, r.text
    tw = r.json()["id"]
    assert "TW" in [p["code"] for p in client.get("/api/org-units", headers=l1).json()["portfolios"]]
    again = client.post("/api/portfolios", headers=l1, json=body)
    assert (again.status_code, again.json()["code"]) == (409, "ALREADY_DONE")
    assert client.post("/api/portfolios", headers=l1, json={**body, "code": "bad code"}).status_code == 400

    r = client.put(f"/api/portfolios/{tw}/rules/CONTACT_WINDOW", headers=l1,
                   json={"params": {"start": "10:00", "end": "12:00"}})
    assert r.status_code == 200, r.text
    assert put_pins(client, l1, a["branches"]["Alpha"], "pincode\n411001\n").status_code == 200
    r = post_import(client, l1, csv_bytes([
        make_row("LN-R22-TW01", phone="+919800022011", portfolio="TW"),
        make_row("LN-R22-PL01", phone="+919800022012"),
    ]))
    assert r.status_code == 202 and r.json()["created_count"] == 2, r.text
    case_of = {r["code"]: str(r["id"]) for r in conn.execute(
        "SELECT c.id, p.code FROM collection_case c JOIN portfolio p ON p.id = c.portfolio_id")}
    r = client.put("/api/demo/simulated-time", headers=l1, json={"simulated_now": "2026-12-14T13:00:00+05:30"})
    assert r.status_code == 200
    send = {"template_key": "REMINDER"}
    blocked = client.post(f"/api/cases/{case_of['TW']}/nudges", headers=l1, json=send)
    assert blocked.status_code == 422 and "CR-01" in blocked.json()["rule_ids"], blocked.text
    assert client.post(f"/api/cases/{case_of['PL']}/nudges", headers=l1, json=send).status_code == 201


# R22-AC1 and NFR-A1: the code the Ops checks run (Test Plan §2, §4 Operations checks) ----------------------


def test_r22_ac1_load_seed_writes_a_separate_lender_through_the_import_path(conn, admin, client):
    """Seed Data Spec §5 Load-test variant: the same generator, history skipped, its own lender."""
    from app.seed import seed_load
    from tests.test_r23 import load_test_directory

    load_test_directory(admin)
    a = seed_load(conn, PASSWORD, cases=120)
    conn.commit()
    n = conn.execute(
        "SELECT count(*) AS n, bool_and(is_synthetic) AS syn, count(*) FILTER (WHERE status = 'OPEN') AS open"
        " FROM collection_case WHERE lender_id = %s", (a["lender"],)).fetchone()
    assert n == {"n": 120, "syn": True, "open": 120}
    assert not conn.execute("SELECT 1 FROM visit WHERE lender_id = %s", (a["lender"],)).fetchone()  # no history
    queue = client.get("/api/cases", headers=sign_in(client, a["users"]["exec"][1])).json()["items"]
    assert len(queue) == 50  # the page the Locust file times


def test_nfr_a1_chain_check_passes_a_good_restore_and_names_a_broken_lender(conn, admin, client, capsys):
    from app import chain_check

    a = seed_lender(conn, "alpha", PASSWORD)
    b = seed_lender(conn, "beta", PASSWORD)
    conn.commit()
    for who in (a, b):
        sign_in(client, who["users"]["exec"][1])
        sign_in(client, who["users"]["l1.north"][1])
    conn.commit()
    assert chain_check.check_all(admin) is True
    admin.execute("UPDATE audit_event SET action = 'EDITED' WHERE lender_id = %s AND seq = 2", (b["lender"],))
    admin.commit()
    assert chain_check.check_all(admin) is False
    out = capsys.readouterr().out
    assert f"FAIL {b['lender']} first_broken_seq=2" in out and f"ok {a['lender']}" in out
