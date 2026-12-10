"""R01 Case Intake: TK-05 and TK-06 acceptance checks (Test Plan §2)."""

import csv
import io
import json
from datetime import UTC, datetime, timedelta
from zoneinfo import ZoneInfo

from app.domain import case_state
from app.seed import seed_lender
from tests.conftest import PASSWORD, events, sign_in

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


def test_r01_ac2_dpd_and_buckets_match_boundary_table(conn, client):
    lender = seed_lender(conn, "r01-ac2", PASSWORD)
    conn.commit()
    headers = sign_in(client, lender["users"]["l1.north"][1])

    # Fixture relative to AS_OF = 2026-12-10: covers 0 (cured), 1, 30/31, 60/61, and 90/91 edges.
    fixtures = [
        ("LN-AC2-0", "2026-12-01", "0", "0", 0, "STANDARD", False, "CLOSED"),
        ("LN-AC2-1", "2026-12-10", "100000", "5000", 1, "SMA_0", False, "OPEN"),
        ("LN-AC2-30", "2026-11-11", "100000", "5000", 30, "SMA_0", False, "OPEN"),
        ("LN-AC2-31", "2026-11-10", "100000", "5000", 31, "SMA_1", False, "OPEN"),
        ("LN-AC2-60", "2026-10-12", "100000", "5000", 60, "SMA_1", False, "OPEN"),
        ("LN-AC2-61", "2026-10-11", "100000", "5000", 61, "SMA_2", False, "OPEN"),
        ("LN-AC2-90", "2026-09-12", "100000", "5000", 90, "SMA_2", False, "OPEN"),
        ("LN-AC2-91", "2026-09-11", "100000", "5000", 91, "NPA", True, "OPEN"),
    ]
    rows = [
        make_row(
            acct,
            phone=f"+9198000001{idx:02d}",
            oldest_unpaid_due_date=due,
            overdue_principal=principal,
            overdue_interest=interest,
            missed_emis="1",
        )
        for idx, (acct, due, principal, interest, *_rest) in enumerate(fixtures, start=1)
    ]
    response = post_import(client, headers, csv_bytes(rows))
    assert response.status_code == 202, response.text
    body = response.json()
    assert (body["created_count"], body["closed_count"], body["rejected"]) == (7, 1, [])

    stored = conn.execute(
        """SELECT l.loan_account_last4, c.dpd, c.asset_tag, c.default_flag, c.default_rule_version_id,
                  c.status, c.close_reason, c.opened_at
           FROM collection_case c
           JOIN loan_account l ON l.id = c.loan_account_id
           WHERE c.lender_id = %s""",
        (lender["lender"],),
    ).fetchall()
    by_last4 = {row["loan_account_last4"]: row for row in stored}
    for acct, _due, _p, _i, exp_dpd, exp_tag, exp_default, exp_status in fixtures:
        row = by_last4[acct[-4:]]
        assert row["dpd"] == exp_dpd, (acct, row)
        assert row["asset_tag"] == exp_tag, (acct, row)
        assert row["default_flag"] is exp_default, (acct, row)
        assert row["default_rule_version_id"] is not None, (acct, row)
        assert row["status"] == exp_status, (acct, row)
        if exp_status == "OPEN":
            assert row["opened_at"] is not None
        else:
            assert row["close_reason"] == "CURED_PER_LENDER_FILE"


