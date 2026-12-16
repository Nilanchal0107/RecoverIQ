"""R04 Allocation (Test Plan §2). TK-10: branch pin codes and the "Unmapped pin code" list (AC4).
TK-11: run, confirm, reassign and the "Needs attention" list on W05 (AC1, AC2, AC3, AC5, AC7, AC8)."""
from datetime import datetime, timedelta

import pytest

from app.domain.classification import IST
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


# TK-11: allocation (W05) -------------------------------------------------------------------------------

DAY = "2026-12-14"
# Synthetic centroids on one line of latitude: 411002 is about 5 km east of 411001, 411003 about 31 km.
CENTROIDS = {"411001": (73.8567, 18.5204), "411002": (73.9041, 18.5204), "411003": (74.15, 18.5204)}


def set_time(client, headers, hhmm="11:00", day=DAY):
    """Simulated India time inside the contact window, so the notice is not blocked by CR-01."""
    r = client.put("/api/demo/simulated-time", headers=headers, json={"simulated_now": f"{day}T{hhmm}:00+05:30"})
    assert r.status_code == 200, r.text


def add_agent(conn, a, name, *, branch="Alpha", home="411001", skills=("SMA_0",), capacity=25,
              valid_until="2027-12-31", engaged_before=False):
    uid = conn.execute(
        "INSERT INTO app_user (lender_id, role, org_unit_id, name, phone) VALUES (%s, 'AGENT', %s, %s, %s) RETURNING id",
        (a["lender"], a["branches"][branch], f"{name} (synthetic)", "+919800009999"),
    ).fetchone()["id"]
    conn.execute(
        """INSERT INTO agent_profile (user_id, lender_id, iibf_cert_no, iibf_valid_until, engaged_before_effective_date,
               capacity, home_pincode, skills, id_card_no, auth_letter_ref, authorised_from, authorised_until, photo_ref)
           VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, 'letter-syn', '2026-01-01', '2027-12-31', 'photo-syn')""",
        (uid, a["lender"], valid_until and "IIBF-SYN", valid_until, engaged_before, capacity, home, list(skills),
         f"ID-{name}"),
    )
    conn.commit()
    return uid


def field_setup(conn, client, admin, slug, cases):
    """`cases`: (last4 suffix, score, asset_tag, pincode). All on branch Alpha, track FIELD, 11:00 India time."""
    for pin, (lon, lat) in CENTROIDS.items():
        admin.execute(
            "INSERT INTO pincode (pincode, district, state, centroid) VALUES (%s, 'Pune', 'Maharashtra',"
            " ST_SetSRID(ST_MakePoint(%s, %s), 4326)::geography) ON CONFLICT DO NOTHING",
            (pin, lon, lat),
        )
    admin.commit()
    a = seed_lender(conn, slug, PASSWORD)
    conn.commit()
    l1 = sign_in(client, a["users"]["l1.north"][1])
    l2 = sign_in(client, a["users"]["l2.alpha"][1])
    assert put_pins(client, l1, a["branches"]["Alpha"], "pincode\n" + "\n".join(CENTROIDS) + "\n").status_code == 200
    set_time(client, l1)
    rows = [make_row(f"LN-ALC-{k}", phone=f"+9198000050{i:02d}", pincode=pin) for i, (k, _, _, pin) in enumerate(cases)]
    assert post_import(client, l1, csv_bytes(rows)).status_code == 202
    ids = {}
    for k, score, tag, _ in cases:
        ids[k] = conn.execute(
            """UPDATE collection_case c SET track = 'FIELD', asset_tag = %s, latest_score_value = %s
               FROM loan_account l WHERE l.id = c.loan_account_id AND l.loan_account_last4 = %s RETURNING c.id""",
            (tag, score, k[-4:]),
        ).fetchone()["id"]
    conn.commit()
    return a, l1, l2, ids


def run(client, headers, a):
    r = client.post("/api/allocations/run", headers=headers, json={"branch_id": str(a["branches"]["Alpha"])})
    assert r.status_code == 201, r.text
    return r.json()


def version(conn, case_id):
    return conn.execute("SELECT version FROM collection_case WHERE id = %s", (case_id,)).fetchone()["version"]


def reassign(client, headers, conn, case_id, agent_id, *, ver=None, channel="SMS"):
    return client.post("/api/allocations/reassign", headers=headers, json={
        "case_id": str(case_id), "version": ver if ver is not None else version(conn, case_id),
        "agent_id": str(agent_id), "reason": "Synthetic test move", "notice_channel": channel,
    })


