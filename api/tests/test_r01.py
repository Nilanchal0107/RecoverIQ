"""R01 Case Intake: TK-05 acceptance checks (Test Plan §2)."""

import csv
import io
import json

from app.seed import seed_lender
from tests.conftest import PASSWORD, sign_in

HEADERS = [
    "loan_account_no", "portfolio_code", "borrower_name", "phone", "pincode", "state",
    "emi_amount", "overdue_principal", "overdue_interest", "oldest_unpaid_due_date",
    "email", "address", "city", "preferred_language", "penal_charges", "penal_reason",
    "outstanding_total", "missed_emis", "bounce_count",
]
AS_OF = "2026-12-10"


def make_row(account="LN-SYN-0001", *, phone="+919800000021", name="Synthetic Borrower",
             portfolio="PL", **overrides):
    row = {
        "loan_account_no": account,
        "portfolio_code": portfolio,
        "borrower_name": name,
        "phone": phone,
        "pincode": "411001",
        "state": "Maharashtra",
        "emi_amount": "500000",
        "overdue_principal": "250000",
        "overdue_interest": "15000",
        "oldest_unpaid_due_date": "2026-12-01",
        "email": "borrower@example.test",
        "address": "1 Synthetic Road",
        "city": "Pune",
        "preferred_language": "en",
        "penal_charges": "0",
        "penal_reason": "",
        "outstanding_total": "900000",
        "missed_emis": "1",
        "bounce_count": "0",
    }
    row.update(overrides)
    return row


def csv_bytes(rows, headers=HEADERS):
    output = io.StringIO(newline="")
    # The missing-header fixture intentionally omits some row keys from the CSV columns.
    writer = csv.DictWriter(output, fieldnames=headers, lineterminator="\n", extrasaction="ignore")
    writer.writeheader()
    writer.writerows(rows)
    return output.getvalue().encode("utf-8")


def post_import(client, headers, content, filename="cases.csv"):
    return client.post(
        "/api/imports",
        headers=headers,
        files={"file": (filename, content, "text/csv" if filename.endswith(".csv") else "application/json")},
        data={"as_of_date": AS_OF, "is_synthetic": "true"},
    )


def test_r01_ac1_reimport_identical_file_is_unchanged_and_audited(conn, client):
    lender = seed_lender(conn, "r01-ac1", PASSWORD)
    conn.commit()
    headers = sign_in(client, lender["users"]["l1.north"][1])
    content = csv_bytes([make_row()])

    first = post_import(client, headers, content)
    assert first.status_code == 202, first.text
    assert first.json()["created_count"] == 1

    second = post_import(client, headers, content)
    assert second.status_code == 202, second.text
    result = second.json()
    assert (result["created_count"], result["updated_count"], result["unchanged_count"]) == (0, 0, 1)
    assert result["rejected"] == []
    assert conn.execute("SELECT count(*) AS n FROM collection_case WHERE lender_id=%s", (lender["lender"],)).fetchone()["n"] == 1
    assert conn.execute("SELECT count(*) AS n FROM borrower WHERE lender_id=%s", (lender["lender"],)).fetchone()["n"] == 1
    event = conn.execute(
        "SELECT count(*) AS n FROM audit_event WHERE lender_id=%s AND entity='import_batch' AND entity_id=%s",
        (lender["lender"], result["id"]),
    ).fetchone()
    assert event["n"] == 1


def test_r01_ac3_borrower_deduplication_is_within_lender_only(conn, client):
    first_lender = seed_lender(conn, "r01-ac3a", PASSWORD)
    second_lender = seed_lender(conn, "r01-ac3b", PASSWORD)
    conn.commit()
    shared_phone = "+919800000022"

    first_result = post_import(
        client, sign_in(client, first_lender["users"]["l1.north"][1]),
        csv_bytes([make_row("LN-AC3-A", phone=shared_phone), make_row("LN-AC3-B", phone=shared_phone)]),
    )
    second_result = post_import(
        client, sign_in(client, second_lender["users"]["l1.north"][1]),
        csv_bytes([make_row("LN-AC3-C", phone=shared_phone)]),
    )
    assert first_result.status_code == second_result.status_code == 202
    assert first_result.json()["created_count"] == 2
    assert second_result.json()["created_count"] == 1

    counts = conn.execute(
        "SELECT lender_id, count(*) AS n FROM borrower WHERE lender_id IN (%s,%s) GROUP BY lender_id",
        (first_lender["lender"], second_lender["lender"]),
    ).fetchall()
    by_lender = {row["lender_id"]: row["n"] for row in counts}
    assert by_lender == {first_lender["lender"]: 1, second_lender["lender"]: 1}
    assert conn.execute(
        "SELECT count(*) AS n FROM collection_case WHERE lender_id=%s", (first_lender["lender"],)
    ).fetchone()["n"] == 2


