"""CR-13 Published recovery agency list: W17 table, CSV export and the 7-day reminder (Test Plan §2, R15-BR10)."""

import csv
import io
from datetime import UTC, datetime, timedelta

from app.seed import seed_lender
from tests.conftest import PASSWORD, events, sign_in

ACME = {"name": "Acme Recovery Pvt Ltd", "type": "CORPORATE", "correspondence_address": "12 MG Road, Pune",
        "engagement_start": "2026-01-01", "engagement_end": "2026-12-31", "purpose": "Field recovery, Pune"}
SOLO = {"name": "R. Patil", "type": "INDIVIDUAL", "correspondence_address": "4 Lane, Nashik",
        "engagement_start": "2026-06-01", "purpose": "Tele-calling"}


def set_clock(client, headers, days: float):
    when = (datetime.now(UTC) + timedelta(days=days)).isoformat()
    assert client.put("/api/demo/simulated-time", headers=headers, json={"simulated_now": when}).status_code == 200


def test_cr13_w17_lists_the_agencies_and_the_csv_export_matches_the_table(conn, client):
    a = seed_lender(conn, "cr13", PASSWORD)
    conn.commit()
    l1 = sign_in(client, a["users"]["l1.north"][1])
    for body in (ACME, SOLO):
        assert client.post("/api/agencies", headers=l1, json=body).status_code == 201
    table = client.get("/api/agencies", headers=l1).json()
    assert [t["name"] for t in table] == ["Acme Recovery Pvt Ltd", "R. Patil"]

    r = client.get("/api/agencies/export.csv", headers=l1)
    assert r.status_code == 200 and r.headers["content-type"].startswith("text/csv")
    rows = list(csv.reader(io.StringIO(r.text)))
    assert rows[0] == ["name", "type", "correspondence_address", "engagement_period", "purpose"]  # CR-13 export fields
    assert rows[1:] == [
        [t["name"], t["type"], t["correspondence_address"],
         f"{t['engagement_start']} to {t['engagement_end'] or 'present'}", t["purpose"]]
        for t in table
    ]
    assert rows[2][3] == "2026-06-01 to present"  # an agency still engaged
    exported = [e for e in events(conn, a["lender"]) if e["action"] == "AGENCY_LIST_EXPORTED"]
    assert len(exported) == 1 and exported[0]["payload"] == {"rows": 2}  # the export is audited


def test_cr13_a_change_7_days_old_raises_the_reminder(conn, client):
    a = seed_lender(conn, "cr13-rem", PASSWORD)
    conn.commit()
    l1 = sign_in(client, a["users"]["l1.north"][1])
    agency = client.post("/api/agencies", headers=l1, json=ACME).json()
    client.post("/api/agencies", headers=l1, json=SOLO)
    assert agency["reminder_due"] is False

    def due():
        return {t["name"]: t["reminder_due"] for t in client.get("/api/agencies", headers=l1).json()}

    set_clock(client, l1, 6.9)
    assert due() == {"Acme Recovery Pvt Ltd": False, "R. Patil": False}
    set_clock(client, l1, 7.1)
    assert due() == {"Acme Recovery Pvt Ltd": True, "R. Patil": True}
    # A new change starts a new 7 days for that agency only (the list is published again).
    r = client.patch(f"/api/agencies/{agency['id']}", headers=l1, json={"engagement_end": "2027-03-31"})
    assert r.status_code == 200 and r.json()["reminder_due"] is False
    assert due() == {"Acme Recovery Pvt Ltd": False, "R. Patil": True}


def test_cr13_changes_are_audited_and_a_patch_that_changes_nothing_is_not(conn, client):
    a = seed_lender(conn, "cr13-aud", PASSWORD)
    conn.commit()
    l1 = sign_in(client, a["users"]["l1.north"][1])
    agency = client.post("/api/agencies", headers=l1, json=ACME).json()
    assert client.patch(f"/api/agencies/{agency['id']}", headers=l1, json={"purpose": ACME["purpose"]}).status_code == 200
    assert client.patch(f"/api/agencies/{agency['id']}", headers=l1, json={"purpose": "Tele-calling"}).status_code == 200
    # engagement_end can be cleared; the engagement can end after it began only.
    assert client.patch(f"/api/agencies/{agency['id']}", headers=l1, json={"engagement_end": None}).json()["engagement_end"] is None
    actions = [e["action"] for e in events(conn, a["lender"]) if e["entity"] == "agency"]
    assert actions == ["AGENCY_CREATED", "AGENCY_CHANGED", "AGENCY_CHANGED"]


def test_cr13_bad_input_is_refused(conn, client):
    a = seed_lender(conn, "cr13-bad", PASSWORD)
    conn.commit()
    l1 = sign_in(client, a["users"]["l1.north"][1])
    r = client.post("/api/agencies", headers=l1, json={**ACME, "engagement_end": "2025-12-31"})
    assert (r.status_code, r.json()["code"]) == (422, "OUT_OF_RANGE")
    assert client.post("/api/agencies", headers=l1, json={**ACME, "type": "TRUST"}).status_code == 400
    assert client.post("/api/agencies", headers=l1, json={**ACME, "name": "  "}).json()["code"] == "VALIDATION_FAILED"
    agency = client.post("/api/agencies", headers=l1, json=ACME).json()
    r = client.patch(f"/api/agencies/{agency['id']}", headers=l1, json={"engagement_start": "2027-01-01"})
    assert r.status_code == 422  # the end date in the table is now before the new start
    assert client.patch(f"/api/agencies/{agency['id']}", headers=l1, json={"name": None}).status_code == 400


def test_cr13_the_export_does_not_let_a_name_run_as_a_spreadsheet_formula(conn, client):
    a = seed_lender(conn, "cr13-csv", PASSWORD)
    conn.commit()
    l1 = sign_in(client, a["users"]["l1.north"][1])
    client.post("/api/agencies", headers=l1, json={**SOLO, "name": "=HYPERLINK(\"http://x\")"})
    assert list(csv.reader(io.StringIO(client.get("/api/agencies/export.csv", headers=l1).text)))[1][0].startswith("'=")


def test_cr13_only_the_l1_reads_or_changes_the_list(conn, client):
    a = seed_lender(conn, "cr13-who", PASSWORD)
    conn.commit()
    for key in ("l2.alpha", "exec"):
        h = sign_in(client, a["users"][key][1])
        for r in (client.get("/api/agencies", headers=h), client.get("/api/agencies/export.csv", headers=h),
                  client.post("/api/agencies", headers=h, json=ACME)):
            assert (r.status_code, r.json()["code"]) == (403, "FORBIDDEN")