def needs(client, headers, a):
    r = client.get(f"/api/allocations/needs-attention?branch_id={a['branches']['Alpha']}", headers=headers)
    assert r.status_code == 200, r.text
    return {(i["case_id"], i["reason"]): i for i in r.json()}


def test_r04_ac1_run_proposes_only_agents_that_pass_every_filter_and_nothing_is_active_before_confirm(
    conn, client, admin
):
    a, _, l2, ids = field_setup(conn, client, admin, "r04-ac1", [("0001", 90, "SMA_0", "411001"),
                                                                 ("0002", 80, "SMA_0", "411002")])
    good = add_agent(conn, a, "good")
    add_agent(conn, a, "bravo", branch="Bravo")  # F1
    add_agent(conn, a, "noskill", skills=("NPA",))  # F2
    add_agent(conn, a, "expired", valid_until="2026-12-01")  # F3
    add_agent(conn, a, "full", capacity=0)  # F4
    body = run(client, l2, a)
    assert body["needs_attention"] == []
    assert [(p["case_id"], p["agent_id"]) for p in body["proposed"]] == [(str(ids["0001"]), str(good)),
                                                                         (str(ids["0002"]), str(good))]
    assert all(p["eligibility"] == dict.fromkeys(("BRANCH", "BUCKET_SKILL", "CERTIFICATE", "CAPACITY"), True)
               for p in body["proposed"])
    states = conn.execute("SELECT state, method FROM allocation").fetchall()
    assert states == [{"state": "PROPOSED", "method": "GREEDY"}] * 2  # nothing active yet (R04-BR8)

    r = client.post("/api/allocations/confirm", headers=l2, json={"items": [
        {"allocation_id": p["allocation_id"], "case_version": p["case_version"], "notice_channel": "SMS"}
        for p in body["proposed"]]})
    assert r.status_code == 200 and r.json()["failed"] == [], r.text
    assert {row["state"] for row in conn.execute("SELECT state FROM allocation")} == {"ACTIVE"}
    # A new run has nothing left to place, and discards nothing active.
    assert run(client, l2, a)["proposed"] == []


def test_r04_ac2_greedy_gives_the_expected_agent_in_queue_order_within_capacity(conn, client, admin):
    a, _, l2, ids = field_setup(conn, client, admin, "r04-ac2", [
        ("0060", 60, "SMA_0", "411001"), ("0090", 90, "SMA_0", "411001"),
        ("0070", 70, "SMA_0", "411001"), ("0080", 80, "SMA_0", "411001"),
    ])
    near = add_agent(conn, a, "near", home="411001", capacity=2)  # rank 0.85
    mid = add_agent(conn, a, "mid", home="411002", capacity=1)  # about 5 km: rank about 0.73
    far = add_agent(conn, a, "far", home="411003", capacity=5)  # beyond 20 km: rank 0.35
    body = run(client, l2, a)
    got = [(p["case_id"], p["agent_id"]) for p in body["proposed"]]
    assert got == [(str(ids["0090"]), str(near)), (str(ids["0080"]), str(near)),
                   (str(ids["0070"]), str(mid)), (str(ids["0060"]), str(far))]
    assert [p["rank_score"] for p in body["proposed"]][:2] == [0.85, 0.85]
    load = conn.execute("""SELECT ap.capacity, count(*) AS n FROM allocation al JOIN agent_profile ap
                           ON ap.user_id = al.agent_id WHERE al.state = 'PROPOSED' GROUP BY ap.user_id""").fetchall()
    assert all(row["n"] <= row["capacity"] for row in load)


def test_r04_ac2_ties_go_to_fewer_open_cases_then_the_lower_user_id(conn, client, admin):
    a, _, l2, ids = field_setup(conn, client, admin, "r04-tie", [("0001", 90, "SMA_0", "411001")])
    first, second = sorted([add_agent(conn, a, "twin1"), add_agent(conn, a, "twin2")], key=str)
    assert run(client, l2, a)["proposed"][0]["agent_id"] == str(first)


