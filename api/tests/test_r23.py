"""R23 demo clock: AC3 API checks from Test Plan Â§2."""

from datetime import UTC, datetime, timedelta

from app.seed import seed_lender
from tests.conftest import PASSWORD, sign_in


def test_r23_ac3_l1_sets_and_clears_demo_time_and_audit_keeps_both_times(conn, client):
    lender = seed_lender(conn, "r23-ac3", PASSWORD)
    conn.commit()
    l1 = sign_in(client, lender["users"]["l1.north"][1])
    target = datetime.now(UTC) + timedelta(days=5, hours=2)

    response = client.put(
        "/api/demo/simulated-time",
        headers=l1,
        json={"simulated_now": target.isoformat()},
    )
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["simulated_now"] is not None
    assert abs((datetime.fromisoformat(body["simulated_now"]) - target).total_seconds()) < 5
    assert body["offset"] > 0

    me = client.get("/api/me", headers=l1)
    assert me.status_code == 200
    assert me.json()["lender"]["demo_mode"] is True
    assert me.json()["lender"]["simulated_now"] is not None

    set_event = conn.execute(
        """SELECT real_time,simulated_time,payload FROM audit_event
           WHERE lender_id=%s AND action='SIMULATED_TIME_CHANGED' ORDER BY seq DESC LIMIT 1""",
        (lender["lender"],),
    ).fetchone()
    assert set_event["real_time"] is not None
    assert set_event["simulated_time"] is not None
    assert set_event["payload"]["offset_seconds"] == body["offset"]
    assert abs((set_event["simulated_time"] - target).total_seconds()) < 5

    cleared = client.put("/api/demo/simulated-time", headers=l1, json={"simulated_now": None})
    assert cleared.status_code == 200, cleared.text
    assert cleared.json() == {"simulated_now": None, "offset": None}

    l2 = sign_in(client, lender["users"]["l2.alpha"][1])
    forbidden = client.put(
        "/api/demo/simulated-time", headers=l2,
        json={"simulated_now": target.isoformat()},
    )
    assert (forbidden.status_code, forbidden.json()["code"]) == (403, "FORBIDDEN")


def test_r23_ac3_non_demo_l1_cannot_set_simulated_time(conn, client):
    lender = seed_lender(conn, "r23-nondemo", PASSWORD)
    conn.execute("UPDATE lender SET demo_mode=false,simulated_offset=NULL WHERE id=%s", (lender["lender"],))
    conn.commit()
    l1 = sign_in(client, lender["users"]["l1.north"][1])
    response = client.put(
        "/api/demo/simulated-time",
        headers=l1,
        json={"simulated_now": (datetime.now(UTC) + timedelta(days=1)).isoformat()},
    )
    assert (response.status_code, response.json()["code"]) == (403, "DEMO_MODE_ONLY")
