"""TK-18: payment links and the FINAL receipt (R09-AC1, AC2, AC5, AC6) with the mock gateway.

Also the Razorpay adapter against a local stand-in server (Integration Specs §1, §2.1)."""

import json
import threading
from datetime import UTC, datetime, timedelta
from http.server import BaseHTTPRequestHandler, HTTPServer
from uuid import uuid4

import psycopg
import pytest

from app.core import config
from app.domain import payment_gateway
from app.domain.payment_gateway import CannotCancel, GatewayDown, GatewayLink, RazorpayGateway
from tests.conftest import events, sign_in
from tests.test_r01 import make_row
from tests.test_r04 import add_agent
from tests.test_r07 import allocate, pull, register
from tests.test_r08 import inbox, nudge, set_time, setup

OVERDUE = 265_000  # make_row: principal 2,500 and interest 150, in paise


def make_link(client, headers, case_id, **body):
    return client.post(f"/api/cases/{case_id}/payment-links", headers=headers, json={"purpose": "MANAGER", **body})


def links(conn, case_id) -> list[dict]:
    return conn.execute("SELECT * FROM payment_link WHERE case_id = %s ORDER BY attempt_no", (case_id,)).fetchall()


def case_row(conn, case_id) -> dict:
    return conn.execute("SELECT * FROM collection_case WHERE id = %s", (case_id,)).fetchone()


def pay(client, link) -> None:
    """Press the button of the simulated page, as the borrower does."""
    r = client.post(f"/api/mock-pay/{link['short_url'].rsplit('/', 1)[1]}")
    assert r.status_code == 200, r.text


def with_agent(conn, client, monkeypatch, rows=None, slug="tk18"):
    a, l1, cases = setup(conn, client, rows, slug)
    agent = add_agent(conn, a, "Pay Agent")
    allocate(conn, a, cases[0], agent)
    return a, l1, cases, agent, register(client, monkeypatch, "phone-pay")


# R09-AC1 --------------------------------------------------------------------------------------------------


def test_r09_ac1_the_agent_gets_a_qr_link_and_a_new_link_cancels_the_old_one(conn, client, monkeypatch):
    a, l1, (case_id,), agent, phone = with_agent(conn, client, monkeypatch)
    r = make_link(client, phone, case_id, purpose="QR")
    assert r.status_code == 201, r.text
    first = r.json()
    assert (first["amount"], first["status"], first["label"]) == (OVERDUE, "CREATED", "Simulated payment")

    second = make_link(client, phone, case_id, purpose="QR", amount=50_000).json()
    rows = links(conn, case_id)
    assert [(x["status"], x["amount"]) for x in rows] == [("CANCELLED", OVERDUE), ("CREATED", 50_000)]
    assert {x["credited_agent_id"] for x in rows} == {agent}  # R13-BR2
    mock = payment_gateway.current()
    assert [mock.fetch(x).status for x in rows] == ["cancelled", "created"]  # the gateway agrees
    assert client.post(f"/api/mock-pay/{rows[0]['gateway_link_id']}").status_code == 409
    assert first["short_url"] != second["short_url"]

    # The database also refuses a second active link.
    with pytest.raises(psycopg.errors.UniqueViolation):
        conn.execute("UPDATE payment_link SET status = 'CREATED' WHERE id = %s", (rows[0]["id"],))
    conn.rollback()

    actions = [e["action"] for e in events(conn, a["lender"]) if e["entity"] == "payment_link"]
    assert actions == ["PAYMENT_LINK_CREATED", "PAYMENT_LINK_CANCELLED", "PAYMENT_LINK_CREATED"]
    # The phone gets the links, so it can show "Payment pending" (R10-BR6).
    synced = pull(client, phone).json()["changes"]["payment_links"]["updated"]
    assert {(x["status"], x["amount"]) for x in synced} == {("CANCELLED", OVERDUE), ("CREATED", 50_000)}
    assert client.get(f"/api/cases/{case_id}", headers=l1).json()["payment_link"]["amount"] == 50_000


