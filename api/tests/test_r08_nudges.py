"""TK-22: the nudge cadence, its stops, the live channels with fallback, and opt-outs.

R08-AC1 to R08-AC6, R15-AC1 (next nudge), CR-16. The clock is simulated time and starts at 11:00 India time on
2026-12-14. `loop` is one run of the one-minute send loop. The providers are replaced at the HTTP call, so the
tests see the real requests. All phones, emails and keys are synthetic."""

import hashlib
import hmac
import io
import json
import threading
from datetime import datetime, timedelta
from urllib.error import HTTPError, URLError

import pytest

from app.core import config, db
from app.domain import channels, delivery_service, nudges_service, payment_gateway, payments_service
from tests.conftest import events, sign_in
from tests.test_r01 import csv_bytes, make_row, post_import
from tests.test_r04 import add_agent, field_setup, reassign
from tests.test_r07 import pull
from tests.test_r07 import setup as phone_setup
from tests.test_r08 import assert_blocked, inbox, nudge, set_time
from tests.test_r08 import setup as plain_setup

PHONE, EMAIL = "+919800000021", "borrower@example.test"
SMS_URL, BREVO_URL, META_URL = "https://sms.example.test/v1", "https://api.brevo.com", "https://graph.facebook.com"
SECRET = "synthetic-sms-secret"


def setup(conn, client, rows=None, **kw):
    """The DIGITAL track starts at 11:00:00, so `at(day)` is a full number of days later. No case is in the hold-out:
    the import puts 5 % of the cases there by chance (R14-BR3)."""
    made = plain_setup(conn, client, rows, **kw)
    conn.execute("UPDATE collection_case SET track_since = date_trunc('minute', track_since), holdout = false")
    conn.commit()
    return made


def loop(conn):
    nudges_service.run_once(conn)


def at(client, headers, day, hhmm="11:00"):  # a day of December 2026
    set_time(client, headers, hhmm, day=f"2026-12-{day:02d}")


def attempts(conn, case_id=None) -> list[dict]:
    return conn.execute(
        "SELECT * FROM contact_attempt WHERE kind = 'NUDGE' AND (%(c)s::uuid IS NULL OR case_id = %(c)s)"
        " ORDER BY created_at, id", {"c": case_id}).fetchall()


def steps(conn) -> list[tuple]:
    return [(a["cadence_step"], a["template_key"], a["status"]) for a in attempts(conn)]


def case_of(conn, case_id) -> dict:
    return conn.execute("SELECT * FROM collection_case WHERE id = %s", (case_id,)).fetchone()


def promise(client, headers, conn, case_id, days=3, amount=100_000):
    today = conn.execute("SELECT (now() + simulated_offset) AT TIME ZONE 'Asia/Kolkata' AS t FROM lender"
                         " WHERE simulated_offset IS NOT NULL").fetchone()["t"].date()
    r = client.post(f"/api/cases/{case_id}/promises", headers=headers, json={
        "version": case_of(conn, case_id)["version"], "amount": amount,
        "due_date": (today + timedelta(days=days)).isoformat()})
    assert r.status_code == 201, r.text
    return r.json()


def switch(client, headers, **on):
    value = {"sms": True, "email": True, "whatsapp": False, **on}
    r = client.put("/api/settings/channel_switches", headers=headers, json={"value": value})
    assert r.status_code == 200, r.text


# The providers ----------------------------------------------------------------------------------------------


class Providers:
    """Stands in for the network. `fail[url]` is an HTTP status or an exception."""

    def __init__(self):
        self.calls, self.fail = [], {}

    def __call__(self, request, timeout):
        assert timeout == 10  # Integration Specs §1
        self.calls.append(request)
        for url, how in self.fail.items():
            if request.full_url.startswith(url):
                if isinstance(how, int):
                    raise HTTPError(request.full_url, how, "synthetic", {}, io.BytesIO(b"{}"))
                raise how
        body = json.loads(request.data)
        if request.full_url.startswith(SMS_URL):
            return io.BytesIO(json.dumps({"id": body["id"], "state": "Pending"}).encode())
        if request.full_url.startswith(META_URL):
            return io.BytesIO(json.dumps({"messages": [{"id": f"wamid.{len(self.calls)}"}]}).encode())
        return io.BytesIO(json.dumps({"messageId": f"<m{len(self.calls)}@example.test>"}).encode())

    def to(self, url) -> list[dict]:
        return [json.loads(c.data) for c in self.calls if c.full_url.startswith(url)]


@pytest.fixture
def live(monkeypatch):
    """All three services live, and the borrower of `make_row` on the team allow-list."""
    for name, value in {
        "SMS_MODE": "live", "EMAIL_MODE": "live", "WHATSAPP_MODE": "live", "EMAIL_PROVIDER": "brevo",
        "SMSGATE_BASE_URL": SMS_URL, "SMSGATE_USERNAME": "u", "SMSGATE_PASSWORD": "p", "SMSGATE_WEBHOOK_SECRET": SECRET,
        "BREVO_API_KEY": "k", "BREVO_SENDER_EMAIL": "team@example.test", "BREVO_WEBHOOK_TOKEN": "synthetic-token",
        "WHATSAPP_PHONE_NUMBER_ID": "100", "WHATSAPP_ACCESS_TOKEN": "t", "WHATSAPP_APP_SECRET": "synthetic-app-secret",
        "WHATSAPP_VERIFY_TOKEN": "synthetic-verify", "DEMO_ALLOW_LIST_PHONES": frozenset({PHONE}),
        "DEMO_ALLOW_LIST_EMAILS": frozenset({EMAIL}),
    }.items():
        monkeypatch.setattr(config, name, value)
    net = Providers()
    monkeypatch.setattr(channels, "urlopen", net)
    return net


def sms_event(client, kind, payload, *, secret=SECRET, ts="1765000000"):
    raw = json.dumps({"event": f"sms:{kind}", "id": "evt", "payload": payload}).encode()
    signature = hmac.new(secret.encode(), raw + ts.encode(), hashlib.sha256).hexdigest()
    return client.post("/api/webhooks/sms", content=raw, headers={"X-Signature": signature, "X-Timestamp": ts})


def brevo_event(client, event, attempt, token="synthetic-token"):
    body = {"event": event, "email": EMAIL, "message-id": attempt["provider_message_id"], "tags": [str(attempt["id"])]}
    return client.post("/api/webhooks/brevo", json=body, headers={"Authorization": f"Bearer {token}"})


