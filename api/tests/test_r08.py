"""TK-09: Compliance Guard, message outbox and demo inbox (R08-AC7, R15-AC1 window part, CR-07, CR-11, CR-12)."""

import psycopg
import pytest

from app.seed import seed_lender
from tests.conftest import PASSWORD, events, sign_in
from tests.test_r01 import csv_bytes, make_row, post_import
from tests.test_r04 import put_pins


def set_time(client, headers, hhmm, day="2026-12-14"):
    r = client.put("/api/demo/simulated-time", headers=headers, json={"simulated_now": f"{day}T{hhmm}:00+05:30"})
    assert r.status_code == 200, r.text


def setup(conn, client, rows=None, slug="tk09"):
    """One lender, pin 411001 on branch Alpha, imported cases, simulated 11:00 India time."""
    a = seed_lender(conn, slug, PASSWORD)
    conn.commit()
    l1 = sign_in(client, a["users"]["l1.north"][1])
    assert put_pins(client, l1, a["branches"]["Alpha"], "pincode\n411001\n").status_code == 200
    set_time(client, l1, "11:00")
    r = post_import(client, l1, csv_bytes(rows or [make_row()]))
    assert r.status_code == 202 and not r.json()["rejected"], r.text
    cases = conn.execute("SELECT * FROM collection_case WHERE lender_id = %s ORDER BY opened_at, id",
                         (a["lender"],)).fetchall()
    return a, l1, [str(c["id"]) for c in cases]


def nudge(client, headers, case_id, **body):
    return client.post(f"/api/cases/{case_id}/nudges", headers=headers, json={"template_key": "REMINDER", **body})


def assert_blocked(response, rule):
    assert response.status_code == 422, response.text
    assert response.json()["code"] == "RULE_BLOCKED" and rule in response.json()["rule_ids"], response.text


def inbox(client, headers):
    r = client.get("/api/demo/inbox", headers=headers)
    assert r.status_code == 200, r.text
    return r.json()["items"]


def test_r08_ac7_a_message_off_the_allow_list_is_simulated_and_shown_in_the_labelled_demo_inbox(conn, client):
    a, l1, (case_id,) = setup(conn, client)
    r = nudge(client, l1, case_id)
    assert r.status_code == 201, r.text
    assert (r.json()["status"], r.json()["channel"]) == ("SIMULATED", "SMS")

    (item,) = inbox(client, l1)
    assert (item["case_id"], item["template_key"], item["channel"]) == (case_id, "REMINDER", "SMS")
    text = item["text"]
    assert "Dear Synthetic, ₹2,650 is overdue on your loan ending 0001 (principal ₹2,500, interest ₹150)." in text
    assert "LN-SYN-0001" not in text
    assert item["borrower"]["phone"] == "98XXXXXX21"  # masked (R16-BR1)
    attempt = conn.execute("SELECT * FROM contact_attempt").fetchone()
    assert attempt["provider_message_id"] is None  # nothing was handed to a provider

    assert inbox(client, sign_in(client, a["users"]["l2.alpha"][1])) == inbox(client, l1)
    other = sign_in(client, a["users"]["l2.delta"][1])
    assert inbox(client, other) == []
    assert nudge(client, other, case_id).status_code == 403

    conn.execute("UPDATE lender SET demo_mode = false, simulated_offset = NULL WHERE id = %s", (a["lender"],))
    conn.commit()
    r = client.get("/api/demo/inbox", headers=l1)
    assert (r.status_code, r.json()["code"]) == (403, "DEMO_MODE_ONLY")


