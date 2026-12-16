"""TK-18: payment confirmation by webhook and poller (R10-AC1, AC2, AC3, AC4, AC5, AC7).

R10-AC6 (cash deposits) is in test_r09_cash.py. The saved payload has the shape of a Razorpay event (synthetic values)."""

import asyncio
import json
import re
import threading
from pathlib import Path

import pytest

from app import main
from app.core import config, db
from app.domain import payment_gateway, payments_service
from app.domain.payment_gateway import GatewayDown
from tests.conftest import events, sign_in
from tests.test_r01 import make_row
from tests.test_r08 import inbox, nudge, setup
from tests.test_r09 import OVERDUE, case_row, links, make_link, with_agent
from tests.test_r17 import REQUESTS

SECRET = "synthetic-webhook-secret"


@pytest.fixture(autouse=True)
def webhook_secret(monkeypatch):
    monkeypatch.setattr(config, "RAZORPAY_WEBHOOK_SECRET", SECRET)
    monkeypatch.setattr(config, "RAZORPAY_WEBHOOK_SECRET_PREVIOUS", "")


def payload(link, kind="paid", payment_id="pay_synthetic1", amount=None) -> bytes:
    """A Razorpay event. The payer's phone and email are in it, as in a real one."""
    body = {
        "entity": "event", "event": f"payment_link.{kind}", "contains": ["payment_link", "order", "payment"],
        "payload": {
            "payment_link": {"entity": {
                "id": link["gateway_link_id"], "reference_id": link["reference_id"], "status": kind,
                "amount": link["amount"], "amount_paid": link["amount"], "customer": {"contact": "+919800000021"},
            }},
        },
    }
    if kind in ("paid", "partially_paid"):
        body["payload"]["payment"] = {"entity": {
            "id": payment_id, "amount": amount or link["amount"], "status": "captured", "method": "upi",
            "contact": "+919800000021", "email": "payer@example.test", "vpa": "success@razorpay",
        }}
    return json.dumps(body, indent=1).encode()


def send(client, raw, event_id="evt_1", secret=SECRET, signature=None):
    headers = {"x-razorpay-signature": signature or payments_service.sign(raw, secret), "content-type": "application/json"}
    return client.post("/api/webhooks/razorpay", content=raw, headers={**headers, **({"x-razorpay-event-id": event_id} if event_id else {})})


def one_link(conn, client, **body):
    a, l1, (case_id,) = setup(conn, client, slug="r10")
    assert make_link(client, l1, case_id, **body).status_code == 201
    return a, l1, case_id, links(conn, case_id)[0]


def payments(conn) -> list[dict]:
    return conn.execute("SELECT * FROM payment ORDER BY created_at").fetchall()


def event_states(conn) -> list[str]:
    return [r["state"] for r in conn.execute("SELECT state FROM inbound_webhook_event ORDER BY created_at")]


# R10-AC1 --------------------------------------------------------------------------------------------------