def whatsapp_event(client, value, secret="synthetic-app-secret"):
    raw = json.dumps({"entry": [{"changes": [{"value": value}]}]}).encode()
    signature = "sha256=" + hmac.new(secret.encode(), raw, hashlib.sha256).hexdigest()
    return client.post("/api/webhooks/whatsapp", content=raw, headers={"X-Hub-Signature-256": signature})


# R08-AC6: the cadence -----------------------------------------------------------------------------------------


def test_r08_ac6_days_0_3_7_and_14_fire_once_and_day_14_hands_the_case_to_field(conn, client):
    _, l1, (case_id,) = setup(conn, client)
    expected = [("DAY_0", "OVERDUE_NOTICE", "SIMULATED")]
    loop(conn)
    loop(conn)  # the next minute sends nothing again
    assert steps(conn) == expected
    for day, hhmm, step in ((17, "10:59", None), (17, "11:00", "DAY_3"), (20, "11:00", None), (21, "11:00", "DAY_7"),
                            (28, "10:59", None)):
        at(client, l1, day, hhmm)
        loop(conn)
        if step:
            expected.append((step, "REMINDER", "SIMULATED"))
        assert steps(conn) == expected, (day, hhmm)
        assert case_of(conn, case_id)["track"] == "DIGITAL"
    at(client, l1, 28)
    loop(conn)
    assert steps(conn) == [*expected, ("DAY_14", "REMINDER", "SIMULATED")]  # the last reminder goes before the move
    assert case_of(conn, case_id)["track"] == "FIELD"
    moved = conn.execute("SELECT payload FROM event_outbox WHERE type = 'case.track_changed' ORDER BY seq DESC LIMIT 1")
    assert moved.fetchone()["payload"]["cause"] == "DAY_14"
    at(client, l1, 31)
    loop(conn)
    assert len(attempts(conn)) == 4


def test_r08_br4_the_move_to_field_waits_for_the_last_reminder_for_one_day_at_most(conn, client):
    _, l1, (case_id,) = setup(conn, client)
    conn.execute("UPDATE collection_case SET track_since = track_since + interval '9 hours'")  # 20:00, after the window
    conn.commit()

    def last():
        return attempts(conn)[-1]["cadence_step"], attempts(conn)[-1]["status"], case_of(conn, case_id)["track"]

    at(client, l1, 28, "20:30")
    loop(conn)
    assert last() == ("DAY_14", "DEFERRED", "DIGITAL")
    at(client, l1, 29, "09:00")
    loop(conn)
    assert last() == ("DAY_14", "SIMULATED", "FIELD")


def test_r08_br4_a_last_reminder_that_cannot_go_does_not_hold_the_move(conn, client):
    _, l1, (case_id,) = setup(conn, client)
    conn.execute("UPDATE collection_case SET track_since = track_since + interval '9 hours'")
    conn.commit()
    at(client, l1, 28, "20:30")
    loop(conn)
    assert case_of(conn, case_id)["track"] == "DIGITAL"
    at(client, l1, 29, "20:30")  # no run in the window of that day
    loop(conn)
    assert case_of(conn, case_id)["track"] == "FIELD"


def test_r08_ac6_a_payment_or_an_open_promise_keeps_the_case_on_digital_at_day_14(conn, client):
    a, l1, (paid, promised) = setup(conn, client, [make_row("LN-SYN-0001"), make_row("LN-SYN-0002", phone="+919800000022")])
    l2 = sign_in(client, a["users"]["l2.alpha"][1])
    r = client.post(f"/api/cases/{paid}/payment-links", headers=l1, json={"purpose": "MANAGER", "amount": 100_000})
    assert r.status_code == 201, r.text
    link = conn.execute("SELECT gateway_link_id FROM payment_link").fetchone()["gateway_link_id"]
    assert client.post(f"/api/mock-pay/{link}").status_code == 200
    at(client, l1, 27)
    promise(client, l2, conn, promised, days=5)
    at(client, l1, 28)
    loop(conn)
    assert [case_of(conn, c)["track"] for c in (paid, promised)] == ["DIGITAL", "DIGITAL"]


def test_r08_ac6_ptp_due_fires_the_day_before_the_promise_and_the_cadence_waits(conn, client):
    a, l1, (case_id,) = setup(conn, client)
    l2 = sign_in(client, a["users"]["l2.alpha"][1])
    loop(conn)
    promise(client, l2, conn, case_id, days=4)  # due on 18 December
    at(client, l1, 16)
    loop(conn)
    assert len(attempts(conn)) == 1
    at(client, l1, 17)  # also day 3 of the cadence: the promise pauses it
    loop(conn)
    loop(conn)
    assert sorted(steps(conn)[1:]) == [("DAY_3", "REMINDER", "CANCELLED"), ("PTP_DUE", "PTP_DUE", "SIMULATED")]
    sent = next(a for a in attempts(conn) if a["template_key"] == "PTP_DUE")
    assert "you agreed to pay ₹1,000 by 18 Dec 2026 for your loan ending 0001." in sent["rendered_text"]
    link = conn.execute("SELECT * FROM payment_link WHERE status = 'CREATED'").fetchone()
    assert link["amount"] == 100_000 and link["short_url"] in sent["rendered_text"]  # the promised part, not all


def pay(client, headers, conn, case_id, amount):
    r = client.post(f"/api/cases/{case_id}/payment-links", headers=headers, json={"purpose": "MANAGER", "amount": amount})
    assert r.status_code == 201, r.text
    link = conn.execute("SELECT gateway_link_id FROM payment_link WHERE id = %s", (r.json()["id"],)).fetchone()
    assert client.post(f"/api/mock-pay/{link['gateway_link_id']}").status_code == 200


def test_r08_br5_the_link_of_ptp_due_asks_only_for_the_part_that_is_not_paid(conn, client):
    a, l1, (case_id,) = setup(conn, client)
    loop(conn)
    promise(client, sign_in(client, a["users"]["l2.alpha"][1]), conn, case_id, days=4)
    pay(client, l1, conn, case_id, 40_000)
    at(client, l1, 17)
    loop(conn)
    sent = next(a for a in attempts(conn) if a["template_key"] == "PTP_DUE")
    link = conn.execute("SELECT * FROM payment_link WHERE status = 'CREATED'").fetchone()
    assert link["amount"] == 60_000 and link["short_url"] in sent["rendered_text"]
    assert "you agreed to pay ₹1,000 by" in sent["rendered_text"]  # the text keeps the amount of the promise


