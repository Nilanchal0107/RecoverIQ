"""TK-26: the evidence pack (O8, R15-AC6, R15-BR8, BR9) and the due-diligence pack (O92, R16-AC7, R16-BR6)."""

import hashlib
import io
import json

import pytest
from pypdf import PdfReader

from app.core import config, crypto
from app.core.masking import ERASED
from app.domain import audit
from app.domain.permissions import BUSINESS_ROLES
from tests import matrix_doc
from tests.conftest import events
from tests.test_r07 import push, row
from tests.test_r09 import case_row
from tests.test_r11 import World
from tests.test_r16_retention import SECRET, call, close, fill_every_text, put_periods, transcribed_note
from tests.test_r20 import WORKER_TOKEN

NOTE = "विद्यार्थी की फीस के बाद भुगतान करूँगा"  # a synthetic Hindi note with joined letters


@pytest.fixture(autouse=True)
def file_store(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "FILE_STORE_DIR", str(tmp_path))
    monkeypatch.setattr(config, "WORKER_TOKEN", WORKER_TOKEN)


@pytest.fixture
def w(conn, client, admin, monkeypatch):
    world = World(conn, client, admin, monkeypatch, n=2)
    fill_every_text(world, admin)
    transcribed_note(world)
    assert push(client, world.phone, [
        row(world.case, "NOTE_TEXT", {"language": "hi", "text": NOTE, "captured_at": "2026-12-14T06:00:00Z"}),
        row(world.case, "VISIT_CHECKIN", {"lat": 18.5204, "lng": 73.8567, "accuracy_m": 12.0, "fix_source": "FRESH",
                                          "mocked": False}),
    ])[0] == ("APPLIED", None)
    return world


def pack(w, headers, fmt="json", case=None):
    return w.client.get(f"/api/cases/{case or w.case}/evidence-pack", headers=headers, params={"format": fmt})


def pdf_text(response) -> str:
    assert response.status_code == 200, response.text
    assert response.headers["content-type"] == "application/pdf" and response.content[:5] == b"%PDF-"
    return "\n".join(page.extract_text() for page in PdfReader(io.BytesIO(response.content)).pages)


# The evidence pack --------------------------------------------------------------------------------------------


def test_r15_ac6_the_json_pack_holds_every_item_of_r15_br8(w):
    r = pack(w, w.l2)
    assert r.status_code == 200, r.text
    assert r.headers["content-disposition"] == f'attachment; filename="evidence-{w.case}.json"'
    p = r.json()
    assert p["pack"]["label"] == "SYNTHETIC DEMO DATA" and p["pack"]["masked"] is True

    c = p["case"]
    assert c["id"] == str(w.case) and c["lender"]["name"] and c["portfolio"]["code"] and c["dpd"] == case_row(w.conn, w.case)["dpd"]
    assert c["borrower"]["phone"].count("X") == 6 and c["borrower"]["loan_account_no"].startswith("XXXX")
    assert isinstance(p["dpd_history"], list)
    (a,) = p["allocations"]
    assert a["agent"] and a["state"] == "ACTIVE" and "eligibility" in a
    assert set(p["pre_visit_notices"][0]) >= {"channel", "sent_at", "delivery_status", "visitable_from"}
    nudge = next(x for x in p["contact_attempts"] if x["kind"] == "NUDGE")
    assert set(nudge) >= {"at", "channel", "template_key", "guard_result", "rule_ids", "status"}
    assert nudge["guard_result"] == "ALLOW" and "rendered_text" not in nudge
    visit = next(x for x in p["visits"] if x["fix_source"] == "FRESH")
    assert (visit["lat"], visit["lng"], visit["accuracy_m"]) == (18.5204, 73.8567, 12.0)
    assert visit["clock_difference_s"] == 0 and isinstance(visit["flags"], list)
    (recorded,) = p["calls"]
    assert recorded["duration_s"] == 30 and recorded["recording"]["id"] and recorded["recording"]["sha256"]
    assert recorded["recording"]["retain_until"].startswith("2027-06-14") and recorded["recording"]["state"] == "KEPT"
    texts = [n["text"] for n in p["notes"]] + [t["text"] for n in p["notes"] for t in n["transcripts"]]
    assert NOTE in texts and f"{SECRET} pays on Friday" in texts
    assert p["outcomes"] and p["promises"] and p["disputes"][0]["resolution_note"] and p["escalations"]
    online = next(x for x in p["payments"] if x["source"] == "WEBHOOK")
    assert online["gateway_payment_id"] and online["receipts"][0]["number"] and online["receipts"][0]["kind"] == "FINAL"