def test_r01_ac4_missing_headers_reject_file_and_bad_rows_are_listed(conn, client):
    lender = seed_lender(conn, "r01-ac4", PASSWORD)
    conn.commit()
    headers = sign_in(client, lender["users"]["l1.north"][1])

    csv_data = csv_bytes([make_row()], headers=[h for h in HEADERS if h != "phone"])
    missing = post_import(client, headers, csv_data)
    assert missing.status_code == 400

    rows = [
        make_row("LN-AC4-GOOD"),
        make_row("LN-AC4-BAD", phone="not-a-phone"),
        make_row("LN-AC4-DUP"),
        make_row("LN-AC4-DUP", name="Other Synthetic Borrower"),
    ]
    imported = post_import(client, headers, csv_bytes(rows))
    assert imported.status_code == 202, imported.text
    result = imported.json()
    assert result["created_count"] == 1
    assert result["rejected"] == [
        {"row": 2, "error": "INVALID_ROW"},
        {"row": 3, "error": "DUPLICATE_KEY_IN_FILE"},
        {"row": 4, "error": "DUPLICATE_KEY_IN_FILE"},
    ]
    assert "not-a-phone" not in imported.text

    # Optional bounce_count omitted (R01-BR3), and JSON per-row missing/null key rejects only that row (R01-BR8).
    without_bounce = csv_bytes([make_row("LN-AC4-NOBOUNCE")], headers=[h for h in HEADERS if h != "bounce_count"])
    assert post_import(client, headers, without_bounce).status_code == 202

    json_rows = [
        make_row("LN-AC4-JSON-OK"),
        {k: v for k, v in make_row("LN-AC4-JSON-MISSING").items() if k != "phone"},
        make_row(None),
    ]
    json_res = post_import(client, headers, json.dumps(json_rows).encode("utf-8"), filename="cases.json")
    assert json_res.status_code == 202, json_res.text
    assert json_res.json()["created_count"] == 1
    assert json_res.json()["rejected"] == [
        {"row": 2, "error": "INVALID_ROW"},
        {"row": 3, "error": "INVALID_ROW"},
    ]


def test_r01_ac6_imported_rows_and_batch_are_synthetic(conn, client):
    lender = seed_lender(conn, "r01-ac6", PASSWORD)
    conn.commit()
    headers = sign_in(client, lender["users"]["l1.north"][1])
    response = post_import(client, headers, csv_bytes([make_row("LN-AC6-SYNTHETIC")]))
    assert response.status_code == 202, response.text
    batch_id = response.json()["id"]

    flags = conn.execute(
        """SELECT b.is_synthetic AS borrower_synthetic, l.is_synthetic AS loan_synthetic,
                  c.is_synthetic AS case_synthetic, ib.is_synthetic AS batch_synthetic
           FROM import_batch ib
           JOIN loan_account l ON l.last_import_batch_id=ib.id
           JOIN borrower b ON b.id=l.borrower_id
           JOIN collection_case c ON c.loan_account_id=l.id
           WHERE ib.id=%s""",
        (batch_id,),
    ).fetchone()
    assert flags == {
        "borrower_synthetic": True,
        "loan_synthetic": True,
        "case_synthetic": True,
        "batch_synthetic": True,
    }


def test_r01_ac6_import_succeeds_when_demo_mode_is_false(conn, client):
    lender = seed_lender(conn, "r01-nondemo", PASSWORD)
    conn.execute("UPDATE lender SET demo_mode=false,simulated_offset=NULL WHERE id=%s", (lender["lender"],))
    conn.commit()
    headers = sign_in(client, lender["users"]["l1.north"][1])
    response = post_import(client, headers, csv_bytes([make_row("LN-AC6-NONDEMO")]))
    assert response.status_code == 202, response.text
    assert response.json()["created_count"] == 1