def test_r10_ac1_the_webhook_makes_the_case_paid_with_everything_that_follows(conn, client, monkeypatch):
    a, l1, (case_id,), agent, phone = with_agent(conn, client, monkeypatch, slug="r10")
    assert make_link(client, phone, case_id, purpose="QR").status_code == 201
    (link,) = links(conn, case_id)
    borrower = case_row(conn, case_id)["borrower_id"]
    for status in ("SCHEDULED", "DEFERRED", "SIMULATED"):
        conn.execute(
            """INSERT INTO contact_attempt (lender_id, case_id, borrower_id, kind, channel, template_key, status,
                                            guard_result, created_at)
               VALUES (%s, %s, %s, 'NUDGE', 'SMS', 'REMINDER', %s, 'ALLOW', now() - interval '1 day')""",
            (a["lender"], case_id, borrower, status),
        )
    conn.execute(
        """INSERT INTO promise_to_pay (lender_id, case_id, amount, due_date, deadline_at, state, created_by)
           VALUES (%s, %s, 10000, '2026-12-20', '2026-12-21', 'CREATED', %s)""",
        (a["lender"], case_id, agent),
    )
    conn.commit()

    r = send(client, payload(link))
    assert (r.status_code, r.json()) == (200, {"result": "PROCESSED"})

    (payment,) = payments(conn)
    assert (payment["state"], payment["source"], payment["amount"], payment["gateway_payment_id"]) == (
        "CONFIRMED", "WEBHOOK", OVERDUE, "pay_synthetic1")
    assert (payment["payment_link_id"], payment["credited_agent_id"]) == (link["id"], agent)
    case = case_row(conn, case_id)
    assert (case["status"], case["overdue_amount"]) == ("PAID", 0)
    assert links(conn, case_id)[0]["status"] == "PAID"
    assert conn.execute("SELECT state FROM promise_to_pay").fetchone()["state"] == "KEPT"
    assert conn.execute("SELECT state FROM allocation").fetchone()["state"] == "ENDED"
    nudges = conn.execute("SELECT status, count(*) AS n FROM contact_attempt WHERE template_key = 'REMINDER' GROUP BY 1")
    assert {r["status"]: r["n"] for r in nudges} == {"CANCELLED": 2, "SIMULATED": 1}
    assert conn.execute("SELECT kind FROM receipt").fetchone()["kind"] == "FINAL"
    actions = [e["action"] for e in events(conn, a["lender"])]
    assert {"PAYMENT_CONFIRMED", "CASE_STATUS_CHANGED", "RECEIPT_ISSUED"} <= set(actions)
    assert nudge(client, l1, case_id).status_code == 422  # nudges stay stopped

    # The stored event holds no personal data (E17).
    stored = conn.execute("SELECT payload::text AS t FROM inbound_webhook_event").fetchone()["t"]
    assert not re.search("98000|example.test|success@|contact|email", stored)


def test_r10_ac1_a_failure_after_the_payment_rolls_everything_back(conn, client, monkeypatch):
    _, _, case_id, link = one_link(conn, client)

    def broken(*_a, **_k):
        raise RuntimeError("synthetic")

    monkeypatch.setattr(payments_service.receipts_service, "issue", broken)
    with pytest.raises(RuntimeError):
        send(client, payload(link))
    assert payments(conn) == [] and event_states(conn) == []
    assert case_row(conn, case_id)["status"] != "PAID" and links(conn, case_id)[0]["status"] == "CREATED"
    monkeypatch.undo()
    monkeypatch.setattr(config, "RAZORPAY_WEBHOOK_SECRET", SECRET)
    assert send(client, payload(link)).json() == {"result": "PROCESSED"}  # Razorpay sends the event again


def test_r10_br1_partially_paid_posts_the_amount_that_was_paid(conn, client):
    _, _, case_id, link = one_link(conn, client)
    assert send(client, payload(link, "partially_paid", amount=65_000)).status_code == 200
    case = case_row(conn, case_id)
    assert (case["overdue_amount"], case["status"] == "PAID") == (200_000, False)


# R10-AC2 --------------------------------------------------------------------------------------------------


def test_r10_ac2_a_bad_signature_is_400_and_changes_nothing(conn, client):
    a, _, case_id, link = one_link(conn, client)
    raw, before = payload(link), len(events(conn, a["lender"]))
    good = payments_service.sign(raw, SECRET)
    tries = [
        send(client, raw, signature="0" * 64), send(client, raw, secret="wrong"), send(client, raw, signature="é".encode()),
        send(client, raw + b" ", signature=good),  # one more byte: the check is on the raw body
        client.post("/api/webhooks/razorpay", content=raw),
    ]
    for r in tries:
        assert (r.status_code, r.json()["code"]) == (400, "BAD_SIGNATURE")
    assert payments(conn) == [] and event_states(conn) == []
    assert case_row(conn, case_id)["status"] != "PAID" and len(events(conn, a["lender"])) == before


