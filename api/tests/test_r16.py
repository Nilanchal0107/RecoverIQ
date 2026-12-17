"""R16 Security and Privacy: AC1, AC2 (API part) and AC3 (Test Plan §2)."""
import base64
import uuid
from datetime import UTC, date, datetime

import psycopg
import pytest
from fastapi.testclient import TestClient

from app import main
from app.core import crypto
from app.domain import pii
from app.domain.permissions import DEFAULT_RANKS
from app.seed import seed_lender
from tests.conftest import PASSWORD, events, sign_in, token_for
from tests.test_r17 import REQUESTS, add_user

# One synthetic borrower. Each test looks for these raw values where they must not be.
RAW = {
    "name": "Ravi Kumar Sharma",
    "phone": "+919876543221",
    "email": "ravi.sharma@example.com",
    "address": "Flat 4, Synthetic Lane, Pune",
    "loan_account_no": "LN00984821",
}


def make_case(conn, lender_id, branch_id, *, phone=RAW["phone"], number=RAW["loan_account_no"]) -> dict:
    """A synthetic portfolio, borrower, loan account and case. The case import (TK-05) does this later."""
    uploader_id = conn.execute(
        "SELECT id FROM app_user WHERE lender_id=%s LIMIT 1", (lender_id,)
    ).fetchone()["id"]
    batch_id = conn.execute(
        """INSERT INTO import_batch
           (lender_id,uploaded_by,source,file_name,file_sha256,format,as_of_date,state,is_synthetic)
           VALUES (%s,%s,'FILE','fixture.csv','test-fixture','CSV',DATE '2026-12-01','COMPLETED',true)
           RETURNING id""",
        (lender_id, uploader_id),
    ).fetchone()["id"]
    portfolio = conn.execute(
        "INSERT INTO portfolio (lender_id, code, name, product) VALUES (%s, %s, 'Personal loans (synthetic)', 'PL')"
        " RETURNING id", (lender_id, f"PL-{uuid.uuid4().hex[:6]}"),
    ).fetchone()["id"]
    borrower = pii.insert_borrower(
        conn, lender_id=lender_id, name=RAW["name"], phone=phone, email=RAW["email"], address=RAW["address"],
        pincode="411001", city="Pune", state="Maharashtra", preferred_language="mr", is_synthetic=True,
    )
    loan = pii.insert_loan_account(
        conn, lender_id=lender_id, portfolio_id=portfolio, borrower_id=borrower["id"], loan_account_no=number,
        emi_amount=500000, overdue_principal=900000, overdue_interest=100000, oldest_unpaid_due_date=date(2026, 10, 5),
        as_of_date=date(2026, 12, 1), last_import_batch_id=batch_id, is_synthetic=True,
    )
    case = conn.execute(
        """
        INSERT INTO collection_case (lender_id, loan_account_id, borrower_id, portfolio_id, branch_id, status, dpd,
            asset_tag, default_flag, track, track_since, overdue_amount, holdout, is_synthetic)
        VALUES (%s, %s, %s, %s, %s, 'OPEN', 57, 'SMA_1', false, 'UNROUTED', %s, 1000000, false, true) RETURNING *
        """,
        (lender_id, loan["id"], borrower["id"], portfolio, branch_id, datetime.now(UTC)),
    ).fetchone()
    conn.commit()
    return {"borrower": borrower, "loan": loan, "case": case}


def raw_values_in(text: str) -> list[str]:
    digits = RAW["phone"][3:]  # also catch the number without +91
    found = [k for k, v in RAW.items() if k != "name" and v.lower() in text.lower()]
    return found + (["phone digits"] if digits in text else [])


# R16-AC1 ------------------------------------------------------------------------------------------------