def test_r15_ac6_a_reader_can_check_the_chain_again_from_the_json_alone(w):
    chain = pack(w, w.l1).json()["audit_chain"]
    assert chain["check"]["ok"] is True and chain["check"]["first_broken_seq"] is None
    assert len(chain["events"]) > 8
    for e in chain["events"]:
        record = json.dumps(e["record"], sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()
        assert hashlib.sha256(record).hexdigest() == e["payload_hash"]
        joined = bytes.fromhex(e["prev_hash"]) + bytes.fromhex(e["payload_hash"]) + e["record"]["seq"].to_bytes(8, "big")
        assert hashlib.sha256(joined).hexdigest() == e["hash"]
    of_case = {e["seq"] for e in events(w.conn, w.a["lender"])
               if str(w.case) in (e["payload"].get("case_id"), str(e["entity_id"])) and e["action"] != "EVIDENCE_PACK_EXPORTED"}
    assert {e["record"]["seq"] for e in chain["events"]} == of_case


def test_r15_ac6_the_pack_tells_that_the_chain_is_broken(w, admin):
    seq = pack(w, w.l1).json()["audit_chain"]["events"][3]["record"]["seq"]
    w.conn.commit()
    admin.execute("UPDATE audit_event SET action = 'EDITED' WHERE lender_id = %s AND seq = %s", (w.a["lender"], seq))
    admin.commit()
    assert pack(w, w.l1).json()["audit_chain"]["check"]["first_broken_seq"] == seq
    assert f"FAILED at event {seq}" in pdf_text(pack(w, w.l1, "pdf"))


def test_r15_ac6_the_pdf_pack_shows_each_part_and_hindi_text(w):
    text = pdf_text(pack(w, w.l2, "pdf"))
    for heading in ("Case", "DPD history", "Allocations", "Pre-visit notices", "Contact attempts", "Visits", "Calls",
                    "Notes and transcripts", "Promises", "Payments and receipts", "Disputes", "Escalations",
                    "Audit chain"):
        assert heading in text, heading
    assert "SYNTHETIC DEMO DATA" in text and "PASSED" in text and "₹500" in text
    assert "भुगतान" in text
    assert "None" not in text and "{" not in text


def test_r15_ac6_each_export_is_one_audit_event_and_a_refusal_writes_no_export(w):
    def exports():
        return [(e["payload"]["format"], e["actor_role"], str(e["entity_id"])) for e in events(w.conn, w.a["lender"])
                if e["action"] == "EVIDENCE_PACK_EXPORTED"]

    pack(w, w.l2)
    pack(w, w.sign_in("exec"), "pdf")
    assert exports() == [("json", "L2", str(w.case)), ("pdf", "EXEC", str(w.case))]
    for headers, status in ((w.phone, 403), (w.sign_in("l2.bravo"), 403), (w.sign_in("l1.south"), 403), ({}, 401)):
        assert pack(w, headers).status_code == status
    assert pack(w, w.l2, case="00000000-0000-0000-0000-000000000001").status_code == 404
    assert pack(w, w.l2, "xml").status_code == 400
    assert len(exports()) == 2
    assert audit.verify(w.conn, w.a["lender"])["ok"]


@pytest.mark.parametrize("fmt", ["json", "pdf"])
def test_r15_br9_no_pack_holds_a_raw_phone_email_or_loan_number(w, fmt):
    b = w.conn.execute("SELECT b.*, a.loan_account_no_enc, a.loan_account_no_key_id FROM borrower b JOIN collection_case c"
                       " ON c.borrower_id = b.id JOIN loan_account a ON a.id = c.loan_account_id WHERE c.id = %s", (w.case,)).fetchone()
    raw = {col: crypto.decrypt(b[f"{col}_enc"], b[f"{col}_key_id"], lender_id=w.a["lender"], column=col)
           for col in ("phone", "email", "loan_account_no") if b[f"{col}_enc"]}
    assert "phone" in raw and "loan_account_no" in raw
    for headers in (w.l2, w.l1, w.sign_in("exec")):
        r = pack(w, headers, fmt)
        text = r.text if fmt == "json" else pdf_text(r)
        assert not [k for k, v in raw.items() if v in text or v.removeprefix("+91") in text]


def test_r15_br9_the_executive_gets_initials_and_no_free_text_or_recording(w):
    r = pack(w, w.sign_in("exec"))
    p = r.json()
    assert p["case"]["borrower"]["name"] == "M. P." and len(p["case"]["borrower"]["address"]) == 6
    assert {n["text"] for n in p["notes"]} == {None} and not any(n["transcripts"] for n in p["notes"])
    assert all(c["recording"]["id"] is None and c["recording"]["sha256"] is None for c in p["calls"])
    without_chain = json.dumps({k: v for k, v in p.items() if k != "audit_chain"}, ensure_ascii=False)
    assert SECRET not in without_chain and NOTE not in without_chain


def test_r15_ac6_the_pack_of_an_erased_case_still_opens_and_its_chain_check_passes(w):
    w.conn.execute("UPDATE visit SET review_state = 'NOT_FLAGGED' WHERE case_id = %s AND review_state = 'FLAGGED'", (w.case,))
    w.conn.commit()
    close(w)
    w.at("2027-12-20")
    r = pack(w, w.l2)
    assert r.status_code == 200, r.text
    p = r.json()
    assert p["case"]["borrower"]["name"] == ERASED and SECRET not in r.text and NOTE not in r.text
    assert p["audit_chain"]["check"]["ok"] is True
    tombstones = [e for e in p["audit_chain"]["events"] if e["record"]["payload"].get("tombstone")]
    (purge,) = [e for e in p["audit_chain"]["events"] if e["record"]["payload"].get("type") == "BORROWER_FIELDS"]
    for e in tombstones:  # the reader checks a tombstone against the hash in the event of the purge
        record = json.dumps(e["record"], sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()
        assert purge["record"]["payload"]["tombstones"][str(e["record"]["seq"])] == hashlib.sha256(record).hexdigest()
    assert len(tombstones) > 8
    pdf_text(pack(w, w.l2, "pdf"))


def test_r15_ac6_a_new_case_with_no_history_also_gives_a_pack(w):
    assert pack(w, w.l2, case=w.cases[1]).json()["visits"] == []
    assert "No records" in pdf_text(pack(w, w.l2, "pdf", case=w.cases[1]))


# The due-diligence pack ---------------------------------------------------------------------------------------


def due_diligence(w, headers):
    return w.client.get("/api/exports/due-diligence", headers=headers)


def test_r16_ac7_the_due_diligence_pack_has_each_part_of_r16_br6(w):
    text = pdf_text(due_diligence(w, w.l1))
    flat = " ".join(text.split())
    for part in ("Data flow", "Personal fields and masking", "Retention", "Sub-processors", "Hosting in India",
                 "Roles and permissions", "Audit chain", "Breach procedure", "Exit export", "Open points"):
        assert part in flat, part
    assert "DRAFT" in flat and "OQ-10" in flat
    for provider in ("Azure", "Razorpay", "Brevo", "SMS Gateway", "Meta"):
        assert provider in flat, provider
    assert "72 hours" in flat and "within 24 hours" in flat
    assert "PASSED" in flat  # the live check of the lender's chain
    assert "can erase the details of old events after the retention period" in flat  # the one exception to R15-BR4


def test_r16_ac7_the_pack_says_which_proofs_are_missing(w):
    flat = " ".join(pdf_text(due_diligence(w, w.l1)).split())
    for pending in ("T-01", "T-10", "OQ-30"):
        assert pending in flat
    assert flat.count("Pending") >= 3


def test_r16_ac7_the_tables_come_from_the_running_configuration(w):
    assert put_periods(w, recording_months=24).status_code == 200
    flat = " ".join(pdf_text(due_diligence(w, w.l1)).split())
    assert "24 months from the call" in flat and "12 months after the case is paid or closed" in flat
    # Every built operation is in the role table.
    for op, (_method, _roles) in matrix_doc.read().items():
        if op in ("O8", "O9", "O92", "O44"):
            assert f"{op} " in flat, op
    assert all(role in flat for role in BUSINESS_ROLES)


def test_o92_only_l1_exports_it_once_audited_and_the_exit_file_is_not_built(w):
    before = len([e for e in events(w.conn, w.a["lender"]) if e["action"] == "DUE_DILIGENCE_EXPORTED"])
    assert due_diligence(w, w.l1).headers["content-disposition"] == 'attachment; filename="due-diligence-pack.pdf"'
    for headers in (w.l2, w.sign_in("exec"), w.phone):
        assert due_diligence(w, headers).status_code == 403
    assert w.client.get("/api/exports/exit", headers=w.l1).status_code == 400  # OQ-30
    (event,) = [e for e in events(w.conn, w.a["lender"]) if e["action"] == "DUE_DILIGENCE_EXPORTED"][before:]
    assert event["payload"] == {"kind": "due-diligence", "format": "pdf"}


def test_o92_the_pack_holds_no_borrower_data(w):
    text = pdf_text(due_diligence(w, w.l1))
    assert SECRET not in text and str(w.case) not in text and "Sync Agent" not in text