def test_r08_br6_a_promise_message_that_waits_past_the_due_date_is_cancelled(conn, client):
    a, l1, (case_id,) = setup(conn, client)
    loop(conn)
    promise(client, sign_in(client, a["users"]["l2.alpha"][1]), conn, case_id, days=2)  # due on 16 December
    at(client, l1, 16, "20:00")
    loop(conn)
    assert steps(conn)[-1] == ("PTP_DUE", "PTP_DUE", "DEFERRED")
    at(client, l1, 17)
    loop(conn)
    last = next(a for a in attempts(conn) if a["template_key"] == "PTP_DUE")
    assert last["status"] == "CANCELLED" and "R08-BR6" in last["rule_ids"]


def test_r08_ac6_ptp_due_also_goes_on_the_field_track(conn, client):
    a, l1, (case_id,) = setup(conn, client, [make_row(bounce_count="5", missed_emis="4", oldest_unpaid_due_date="2026-08-01")])
    assert case_of(conn, case_id)["track"] == "FIELD"
    promise(client, sign_in(client, a["users"]["l2.alpha"][1]), conn, case_id, days=2)
    at(client, l1, 15)
    loop(conn)
    assert steps(conn) == [("PTP_DUE", "PTP_DUE", "SIMULATED")]


def test_r08_br4_after_a_clock_jump_only_the_newest_step_goes(conn, client):
    _, l1, _ = setup(conn, client)
    at(client, l1, 22)
    loop(conn)
    assert steps(conn) == [("DAY_7", "REMINDER", "SIMULATED")]


def test_r08_br4_a_newer_step_cancels_an_older_step_that_still_waits(conn, client):
    _, l1, _ = setup(conn, client)
    at(client, l1, 14, "20:00")
    loop(conn)  # outside the window: the notice waits
    assert steps(conn) == [("DAY_0", "OVERDUE_NOTICE", "DEFERRED")]
    at(client, l1, 17)
    loop(conn)
    assert steps(conn) == [("DAY_0", "OVERDUE_NOTICE", "CANCELLED"), ("DAY_3", "REMINDER", "SIMULATED")]
    assert attempts(conn)[0]["rule_ids"] == ["R08-BR4"]


def test_r08_br4_a_step_missed_in_a_pause_is_cancelled_and_does_not_come_back(conn, client):
    a, l1, (case_id,) = setup(conn, client)
    loop(conn)
    conn.execute("UPDATE collection_case SET pending_amount = 100")
    conn.commit()
    at(client, l1, 17)
    loop(conn)
    conn.execute("UPDATE collection_case SET pending_amount = 0")
    conn.commit()
    at(client, l1, 18)
    loop(conn)
    assert steps(conn)[1:] == [("DAY_3", "REMINDER", "CANCELLED")]
    at(client, l1, 21)
    loop(conn)
    assert steps(conn)[2:] == [("DAY_7", "REMINDER", "SIMULATED")]


def test_r14_br3_the_hold_out_gets_the_notice_and_the_move_but_no_reminder(conn, client):
    _, l1, (case_id,) = setup(conn, client)
    conn.execute("UPDATE collection_case SET holdout = true")
    conn.commit()
    for day in (14, 17, 21, 28):
        at(client, l1, day)
        loop(conn)
    assert steps(conn) == [("DAY_0", "OVERDUE_NOTICE", "SIMULATED")]
    assert case_of(conn, case_id)["track"] == "FIELD"


# R08-AC2: the window --------------------------------------------------------------------------------------------


def test_r08_ac2_outside_the_window_a_manual_send_is_blocked_and_a_step_waits_for_the_next_opening(conn, client):
    _, l1, (case_id,) = setup(conn, client)
    portfolio = case_of(conn, case_id)["portfolio_id"]
    r = client.put(f"/api/portfolios/{portfolio}/rules/CONTACT_WINDOW", headers=l1,
                   json={"params": {"start": "08:00", "end": "10:00"}})
    assert r.status_code == 200, r.text
    assert_blocked(nudge(client, l1, case_id), "CR-01")
    loop(conn)
    (manual, step) = attempts(conn)
    assert (manual["status"], step["status"], step["rule_ids"][0]) == ("BLOCKED", "DEFERRED", "CR-01")
    assert step["send_after"] == datetime.fromisoformat("2026-12-15T08:00:00+05:30")
    at(client, l1, 15, "07:59")
    loop(conn)
    assert attempts(conn)[1]["status"] == "DEFERRED"
    at(client, l1, 15, "08:00")
    loop(conn)
    (_, sent) = attempts(conn)
    assert (sent["id"], sent["status"], sent["rule_ids"]) == (step["id"], "SIMULATED", None)
    kinds = [e["type"] for e in conn.execute("SELECT type FROM event_outbox WHERE type LIKE 'contact.%' ORDER BY seq")]
    assert kinds == ["contact.deferred", "contact.simulated"]


def test_r08_br3_before_the_opening_a_step_waits_for_the_same_day(conn, client):
    _, l1, _ = setup(conn, client)
    set_time(client, l1, "06:30", day="2026-12-17")
    loop(conn)
    assert attempts(conn)[0]["send_after"] == datetime.fromisoformat("2026-12-17T08:00:00+05:30")


# R08-AC5: the stops, at send time ----------------------------------------------------------------------------------


STOPS = {
    "paid": "UPDATE collection_case SET status = 'PAID', track = 'UNROUTED'",
    "promise": "UPDATE collection_case SET status = 'PTP'",
    "cash": "UPDATE collection_case SET pending_amount = 100",
    "dispute": "INSERT INTO dispute (lender_id, case_id, type, raised_by, owner_user_id, level, state, due_at)"
               " SELECT c.lender_id, c.id, 'PAID_CLAIM', u.id, u.id, 'L2', 'OPEN', now() FROM collection_case c,"
               " LATERAL (SELECT id FROM app_user WHERE role = 'L2' LIMIT 1) u",
    "field": "UPDATE collection_case SET track = 'FIELD'",
}


@pytest.mark.parametrize("stop", STOPS)
def test_r08_ac5_a_stop_after_the_step_was_scheduled_cancels_it(conn, client, stop):
    _, l1, _ = setup(conn, client)
    at(client, l1, 14, "20:00")
    loop(conn)
    assert steps(conn) == [("DAY_0", "OVERDUE_NOTICE", "DEFERRED")]
    conn.execute(STOPS[stop])
    conn.commit()
    at(client, l1, 15)
    loop(conn)
    (a,) = attempts(conn)
    assert (a["status"], a["rendered_text"]) == ("CANCELLED", None)
    assert set(a["rule_ids"]) & {"R08-BR6", "CR-07"}
    assert inbox(client, l1) == []