# Permissions Matrix §3, for the borrower above.
EXPECTED = {
    "AGENT": {"name": RAW["name"], "phone": None, "email": "r***@e***.com", "address": RAW["address"],
              "loan_account_no": "XXXX4821"},
    "L2": {"name": RAW["name"], "phone": "98XXXXXX21", "email": "r***@e***.com", "address": RAW["address"],
           "loan_account_no": "XXXX4821"},
    "L1": {"name": RAW["name"], "phone": "98XXXXXX21", "email": "r***@e***.com", "address": RAW["address"],
           "loan_account_no": "XXXX4821"},
    "EXEC": {"name": "R. K. S.", "phone": "98XXXXXX21", "email": "r***@e***.com", "address": "411001",
             "loan_account_no": "XXXX4821"},
}


@pytest.mark.parametrize("role", EXPECTED)
def test_r16_ac1_each_role_sees_each_borrower_field_as_the_matrix_says(conn, role):
    a = seed_lender(conn, "alpha", PASSWORD)
    made = make_case(conn, a["lender"], a["branches"]["Alpha"])
    view = pii.borrower_view(made["borrower"], made["loan"], DEFAULT_RANKS[role])
    assert {k: view[k] for k in EXPECTED[role]} == EXPECTED[role]
    assert view["pincode"] == "411001"  # pin code, state and amounts are never masked (R16-BR1)


def test_r16_ac1_a_reader_with_no_rank_sees_no_personal_field(conn):
    a = seed_lender(conn, "alpha", PASSWORD)
    made = make_case(conn, a["lender"], a["branches"]["Alpha"])
    view = pii.borrower_view(made["borrower"], made["loan"], None)  # the setup account
    assert [view[k] for k in ("name", "phone", "email", "address", "loan_account_no")] == [None] * 5


def test_r16_ac1_no_response_of_any_route_carries_raw_personal_data(conn, client):
    a = seed_lender(conn, "alpha", PASSWORD)
    made = make_case(conn, a["lender"], a["branches"]["Alpha"])
    l2 = sign_in(client, a["users"]["l2.alpha"][1])
    for field in pii.UNMASKABLE:  # unmask each field first, so that the audit log has the events
        assert client.post(f"/api/cases/{made['case']['id']}/unmask", headers=l2,
                           json={"field": field, "reason": "Borrower asked for a callback"}).status_code == 200
    users = {
        "AGENT": add_user(conn, a["lender"], "AGENT", a["branches"]["Alpha"]),
        "L2": a["users"]["l2.alpha"][0], "L1": a["users"]["l1.north"][0], "EXEC": a["users"]["exec"][0],
        "SETUP": add_user(conn, a["lender"], "SETUP"),
    }
    conn.commit()
    requests = {op: r for op, r in REQUESTS.items() if op not in ("O9", "O46")}  # O9 is the unmask itself (AC2)
    requests["O24 csv"] = ("GET", "/api/audit-events?format=csv", None)
    for role, user_id in users.items():
        headers = token_for(conn, user_id)
        for op, (method, path, body) in requests.items():
            if op == "O26":
                r = client.post(path, headers=headers, files={"file": ("bad.csv", b"bad", "text/csv")},
                                data={"is_synthetic": "true"})
            elif op == "O49":  # a live stream does not end, so read its first line only; test_r12_ac3 reads its events
                with client.stream(method, path, headers=headers) as stream:
                    assert raw_values_in(next(stream.iter_lines(), "")) == [], (role, op)
                continue
            else:
                r = client.request(method, path, headers=headers, json=body)
            assert raw_values_in(r.text) == [], (role, op)


def test_r16_ac1_the_executive_does_not_see_agent_phones(conn, client):
    a = seed_lender(conn, "alpha", PASSWORD)
    agent = add_user(conn, a["lender"], "AGENT", a["branches"]["Alpha"], key="agent.one")
    conn.execute("UPDATE app_user SET phone = '+919800000055' WHERE id = %s", (agent,))
    conn.commit()
    phone_seen_by = lambda key: next(  # noqa: E731
        u["phone"] for u in client.get("/api/users", headers=sign_in(client, a["users"][key][1])).json()
        if u["id"] == str(agent)
    )
    assert phone_seen_by("l1.north") == "+919800000055"
    assert phone_seen_by("exec") is None