def test_r04_ac3_an_expired_certificate_is_never_proposed_and_a_manual_move_to_it_names_the_filter(
    conn, client, admin
):
    a, _, l2, ids = field_setup(conn, client, admin, "r04-ac3", [("0001", 90, "SMA_0", "411001"),
                                                                 ("0002", 80, "SMA_1", "411001")])
    expired = add_agent(conn, a, "expired", skills=("SMA_0",), valid_until="2026-12-01")
    grace = add_agent(conn, a, "grace", skills=("SMA_1",), valid_until=None, engaged_before=True)  # CR-04 grace
    body = run(client, l2, a)
    assert [(p["case_id"], p["agent_id"]) for p in body["proposed"]] == [(str(ids["0002"]), str(grace))]
    assert [(n["case_id"], n["failed_filter"]) for n in body["needs_attention"]] == [(str(ids["0001"]), "CERTIFICATE")]
    assert needs(client, l2, a)[(str(ids["0001"]), "NO_ELIGIBLE_AGENT")]["failed_filter"] == "CERTIFICATE"

    r = reassign(client, l2, conn, ids["0001"], expired)
    assert (r.status_code, r.json()["code"]) == (422, "INELIGIBLE_AGENT"), r.text
    assert r.json()["errors"][0]["code"] == "CERTIFICATE"
    # R15-AC1: the manager reads why, with the rule ID, and not only the name of the filter.
    assert r.json()["errors"][0]["message"] == "The agent has no valid certificate (CR-04)."
    assert r.json()["rule_ids"] == ["CR-04", "R15-BR5", "R04-BR3", "R04-BR10"]
    agents = {x["id"]: x for x in client.get(f"/api/agents?branch_id={a['branches']['Alpha']}", headers=l2).json()}
    assert agents[str(expired)]["eligible"] is False
    assert (agents[str(grace)]["eligible"], agents[str(grace)]["grace_ends"]) == (True, "2028-01-01")


@pytest.mark.parametrize("agent, code, message", [
    ({"branch": "Bravo"}, "BRANCH", "The agent is not in the branch of the case (R04-BR3)."),
    ({"skills": ("NPA",)}, "BUCKET_SKILL", "The agent does not have the skill for the bucket of the case (R04-BR3)."),
    ({"capacity": 0}, "CAPACITY", "The agent is at full capacity (R04-BR3)."),
])
def test_r04_br10_a_manual_move_says_in_words_which_filter_failed(conn, client, admin, agent, code, message):
    a, _, l2, ids = field_setup(conn, client, admin, "r04-words", [("0001", 90, "SMA_0", "411001")])
    r = reassign(client, l2, conn, ids["0001"], add_agent(conn, a, "other", **agent))
    assert (r.status_code, r.json()["code"]) == (422, "INELIGIBLE_AGENT"), r.text
    assert [(e["code"], e["message"]) for e in r.json()["errors"]] == [(code, message)]
    assert r.json()["rule_ids"] == ["R04-BR3", "R04-BR10"]


def test_r15_ac1_confirm_names_cr_04_when_the_certificate_ended_after_the_run(conn, client, admin):
    a, _, l2, ids = field_setup(conn, client, admin, "r04-late", [("0001", 90, "SMA_0", "411001")])
    agent = add_agent(conn, a, "late")
    (p,) = run(client, l2, a)["proposed"]
    conn.execute("UPDATE agent_profile SET iibf_valid_until = '2026-12-01' WHERE user_id = %s", (agent,))
    conn.commit()
    r = client.post("/api/allocations/confirm", headers=l2, json={"items": [
        {"allocation_id": p["allocation_id"], "case_version": p["case_version"], "notice_channel": "SMS"}]})
    (failed,) = r.json()["failed"]
    assert (failed["code"], failed["message"]) == ("INELIGIBLE_AGENT", "The agent has no valid certificate (CR-04).")