def test_r09_ac1_only_the_allocated_agent_and_the_managers_in_scope_make_links(conn, client, monkeypatch):
    rows = [make_row("LN-SYN-0001"), make_row("LN-SYN-0002")]
    a, l1, (own, other), _agent, phone = with_agent(conn, client, monkeypatch, rows)
    assert make_link(client, phone, other, purpose="QR").status_code == 403  # not this agent's case
    assert make_link(client, phone, uuid4(), purpose="QR").status_code == 404
    assert make_link(client, phone, own, purpose="MANAGER").status_code == 400
    assert make_link(client, sign_in(client, a["users"]["l2.delta"][1]), own).status_code == 403
    assert make_link(client, sign_in(client, a["users"]["exec"][1]), own).status_code == 403
    assert links(conn, own) == links(conn, other) == []
    assert make_link(client, sign_in(client, a["users"]["l2.alpha"][1]), own).status_code == 201


# R09-AC2 --------------------------------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("amount", "status"), [(99, 422), (100, 201), (OVERDUE, 201), (OVERDUE + 1, 422), (0, 422), (-100, 422), (1.5, 400)]
)
def test_r09_ac2_the_amount_is_from_1_rupee_to_the_overdue_amount(conn, client, amount, status):
    _, l1, (case_id,) = setup(conn, client)
    r = make_link(client, l1, case_id, amount=amount)
    assert r.status_code == status, r.text
    if status == 422:
        assert (r.json()["code"], r.json()["rule_ids"]) == ("OUT_OF_RANGE", ["R09-BR2"])
    assert len(links(conn, case_id)) == (status == 201)


def test_r09_ac2_references_are_unique_and_at_most_40_characters(conn, client):
    _, l1, cases = setup(conn, client, [make_row("LN-SYN-0001"), make_row("LN-SYN-0002")])
    for _ in range(2):
        for case_id in cases:
            assert make_link(client, l1, case_id).status_code == 201
    references = [x["reference_id"] for c in cases for x in links(conn, c)]
    assert len(set(references)) == 4 and max(map(len, references)) <= 40


def test_r09_br2_a_qr_is_valid_for_24_hours_and_a_manager_link_for_7_days_in_real_time(conn, client):
    _, l1, (case_id,) = setup(conn, client)  # the simulated clock is on
    for purpose, valid in (("QR", timedelta(hours=24)), ("MANAGER", timedelta(days=7))):
        assert make_link(client, l1, case_id, purpose=purpose).status_code == 201
        link = links(conn, case_id)[-1]
        assert abs(link["expire_by"] - datetime.now(UTC) - valid) < timedelta(minutes=1)
        assert link["poll_until"] - link["expire_by"] == timedelta(days=1)  # R10-BR4


def test_r21_br5_a_paid_case_gets_no_link(conn, client):
    _, l1, (case_id,) = setup(conn, client)
    pay(client, make_link(client, l1, case_id).json())
    r = make_link(client, l1, case_id)
    assert (r.status_code, r.json()["code"], r.json()["rule_ids"]) == (422, "STATUS_LOCKED", ["R21-BR5"])


def test_r09_br2_when_the_gateway_is_down_the_answer_is_503_and_the_old_link_stays(conn, client, monkeypatch):
    _, l1, (case_id,) = setup(conn, client)
    assert make_link(client, l1, case_id).status_code == 201

    def down(*_a, **_k):
        raise GatewayDown

    monkeypatch.setattr(payment_gateway.MockGateway, "cancel", down)
    r = make_link(client, l1, case_id)
    assert (r.status_code, r.json()["code"]) == (503, "PROVIDER_UNAVAILABLE")
    assert [x["status"] for x in links(conn, case_id)] == ["CREATED"]
    monkeypatch.undo()
    # The cancel works, but the create fails: the cancelled link must stay cancelled in our table too.
    monkeypatch.setattr(payment_gateway.MockGateway, "create", down)
    assert make_link(client, l1, case_id).status_code == 503
    assert [x["status"] for x in links(conn, case_id)] == ["CANCELLED"]