def test_r01_ac5_cured_row_closes_open_case_and_missing_account_is_unchanged(conn, client):
    lender = seed_lender(conn, "r01-ac5a", PASSWORD)
    conn.commit()
    l1 = sign_in(client, lender["users"]["l1.north"][1])

    first = post_import(
        client,
        l1,
        csv_bytes([
            make_row("LN-CURE-1", phone="+919800000501", oldest_unpaid_due_date="2026-09-01", missed_emis="4"),
            make_row("LN-MISS-2", phone="+919800000502", oldest_unpaid_due_date="2026-11-15", missed_emis="1"),
        ]),
    )
    assert first.status_code == 202, first.text
    assert first.json()["created_count"] == 2

    cases = conn.execute(
        """SELECT l.loan_account_last4, c.*
           FROM collection_case c JOIN loan_account l ON l.id = c.loan_account_id
           WHERE c.lender_id = %s""",
        (lender["lender"],),
    ).fetchall()
    by_last4 = {row["loan_account_last4"]: row for row in cases}
    cured_before = by_last4["RE-1"]
    missing_before = by_last4["SS-2"]
    assert cured_before["asset_tag"] == "NPA"

    # Put LN-CURE-1 into PTP with an open promise before the lender file reports it cured.
    case_state.transition_case(
        conn, lender_id=lender["lender"], case_id=cured_before["id"],
        to_status="IN_PROGRESS", cause="FIRST_CONTACT",
        actor_id=case_state.SYSTEM_ACTOR_ID, actor_role="SYSTEM",
    )
    case_state.transition_case(
        conn, lender_id=lender["lender"], case_id=cured_before["id"],
        to_status="PTP", cause="PROMISE_RECORDED",
        actor_id=lender["users"]["l2.alpha"][0], actor_role="L2",
    )
    conn.execute(
        """INSERT INTO promise_to_pay (lender_id, case_id, amount, due_date, deadline_at, state, created_by)
           VALUES (%s, %s, 50000, '2026-12-15', '2026-12-16T18:29:00Z', 'CREATED', %s)""",
        (lender["lender"], cured_before["id"], lender["users"]["l2.alpha"][0]),
    )
    conn.commit()
    cured_before = conn.execute("SELECT * FROM collection_case WHERE id = %s", (cured_before["id"],)).fetchone()

    # Second file reports LN-CURE-1 with nothing overdue and omits LN-MISS-2 completely.
    second = post_import(
        client,
        l1,
        csv_bytes([
            make_row(
                "LN-CURE-1",
                phone="+919800000501",
                oldest_unpaid_due_date="2026-09-01",
                overdue_principal="0",
                overdue_interest="0",
                penal_charges="0",
                missed_emis="0",
            ),
        ]),
    )
    assert second.status_code == 202, second.text
    body = second.json()
    assert (body["created_count"], body["updated_count"], body["closed_count"]) == (0, 0, 1)

    cured_after = conn.execute("SELECT * FROM collection_case WHERE id = %s", (cured_before["id"],)).fetchone()
    missing_after = conn.execute("SELECT * FROM collection_case WHERE id = %s", (missing_before["id"],)).fetchone()

    assert cured_after["status"] == "CLOSED"
    assert cured_after["status"] != "PAID"
    assert cured_after["close_reason"] == "CURED_PER_LENDER_FILE"
    assert cured_after["closed_at"] is not None
    assert cured_after["paid_at"] is None
    assert cured_after["dpd"] == 0
    assert cured_after["asset_tag"] == "STANDARD"
    assert cured_after["default_flag"] is False
    assert cured_after["version"] == cured_before["version"] + 1
    promise_state = conn.execute(
        "SELECT state, judged_at FROM promise_to_pay WHERE case_id = %s",
        (cured_before["id"],),
    ).fetchone()
    assert promise_state["state"] == "CANCELLED" and promise_state["judged_at"] is not None

    # Account omitted from the file is left completely unchanged (R01-BR6).
    assert missing_after["status"] == missing_before["status"]
    assert missing_after["dpd"] == missing_before["dpd"]
    assert missing_after["overdue_amount"] == missing_before["overdue_amount"]
    assert missing_after["version"] == missing_before["version"]

    assert any(
        e["action"] == "CASE_STATUS_CHANGED"
        and e["entity_id"] == cured_before["id"]
        and e["payload"].get("to") == "CLOSED"
        and e["payload"].get("close_reason") == "CURED_PER_LENDER_FILE"
        for e in events(conn, lender["lender"])
    )


