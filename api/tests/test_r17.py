import pytest
from fastapi import Depends

from app import main, security
from app.seed import seed_lender
from tests.conftest import PASSWORD, sign_in


def branch_names(client, headers):
    r = client.get("/api/org-units", headers=headers)
    assert r.status_code == 200, r.text
    return sorted(b["name"] for reg in r.json()["regions"] for b in reg["branches"])


def test_r17_ac2_each_role_sees_only_its_scope(conn, client):
    a = seed_lender(conn, "alpha", PASSWORD)
    seed_lender(conn, "beta", PASSWORD)  # a second lender that nobody in `alpha` may see
    conn.commit()
    email = lambda key: a["users"][key][1]

    assert branch_names(client, sign_in(client, email("exec"))) == ["North Alpha", "North Bravo", "South Charlie", "South Delta"]
    assert branch_names(client, sign_in(client, email("l1.north"))) == ["North Alpha", "North Bravo"]
    assert branch_names(client, sign_in(client, email("l1.south"))) == ["South Charlie", "South Delta"]
    assert branch_names(client, sign_in(client, email("l2.alpha"))) == ["North Alpha"]
    assert branch_names(client, sign_in(client, email("l2.delta"))) == ["South Delta"]
    # Every unit in every response belongs to lender alpha: beta's ids never appear.
    beta_ids = {str(r["id"]) for r in conn.execute("SELECT id FROM org_unit WHERE lender_id <> %s", (a["lender"],))}
    body = client.get("/api/org-units", headers=sign_in(client, email("exec"))).text
    assert not any(i in body for i in beta_ids)


def test_r17_ac3_swapping_l1_and_l2_ranks_swaps_their_powers(conn, client, monkeypatch):
    a = seed_lender(conn, "alpha", PASSWORD)
    conn.commit()
    # A probe permission held only by rank 3 (L1 by default); the shared check is the code under test.
    monkeypatch.setitem(security.PERMISSIONS, "PROBE", {3})
    main.app.add_api_route("/api/probe", lambda p=Depends(security.require("PROBE")): {}, methods=["GET"])
    l1, l2 = sign_in(client, a["users"]["l1.north"][1]), sign_in(client, a["users"]["l2.alpha"][1])

    assert (client.get("/api/probe", headers=l1).status_code, client.get("/api/probe", headers=l2).status_code) == (200, 403)

    conn.execute(
        "INSERT INTO lender_setting (lender_id, key, version, value) VALUES (%s, 'role_ranks', 1, %s::jsonb)",
        (a["lender"], '{"AGENT": 1, "L2": 3, "L1": 2, "EXEC": 4}'),
    )
    conn.commit()
    assert (client.get("/api/probe", headers=l1).status_code, client.get("/api/probe", headers=l2).status_code) == (403, 200)


def test_r17_br6_sign_in_rejects_bad_password_and_unsigned_requests(conn, client):
    a = seed_lender(conn, "alpha", PASSWORD)
    conn.commit()
    r = client.post("/api/auth/login", json={"email": a["users"]["exec"][1], "password": "wrong"})
    assert (r.status_code, r.json()["code"]) == (401, "BAD_CREDENTIALS")
    r = client.post("/api/auth/login", json={"email": "nobody@alpha.example", "password": "x"})
    assert (r.status_code, r.json()["code"]) == (401, "BAD_CREDENTIALS")
    assert client.get("/api/me").json()["code"] == "UNAUTHENTICATED"
    me = client.get("/api/me", headers=sign_in(client, a["users"]["l2.alpha"][1])).json()
    assert (me["role"], me["rank"], me["scope"]["kind"], me["lender"]["is_synthetic"]) == ("L2", 2, "BRANCH", True)