def test_r09_br2_a_link_paid_before_the_cancel_is_posted_and_the_request_is_checked_again(conn, client):
    _, l1, (case_id,) = setup(conn, client)
    assert make_link(client, l1, case_id, amount=65_000).status_code == 201
    payment_gateway.current().pay(links(conn, case_id)[0])  # paid at the gateway; no webhook came

    r = make_link(client, l1, case_id, amount=OVERDUE)  # more than what is left now
    assert (r.status_code, r.json()["code"]) == (422, "OUT_OF_RANGE")
    assert [x["status"] for x in links(conn, case_id)] == ["PAID"]
    assert case_row(conn, case_id)["overdue_amount"] == 200_000  # the payment stays posted after the 422
    assert make_link(client, l1, case_id).json()["amount"] == 200_000


def test_r09_br2_after_a_crash_the_link_of_the_earlier_call_is_not_used_for_another_amount(conn, client, monkeypatch):
    _, l1, (case_id,) = setup(conn, client)
    mock, real_create = payment_gateway.current(), payment_gateway.MockGateway.create
    # The gateway made this link, but our transaction was lost. The same reference gives the same link back.
    lost = mock.create(
        reference_id="lost", amount=70_000, expire_by=datetime.now(UTC) + timedelta(days=7), case_id=case_id
    )
    answers = [lost]
    monkeypatch.setattr(
        payment_gateway.MockGateway, "create",
        lambda self, **kw: answers.pop() if answers else real_create(self, **kw),
    )
    r = make_link(client, l1, case_id)
    assert (r.status_code, r.json()["amount"]) == (201, OVERDUE), r.text
    assert [(x["status"], x["amount"]) for x in links(conn, case_id)] == [("CANCELLED", 70_000), ("CREATED", OVERDUE)]


# R09-AC5 and R09-AC6 ----------------------------------------------------------------------------------------


def test_r09_ac5_a_digital_payment_gets_one_final_receipt_with_every_field(conn, client, monkeypatch):
    row = make_row(name="Asha <b>Rao</b>", penal_charges="5000", penal_reason="Late fee")
    a, l1, (case_id,), _agent, phone = with_agent(conn, client, monkeypatch, [row])
    conn.execute("UPDATE agent_profile SET id_card_no = 'ID-0042'")
    conn.commit()
    link = make_link(client, phone, case_id, purpose="QR").json()
    pay(client, link)

    (receipt,) = conn.execute("SELECT * FROM receipt").fetchall()
    payment = conn.execute("SELECT * FROM payment").fetchone()
    assert (receipt["kind"], receipt["payment_id"], receipt["number"]) == ("FINAL", payment["id"], "PL-202612-000001")
    assert len(receipt["public_token"]) >= 43  # 32 random bytes

    r = client.get(f"/api/receipts/{receipt['public_token']}")  # no sign-in
    assert r.status_code == 200 and r.headers["content-type"].startswith("text/html")
    assert r.headers["cache-control"] == "no-store"
    for text in (
        "PL-202612-000001", "Tk18 NBFC (synthetic)", "•••• 0001", "₹2,700", "Online (UPI)", "14 Dec 2026, 11:0",
        "Pay Agent", "ID-0042", payment["gateway_payment_id"], "Principal", "₹2,500", "Interest", "₹150",
        "Penal charges", "₹50", "Total overdue", "FINAL", "Synthetic GRO", "+910000000000", "gro@tk18.example",
        "SYNTHETIC DEMO DATA", "Simulated payment",
    ):
        assert text in r.text, text
    assert "Asha &lt;b&gt;Rao&lt;/b&gt;" in r.text and "<b>Rao" not in r.text
    assert "LN-SYN-0001" not in r.text and "9800000021" not in r.text
    assert client.get("/api/receipts/not-a-token").status_code == 404

    # The message has the amount, the receipt link and the GRO footer (R08-BR5), and the receipt says it was sent.
    (message,) = [m for m in inbox(client, l1) if m["template_key"] == "PAYMENT_RECEIVED"]
    assert "we received ₹2,700 for your loan ending 0001 on 14 Dec 2026" in message["text"]
    assert f"/api/receipts/{receipt['public_token']}" in message["text"]
    assert "Grievance Officer, Synthetic GRO, +910000000000" in message["text"]
    assert (receipt["sent_via"], receipt["sent_at"] is not None) == (["SMS"], True)
    timeline = [t["summary"] for t in client.get(f"/api/cases/{case_id}", headers=l1).json()["timeline"]]
    assert "FINAL receipt PL-202612-000001" in timeline
    assert "RECEIPT_ISSUED" in [e["action"] for e in events(conn, a["lender"])]


