"""R04 Allocation, TK-10 part: branch pin codes and the "Unmapped pin code" list (Test Plan §2)."""

from app.seed import seed_lender
from tests.conftest import PASSWORD, events, sign_in
from tests.test_r01 import csv_bytes, make_row, post_import


def put_pins(client, headers, branch, text, name="pins.csv"):
    return client.put(
        f"/api/org-units/{branch}/pincodes", headers=headers, files={"file": (name, text.encode(), "text/csv")}
    )


def unmapped(client, headers) -> dict:
    r = client.get("/api/cases?unmapped=true", headers=headers)
    assert r.status_code == 200, r.text
    return {i["borrower"]["pincode"]: i for i in r.json()["items"]}


def branch_of(conn, last4):
    return conn.execute(
        "SELECT c.branch_id FROM collection_case c JOIN loan_account l ON l.id = c.loan_account_id"
        " WHERE l.loan_account_last4 = %s",
        (last4,),
    ).fetchone()["branch_id"]


def test_r04_ac4_a_case_whose_pincode_no_branch_owns_is_in_the_unmapped_list(conn, client):
    """SC-14: the L1 loads a branch's pin codes; only the case with no owner stays on the list."""
    lender = seed_lender(conn, "r04-ac4", PASSWORD)
    conn.commit()
    l1 = sign_in(client, lender["users"]["l1.north"][1])
    alpha = lender["branches"]["Alpha"]
    imported = post_import(
        client, l1,
        csv_bytes([
            make_row("LN-R04-MAPD", phone="+919800004001", pincode="411001"),
            make_row("LN-R04-LOST", phone="+919800004002", pincode="400001"),
        ]),
    )
    assert imported.status_code == 202, imported.text
    assert sorted(unmapped(client, l1)) == ["400001", "411001"]  # no branch owns anything yet

    r = put_pins(client, l1, alpha, "pincode\n411001\n")
    assert (r.status_code, r.json()) == (200, {"added": 1, "removed": 0, "rejected": []})
    assert sorted(unmapped(client, l1)) == ["400001"]
    assert branch_of(conn, "MAPD") == alpha
    assert branch_of(conn, "LOST") is None

    # A file that arrives later is mapped at intake, with no upload needed.
    post_import(client, l1, csv_bytes([make_row("LN-R04-LATE", phone="+919800004003", pincode="411001")]))
    assert branch_of(conn, "LATE") == alpha

    # The upload replaces the list: a pin code that leaves it puts its cases back on the list.
    r = put_pins(client, l1, alpha, "pincode\n422002\n")
    assert (r.json()["added"], r.json()["removed"]) == (1, 1)
    assert sorted(unmapped(client, l1)) == ["400001", "411001"]


def test_r04_br2_a_changed_pincode_in_a_later_file_moves_the_case(conn, client):
    lender = seed_lender(conn, "r04-move", PASSWORD)
    conn.commit()
    l1 = sign_in(client, lender["users"]["l1.north"][1])
    put_pins(client, l1, lender["branches"]["Alpha"], "pincode\n411001\n")
    row = make_row("LN-R04-MOVE", phone="+919800004010", pincode="411001")
    post_import(client, l1, csv_bytes([row]))
    assert branch_of(conn, "MOVE") == lender["branches"]["Alpha"]
    post_import(client, l1, csv_bytes([{**row, "pincode": "400001"}]))
    assert branch_of(conn, "MOVE") is None
    assert sorted(unmapped(client, l1)) == ["400001"]


def test_r04_br2_bad_rows_are_listed_and_a_pincode_has_one_owner(conn, client):
    lender = seed_lender(conn, "r04-csv", PASSWORD)
    conn.commit()
    l1 = sign_in(client, lender["users"]["l1.north"][1])
    alpha, bravo = lender["branches"]["Alpha"], lender["branches"]["Bravo"]
    assert put_pins(client, l1, bravo, "﻿pincode\n422002\n").json()["added"] == 1  # a BOM is allowed

    r = put_pins(client, l1, alpha, "pincode\n411001\nabc\n411001\n422002\n\n")
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["added"] == 1
    assert sorted(body["rejected"], key=lambda x: x["row"]) == [
        {"row": 3, "error": "INVALID_PINCODE"},
        {"row": 4, "error": "DUPLICATE_PINCODE_IN_FILE"},
        {"row": 5, "error": "OWNED_BY_OTHER_BRANCH"},
    ]

    r = put_pins(client, l1, alpha, "code\n411001\n")
    assert (r.status_code, r.json()["code"]) == (400, "MISSING_HEADER")
    assert put_pins(client, l1, alpha, "pincode\n" + "x" * (10 * 1024 * 1024 + 1)).status_code == 413


def test_r04_br2_only_the_l1_of_the_region_loads_its_branches_and_it_is_audited(conn, client):
    lender = seed_lender(conn, "r04-who", PASSWORD)
    conn.commit()
    south, north = (sign_in(client, lender["users"][k][1]) for k in ("l1.south", "l1.north"))
    l2 = sign_in(client, lender["users"]["l2.alpha"][1])
    alpha, charlie = lender["branches"]["Alpha"], lender["branches"]["Charlie"]
    assert put_pins(client, south, alpha, "pincode\n411001\n").status_code == 403  # a branch of another region
    assert put_pins(client, l2, alpha, "pincode\n411001\n").json()["code"] == "FORBIDDEN"
    assert put_pins(client, north, lender["regions"]["North"], "pincode\n411001\n").status_code == 403  # a region
    assert put_pins(client, north, charlie, "pincode\n411001\n").status_code == 403
    assert put_pins(client, north, alpha, "pincode\n411001\n").status_code == 200
    event = [e for e in events(conn, lender["lender"]) if e["action"] == "BRANCH_PINCODES_REPLACED"]
    assert len(event) == 1 and event[0]["branch_id"] == alpha
    assert event[0]["payload"]["added"] == 1
