"""The judges' demo profile (`python -m app.seed --mumbai`): shape of the org chart and Mumbai-area placement."""
from datetime import date

import pytest

from app import seed
from app.seed import MUMBAI, seed_demo, seed_lender
from tests.conftest import PASSWORD


PINS = ("400601", "400701", "400070", "400049", "400001", "400045")  # one per branch, and one that no branch owns


@pytest.fixture
def mumbai(monkeypatch):
    for k, v in MUMBAI.items():
        monkeypatch.setattr(seed, k, v)
    monkeypatch.setattr(seed, "REGION_OF", {b: r for r, bs in MUMBAI["REGIONS"].items() for b in bs})


def test_profile_has_the_requested_org_chart():
    assert 2 <= len(MUMBAI["REGIONS"]) <= 3  # L1 managers under one Executive
    branches = [b for bs in MUMBAI["REGIONS"].values() for b in bs]
    assert all(2 <= len(bs) <= 4 for bs in MUMBAI["REGIONS"].values())  # L2 managers per L1
    for b in branches:
        assert 3 <= sum(1 for _, ab, *_ in MUMBAI["AGENTS"] if ab == b) <= 5  # agents per L2
    assert {a for a, *_ in MUMBAI["AGENTS"]} <= set(MUMBAI["NAMES"])  # every agent has a real name
    assert {a for p in MUMBAI["DEMO_PLAN"].values() for a, *_ in p} <= {a for a, *_ in MUMBAI["AGENTS"]}


def test_mumbai_seed_places_everyone_near_mumbai(conn, admin, tmp_path, mumbai):
    a = seed_lender(conn, "mumbai", PASSWORD)
    for i, p in enumerate(PINS):
        admin.execute("INSERT INTO pincode (pincode, district, state, centroid) VALUES (%s, 'Mumbai', 'Maharashtra',"
                      " ST_SetSRID(ST_MakePoint(%s, 19.1), 4326)::geography)", (p, 72.85 + i * 0.01))
    admin.commit()
    out = seed_demo(conn, a, cases=100, as_of=date.today(), files_dir=tmp_path)
    conn.commit()
    roles = {r["role"]: r["n"] for r in conn.execute(
        "SELECT role, count(*) AS n FROM app_user WHERE lender_id = %s GROUP BY role", (a["lender"],)).fetchall()}
    assert (roles["EXEC"], roles["L1"], roles["L2"], roles["AGENT"]) == (1, 2, 5, 20) and len(out["agents"]) == 20
    states = {r["state"] for r in conn.execute("SELECT DISTINCT state FROM borrower WHERE lender_id = %s", (a["lender"],))}
    assert states == {"Maharashtra"}
    assert conn.execute("SELECT count(*) AS n FROM app_user WHERE lender_id = %s AND name LIKE 'AG-%%'", (a["lender"],)).fetchone()["n"] == 0