def test_r09_ac6_a_partial_payment_lowers_the_overdue_amount_and_keeps_the_status(conn, client):
    _, l1, (case_id,) = setup(conn, client)
    before = case_row(conn, case_id)["status"]
    for left in (200_000, 135_000):
        pay(client, make_link(client, l1, case_id, amount=65_000).json())
        case = case_row(conn, case_id)
        assert (case["status"], case["overdue_amount"]) == (before, left)
    receipts = conn.execute("SELECT * FROM receipt ORDER BY number").fetchall()
    assert [r["number"][-6:] for r in receipts] == ["000001", "000002"]
    # The second receipt shows the first payment, so the split and the total agree (R09-BR4).
    dues = receipts[1]["content"]["dues_before"]
    assert (dues["paid_since"], dues["total"]) == (65_000, 200_000)
    assert dues["principal"] + dues["interest"] + dues["penal"] - dues["paid_since"] == dues["total"]
    page = client.get(f"/api/receipts/{receipts[1]['public_token']}").text
    assert "Paid since the lender&#x27;s last statement" in page and "None. Paid online" in page


def test_r08_br3_the_receipt_goes_at_night_over_the_cap_and_during_a_dispute(conn, client, monkeypatch):
    a, l1, (case_id,), agent, _phone = with_agent(conn, client, monkeypatch)
    for _ in range(3):  # the daily cap
        assert nudge(client, l1, case_id).status_code == 201
    conn.execute(
        """INSERT INTO dispute (lender_id, case_id, type, raised_by, owner_user_id, level, state, due_at)
           VALUES (%s, %s, 'AMOUNT_WRONG', %s, %s, 'L2', 'OPEN', now())""",
        (a["lender"], case_id, agent, a["users"]["l2.alpha"][0]),
    )
    conn.commit()
    set_time(client, l1, "21:30")
    assert nudge(client, l1, case_id).status_code == 422
    pay(client, links(conn, case_id)[-1])
    assert inbox(client, l1)[0]["template_key"] == "PAYMENT_RECEIVED"


def test_r08_br6_the_receipt_skips_an_opted_out_channel_and_whatsapp_without_wording(conn, client):
    a, l1, (first, second) = setup(conn, client, [make_row("LN-SYN-0001"), make_row("LN-SYN-0002")])
    conn.execute("UPDATE borrower SET whatsapp_opt_in_at = now(), sms_opt_out_at = now()")
    conn.execute(
        """INSERT INTO lender_setting (lender_id, key, version, value)
           VALUES (%s, 'channel_switches', 1, '{"sms": true, "email": true, "whatsapp": true}')""",
        (a["lender"],),
    )
    conn.commit()
    pay(client, make_link(client, l1, first).json())
    assert conn.execute("SELECT sent_via FROM receipt").fetchone()["sent_via"] == ["EMAIL"]

    # Out of every channel: the payment and the receipt stay, and the message is BLOCKED.
    conn.execute("UPDATE borrower SET email_opt_out_at = now(), whatsapp_opt_out_at = now()")
    conn.commit()
    pay(client, make_link(client, l1, second).json())
    receipt = conn.execute("SELECT * FROM receipt ORDER BY number DESC LIMIT 1").fetchone()
    assert receipt["sent_via"] is None and case_row(conn, second)["status"] == "PAID"
    assert client.get(f"/api/receipts/{receipt['public_token']}").status_code == 200


def test_r09_br5_a_manager_cannot_send_the_receipt_message_by_hand(conn, client):
    _, l1, (case_id,) = setup(conn, client)
    r = nudge(client, l1, case_id, template_key="PAYMENT_RECEIVED")
    assert r.status_code == 422 and "R09-BR5" in r.json()["rule_ids"]