def test_r04_ac5_confirm_sends_the_agent_notice_and_sets_visitable_from_24_hours_later(conn, client, admin):
    a, _, l2, ids = field_setup(conn, client, admin, "r04-ac5", [("0001", 90, "SMA_0", "411001"),
                                                                 ("0002", 80, "SMA_0", "411001"),
                                                                 ("0003", 70, "SMA_0", "411001")])
    add_agent(conn, a, "Asha")
    p1, p2, p3 = run(client, l2, a)["proposed"]
    letter = {"allocation_id": p3["allocation_id"], "case_version": p3["case_version"], "notice_channel": "POST"}
    r = client.post("/api/allocations/confirm", headers=l2, json={"items": [letter]})
    assert r.json()["failed"][0]["code"] == "RULE_BLOCKED"  # a letter only when there is no phone or email
    conn.execute(  # only an erased borrower has neither (R01 requires a phone)
        """UPDATE borrower b SET erased_at = now(), phone_enc = NULL, phone_key_id = NULL, phone_bidx = NULL,
                  email_enc = NULL, email_key_id = NULL FROM collection_case c
           WHERE c.borrower_id = b.id AND c.id = %s""", (ids["0003"],))
    conn.commit()
    r = client.post("/api/allocations/confirm", headers=l2, json={"items": [
        {"allocation_id": p1["allocation_id"], "case_version": p1["case_version"], "notice_channel": "SMS"},
        {"allocation_id": p2["allocation_id"], "case_version": p2["case_version"] - 1, "notice_channel": "SMS"},
        letter,
    ]})
    assert r.status_code == 200, r.text
    assert r.json()["failed"] == [{"allocation_id": p2["allocation_id"], "code": "STALE_VERSION",
                                   "message": "This case changed before your edit. Reload and try again."}]
    rows = {str(x["id"]): x for x in conn.execute("SELECT * FROM allocation")}
    sms, post = rows[p1["allocation_id"]], rows[p3["allocation_id"]]
    assert sms["state"] == "ACTIVE" and sms["visitable_from"] == sms["notice_sent_at"] + timedelta(hours=24)
    assert rows[p2["allocation_id"]]["state"] == "PROPOSED"  # one stale item does not undo the others
    attempt = conn.execute("SELECT * FROM contact_attempt WHERE id = %s", (sms["notice_attempt_id"],)).fetchone()
    assert (attempt["template_key"], attempt["status"], attempt["channel"]) == ("AGENT_ASSIGNED", "SIMULATED", "SMS")
    assert "Asha (synthetic)" in attempt["rendered_text"] and "ID-Asha" in attempt["rendered_text"]
    assert "15 Dec 2026, 11:00 AM" in attempt["rendered_text"]  # 24 h after 11:00 India time
    assert version(conn, ids["0001"]) == p1["case_version"] + 1
    listed = {c["id"]: c for c in client.get("/api/cases", headers=l2).json()["items"]}[str(ids["0001"])]
    assert listed["agent"]["name"] == "Asha (synthetic)"
    assert datetime.fromisoformat(listed["visitable_from"]) == sms["visitable_from"]

    # A letter: no contact until 3 days after the posting date the L2 enters (R04-BR9).
    assert post["state"] == "ACTIVE" and post["visitable_from"] is None
    r = client.post(f"/api/allocations/{p3['allocation_id']}/posted-on", headers=l2, json={"posted_on": DAY})
    assert r.status_code == 200, r.text
    assert datetime.fromisoformat(r.json()["visitable_from"]) == datetime(2026, 12, 17, tzinfo=IST)
    again = client.post(f"/api/allocations/{p3['allocation_id']}/posted-on", headers=l2, json={"posted_on": DAY})
    assert again.json()["code"] == "ALREADY_DONE"
    assert {e["action"] for e in events(conn, a["lender"])} >= {"ALLOCATION_RUN", "ALLOCATION_CONFIRMED",
                                                               "ALLOCATION_LETTER_POSTED", "GUARD_DECISION"}


def test_r04_ac7_deactivation_or_an_ended_certificate_unassigns_and_idle_cases_are_only_suggested(
    conn, client, admin
):
    a, l1, l2, ids = field_setup(conn, client, admin, "r04-ac7", [("0001", 90, "SMA_0", "411001"),
                                                                 ("0002", 80, "SMA_0", "411001"),
                                                                 ("0003", 70, "SMA_0", "411001")])
    stays = add_agent(conn, a, "stays")
    leaves = add_agent(conn, a, "leaves")
    lapses = add_agent(conn, a, "lapses", valid_until="2026-12-20")
    for k, agent in (("0001", stays), ("0002", leaves), ("0003", lapses)):
        assert reassign(client, l2, conn, ids[k], agent).status_code == 201

    r = client.patch(f"/api/users/{leaves}", headers=l1, json={"state": "DEACTIVATED"})
    assert r.status_code == 200, r.text
    ended = conn.execute("SELECT state, end_reason FROM allocation WHERE agent_id = %s", (leaves,)).fetchone()
    assert ended == {"state": "ENDED", "end_reason": "AGENT_DEACTIVATED"}

    set_time(client, l1, day="2026-12-22")  # the certificate has ended and 8 days have passed
    found = needs(client, l2, a)
    assert (str(ids["0002"]), "AGENT_ENDED") in found
    assert found[(str(ids["0003"]), "AGENT_ENDED")]["end_reason"] == "CERT_ENDED"
    assert (str(ids["0001"]), "NO_ACTIVITY_7_DAYS") in found
    # The idle case is suggested, not moved (R04-BR11 d).
    assert conn.execute("SELECT state FROM allocation WHERE agent_id = %s", (stays,)).fetchone()["state"] == "ACTIVE"
    # The returned cases are placed again by the next run.
    assert {p["case_id"] for p in run(client, l2, a)["proposed"]} == {str(ids["0002"]), str(ids["0003"])}