def test_r08_ac5_a_confirmed_payment_cancels_the_waiting_step_but_not_the_receipt(conn, client, live):
    _, l1, (case_id,) = setup(conn, client)
    at(client, l1, 14, "20:00")
    loop(conn)
    r = client.post(f"/api/cases/{case_id}/payment-links", headers=l1, json={"purpose": "MANAGER", "amount": None})
    assert r.status_code == 201, r.text
    link = conn.execute("SELECT gateway_link_id FROM payment_link").fetchone()["gateway_link_id"]
    assert client.post(f"/api/mock-pay/{link}").status_code == 200
    loop(conn)
    assert {a["template_key"]: a["status"] for a in attempts(conn)} == {
        "OVERDUE_NOTICE": "CANCELLED", "PAYMENT_RECEIVED": "SENT"}
    receipt = conn.execute("SELECT sent_via, sent_at FROM receipt").fetchone()
    assert receipt["sent_via"] == ["SMS"] and receipt["sent_at"] is not None


def test_r10_br1_a_receipt_that_waits_still_goes_when_the_case_becomes_paid(conn, client, live):
    _, l1, (case_id,) = setup(conn, client)
    pay(client, l1, conn, case_id, 100_000)
    pay(client, l1, conn, case_id, None)  # the rest, before the next run of the loop
    assert case_of(conn, case_id)["status"] == "PAID"
    loop(conn)
    assert [a["status"] for a in attempts(conn) if a["template_key"] == "PAYMENT_RECEIVED"] == ["SENT", "SENT"]


# R08-AC3: the caps --------------------------------------------------------------------------------------------------


def test_r08_ac3_the_cap_counts_all_loans_and_channels_and_blocks_the_step(conn, client):
    _, l1, (first, second) = setup(conn, client, [make_row("LN-SYN-0001"), make_row("LN-SYN-0002")])
    for case_id, channel in ((first, "SMS"), (second, "EMAIL")):
        assert nudge(client, l1, case_id, channel=channel).status_code == 201
    loop(conn)  # day 0 of both loans: one place is left
    assert sorted(s[2] for s in steps(conn) if s[0]) == ["BLOCKED", "SIMULATED"]
    blocked = next(a for a in attempts(conn) if a["status"] == "BLOCKED")
    assert "CR-06" in blocked["rule_ids"]


def test_r08_ac3_the_weekly_cap_blocks_and_blocked_attempts_do_not_count(conn, client):
    _, l1, (case_id,) = setup(conn, client)
    for day, n in ((14, 3), (15, 3), (16, 3)):
        at(client, l1, day)
        for _ in range(n):
            assert nudge(client, l1, case_id).status_code == 201
        assert_blocked(nudge(client, l1, case_id), "CR-06")  # these must not count
    at(client, l1, 17)
    assert nudge(client, l1, case_id).status_code == 201  # the tenth in 7 days
    assert_blocked(nudge(client, l1, case_id), "CR-06")


# R08-AC1: a live message ---------------------------------------------------------------------------------------------


def test_r08_ac1_the_nudge_goes_to_the_team_phone_with_the_link_and_the_grievance_footer(conn, client, live):
    a, l1, (case_id,) = setup(conn, client)
    loop(conn)
    (body,) = live.to(SMS_URL)
    (row,) = attempts(conn)
    assert body["phoneNumbers"] == [PHONE] and body["id"] == str(row["id"])
    text = body["textMessage"]["text"]
    link = conn.execute("SELECT short_url FROM payment_link").fetchone()["short_url"]
    assert link in text and "Grievance Officer, Synthetic GRO, +910000000000" in text and "LN-SYN-0001" not in text
    request = live.calls[0]
    assert request.full_url == SMS_URL + "/message" and request.get_header("Authorization").startswith("Basic ")
    assert (row["status"], row["provider_message_id"]) == ("SENT", str(row["id"])) and row["sent_at"] is not None
    assert inbox(client, l1) == []
    assert case_of(conn, case_id)["status"] == "OPEN"  # only a delivery is a first contact

    assert sms_event(client, "delivered", {"messageId": str(row["id"])}).status_code == 200
    (row,) = attempts(conn)
    assert row["status"] == "DELIVERED" and row["delivered_at"] is not None
    assert case_of(conn, case_id)["status"] == "IN_PROGRESS"  # State Machines C2
    log = json.dumps([e["payload"] for e in events(conn, a["lender"])])
    log += json.dumps([e["payload"] for e in conn.execute("SELECT payload FROM event_outbox")])
    assert PHONE not in log and EMAIL not in log and "Dear" not in log


def test_r08_br8_only_the_allow_list_gets_a_real_message(conn, client, live, monkeypatch):
    _, l1, (case_id,) = setup(conn, client, [make_row(phone="+919800000099", email="other@example.test")])
    assert nudge(client, l1, case_id).json()["status"] == "SIMULATED"
    assert nudge(client, l1, case_id, channel="EMAIL").json()["status"] == "SIMULATED"
    assert live.calls == [] and len(inbox(client, l1)) == 2
    for channel, to in (("SMS", "+919800000099"), ("EMAIL", "other@example.test")):  # the second lock
        with pytest.raises(channels.SendFailed):
            channels.send(channel, channels.Message(ref="x", to=to, text="t", subject="s", html="h"))
    assert live.calls == []
    monkeypatch.setattr(config, "SMS_MODE", "mock")
    assert not channels.is_live("SMS", PHONE)


def test_o6_a_manual_live_send_answers_sent_and_503_when_every_channel_failed(conn, client, live):
    _, l1, (case_id,) = setup(conn, client)
    r = nudge(client, l1, case_id)
    assert (r.status_code, r.json()["status"], r.json()["channel"]) == (201, "SENT", "SMS"), r.text
    live.fail = {SMS_URL: 500}
    r = nudge(client, l1, case_id)
    assert (r.status_code, r.json()["status"], r.json()["channel"]) == (201, "SENT", "EMAIL"), r.text
    live.fail = {SMS_URL: 500, BREVO_URL: 400}
    r = nudge(client, l1, case_id)
    assert (r.status_code, r.json()["code"]) == (503, "PROVIDER_UNAVAILABLE"), r.text
    shown = {(m["channel"], m["status"]) for m in inbox(client, l1)}
    assert shown == {("SMS", "FAILED"), ("EMAIL", "FAILED")}  # the demo inbox shows what did not go out