def test_r09_br1_a_reminder_sends_a_real_link_and_uses_it_again(conn, client):
    _, l1, (case_id,) = setup(conn, client)
    for _ in range(2):
        assert nudge(client, l1, case_id).status_code == 201
    (link,) = links(conn, case_id)  # one link for two reminders: test mode allows 30 (R09-BR2)
    assert (link["purpose"], link["amount"], link["created_by"]) == ("NUDGE", OVERDUE, None)
    assert all(f"Pay securely here: {link['short_url']}." in m["text"] for m in inbox(client, l1))

    assert make_link(client, l1, case_id, amount=50_000).status_code == 201
    assert nudge(client, l1, case_id).status_code == 201  # the active link is for less, so a new one is made
    assert [(x["purpose"], x["status"]) for x in links(conn, case_id)] == [
        ("NUDGE", "CANCELLED"), ("MANAGER", "CANCELLED"), ("NUDGE", "CREATED"),
    ]


def test_r09_br2_a_blocked_reminder_makes_no_link(conn, client):
    _, l1, (case_id,) = setup(conn, client)
    set_time(client, l1, "21:00")
    assert nudge(client, l1, case_id).status_code == 422
    assert links(conn, case_id) == []


# The simulated page --------------------------------------------------------------------------------------


def test_the_simulated_page_exists_only_in_mock_mode_and_for_a_demo_lender(conn, client, monkeypatch):
    a, l1, (case_id,) = setup(conn, client)
    path = "/api/mock-pay/" + make_link(client, l1, case_id).json()["short_url"].rsplit("/", 1)[1]
    page = client.get(path)
    assert page.status_code == 200 and "Simulated payment" in page.text and "₹2,650" in page.text

    monkeypatch.setattr(config, "RAZORPAY_MODE", "live")
    assert (client.get(path).status_code, client.post(path).status_code) == (404, 404)
    monkeypatch.undo()
    conn.execute("UPDATE lender SET demo_mode = false, simulated_offset = NULL WHERE id = %s", (a["lender"],))
    conn.commit()
    assert (client.get(path).status_code, client.post(path).status_code) == (404, 404)
    assert make_link(client, l1, case_id).status_code == 503  # a simulated payment never settles a real loan
    assert case_row(conn, case_id)["status"] != "PAID"


def test_the_mock_knows_its_links_after_a_restart(conn, client, monkeypatch):
    _, l1, (case_id,) = setup(conn, client)
    link = make_link(client, l1, case_id).json()
    monkeypatch.setattr(payment_gateway, "_mock", payment_gateway.MockGateway())
    pay(client, link)
    assert case_row(conn, case_id)["status"] == "PAID"


# The Razorpay adapter ------------------------------------------------------------------------------------


@pytest.fixture
def razorpay(monkeypatch):
    """A local server that answers as Razorpay does. `answers` holds (status, body); `calls` holds what it got."""
    calls, answers = [], []

    class Handler(BaseHTTPRequestHandler):
        def answer(self):
            body = self.rfile.read(int(self.headers.get("Content-Length") or 0))
            calls.append((self.command, self.path, self.headers["Authorization"], json.loads(body) if body else None))
            status, payload = answers.pop(0)
            self.send_response(status)
            self.end_headers()
            self.wfile.write(json.dumps(payload).encode())

        do_GET = do_POST = answer

        def log_message(self, *_):
            pass

    server = HTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    monkeypatch.setattr(RazorpayGateway, "base_url", f"http://127.0.0.1:{server.server_port}")
    monkeypatch.setattr(config, "RAZORPAY_KEY_ID", "rzp_test_synthetic")
    monkeypatch.setattr(config, "RAZORPAY_KEY_SECRET", "synthetic")
    yield calls, answers
    server.shutdown()
    server.server_close()