def test_r04_ac8_the_second_of_two_reassigns_at_the_same_version_gets_409(conn, client, admin):
    a, l1, l2, ids = field_setup(conn, client, admin, "r04-ac8", [("0001", 90, "SMA_0", "411001")])
    one, two = add_agent(conn, a, "one"), add_agent(conn, a, "two")
    ver = version(conn, ids["0001"])
    assert reassign(client, l2, conn, ids["0001"], one, ver=ver).status_code == 201
    r = reassign(client, l1, conn, ids["0001"], two, ver=ver)
    assert (r.status_code, r.json()["code"]) == (409, "STALE_VERSION"), r.text
    assert conn.execute("SELECT agent_id FROM allocation WHERE state = 'ACTIVE'").fetchone()["agent_id"] == one


def test_r04_br11_a_manual_move_ends_the_old_allocation_and_sends_a_fresh_notice(conn, client, admin):
    a, _, l2, ids = field_setup(conn, client, admin, "r04-move", [("0001", 90, "SMA_0", "411001")])
    one, two = add_agent(conn, a, "one"), add_agent(conn, a, "two")
    assert reassign(client, l2, conn, ids["0001"], one).status_code == 201
    r = reassign(client, l2, conn, ids["0001"], two)
    assert r.status_code == 201 and r.json()["method"] == "MANUAL", r.text
    rows = conn.execute("SELECT agent_id, state, end_reason FROM allocation ORDER BY created_at, state").fetchall()
    assert {(x["agent_id"], x["state"], x["end_reason"]) for x in rows} == {(one, "ENDED", "REASSIGNED"),
                                                                           (two, "ACTIVE", None)}
    notices = conn.execute("SELECT count(*) AS n FROM contact_attempt WHERE template_key = 'AGENT_ASSIGNED'"
                           " AND status = 'SIMULATED'").fetchone()["n"]
    assert notices == 2
    blank = client.post("/api/allocations/reassign", headers=l2, json={
        "case_id": str(ids["0001"]), "version": version(conn, ids["0001"]), "agent_id": str(one),
        "reason": " ", "notice_channel": "SMS"})
    assert blank.status_code == 400


def test_r04_br5_the_l2_edits_capacity_and_lowering_it_suggests_the_newest_case(conn, client, admin):
    a, _, l2, ids = field_setup(conn, client, admin, "r04-cap", [("0001", 90, "SMA_0", "411001"),
                                                                 ("0002", 80, "SMA_0", "411001")])
    agent = add_agent(conn, a, "busy")
    for k in ("0001", "0002"):
        assert reassign(client, l2, conn, ids[k], agent).status_code == 201
    assert client.patch(f"/api/agents/{agent}", headers=l2, json={"capacity": -1}).json()["code"] == "OUT_OF_RANGE"
    r = client.patch(f"/api/agents/{agent}", headers=l2, json={"capacity": 1})
    assert (r.status_code, r.json()["capacity"], r.json()["open_cases"]) == (200, 1, 2), r.text
    lowered = [k for k, reason in needs(client, l2, a) if reason == "CAPACITY_LOWERED"]
    assert lowered == [str(ids["0002"])]  # the newest


def test_r04_br9_a_notice_the_guard_blocks_leaves_the_proposal_and_keeps_the_blocked_attempt(conn, client, admin):
    a, l1, l2, ids = field_setup(conn, client, admin, "r04-night", [("0001", 90, "SMA_0", "411001")])
    add_agent(conn, a, "late")
    (p,) = run(client, l2, a)["proposed"]
    set_time(client, l1, "22:00")  # outside the contact window (CR-01)
    r = client.post("/api/allocations/confirm", headers=l2, json={"items": [
        {"allocation_id": p["allocation_id"], "case_version": p["case_version"], "notice_channel": "SMS"}]})
    assert r.status_code == 200 and r.json()["failed"][0]["code"] == "RULE_BLOCKED", r.text
    assert conn.execute("SELECT state FROM allocation").fetchone()["state"] == "PROPOSED"
    blocked = conn.execute("SELECT status FROM contact_attempt WHERE template_key = 'AGENT_ASSIGNED'").fetchall()
    assert blocked == [{"status": "BLOCKED"}]
    assert version(conn, ids["0001"]) == p["case_version"]