# R08-AC4: the fallback -------------------------------------------------------------------------------------------------


def test_r08_ac4_a_channel_that_is_off_or_fails_gives_the_step_to_the_next_one_never_two(conn, client, live):
    _, l1, _ = setup(conn, client)
    switch(client, l1, sms=False)
    loop(conn)
    assert [(a["channel"], a["status"]) for a in attempts(conn)] == [("EMAIL", "SENT")]
    switch(client, l1)
    live.fail = {SMS_URL: 503}
    at(client, l1, 17)
    loop(conn)
    loop(conn)
    (_, failed, sent) = attempts(conn)
    assert (failed["channel"], failed["status"], sent["channel"], sent["status"]) == ("SMS", "FAILED", "EMAIL", "SENT")
    assert sent["fallback_of_id"] == failed["id"] and sent["cadence_step"] == "DAY_3"
    assert len(live.to(SMS_URL)) == 1  # no second try on the same channel


@pytest.mark.parametrize("error", [TimeoutError(), URLError(TimeoutError())])
def test_r08_br1_a_timeout_waits_for_a_status_or_the_next_run(conn, client, live, error):
    _, l1, _ = setup(conn, client)
    live.fail = {SMS_URL: error}
    loop(conn)
    (a,) = attempts(conn)
    assert a["status"] == "UNKNOWN"
    loop(conn)  # the same minute
    assert len(attempts(conn)) == 1
    set_time(client, l1, "11:02")
    loop(conn)
    (unknown, sent) = attempts(conn)
    assert (unknown["status"], sent["channel"], sent["status"]) == ("UNKNOWN", "EMAIL", "SENT")
    set_time(client, l1, "11:04")
    loop(conn)
    assert len(attempts(conn)) == 2


def test_r08_br1_a_late_status_after_a_timeout_stops_the_fallback(conn, client, live):
    _, l1, _ = setup(conn, client)
    live.fail = {SMS_URL: TimeoutError()}
    loop(conn)
    (a,) = attempts(conn)
    assert sms_event(client, "delivered", {"messageId": str(a["id"])}).status_code == 200  # our own ID finds it
    set_time(client, l1, "11:02")
    loop(conn)
    assert [x["status"] for x in attempts(conn)] == ["DELIVERED"]


def test_r08_br1_a_crash_during_the_call_never_sends_the_message_again(conn, client, live):
    setup(conn, client)
    live.fail = {SMS_URL: KeyboardInterrupt()}
    with pytest.raises(KeyboardInterrupt):
        loop(conn)
    conn.rollback()
    assert attempts(conn)[0]["status"] == "UNKNOWN"
    live.fail = {}
    loop(conn)
    assert len(live.to(SMS_URL)) == 1


def test_two_workers_never_send_the_same_message_twice(conn, client, live):
    _, _, (case_id,) = setup(conn, client)
    loop(conn)
    conn.execute("UPDATE contact_attempt SET status = 'SCHEDULED', send_after = sent_at, sent_at = NULL")
    conn.commit()
    attempt_id = attempts(conn)[0]["id"]
    conn.commit()
    live.calls.clear()
    errors = []

    def work():
        try:
            with db.connect(conn.info.dsn + f" password={conn.info.password}") as own:
                delivery_service.deliver(own, attempt_id)
        except Exception as e:
            errors.append(e)

    threads = [threading.Thread(target=work) for _ in range(4)]
    for t in threads:
        t.start()
    for t in threads:
        t.join(20)
    assert errors == [] and len(live.to(SMS_URL)) == 1
    assert [a["status"] for a in attempts(conn)] == ["SENT"]


def test_cr06_a_message_with_no_answer_yet_takes_a_place_under_the_cap(conn, client, live):
    _, l1, (case_id,) = setup(conn, client)
    for _ in range(2):
        assert nudge(client, l1, case_id).status_code == 201
    live.fail = {SMS_URL: TimeoutError()}
    assert nudge(client, l1, case_id).json()["status"] == "UNKNOWN"
    assert_blocked(nudge(client, l1, case_id), "CR-06")


def test_r08_br1_a_failure_that_comes_later_gives_the_step_to_the_next_channel(conn, client, live):
    setup(conn, client)
    loop(conn)
    (a,) = attempts(conn)
    failed = {"messageId": str(a["id"]), "reason": "synthetic"}
    assert sms_event(client, "failed", failed).json() == {"result": "PROCESSED"}
    assert sms_event(client, "failed", failed).json() == {"result": "DUPLICATE"}
    loop(conn)
    assert [(x["channel"], x["status"]) for x in attempts(conn)] == [("SMS", "FAILED"), ("EMAIL", "SENT")]


def test_r08_br6_a_message_that_waits_is_checked_again_before_the_call(conn, client, live):
    """The API stopped between the decision and the call; the borrower paid in the meantime."""
    _, l1, (case_id,) = setup(conn, client)
    loop(conn)
    conn.execute("UPDATE contact_attempt SET status = 'SCHEDULED', provider_message_id = NULL,"
                 " send_after = sent_at, sent_at = NULL")
    conn.execute(STOPS["cash"])
    conn.commit()
    live.calls.clear()
    loop(conn)
    assert live.calls == [] and attempts(conn)[0]["status"] == "CANCELLED"


# CR-16 and the approved texts --------------------------------------------------------------------------------------------


def test_cr16_the_overdue_notice_shows_each_amount_and_the_penal_reason(conn, client):
    _, l1, (case_id,) = setup(conn, client, [make_row(penal_charges="5000", penal_reason="Late EMI fee")])
    loop(conn)
    (item,) = inbox(client, l1)
    assert item["text"].startswith(
        "Dear Synthetic, ₹2,700 is overdue on your loan ending 0001: principal ₹2,500, interest ₹150,"
        " penal charges ₹50 (Late EMI fee). Pay securely here: http")
    assert item["text"].endswith(". Questions or a complaint? Grievance Officer, Synthetic GRO, +910000000000."
                                 f" — {conn.execute('SELECT name FROM lender LIMIT 1').fetchone()['name']}")


def test_cr16_the_amounts_of_the_notice_add_up_after_a_part_payment(conn, client):
    _, l1, (case_id,) = setup(conn, client)
    conn.execute("UPDATE collection_case SET overdue_amount = 200000")
    conn.commit()
    loop(conn)
    (item,) = inbox(client, l1)
    assert "₹2,000 is overdue on your loan ending 0001: principal ₹2,500, interest ₹150, less ₹650 already paid." in item["text"]