EXPIRES = datetime(2030, 1, 1, tzinfo=UTC)
RAW_LINK = {
    "id": "plink_1", "short_url": "https://rzp.example/i/1", "status": "created", "amount": 5000,
    "reference_id": "ref-1", "expire_by": int(EXPIRES.timestamp()), "payments": None,
}
DUPLICATE = (400, {"error": {"description": "payment link creation with reference ID already attempted"}})


def create_razorpay():
    return RazorpayGateway().create(reference_id="ref-1", amount=5000, expire_by=EXPIRES, case_id="case-1")


def test_r09_ac2_razorpay_gets_accept_partial_false_and_no_borrower_data(razorpay):
    calls, answers = razorpay
    answers.append((200, RAW_LINK))
    assert create_razorpay() == GatewayLink("plink_1", "https://rzp.example/i/1", "created", 5000, "ref-1", EXPIRES)
    ((method, path, auth, body),) = calls
    assert (method, path) == ("POST", "/v1/payment_links/") and auth.startswith("Basic ")
    assert body == {
        "amount": 5000, "currency": "INR", "accept_partial": False, "reference_id": "ref-1",
        "description": "Loan repayment", "notify": {"sms": False, "email": False},
        "expire_by": int(EXPIRES.timestamp()), "notes": {"case_id": "case-1"},
    }


def test_razorpay_create_is_tried_again_once_with_the_same_reference(razorpay):
    calls, answers = razorpay
    answers += [(502, {}), (200, RAW_LINK)]
    assert create_razorpay().id == "plink_1"
    assert [c[3]["reference_id"] for c in calls] == ["ref-1", "ref-1"]
    answers += [(502, {}), (502, {})]
    with pytest.raises(GatewayDown):
        create_razorpay()
    assert len(calls) == 4


def test_razorpay_a_duplicate_reference_gives_the_link_that_exists(razorpay):
    calls, answers = razorpay
    answers += [(502, {}), DUPLICATE, (200, {"payment_links": [{**RAW_LINK, "reference_id": "other"}, RAW_LINK]})]
    assert create_razorpay().reference_id == "ref-1"
    assert calls[-1][:2] == ("GET", "/v1/payment_links/?reference_id=ref-1")


def test_razorpay_the_30_link_cap_wrong_keys_and_bad_answers_are_gateway_down(razorpay):
    _calls, answers = razorpay
    for answer in ([(400, {"error": {"description": "limit reached"}})], [(401, {}), (401, {})], [(200, {}), (200, {})]):
        answers += answer
        with pytest.raises(GatewayDown):
            create_razorpay()


def test_razorpay_fetch_reads_the_captured_payments_and_cancel_can_be_refused(razorpay):
    calls, answers = razorpay
    pays = [
        {"payment_id": "pay_0", "amount": 5000, "status": "failed", "method": "card"},
        {"payment_id": "pay_1", "amount": 5000, "status": "captured", "method": "upi"},
    ]
    answers += [(200, {**RAW_LINK, "status": "paid", "payments": pays}), (400, {"error": {}}), (200, RAW_LINK)]
    row = {"gateway_link_id": "plink_1"}
    assert [p.id for p in RazorpayGateway().fetch(row).payments] == ["pay_1"]
    with pytest.raises(CannotCancel):
        RazorpayGateway().cancel(row)
    RazorpayGateway().cancel(row)
    assert [c[:2] for c in calls] == [
        ("GET", "/v1/payment_links/plink_1"), *[("POST", "/v1/payment_links/plink_1/cancel")] * 2,
    ]


def test_live_mode_needs_the_three_secrets(monkeypatch):
    assert payment_gateway.settings_problem() is None
    monkeypatch.setattr(config, "RAZORPAY_MODE", "live")
    assert "RAZORPAY_KEY_ID" in payment_gateway.settings_problem()
    for name in ("RAZORPAY_KEY_ID", "RAZORPAY_KEY_SECRET", "RAZORPAY_WEBHOOK_SECRET"):
        monkeypatch.setattr(config, name, "synthetic")
    assert payment_gateway.settings_problem() is None
    monkeypatch.setattr(config, "RAZORPAY_MODE", "maybe")
    assert payment_gateway.settings_problem()