def test_r10_ac2_an_empty_secret_accepts_nothing(conn, client, monkeypatch):
    *_, link = one_link(conn, client)
    monkeypatch.setattr(config, "RAZORPAY_WEBHOOK_SECRET", "")
    assert send(client, payload(link), secret="").status_code == 400


def test_r10_br2_the_previous_secret_is_accepted_after_a_rotation(conn, client, monkeypatch):
    *_, link = one_link(conn, client)
    monkeypatch.setattr(config, "RAZORPAY_WEBHOOK_SECRET", "new-secret")
    monkeypatch.setattr(config, "RAZORPAY_WEBHOOK_SECRET_PREVIOUS", SECRET)
    assert send(client, payload(link)).json() == {"result": "PROCESSED"}


@pytest.mark.parametrize("raw", [b"", b"not json", b"[]", b"{}", b'{"event": "payment_link.paid", "payload": []}'])
def test_r10_br2_a_signed_body_that_is_not_an_event_is_400(conn, client, raw):
    r = send(client, raw)
    assert (r.status_code, r.json()["code"]) == (400, "VALIDATION_FAILED")


# R10-AC3 --------------------------------------------------------------------------------------------------


def test_r10_ac3_the_same_event_twice_is_posted_once(conn, client):
    _, _, case_id, link = one_link(conn, client, amount=65_000)
    raw = payload(link)
    assert [send(client, raw).json()["result"] for _ in range(3)] == ["PROCESSED", "DUPLICATE", "DUPLICATE"]
    assert len(payments(conn)) == 1 and case_row(conn, case_id)["overdue_amount"] == 200_000
    # The same payment in an event with another ID, and an event with no ID, are posted once too.
    assert send(client, raw, event_id="evt_2").status_code == 200
    assert [send(client, raw, event_id=None).json()["result"] for _ in range(2)] == ["PROCESSED", "DUPLICATE"]
    assert len(payments(conn)) == 1 and case_row(conn, case_id)["overdue_amount"] == 200_000
    assert conn.execute("SELECT count(*) AS n FROM receipt").fetchone()["n"] == 1


def test_r10_ac3_the_same_payment_by_webhook_and_poller_is_posted_once(conn, client):
    _, l1, case_id, link = one_link(conn, client, amount=65_000)
    paid = payment_gateway.current().pay(link)
    payments_service.poll_once(conn)
    assert [p["source"] for p in payments(conn)] == ["POLL"]
    assert send(client, payload(link, payment_id=paid.payments[0].id)).json() == {"result": "PROCESSED"}
    assert len(payments(conn)) == 1 and case_row(conn, case_id)["overdue_amount"] == 200_000


def test_r10_ac3_webhook_and_poller_at_the_same_moment_post_once(conn, client, database):
    _, _, case_id, link = one_link(conn, client, amount=65_000)
    paid = payment_gateway.current().pay(link)
    raw = payload(link, payment_id=paid.payments[0].id)
    start, errors = threading.Barrier(4), []

    def run(work):
        with db.connect(database[1]) as c:
            start.wait()
            try:
                work(c)
            except Exception as e:
                errors.append(e)

    def webhook(event_id):
        return lambda c: payments_service.receive_webhook(
            c, raw=raw, signature=payments_service.sign(raw, SECRET), event_id=event_id
        )

    works = [payments_service.poll_once, webhook("evt_a"), webhook("evt_a"), webhook("evt_b")]
    threads = [threading.Thread(target=run, args=(w,)) for w in works]
    for t in threads:
        t.start()
    for t in threads:
        t.join(20)
    assert errors == []
    assert len(payments(conn)) == 1 and case_row(conn, case_id)["overdue_amount"] == 200_000
    assert conn.execute("SELECT count(*) AS n FROM receipt").fetchone()["n"] == 1


# R10-AC4 --------------------------------------------------------------------------------------------------