# R16-AC2 (API part; the [Unmask] button on W04 arrives with TK-07) -------------------------------------


def unmask(client, headers, case_id, field="PHONE", reason="Borrower asked for a callback"):
    return client.post(f"/api/cases/{case_id}/unmask", headers=headers, json={"field": field, "reason": reason})


def test_r16_ac2_l2_unmasks_with_a_reason_and_the_audit_keeps_the_reason_not_the_value(conn, client):
    a = seed_lender(conn, "alpha", PASSWORD)
    made = make_case(conn, a["lender"], a["branches"]["Alpha"])
    l2 = sign_in(client, a["users"]["l2.alpha"][1])
    case_id = made["case"]["id"]
    before = len(events(conn, a["lender"]))

    r = unmask(client, l2, case_id)
    assert (r.status_code, r.json()) == (200, {"field": "PHONE", "value": RAW["phone"]})
    assert r.headers["cache-control"] == "no-store"
    assert unmask(client, l2, case_id, "EMAIL").json()["value"] == RAW["email"]
    assert unmask(client, l2, case_id, "LOAN_ACCOUNT_NO").json()["value"] == RAW["loan_account_no"]

    new = events(conn, a["lender"])[before:]
    assert [(e["action"], e["result"], e["reason"], e["payload"]["field"]) for e in new] == [
        ("PII_UNMASKED", "OK", "Borrower asked for a callback", f) for f in ("PHONE", "EMAIL", "LOAN_ACCOUNT_NO")
    ]
    assert all(e["branch_id"] == a["branches"]["Alpha"] for e in new)
    assert raw_values_in(str([e["payload"] for e in new])) == []


@pytest.mark.parametrize("reason", ["", "   ", None])
def test_r16_ac2_an_unmask_without_a_reason_is_refused(conn, client, reason):
    a = seed_lender(conn, "alpha", PASSWORD)
    made = make_case(conn, a["lender"], a["branches"]["Alpha"])
    l2 = sign_in(client, a["users"]["l2.alpha"][1])
    before = len(events(conn, a["lender"]))
    body = {"field": "PHONE"} | ({} if reason is None else {"reason": reason})
    r = client.post(f"/api/cases/{made['case']['id']}/unmask", headers=l2, json=body)
    assert (r.status_code, r.json()["code"]) == (400, "VALIDATION_FAILED")
    assert len(events(conn, a["lender"])) == before


def test_r16_ac2_the_executive_and_the_agent_get_403_and_the_attempt_is_audited(conn, client):
    a = seed_lender(conn, "alpha", PASSWORD)
    made = make_case(conn, a["lender"], a["branches"]["Alpha"])
    agent = add_user(conn, a["lender"], "AGENT", a["branches"]["Alpha"])
    for headers in (sign_in(client, a["users"]["exec"][1]), token_for(conn, agent)):
        before = len(events(conn, a["lender"]))
        r = unmask(client, headers, made["case"]["id"])
        assert (r.status_code, r.json()["code"]) == (403, "FORBIDDEN")
        new = events(conn, a["lender"])[before:]
        assert [(e["action"], e["result"], e["payload"]["cause"]) for e in new] == [
            ("PII_UNMASK_REFUSED", "REJECTED", "NO_PERMISSION")
        ]