def test_r15_ac1_contact_window_editing_the_end_time_blocks_the_next_nudge(conn, client):
    a, l1, (case_id,) = setup(conn, client)
    portfolio = conn.execute("SELECT portfolio_id FROM collection_case").fetchone()["portfolio_id"]
    assert nudge(client, l1, case_id).status_code == 201

    r = client.put(f"/api/portfolios/{portfolio}/rules/CONTACT_WINDOW", headers=l1,
                   json={"params": {"start": "08:00", "end": "10:00"}})
    assert r.status_code == 200, r.text
    r = nudge(client, l1, case_id)
    assert_blocked(r, "CR-01")

    attempt_id = r.json()["errors"][0]["message"]  # the BLOCKED attempt is kept (API Contracts O6)
    attempt = conn.execute("SELECT * FROM contact_attempt WHERE id = %s", (attempt_id,)).fetchone()
    assert (attempt["status"], attempt["guard_result"]) == ("BLOCKED", "BLOCK")
    assert "CR-01" in attempt["rule_ids"]
    decisions = [e for e in events(conn, a["lender"]) if e["action"] == "GUARD_DECISION"]
    assert [e["result"] for e in decisions] == ["OK", "BLOCKED"]
    assert len(inbox(client, l1)) == 1
    timeline = client.get(f"/api/cases/{case_id}", headers=l1).json()["timeline"]
    assert any(t["kind"] == "NUDGE" and "CR-01" in (t["rule_ids"] or []) for t in timeline)


@pytest.mark.parametrize(("hhmm", "allowed"), [("07:59", False), ("08:00", True), ("18:59", True), ("19:00", False)])
def test_r15_ac1_contact_window_edges(conn, client, hhmm, allowed):
    _, l1, (case_id,) = setup(conn, client)
    set_time(client, l1, hhmm)
    r = nudge(client, l1, case_id)
    assert r.status_code == (201 if allowed else 422), r.text


def test_r15_br5_caps_count_per_borrower_across_loans_and_blocked_attempts_do_not_count(conn, client):
    _, l1, (first, second) = setup(conn, client, [make_row("LN-SYN-0001"), make_row("LN-SYN-0002")])
    set_time(client, l1, "07:00")
    for _ in range(3):
        assert_blocked(nudge(client, l1, first), "CR-01")
    set_time(client, l1, "11:00")
    for case_id in (first, second, first):
        assert nudge(client, l1, case_id).status_code == 201
    assert_blocked(nudge(client, l1, second), "CR-06")
    set_time(client, l1, "11:00", day="2026-12-15")
    assert nudge(client, l1, second).status_code == 201


def test_cr07_an_open_dispute_and_a_paid_case_stop_nudges(conn, client):
    a, l1, (case_id,) = setup(conn, client)
    conn.execute(
        "INSERT INTO dispute (lender_id, case_id, type, raised_by, owner_user_id, level, state, due_at)"
        " SELECT lender_id, id, 'PAID_CLAIM', %s, %s, 'L2', 'OPEN', now() FROM collection_case",
        [a["users"]["l2.alpha"][0]] * 2,
    )
    conn.commit()
    assert_blocked(nudge(client, l1, case_id), "CR-07")
    conn.execute("DELETE FROM dispute")
    for paused in ("status = 'PTP'", "status = 'OPEN', pending_amount = 100"):
        conn.execute(f"UPDATE collection_case SET {paused}")
        conn.commit()
        assert_blocked(nudge(client, l1, case_id), "R08-BR6")
    conn.execute("UPDATE collection_case SET status = 'PAID', pending_amount = 0")
    conn.commit()
    assert_blocked(nudge(client, l1, case_id), "R08-BR6")