def test_r10_ac4_the_poller_posts_a_payment_that_the_webhook_missed(conn, client):
    _, _, case_id, link = one_link(conn, client)
    payments_service.poll_once(conn)
    assert payments(conn) == [] and links(conn, case_id)[0]["status"] == "CREATED"
    payment_gateway.current().pay(link)  # no webhook
    payments_service.poll_once(conn)
    (payment,) = payments(conn)
    assert (payment["source"], payment["state"]) == ("POLL", "CONFIRMED")
    assert case_row(conn, case_id)["status"] == "PAID"
    assert conn.execute("SELECT kind FROM receipt").fetchone()["kind"] == "FINAL"
    payments_service.poll_once(conn)
    assert len(payments(conn)) == 1


def test_r10_ac4_the_api_runs_the_poller_every_5_minutes_and_survives_a_failure(monkeypatch):
    assert config.PAYMENT_POLL_SECONDS == 300
    monkeypatch.setattr(config, "PAYMENT_POLL_SECONDS", 0.01)
    cycles = []

    def poll():
        cycles.append(1)
        if len(cycles) == 1:
            raise RuntimeError("the database is down")

    monkeypatch.setattr(payments_service, "poll", poll)

    async def run():
        async with main.lifespan(main.app):
            for _ in range(200):
                if len(cycles) >= 3:
                    return
                await asyncio.sleep(0.01)

    monkeypatch.setattr(main, "least_privilege_problem", lambda _c: None)
    asyncio.run(run())
    assert len(cycles) >= 3


def test_r10_br4_one_failure_does_not_stop_the_other_links(conn, client, monkeypatch):
    _, l1, cases = setup(conn, client, [make_row("LN-SYN-0001"), make_row("LN-SYN-0002")], "r10")
    for case_id in cases:
        assert make_link(client, l1, case_id).status_code == 201
        payment_gateway.current().pay(links(conn, case_id)[0])
    first, real = links(conn, cases[0])[0]["id"], payment_gateway.MockGateway.fetch

    def fetch(self, link):
        if link["id"] == first:
            raise GatewayDown
        return real(self, link)

    monkeypatch.setattr(payment_gateway.MockGateway, "fetch", fetch)
    payments_service.poll_once(conn)
    assert [case_row(conn, c)["status"] == "PAID" for c in cases] == [False, True]


def test_r10_br4_the_poller_expires_a_link_and_stops_one_day_after(conn, client, monkeypatch):
    _, l1, case_id, link = one_link(conn, client)
    monkeypatch.setattr(payment_gateway, "_mock", payment_gateway.MockGateway())
    conn.execute("UPDATE payment_link SET expire_by = now() - interval '2 day', poll_until = now() - interval '1 day'")
    conn.commit()
    payments_service.poll_once(conn)
    assert links(conn, case_id)[0]["status"] == "CREATED"  # too late: not asked any more
    conn.execute("UPDATE payment_link SET poll_until = now() + interval '1 hour'")
    conn.commit()
    payments_service.poll_once(conn)
    assert links(conn, case_id)[0]["status"] == "EXPIRED"
    assert make_link(client, l1, case_id).status_code == 201


def test_r10_br2_an_event_before_its_link_is_unmatched_and_the_poller_matches_it(conn, client):
    _, l1, case_id, link = one_link(conn, client)
    other = {**link, "gateway_link_id": "plink_not_yet"}
    assert send(client, payload(other)).json() == {"result": "UNMATCHED"}
    assert payments(conn) == [] and case_row(conn, case_id)["status"] != "PAID"
    assert send(client, payload(other)).json() == {"result": "DUPLICATE"}
    payments_service.poll_once(conn)
    assert event_states(conn) == ["UNMATCHED"]

    conn.execute("UPDATE payment_link SET gateway_link_id = 'plink_not_yet'")  # now the link row is there
    conn.commit()
    payments_service.poll_once(conn)
    assert event_states(conn) == ["PROCESSED"]
    assert [p["gateway_payment_id"] for p in payments(conn)] == ["pay_synthetic1"]
    assert case_row(conn, case_id)["status"] == "PAID"