def test_r08_br5_a_manual_promise_message_needs_an_open_promise(conn, client):
    _, l1, (case_id,) = setup(conn, client)
    r = client.post(f"/api/cases/{case_id}/nudges", headers=l1, json={"template_key": "PTP_DUE"})
    assert_blocked(r, "R08-BR6")


def test_r08_br6_every_email_has_the_approved_subject_and_the_unsubscribe_link(conn, client, live):
    a, l1, (case_id,) = setup(conn, client)
    switch(client, l1, sms=False)
    loop(conn)
    (mail,) = live.to(BREVO_URL)
    (row,) = attempts(conn)
    lender = conn.execute("SELECT name FROM lender WHERE id = %s", (a["lender"],)).fetchone()["name"]
    assert mail["subject"] == f"About your loan ending 0001 — {lender}"
    assert mail["to"] == [{"email": EMAIL}] and mail["tags"] == [str(row["id"])]
    line = mail["textContent"].splitlines()[-1]
    assert line.startswith("To stop these emails, open this link: http://localhost:8000/api/unsubscribe/")
    link = line.split(": ", 1)[1]
    assert f'href="{link}"' in mail["htmlContent"]
    path = link.removeprefix("http://localhost:8000")

    assert client.get(path[:-1] + ("a" if path[-1] != "a" else "b")).status_code == 404  # forged
    assert conn.execute("SELECT email_opt_out_at FROM borrower").fetchone()["email_opt_out_at"] is None
    for _ in range(2):
        r = client.get(path)
        assert r.status_code == 200 and r.headers["content-type"].startswith("text/html")
    assert conn.execute("SELECT email_opt_out_at FROM borrower").fetchone()["email_opt_out_at"] is not None
    assert len([e for e in events(conn, a["lender"]) if e["action"] == "OPT_OUT_RECEIVED"]) == 1
    assert_blocked(nudge(client, l1, case_id, channel="EMAIL"), "R08-BR6")


def test_the_email_html_escapes_the_text(conn, client, live):
    _, l1, _ = setup(conn, client, [make_row(penal_charges="5000", penal_reason="<script>x</script>")])
    switch(client, l1, sms=False)
    loop(conn)
    (mail,) = live.to(BREVO_URL)
    assert "<script>" not in mail["htmlContent"] and "&lt;script&gt;" in mail["htmlContent"]


# Webhooks and opt-outs ----------------------------------------------------------------------------------------------------


def test_o99_o100_o101_refuse_a_bad_signature_and_a_missing_secret(conn, client, live, monkeypatch):
    assert sms_event(client, "received", {"messageId": "1", "message": "STOP", "sender": PHONE}, secret="wrong").status_code == 400
    assert client.post("/api/webhooks/brevo", json={"event": "delivered"}, headers={"Authorization": "Bearer x"}).status_code == 400
    assert whatsapp_event(client, {}, secret="wrong").status_code == 400
    for name in ("SMSGATE_WEBHOOK_SECRET", "BREVO_WEBHOOK_TOKEN", "WHATSAPP_APP_SECRET", "WHATSAPP_VERIFY_TOKEN"):
        monkeypatch.setattr(config, name, "")
    assert sms_event(client, "received", {}, secret="").status_code == 400
    assert client.post("/api/webhooks/brevo", json={}, headers={"Authorization": "Bearer "}).status_code == 400
    assert whatsapp_event(client, {}, secret="").status_code == 400
    assert client.get("/api/webhooks/whatsapp?hub.mode=subscribe&hub.verify_token=&hub.challenge=7").status_code == 403
    assert conn.execute("SELECT count(*) AS n FROM inbound_webhook_event").fetchone()["n"] == 0


def test_r08_br6_stop_by_sms_stops_sms_at_once_and_a_second_opt_out_moves_the_case_to_field(conn, client, live):
    a, l1, (case_id,) = setup(conn, client)
    loop(conn)
    assert sms_event(client, "received", {"messageId": "in-1", "message": " Stop. ", "sender": "9800000021"}).status_code == 200
    assert_blocked(nudge(client, l1, case_id, channel="SMS"), "R08-BR6")
    assert case_of(conn, case_id)["track"] == "DIGITAL"
    assert nudge(client, l1, case_id).json()["channel"] == "EMAIL"
    (row,) = [x for x in attempts(conn) if x["channel"] == "EMAIL"]
    assert brevo_event(client, "unsubscribed", row).status_code == 200
    assert case_of(conn, case_id)["track"] == "FIELD"  # R03-BR3: no channel is left
    sent = [e for e in conn.execute("SELECT payload FROM event_outbox WHERE type = 'optout.received' ORDER BY seq")]
    assert [e["payload"]["channel"] for e in sent] == ["SMS", "EMAIL"]


def test_r19_br1_another_reply_is_kept_for_sentiment_and_never_logged(conn, client, live):
    a, _, _ = setup(conn, client)
    body = {"messageId": "in-1", "message": "I will pay after the salary comes", "sender": PHONE}
    assert sms_event(client, "received", body).json() == {"result": "PROCESSED"}
    assert sms_event(client, "received", body).json() == {"result": "DUPLICATE"}
    (m,) = conn.execute("SELECT * FROM inbound_message").fetchall()
    assert (m["channel"], m["text"], m["is_opt_out"]) == ("SMS", body["message"], False)
    stored = json.dumps([e["payload"] for e in events(conn, a["lender"])])
    stored += json.dumps([e["payload"] for e in conn.execute("SELECT payload FROM event_outbox")])
    stored += json.dumps([e["payload"] for e in conn.execute("SELECT payload FROM inbound_webhook_event")])
    assert "salary" not in stored and PHONE not in stored
    unknown = {"messageId": "in-2", "message": "STOP", "sender": "+919811111111"}
    assert sms_event(client, "received", unknown).json() == {"result": "UNMATCHED"}