def test_cr07_every_template_renders_the_gro_footer_on_every_channel(conn, client):
    a, l1, (case_id,) = setup(conn, client, [make_row(preferred_language="hi")])
    switches = {"sms": True, "email": True, "whatsapp": True}
    assert client.put("/api/settings/channel_switches", headers=l1, json={"value": switches}).status_code == 200
    conn.execute("UPDATE borrower SET whatsapp_opt_in_at = now()")
    conn.commit()
    for channel in ("SMS", "EMAIL", "WHATSAPP"):
        r = nudge(client, l1, case_id, channel=channel)
        assert r.status_code == 201, r.text
        assert r.json()["language"] == "en"  # no approved Hindi text yet (OQ-12)
    items = inbox(client, l1)
    assert len(items) == 3
    assert all("Grievance Officer, Synthetic GRO, +910000000000" in i["text"] for i in items)
    templates = conn.execute("SELECT body FROM message_template WHERE lender_id = %s", (a["lender"],)).fetchall()
    assert len(templates) == 15 and all("{gro_name}" in t["body"] and "{gro_phone}" in t["body"] for t in templates)
    with pytest.raises(psycopg.errors.CheckViolation):
        conn.execute("UPDATE message_template SET body = 'Pay now'")
    conn.rollback()


def test_cr11_every_sms_template_row_has_its_dlt_fields(conn, client):
    setup(conn, client)
    rows = conn.execute("SELECT * FROM message_template WHERE channel = 'SMS'").fetchall()
    assert rows
    for row in rows:
        assert row["dlt_template_id"] and row["dlt_header"] and row["dlt_category"] in ("-S", "-T")
    for change in ("dlt_category = '-P'", "dlt_template_id = NULL", "dlt_header = NULL"):
        with pytest.raises(psycopg.errors.CheckViolation):
            conn.execute(f"UPDATE message_template SET {change} WHERE channel = 'SMS'")
        conn.rollback()


def test_cr12_a_new_lender_starts_with_whatsapp_off_and_only_opted_in_borrowers_get_utility_templates(conn, client):
    _, l1, (case_id,) = setup(conn, client)
    assert client.get("/api/settings", headers=l1).json()["channel_switches"] == {
        "version": 0, "value": {"sms": True, "email": True, "whatsapp": False}}
    conn.execute("UPDATE borrower SET whatsapp_opt_in_at = now()")
    conn.commit()
    assert_blocked(nudge(client, l1, case_id, channel="WHATSAPP"), "CR-12")

    conn.execute("UPDATE borrower SET whatsapp_opt_in_at = NULL")
    conn.commit()
    r = client.put("/api/settings/channel_switches", headers=l1,
                   json={"value": {"sms": True, "email": True, "whatsapp": True}})
    assert r.status_code == 200 and "CR-12" in r.json()["warnings"][0], r.text
    assert_blocked(nudge(client, l1, case_id, channel="WHATSAPP"), "CR-12")
    assert nudge(client, l1, case_id).json()["channel"] == "SMS"

    conn.execute("UPDATE borrower SET whatsapp_opt_in_at = now()")
    conn.commit()
    assert nudge(client, l1, case_id).json()["channel"] == "WHATSAPP"  # first for opted-in borrowers (R08-BR1)
    with pytest.raises(psycopg.errors.CheckViolation):
        conn.execute("UPDATE message_template SET wa_category = 'MARKETING' WHERE channel = 'WHATSAPP'")
    conn.rollback()


def test_r08_br1_a_channel_that_is_off_or_opted_out_goes_to_the_next_allowed_one(conn, client):
    _, l1, (case_id,) = setup(conn, client)
    conn.execute("UPDATE borrower SET sms_opt_out_at = now()")
    conn.commit()
    assert_blocked(nudge(client, l1, case_id, channel="SMS"), "R08-BR6")
    assert nudge(client, l1, case_id).json()["channel"] == "EMAIL"
    r = client.put("/api/settings/channel_switches", headers=l1,
                   json={"value": {"sms": True, "email": False, "whatsapp": False}})
    assert r.status_code == 200
    assert_blocked(nudge(client, l1, case_id), "R08-BR6")


def test_r15_br5_a_key_with_no_approved_template_is_blocked(conn, client):
    _, l1, (case_id,) = setup(conn, client)
    assert_blocked(client.post(f"/api/cases/{case_id}/nudges", headers=l1, json={"template_key": "AGENT_ASSIGNED", "channel": "WHATSAPP"}),
                   "CR-06")