def test_r16_ac2_unmask_follows_the_case_scope(conn, client):
    a = seed_lender(conn, "alpha", PASSWORD)
    b = seed_lender(conn, "beta", PASSWORD)
    alpha_case = make_case(conn, a["lender"], a["branches"]["Alpha"])["case"]["id"]
    unmapped = make_case(conn, a["lender"], None, phone="+919800000088", number="LN0000000088")["case"]["id"]
    beta_case = make_case(conn, b["lender"], b["branches"]["Alpha"], phone="+919800000099")["case"]["id"]
    status = lambda key, case: unmask(client, sign_in(client, a["users"][key][1]), case).status_code  # noqa: E731

    assert status("l2.alpha", alpha_case) == 200
    assert status("l1.north", alpha_case) == 200
    assert status("l2.bravo", alpha_case) == 403  # another branch
    assert status("l1.south", alpha_case) == 403  # another region
    assert status("l1.south", unmapped) == 200  # the "Unmapped pin code" list belongs to the L1 managers (R4-BR2)
    assert status("l2.alpha", unmapped) == 403
    assert status("l1.north", beta_case) == 403  # another lender: 403, not 404
    assert status("l1.north", uuid.uuid4()) == 404
    refused = [e for e in events(conn, a["lender"]) if e["action"] == "PII_UNMASK_REFUSED"]
    assert [e["payload"]["cause"] for e in refused] == ["OUT_OF_SCOPE"] * 4  # the 404 is not an attempt on a case
    assert events(conn, b["lender"]) == []  # nothing goes into the other lender's chain


# R16-AC3 ------------------------------------------------------------------------------------------------


def test_r16_ac3_personal_columns_are_ciphertext_with_a_key_id(conn, admin):
    a = seed_lender(conn, "alpha", PASSWORD)
    made = make_case(conn, a["lender"], a["branches"]["Alpha"])
    b = admin.execute("SELECT * FROM borrower WHERE id = %s", (made["borrower"]["id"],)).fetchone()
    loan = admin.execute("SELECT * FROM loan_account WHERE id = %s", (made["loan"]["id"],)).fetchone()
    for row, column in ((b, "phone"), (b, "email"), (b, "address"), (loan, "loan_account_no")):
        stored = bytes(row[f"{column}_enc"])
        assert row[f"{column}_key_id"] == "test-k1"
        assert RAW[column].encode() not in stored
        assert len(stored) == 12 + len(RAW[column]) + 16  # nonce, ciphertext, tag
        plain = crypto.decrypt(stored, row[f"{column}_key_id"], lender_id=a["lender"], column=column)
        assert plain == RAW[column]
    # The whole rows, as PostgreSQL shows them, hold no raw value; the name stays plain (R16-BR3).
    as_text = admin.execute(
        "SELECT b::text || l::text AS t FROM borrower b JOIN loan_account l ON l.borrower_id = b.id"
    ).fetchone()["t"]
    assert raw_values_in(as_text) == [] and RAW["name"] in as_text
    assert loan["loan_account_last4"] == "4821"


def test_r16_ac3_lookup_by_phone_and_account_number_works_through_the_blind_index(conn):
    a = seed_lender(conn, "alpha", PASSWORD)
    b = seed_lender(conn, "beta", PASSWORD)
    made = make_case(conn, a["lender"], a["branches"]["Alpha"])
    assert pii.find_borrower_by_phone(conn, a["lender"], "+91 98765-43221")["id"] == made["borrower"]["id"]
    assert pii.find_borrower_by_phone(conn, a["lender"], "+919876543222") is None
    assert pii.find_loan_account(conn, a["lender"], "ln0098 4821")["id"] == made["loan"]["id"]

    other = make_case(conn, b["lender"], b["branches"]["Alpha"])  # the same phone in another lender is allowed
    assert bytes(other["borrower"]["phone_bidx"]) != bytes(made["borrower"]["phone_bidx"])
    assert pii.find_borrower_by_phone(conn, b["lender"], RAW["phone"])["id"] == other["borrower"]["id"]

    with pytest.raises(psycopg.errors.UniqueViolation):  # one borrower for each phone in each lender (R1-BR2)
        pii.insert_borrower(conn, lender_id=a["lender"], name="Copy", phone=RAW["phone"], pincode="411001",
                            state="Maharashtra", preferred_language="en", is_synthetic=True)
    conn.rollback()