# R10-AC5 --------------------------------------------------------------------------------------------------


def test_r10_ac5_no_endpoint_of_any_role_can_set_paid(conn, client, monkeypatch):
    a, l1, (case_id,), _agent, phone = with_agent(conn, client, monkeypatch, slug="r10")
    make_link(client, l1, case_id)
    roles = [phone, *(sign_in(client, a["users"][u][1]) for u in ("l1.north", "l2.alpha", "exec"))]
    version = case_row(conn, case_id)["version"]
    uuid_in_path = re.compile(r"[0-9a-f]{8}(-[0-9a-f]{4}){3}-[0-9a-f]{12}")
    tried = 0
    for op, (method, path, body) in REQUESTS.items():
        if method == "GET" or op == "O46":  # O46 signs the user out
            continue
        for extra in ({}, {"version": version}, {"version": version, "status": "PAID", "state": "CONFIRMED"}):
            for headers in roles:
                r = client.request(
                    method, uuid_in_path.sub(case_id, path), headers=headers, json={**(body or {}), **extra}
                )
                assert r.status_code < 500, (op, r.text)
                tried += 1
                assert case_row(conn, case_id)["status"] != "PAID", op
    assert tried > 200 and payments(conn) == []
    # The sync push cannot do it either: a payment row from a phone has no such action.
    for action in ("PAYMENT", "CASH", "STATUS"):
        client.post("/api/sync/push", headers=phone, json={"rows": [{
            "client_uuid": "7b1f3c52-6d5e-4b7e-9d3c-1f2e3d4c5b6a", "action_type": action, "case_id": case_id,
            "device_time": "2026-12-14T06:00:00Z", "gps_time": "2026-12-14T06:00:00Z", "uptime_ms": 1,
            "payload": {"amount": OVERDUE, "state": "CONFIRMED", "status": "PAID"},
        }]})
    assert case_row(conn, case_id)["status"] != "PAID"


def test_r10_ac5_only_the_payment_and_cash_services_confirm_a_payment():
    """A new caller of `apply_confirmed_payment` must be one of the three paths of R10-BR1: the webhook and the poller
    (payments_service), and the cash deposit (cash_service).

    The import also sets PAID, when payments that are already confirmed cover the new arrears (R18-BR3)."""
    app = Path(main.__file__).parent
    callers = {
        p.name for p in app.rglob("*.py")
        if "apply_confirmed_payment(" in p.read_text() and p.name != "case_state.py"
    }
    assert callers == {"payments_service.py", "cash_service.py"}
    setters = {p.name for p in app.rglob("*.py") if 'to_status="PAID"' in p.read_text()}
    assert setters == {"case_state.py", "imports_service.py"}


# R10-AC7 --------------------------------------------------------------------------------------------------


@pytest.mark.parametrize("kind", ["expired", "cancelled"])
def test_r10_ac7_a_paid_link_ignores_a_later_expired_or_cancelled(conn, client, kind):
    _, _, case_id, link = one_link(conn, client)
    assert send(client, payload(link)).status_code == 200
    assert send(client, payload(link, kind), event_id="evt_late").json() == {"result": "PROCESSED"}
    assert links(conn, case_id)[0]["status"] == "PAID" and case_row(conn, case_id)["status"] == "PAID"
    assert event_states(conn) == ["PROCESSED", "PROCESSED"]


@pytest.mark.parametrize(("kind", "status"), [("expired", "EXPIRED"), ("cancelled", "CANCELLED")])
def test_r10_br1_expired_and_cancelled_change_only_the_link_and_a_late_payment_still_counts(conn, client, kind, status):
    _, _, case_id, link = one_link(conn, client)
    before = case_row(conn, case_id)
    assert send(client, payload(link, kind), event_id="evt_close").status_code == 200
    assert links(conn, case_id)[0]["status"] == status and case_row(conn, case_id) == before
    assert send(client, payload(link)).status_code == 200  # the gateway took the money
    assert links(conn, case_id)[0]["status"] == "PAID" and case_row(conn, case_id)["status"] == "PAID"