def test_o100_a_status_only_moves_forward_and_a_hard_bounce_stops_email(conn, client, live):
    _, l1, (case_id,) = setup(conn, client)
    switch(client, l1, sms=False)
    loop(conn)
    (row,) = attempts(conn)
    for event, status in (("delivered", "DELIVERED"), ("request", "DELIVERED"), ("opened", "DELIVERED")):
        assert brevo_event(client, event, row).status_code == 200
        assert attempts(conn)[0]["status"] == status
    switch(client, l1)
    r = nudge(client, l1, case_id, channel="EMAIL")
    bounced = next(a for a in attempts(conn) if str(a["id"]) == r.json()["id"])
    assert brevo_event(client, "hard_bounce", bounced).status_code == 200
    assert_blocked(nudge(client, l1, case_id, channel="EMAIL"), "R08-BR1")
    loop(conn)
    (following,) = [a for a in attempts(conn) if a["fallback_of_id"]]
    assert (following["channel"], following["status"], following["fallback_of_id"]) == ("SMS", "SENT", bounced["id"])


def test_a_new_email_address_from_the_lender_ends_the_stop_after_a_bounce(conn, client, live):
    _, l1, (case_id,) = setup(conn, client)
    conn.execute("UPDATE borrower SET email_bounced_at = now()")
    conn.commit()
    assert_blocked(nudge(client, l1, case_id, channel="EMAIL"), "R08-BR1")
    for email, blocked in ((EMAIL, True), ("new@example.test", False)):
        row = make_row(email=email, overdue_principal="240000" if blocked else "230000")
        assert post_import(client, l1, csv_bytes([row])).status_code == 202
        stopped = conn.execute("SELECT email_bounced_at FROM borrower").fetchone()["email_bounced_at"] is not None
        conn.commit()
        assert stopped is blocked


def test_o101_whatsapp_sends_the_template_reads_the_status_and_takes_a_stop(conn, client, live):
    _, l1, (case_id,) = setup(conn, client)
    switch(client, l1, whatsapp=True)
    conn.execute("UPDATE borrower SET whatsapp_opt_in_at = now()")
    conn.commit()
    r = nudge(client, l1, case_id)
    assert (r.json()["channel"], r.json()["status"]) == ("WHATSAPP", "SENT"), r.text
    (body,) = live.to(META_URL)
    assert body["to"] == PHONE.lstrip("+") and body["type"] == "template"
    assert (body["template"]["name"], body["template"]["language"]) == ("reminder", {"code": "en"})
    values = [p["text"] for p in body["template"]["components"][0]["parameters"]]
    assert values[:5] == ["Synthetic", "2,650", "0001", "2,500", "150"] and values[5].startswith("http")
    assert values[6:8] == ["Synthetic GRO", "+910000000000"]

    (row,) = attempts(conn)
    for status in ("delivered", "read", "delivered"):
        r = whatsapp_event(client, {"statuses": [{"id": row["provider_message_id"], "status": status}]})
        assert r.status_code == 200, r.text
    assert attempts(conn)[0]["status"] == "READ"
    stop = {"messages": [{"from": "919800000021", "id": "wamid.in", "type": "text", "text": {"body": "STOP"}}]}
    assert whatsapp_event(client, stop).status_code == 200
    assert conn.execute("SELECT whatsapp_opt_out_at FROM borrower").fetchone()["whatsapp_opt_out_at"] is not None
    ok = client.get("/api/webhooks/whatsapp?hub.mode=subscribe&hub.verify_token=synthetic-verify&hub.challenge=77")
    assert (ok.status_code, ok.text) == (200, "77")
    assert client.get("/api/webhooks/whatsapp?hub.mode=subscribe&hub.verify_token=x&hub.challenge=77").status_code == 403


# Notices and receipts ---------------------------------------------------------------------------------------------------


def test_r04_br9_the_24_hours_start_when_the_agent_notice_is_sent(conn, client, admin, live, monkeypatch):
    a, l1, l2, ids = field_setup(conn, client, admin, "tk22", [("0001", 90, "SMA_0", "411001")])
    monkeypatch.setattr(channels, "is_live", lambda channel, address: True)
    monkeypatch.setattr(channels, "on_allow_list", lambda channel, address: True)
    live.fail = {SMS_URL: 500}
    r = reassign(client, l2, conn, ids["0001"], add_agent(conn, a, "one"))
    assert r.status_code == 201, r.text
    row = "SELECT * FROM allocation WHERE state = 'ACTIVE'"
    waiting = conn.execute(row).fetchone()
    assert (waiting["notice_sent_at"], waiting["visitable_from"]) == (None, None)
    loop(conn)
    sent = conn.execute(row).fetchone()
    notice = next(x for x in attempts(conn) if x["template_key"] == "AGENT_ASSIGNED" and x["status"] == "SENT")
    assert notice["channel"] == "EMAIL" and sent["notice_attempt_id"] == notice["id"]
    assert sent["visitable_from"] - sent["notice_sent_at"] == timedelta(hours=24)


def test_r04_br9_a_notice_that_fails_later_starts_the_24_hours_again(conn, client, admin, live, monkeypatch):
    a, l1, l2, ids = field_setup(conn, client, admin, "tk22", [("0001", 90, "SMA_0", "411001")])
    monkeypatch.setattr(channels, "is_live", lambda channel, address: True)
    monkeypatch.setattr(channels, "on_allow_list", lambda channel, address: True)
    set_time(client, l1, "11:00")
    assert reassign(client, l2, conn, ids["0001"], add_agent(conn, a, "one")).status_code == 201
    loop(conn)
    row = "SELECT * FROM allocation WHERE state = 'ACTIVE'"
    first = conn.execute(row).fetchone()
    assert first["notice_channel"] == "SMS" and first["visitable_from"] is not None
    set_time(client, l1, "14:00")
    sms_event(client, "failed", {"messageId": str(first["notice_attempt_id"])})
    loop(conn)
    again = conn.execute(row).fetchone()
    assert again["notice_channel"] == "EMAIL"
    assert again["visitable_from"] - first["visitable_from"] >= timedelta(hours=2, minutes=59)


# The loop and the settings -------------------------------------------------------------------------------------------------


def test_one_bad_case_does_not_stop_the_others_and_the_log_has_no_personal_data(conn, client, monkeypatch, caplog):
    _, _, cases = setup(conn, client, [make_row("LN-SYN-0001"), make_row("LN-SYN-0002", phone="+919800000022")])
    real, bad = nudges_service.record_step, []

    def broken(conn_, lender_id, case_id, **step):
        if not bad:
            bad.append(case_id)
            raise ValueError("Synthetic Borrower +919800000021")
        return real(conn_, lender_id, case_id, **step)

    monkeypatch.setattr(nudges_service, "record_step", broken)
    loop(conn)
    assert len(attempts(conn)) == 1
    assert "ValueError" in caplog.text and "Synthetic Borrower" not in caplog.text