def test_r01_ac5_provisional_cash_or_open_dispute_holds_cure_and_escalates_to_l2(conn, client):
    lender = seed_lender(conn, "r01-ac5b", PASSWORD)
    conn.commit()
    l1 = sign_in(client, lender["users"]["l1.north"][1])

    first = post_import(
        client,
        l1,
        csv_bytes([
            make_row("LN-CASH-1", phone="+919800000511", overdue_principal="200000", overdue_interest="0"),
            make_row("LN-DISP-2", phone="+919800000512", overdue_principal="200000", overdue_interest="0"),
        ]),
    )
    assert first.status_code == 202, first.text
    rows = conn.execute(
        """SELECT l.loan_account_last4, c.*
           FROM collection_case c JOIN loan_account l ON l.id = c.loan_account_id
           WHERE c.lender_id = %s""",
        (lender["lender"],),
    ).fetchall()
    by_last4 = {row["loan_account_last4"]: row for row in rows}
    cash_case = by_last4["SH-1"]
    disp_case = by_last4["SP-2"]

    now = datetime.now(UTC)
    conn.execute("UPDATE collection_case SET branch_id = %s WHERE id = %s",
                 (lender["branches"]["Alpha"], cash_case["id"]))
    conn.execute(
        """INSERT INTO payment (lender_id, case_id, borrower_id, source, amount, state,
                                collected_at, sync_result, deposit_due_at)
           VALUES (%s, %s, %s, 'CASH', 200000, 'PROVISIONAL', %s, 'APPLIED', %s)""",
        (lender["lender"], cash_case["id"], cash_case["borrower_id"], now, now + timedelta(days=1)),
    )
    conn.execute(
        "UPDATE collection_case SET status = 'DISPUTED', status_before_dispute = 'OPEN', pending_amount = 0 WHERE id = %s",
        (disp_case["id"],),
    )
    conn.execute(
        """INSERT INTO dispute (lender_id, case_id, type, note, raised_by, owner_user_id, level, state, due_at)
           VALUES (%s, %s, 'PAID_CLAIM', 'Borrower claims paid', %s, %s, 'L2', 'OPEN', %s)""",
        (lender["lender"], disp_case["id"], lender["users"]["l2.alpha"][0], lender["users"]["l2.alpha"][0],
         now + timedelta(days=7)),
    )
    conn.commit()

    cured_rows = [
        make_row("LN-CASH-1", phone="+919800000511", overdue_principal="0", overdue_interest="0", missed_emis="0"),
        make_row("LN-DISP-2", phone="+919800000512", overdue_principal="0", overdue_interest="0", missed_emis="0"),
    ]
    second = post_import(client, l1, csv_bytes(cured_rows))
    assert second.status_code == 202, second.text
    assert (second.json()["closed_count"], second.json()["updated_count"]) == (0, 2)

    cash_after = conn.execute("SELECT status FROM collection_case WHERE id = %s", (cash_case["id"],)).fetchone()
    disp_after = conn.execute("SELECT status FROM collection_case WHERE id = %s", (disp_case["id"],)).fetchone()
    assert cash_after["status"] == "OPEN"
    assert disp_after["status"] == "DISPUTED"

    escs = conn.execute(
        "SELECT * FROM escalation WHERE lender_id = %s AND cause = 'CURE_HELD' ORDER BY case_id",
        (lender["lender"],),
    ).fetchall()
    assert len(escs) == 2
    by_case = {e["case_id"]: e for e in escs}
    assert by_case[cash_case["id"]]["owner_user_id"] == lender["users"]["l2.alpha"][0]
    assert by_case[cash_case["id"]]["level"] == "L2"
    assert by_case[disp_case["id"]]["level"] == "L1"  # unmapped branch falls back to L1

    # Re-importing the same cured rows with modified email must not stack duplicate CURE_HELD escalations.
    third = post_import(
        client,
        l1,
        csv_bytes([
            make_row("LN-CASH-1", phone="+919800000511", overdue_principal="0", overdue_interest="0",
                     missed_emis="0", email="updated@example.test"),
        ]),
    )
    assert third.status_code == 202, third.text
    assert conn.execute(
        "SELECT count(*) AS n FROM escalation WHERE case_id = %s AND cause = 'CURE_HELD'",
        (cash_case["id"],),
    ).fetchone()["n"] == 1

    # Mapped branch without an active L2 falls back to that branch's parent regional L1 (not another region's L1).
    first_reg = post_import(
        client,
        l1,
        csv_bytes([
            make_row("LN-REG-3", phone="+919800000513", overdue_principal="200000", overdue_interest="0"),
            make_row("LN-BACK-4", phone="+919800000514", oldest_unpaid_due_date="2026-12-01",
                     overdue_principal="200000", overdue_interest="0"),
        ]),
    )
    assert first_reg.status_code == 202, first_reg.text
    reg_rows = {
        r["loan_account_last4"]: r
        for r in conn.execute(
            """SELECT l.loan_account_last4, c.*
               FROM collection_case c JOIN loan_account l ON l.id = c.loan_account_id
               WHERE c.lender_id = %s AND l.loan_account_last4 IN ('EG-3', 'CK-4')""",
            (lender["lender"],),
        ).fetchall()
    }
    reg_case = reg_rows["EG-3"]
    back_case = reg_rows["CK-4"]
    echo_branch = conn.execute(
        "INSERT INTO org_unit (lender_id, kind, parent_id, name) VALUES (%s, 'BRANCH', %s, 'South Echo') RETURNING id",
        (lender["lender"], lender["regions"]["South"]),
    ).fetchone()["id"]
    conn.execute("UPDATE collection_case SET branch_id = %s WHERE id = %s", (echo_branch, reg_case["id"]))
    conn.execute(
        """INSERT INTO payment (lender_id, case_id, borrower_id, source, amount, state,
                                collected_at, sync_result, deposit_due_at)
           VALUES (%s, %s, %s, 'CASH', 200000, 'PROVISIONAL', %s, 'APPLIED', %s)""",
        (lender["lender"], reg_case["id"], reg_case["borrower_id"], now, now + timedelta(days=1)),
    )
    # Post-cutoff confirmed payment covers LN-BACK-4 for an older snapshot (must close as PAID, not CURED_PER_LENDER_FILE).
    case_state.apply_confirmed_payment(
        conn, lender_id=lender["lender"], case_id=back_case["id"], amount=100000,
        source="WEBHOOK", gateway_payment_id="pay_r01_ac5_postcutoff",
        confirmed_at=datetime(2026, 12, 10, 15, 0, tzinfo=ZoneInfo("Asia/Kolkata")),
    )
    conn.commit()

    # Trigger CURE_HELD on LN-REG-3 and re-import backdated LN-BACK-4 (as_of_date = 2026-12-09) with remaining 100,000.
    held_reg = post_import(
        client, l1,
        csv_bytes([make_row("LN-REG-3", phone="+919800000513", overdue_principal="0", overdue_interest="0", missed_emis="0")]),
    )
    assert held_reg.status_code == 202 and held_reg.json()["updated_count"] == 1
    reg_esc = conn.execute(
        "SELECT owner_user_id, level FROM escalation WHERE case_id = %s AND cause = 'CURE_HELD'",
        (reg_case["id"],),
    ).fetchone()
    assert reg_esc == {"owner_user_id": lender["users"]["l1.south"][0], "level": "L1"}

    back_resp = client.post(
        "/api/imports",
        headers=l1,
        files={"file": ("back.csv", csv_bytes([
            make_row("LN-BACK-4", phone="+919800000514", oldest_unpaid_due_date="2026-12-01",
                     overdue_principal="100000", overdue_interest="0", missed_emis="1"),
        ]), "text/csv")},
        data={"as_of_date": "2026-12-09", "is_synthetic": "true"},
    )
    assert back_resp.status_code == 202, back_resp.text
    back_after = conn.execute("SELECT status, close_reason FROM collection_case WHERE id = %s", (back_case["id"],)).fetchone()
    assert (back_after["status"], back_after["close_reason"]) == ("PAID", None)