def test_r21_br5_a_payment_on_a_closed_case_is_kept_flagged_and_gets_its_receipt(conn, client):
    a, l1, case_id, link = one_link(conn, client)
    version = case_row(conn, case_id)["version"]
    r = client.post(f"/api/cases/{case_id}/close", headers=l1,
                    json={"version": version, "close_reason": "SETTLED", "reason": "Synthetic settlement"})
    assert r.status_code == 200, r.text
    assert send(client, payload(link)).status_code == 200
    assert case_row(conn, case_id)["status"] == "CLOSED" and len(payments(conn)) == 1
    assert inbox(client, l1)[0]["template_key"] == "PAYMENT_RECEIVED"
    flagged = [e for e in events(conn, a["lender"]) if e["action"] == "PAYMENT_CONFIRMED"]
    assert [e["result"] for e in flagged] == ["FLAGGED"]


def test_r10_ac7_each_role_sees_its_own_pending_view(conn, client, monkeypatch):
    rows = [make_row("LN-SYN-0001", name="First Borrower"), make_row("LN-SYN-0002"), make_row("LN-SYN-0003")]
    a, l1, cases, agent, phone = with_agent(conn, client, monkeypatch, rows, "r10")
    for case_id in cases[:2]:
        assert make_link(client, l1, case_id, amount=50_000).status_code == 201
    # Here the cash is put in the table: one deposit in time, one overdue.
    for due, amount in (("2026-12-20", 10_000), ("2026-12-01", 20_000)):
        conn.execute(
            """INSERT INTO payment (lender_id, case_id, borrower_id, source, amount, state, sync_result, deposit_due_at,
                                    collected_at, credited_agent_id)
               SELECT lender_id, id, borrower_id, 'CASH', %s, 'PROVISIONAL', 'APPLIED', %s, now(), %s
               FROM collection_case WHERE id = %s""",
            (amount, due, agent, cases[2]),
        )
    conn.commit()
    ghost = {**links(conn, cases[0])[0], "gateway_link_id": "plink_ghost"}
    assert send(client, payload(ghost)).json() == {"result": "UNMATCHED"}
    unknown = {**ghost, "reference_id": "made-outside-recoveriq", "gateway_link_id": "plink_other"}
    assert send(client, payload(unknown), event_id="evt_2").json() == {"result": "UNMATCHED"}

    def view(user, **params):
        return client.get("/api/payments/pending", headers=sign_in(client, a["users"][user][1]), params=params)

    for user in ("l2.alpha", "l1.north"):
        seen = view(user).json()
        assert [x["case_id"] for x in seen["links_unpaid"]] == cases[:2]  # oldest first
        assert seen["links_unpaid"][0]["agent_name"].startswith("Pay Agent")
        assert [(x["amount"], x["overdue"]) for x in seen["cash_awaiting_deposit"]] == [(20_000, True), (10_000, False)]
        # The event whose case nobody knows is not shown: it can belong to another lender.
        assert [x["gateway_link_id"] for x in seen["unmatched_webhook_events"]] == ["plink_ghost"]
    empty = {"links_unpaid": [], "cash_awaiting_deposit": [], "unmatched_webhook_events": [], "paid_too_much": []}
    assert view("l2.bravo").json() == view("l1.south").json() == empty
    assert view("l1.north", branch_id=str(a["branches"]["Bravo"])).json() == empty
    assert view("l2.alpha", branch_id=str(a["branches"]["Bravo"])).status_code == 403
    assert view("exec").json() == {"totals": {
        "links_unpaid": {"count": 2, "amount": 100_000},
        "cash_awaiting_deposit": {"count": 2, "amount": 30_000},
        "unmatched_webhook_events": {"count": 1},
        "paid_too_much": {"count": 0, "amount": 0},
    }}
    assert client.get("/api/payments/pending", headers=phone).status_code == 403