def test_when_no_link_can_be_made_the_step_waits_for_the_next_run(conn, client, monkeypatch):
    setup(conn, client)
    real = payment_gateway.MockGateway.create

    def down(*_a, **_k):
        raise payment_gateway.GatewayDown

    monkeypatch.setattr(payment_gateway.MockGateway, "create", down)
    loop(conn)
    assert attempts(conn) == []
    monkeypatch.setattr(payment_gateway.MockGateway, "create", real)
    loop(conn)
    assert steps(conn) == [("DAY_0", "OVERDUE_NOTICE", "SIMULATED")]


def test_a_simulated_step_makes_no_link_at_the_real_gateway(conn, client, monkeypatch):
    """Razorpay test mode allows 30 links, so synthetic borrowers must not use them."""
    setup(conn, client)
    monkeypatch.setattr(payment_gateway, "current", lambda: payment_gateway.RazorpayGateway())
    monkeypatch.setattr(payments_service, "make_link", lambda *_a, **_k: pytest.fail("made a link"))
    loop(conn)
    (a,) = attempts(conn)
    assert a["status"] == "SIMULATED" and "[payment link]" in a["rendered_text"]


def test_two_lenders_keep_their_own_clock(conn, client):
    setup(conn, client, slug="one")
    b, l1, _ = setup(conn, client, slug="two")
    at(client, l1, 17)
    loop(conn)
    assert sorted(s[0] for s in steps(conn)) == ["DAY_0", "DAY_3"]


@pytest.mark.parametrize(("name", "value"), [("SMS_MODE", "on"), ("SMSGATE_PASSWORD", ""), ("SMSGATE_WEBHOOK_SECRET", ""),
                                             ("BREVO_API_KEY", ""), ("EMAIL_PROVIDER", "x"), ("WHATSAPP_APP_SECRET", "")])
def test_the_api_refuses_to_start_with_wrong_channel_settings(live, monkeypatch, name, value):
    assert channels.settings_problem() is None
    monkeypatch.setattr(config, name, value)
    assert name in channels.settings_problem()


def test_the_default_is_mock_and_needs_no_keys():
    assert (config.SMS_MODE, config.EMAIL_MODE, config.WHATSAPP_MODE) == ("mock", "mock", "mock")
    assert channels.settings_problem() is None


# What the screens show -----------------------------------------------------------------------------------------------


def timeline(client, headers, case_id) -> list[str]:
    r = client.get(f"/api/cases/{case_id}", headers=headers)
    assert r.status_code == 200, r.text
    return [i["summary"] for i in r.json()["timeline"] if i["kind"] == "NUDGE"]


def test_the_events_hold_the_facts_of_the_event_catalogue(conn, client, live):
    _, l1, (case_id,) = setup(conn, client)
    at(client, l1, 14, "20:00")
    loop(conn)
    at(client, l1, 15)
    live.fail = {SMS_URL: 500}
    loop(conn)
    conn.execute("UPDATE collection_case SET pending_amount = 100")
    conn.commit()
    at(client, l1, 18)
    loop(conn)
    sent = conn.execute("SELECT type, payload FROM event_outbox WHERE type LIKE 'contact.%' ORDER BY seq").fetchall()
    by_type = {e["type"]: e["payload"] for e in sent}
    assert [e["type"] for e in sent] == [
        "contact.deferred", "contact.scheduled", "contact.failed", "contact.scheduled", "contact.sent", "contact.cancelled"]
    assert by_type["contact.deferred"]["send_after"].startswith("2026-12-15T")
    assert by_type["contact.failed"]["error"] == "The provider answered 500"
    assert by_type["contact.sent"]["message_id"].startswith("<m")
    assert "R08-BR6" in by_type["contact.cancelled"]["rule_ids"]


def test_the_timeline_shows_what_really_happened_to_a_message(conn, client, live):
    _, l1, (case_id,) = setup(conn, client)
    loop(conn)
    assert timeline(client, l1, case_id) == ["OVERDUE_NOTICE by SMS: sent"]
    (row,) = attempts(conn)
    sms_event(client, "delivered", {"messageId": str(row["id"])})
    assert timeline(client, l1, case_id) == ["OVERDUE_NOTICE by SMS: delivered"]
    live.fail = {SMS_URL: 500}
    nudge(client, l1, case_id)
    assert timeline(client, l1, case_id)[:2] == ["REMINDER by EMAIL: sent", "REMINDER by SMS: failed"]


def test_the_timeline_shows_a_step_that_waits_and_then_goes(conn, client):
    _, l1, (case_id,) = setup(conn, client)
    at(client, l1, 14, "20:00")
    loop(conn)
    assert timeline(client, l1, case_id) == ["OVERDUE_NOTICE by SMS: waits for the contact window"]
    at(client, l1, 15)
    loop(conn)
    assert timeline(client, l1, case_id)[0] == "OVERDUE_NOTICE by SMS: simulated, not sent"


def test_w18_gives_the_status_of_each_message(conn, client):
    _, l1, (case_id,) = setup(conn, client)
    nudge(client, l1, case_id)
    assert [m["status"] for m in inbox(client, l1)] == ["SIMULATED"]


def test_w18_shows_the_time_of_the_send_and_not_the_time_in_the_queue(conn, client):
    """A step made at night goes in the morning. The inbox must not show a time outside the contact window."""
    _, l1, _ = setup(conn, client)
    at(client, l1, 14, "20:00")
    loop(conn)
    at(client, l1, 15, "11:00")
    loop(conn)
    (item,) = inbox(client, l1)
    sent = attempts(conn)[0]["sent_at"]
    assert datetime.fromisoformat(item["at"]) == sent != attempts(conn)[0]["created_at"]


def test_the_phone_gets_a_new_status_at_the_next_sync(conn, client, admin, monkeypatch):
    a, _, cases, phone = phone_setup(conn, client, admin, monkeypatch, slug="tk22p")
    l1 = sign_in(client, a["users"]["l1.north"][1])
    set_time(client, l1, "11:00")
    assert nudge(client, l1, cases[0]).status_code == 201
    cursor = pull(client, phone).json()["timestamp"]
    conn.execute("UPDATE contact_attempt SET status = 'DELIVERED' WHERE case_id = %s", (cases[0],))
    conn.commit()
    changed = pull(client, phone, cursor).json()["changes"]["contact_attempts"]["updated"]
    assert [c["status"] for c in changed] == ["DELIVERED"]