def test_r16_ac3_old_values_decrypt_with_the_previous_key_after_a_rotation(conn, monkeypatch):
    a = seed_lender(conn, "alpha", PASSWORD)
    made = make_case(conn, a["lender"], a["branches"]["Alpha"])
    old_key = made["borrower"]["phone_key_id"]
    monkeypatch.setenv("PII_ENC_KEY_PREVIOUS", base64.b64encode(bytes([1]) * 32).decode())
    monkeypatch.setenv("PII_ENC_KEY_PREVIOUS_ID", old_key)
    monkeypatch.setenv("PII_ENC_KEY", base64.b64encode(bytes([3]) * 32).decode())
    monkeypatch.setenv("PII_ENC_KEY_ID", "test-k2")

    assert pii.unmask(made["borrower"], made["loan"], "PHONE") == RAW["phone"]  # old value, previous key
    _, key_id = crypto.encrypt("new value", lender_id=a["lender"], column="email")
    assert key_id == "test-k2"  # new values use the current key
    monkeypatch.delenv("PII_ENC_KEY_PREVIOUS_ID")
    with pytest.raises(crypto.CryptoError):
        pii.unmask(made["borrower"], made["loan"], "PHONE")


def test_r16_ac3_a_value_copied_to_another_column_or_lender_does_not_decrypt(conn):
    a = seed_lender(conn, "alpha", PASSWORD)
    b = seed_lender(conn, "beta", PASSWORD)
    made = make_case(conn, a["lender"], a["branches"]["Alpha"])
    stored, key_id = bytes(made["borrower"]["phone_enc"]), made["borrower"]["phone_key_id"]
    with pytest.raises(crypto.CryptoError):
        crypto.decrypt(stored, key_id, lender_id=a["lender"], column="email")
    with pytest.raises(crypto.CryptoError):
        crypto.decrypt(stored, key_id, lender_id=b["lender"], column="phone")


def test_r16_ac3_a_row_cannot_point_to_a_row_of_another_lender(conn):
    a = seed_lender(conn, "alpha", PASSWORD)
    b = seed_lender(conn, "beta", PASSWORD)
    made = make_case(conn, a["lender"], a["branches"]["Alpha"])
    foreign_batch = conn.execute(
        """INSERT INTO import_batch
           (lender_id,uploaded_by,source,file_name,file_sha256,format,as_of_date,state,is_synthetic)
           VALUES (%s,%s,'FILE','fixture.csv','test-fixture','CSV',DATE '2026-12-01','COMPLETED',true)
           RETURNING id""",
        (b["lender"], b["users"]["exec"][0]),
    ).fetchone()["id"]
    with pytest.raises(psycopg.errors.ForeignKeyViolation):
        pii.insert_loan_account(
            conn, lender_id=b["lender"], portfolio_id=made["case"]["portfolio_id"], borrower_id=made["borrower"]["id"],
            loan_account_no="LN77", emi_amount=1, overdue_principal=0, overdue_interest=0,
            oldest_unpaid_due_date=date(2026, 1, 1), as_of_date=date(2026, 1, 1), last_import_batch_id=foreign_batch,
            is_synthetic=True,
        )
    conn.rollback()


@pytest.mark.parametrize(("name", "value"), [
    ("PII_ENC_KEY", "change-me"),
    ("PII_ENC_KEY", base64.b64encode(b"short").decode()),
    ("PII_ENC_KEY_ID", ""),
    ("PII_BIDX_KEY", base64.b64encode(bytes([1]) * 32).decode()),  # the same as the encryption key
])
def test_r16_ac3_the_api_refuses_to_start_with_a_missing_or_wrong_key(monkeypatch, name, value):
    crypto.check_keys()
    monkeypatch.setenv(name, value)
    with pytest.raises(crypto.CryptoError), TestClient(main.app):  # TestClient in `with` runs the start
        pass
