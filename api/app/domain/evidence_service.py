"""The evidence pack of one case, to read (PDF) and to check by machine (JSON) (O8, W04; R15-BR8, R15-BR9).

The pack is always masked. Each reader gets the borrower fields that their role sees (R16-BR1). An Executive gets no
free text, no transcripts and no reference to a recording. The pack does not hold the audio.
"""

import json
from datetime import datetime
from uuid import UUID

from ..core.pdf import EMPTY, Pdf
from . import audit, cases_service, classification, pii, scoring
from .auth import Principal

LABEL_SYNTHETIC = "SYNTHETIC DEMO DATA"
LABEL_MASKED = "CONFIDENTIAL: MASKED"
HOW_TO_CHECK = (
    "For each event: write `record` as JSON with sorted keys, no spaces, and UTF-8. Its SHA-256 is `payload_hash`. "
    "The SHA-256 of prev_hash, payload_hash and seq (8 bytes, big-endian) is `hash`. "
    "The purge replaced the payload of an event that has `tombstone` in its payload (R15-BR4). For such an event, "
    "the SHA-256 of `record` is in `tombstones` of the RETENTION_PURGED event of this case."
)


def _case_events(conn, lender_id: UUID, case_id: UUID) -> list[dict]:
    return conn.execute(
        "SELECT * FROM audit_event WHERE lender_id = %s"
        " AND (payload->>'case_id' = %s OR (entity = 'collection_case' AND entity_id = %s)) ORDER BY seq",
        (lender_id, str(case_id), case_id)).fetchall()


def _chain(conn, lender_id: UUID, events: list[dict]) -> dict:
    """The check of the part of the chain that holds the events of this case, and the hashes to do it again."""
    check = (audit.verify(conn, lender_id, events[0]["seq"], events[-1]["seq"]) if events
             else {"ok": True, "checked": 0, "first_broken_seq": None})
    return {
        "check": check,
        "from_seq": events[0]["seq"] if events else None,
        "to_seq": events[-1]["seq"] if events else None,
        "how_to_check": HOW_TO_CHECK,
        "events": [{"record": json.loads(audit.canonical({f: e[f] for f in audit.RECORD_FIELDS})),
                    **{h: bytes(e[h]).hex() for h in ("payload_hash", "prev_hash", "hash")}} for e in events],
    }


def build(conn, p: Principal, case_id: UUID) -> dict:
    case = cases_service.ensure_case_in_scope(conn, p, case_id)
    lender_id = case["lender_id"]
    hide_text = pii.how("name", p.rank) != pii.FULL  # the readers who see initials see no free text (R16-BR1)
    text = lambda value: None if hide_text else value  # noqa: E731

    def rows(sql: str) -> list[dict]:
        return conn.execute(sql, {"case": case_id, "lender": lender_id}).fetchall()

    borrower = rows("SELECT b.* FROM borrower b JOIN collection_case c ON c.borrower_id = b.id WHERE c.id = %(case)s")[0]
    loan = rows("SELECT a.* FROM loan_account a JOIN collection_case c ON c.loan_account_id = a.id WHERE c.id = %(case)s")[0]
    names = rows("""SELECT l.name AS lender, l.type AS lender_type, f.code, f.name AS portfolio, f.product, o.name AS branch
                    FROM collection_case c JOIN lender l ON l.id = c.lender_id JOIN portfolio f ON f.id = c.portfolio_id
                    LEFT JOIN org_unit o ON o.id = c.branch_id WHERE c.id = %(case)s""")[0]
    view = pii.borrower_view(borrower, loan, p.rank)
    events = _case_events(conn, lender_id, case_id)

    attempts = rows("""SELECT a.*, coalesce(a.sent_at, a.created_at) AS at, u.name AS requested_by_name,
                              r.id AS recording_id, r.sha256, r.notice_played_at, r.retain_until, r.state AS recording_state
                       FROM contact_attempt a LEFT JOIN app_user u ON u.id = a.requested_by
                       LEFT JOIN recording r ON r.contact_attempt_id = a.id
                       WHERE a.case_id = %(case)s ORDER BY at, a.id""")
    transcripts: dict[UUID, list[dict]] = {}
    if not hide_text:
        for t in rows("""SELECT t.note_id, t.version, t.source, t.text, t.created_at FROM transcript_version t
                         JOIN note n ON n.id = t.note_id WHERE n.case_id = %(case)s ORDER BY t.note_id, t.version"""):
            transcripts.setdefault(t.pop("note_id"), []).append(t)
    receipts: dict[UUID, list[dict]] = {}
    for r in rows("""SELECT r.payment_id, r.number, r.kind, r.sent_via, r.sent_at FROM receipt r
                     JOIN payment y ON y.id = r.payment_id WHERE y.case_id = %(case)s ORDER BY r.created_at"""):
        receipts.setdefault(r.pop("payment_id"), []).append(r)
    allocations = rows("""SELECT a.*, u.name AS agent, m.name AS delivery_by, c.status AS delivery_status
                          FROM allocation a JOIN app_user u ON u.id = a.agent_id
                          LEFT JOIN app_user m ON m.id = a.confirmed_by
                          LEFT JOIN contact_attempt c ON c.id = a.notice_attempt_id
                          WHERE a.case_id = %(case)s ORDER BY a.created_at, a.id""")

    return {
        "pack": {
            "kind": "evidence-pack",
            "label": LABEL_SYNTHETIC if case["is_synthetic"] else LABEL_MASKED,
            "masked": True,
            "made_at": datetime.now(classification.IST),
            "case_time": classification.effective_now(conn, lender_id),  # the demo clock, when it is set (R15-BR2)
            "made_by_role": p.role,
        },
        "case": {
            "id": case["id"],
            "lender": {"name": names["lender"], "type": names["lender_type"]},
            "portfolio": {"code": names["code"], "name": names["portfolio"], "product": names["product"]},
            "branch": names["branch"],
            "borrower": {k: v for k, v in view.items() if k != "id"},
            **{k: case[k] for k in ("status", "close_reason", "track", "dpd", "asset_tag", "default_flag",
                                    "overdue_amount", "pending_amount", "legal_hold", "opened_at", "paid_at",
                                    "closed_at", "reopened_at", "is_synthetic")},
            **{k: loan[k] for k in ("emi_amount", "outstanding_total", "missed_emis", "oldest_unpaid_due_date",
                                    "as_of_date")},
        },
        "dpd_history": [
            {"at": e["simulated_time"] or e["real_time"], "seq": e["seq"],
             **{k: e["payload"].get(k) for k in ("from_dpd", "to_dpd", "from_asset_tag", "to_asset_tag")}}
            for e in events if e["action"] == "CASE_AGED" and not e["payload"].get("tombstone")],
        "allocations": [
            {"id": a["id"], "agent": a["agent"], "confirmed_by": a["delivery_by"], "reason": text(a["reason"]),
             **{k: a[k] for k in ("method", "state", "rank_score", "eligibility", "created_at", "confirmed_at",
                                  "ended_at", "end_reason")}} for a in allocations],
        "pre_visit_notices": [
            {"allocation_id": a["id"], "agent": a["agent"], "channel": a["notice_channel"], "sent_at": a["notice_sent_at"],
             "delivery_status": a["delivery_status"], "letter_posted_on": a["posted_on"],
             "visitable_from": a["visitable_from"]} for a in allocations if a["confirmed_at"]],
        "contact_attempts": [
            {"requested_by": a["requested_by_name"],
             **{k: a[k] for k in ("id", "at", "kind", "channel", "template_key", "language", "guard_result", "rule_ids",
                                  "status", "delivered_at", "read_at")}} for a in attempts],
        "visits": [
            {"clock_difference_s": v["gps_time"] and round(abs((v["device_time"] - v["gps_time"]).total_seconds())),
             "review_note": text(v["review_note"]),
             **{k: v[k] for k in ("id", "agent", "gps_time", "device_time", "received_at", "lat", "lng", "accuracy_m",
                                  "accuracy_band", "fix_source", "mocked", "distance_m", "flags", "rule_ids",
                                  "sync_result", "review_state", "reviewed_at")}}
            for v in rows("""SELECT v.*, u.name AS agent FROM visit v JOIN app_user u ON u.id = v.agent_id
                             WHERE v.case_id = %(case)s AND v.deleted_at IS NULL ORDER BY v.received_at, v.id""")],
        "calls": [
            {"contact_attempt_id": a["id"], "at": a["at"], "agent": a["requested_by_name"],
             "duration_s": a["call_duration_s"], "status": a["status"],
             "recording": a["recording_id"] and {
                 "id": text(a["recording_id"]), "sha256": text(a["sha256"]), "notice_played_at": a["notice_played_at"],
                 "retain_until": a["retain_until"], "state": a["recording_state"]}}
            for a in attempts if a["kind"] == "CALL" and a["status"] != "BLOCKED"],
        "notes": [
            {"text": text(n["text"]), "transcripts": transcripts.get(n["id"], []),
             **{k: n[k] for k in ("id", "agent", "kind", "language", "consent_given", "duration_s", "captured_at",
                                  "gps_time", "retain_until", "purged_at")}}
            for n in rows("""SELECT n.*, u.name AS agent FROM note n JOIN app_user u ON u.id = n.agent_id
                             WHERE n.case_id = %(case)s AND n.deleted_at IS NULL ORDER BY n.captured_at, n.id""")],
        "outcomes": [
            {**o, "note": text(o["note"])}
            for o in rows("""SELECT o.id, u.name AS agent, coalesce(o.gps_time, o.device_time, o.received_at) AS at,
                                    o.who_reached, o.result, o.callback_at, o.note
                             FROM contact_outcome o JOIN app_user u ON u.id = o.agent_id
                             WHERE o.case_id = %(case)s AND o.deleted_at IS NULL ORDER BY at, o.id""")],
        "promises": [
            {**x, "borrower_words": text(x["borrower_words"])}
            for x in rows("""SELECT id, created_at, amount, due_date, deadline_at, state, judged_at, counted_amount,
                                    replaced_by_id, borrower_words
                             FROM promise_to_pay WHERE case_id = %(case)s AND deleted_at IS NULL ORDER BY created_at, id""")],
        "payments": [
            {"receipts": receipts.get(y["id"], []), **y, "reject_reason": text(y["reject_reason"])}
            for y in rows("""SELECT y.id, y.source, y.amount, y.state, y.gateway_payment_id, k.reference_id AS link_reference,
                                    y.collected_at, y.confirmed_at, y.bank_ref, y.deposit_due_at, y.excess_amount,
                                    y.sync_result, y.reject_reason, u.name AS credited_agent
                             FROM payment y LEFT JOIN payment_link k ON k.id = y.payment_link_id
                             LEFT JOIN app_user u ON u.id = y.credited_agent_id
                             WHERE y.case_id = %(case)s AND y.deleted_at IS NULL ORDER BY y.created_at, y.id""")],
        "disputes": [
            {**d, "note": text(d["note"]), "resolution_note": text(d["resolution_note"])}
            for d in rows("""SELECT d.id, d.type, d.state, d.level, r.name AS raised_by, o.name AS owner, d.created_at,
                                    d.due_at, d.resolved_at, d.note, d.resolution_note
                             FROM dispute d LEFT JOIN app_user r ON r.id = d.raised_by
                             LEFT JOIN app_user o ON o.id = d.owner_user_id
                             WHERE d.case_id = %(case)s AND d.deleted_at IS NULL ORDER BY d.created_at, d.id""")],
        "escalations": [
            {**x, "next_action": text(x["next_action"])}
            for x in rows("""SELECT e.id, e.cause, e.state, e.level, u.name AS owner, e.created_at, e.due_at, e.next_action
                             FROM escalation e LEFT JOIN app_user u ON u.id = e.owner_user_id
                             WHERE e.case_id = %(case)s ORDER BY e.created_at, e.id""")],
        "audit_chain": _chain(conn, lender_id, events),
    }


def export(conn, p: Principal, *, case_id: UUID, fmt: str) -> bytes:
    """Make the pack and audit the export (R15-BR9). The file does not hold the event of its own export."""
    pack = build(conn, p, case_id)
    content = (to_pdf(pack) if fmt == "pdf"
               else json.dumps(pack, ensure_ascii=False, indent=2, default=_json_value).encode())
    case = conn.execute("SELECT branch_id FROM collection_case WHERE id = %s", (case_id,)).fetchone()
    audit.record(
        conn, lender_id=p.lender_id, actor_id=p.user_id, actor_role=p.role, action="EVIDENCE_PACK_EXPORTED",
        entity="collection_case", entity_id=case_id, org_unit_id=case["branch_id"], rule_ids=["R15-BR9"],
        payload={"case_id": case_id, "format": fmt})
    return content


def _json_value(value):
    if isinstance(value, datetime):
        return value.astimezone(classification.IST).isoformat()
    return value.isoformat() if hasattr(value, "isoformat") else float(value) if hasattr(value, "as_tuple") else str(value)


# The PDF ------------------------------------------------------------------------------------------------------


def when(value) -> str:
    if value is None:
        return EMPTY
    if isinstance(value, datetime):
        return value.astimezone(classification.IST).strftime("%d %b %Y %H:%M")
    return value.strftime("%d %b %Y")


def money(paise: int | None) -> str:
    return EMPTY if paise is None else f"₹{scoring.format_inr(paise)}"


def _list(values) -> str:
    return ", ".join(values or []) or EMPTY


def _yes(value) -> str:
    return EMPTY if value is None else "Yes" if value else "No"


def to_pdf(pack: dict) -> bytes:
    c, b, chain = pack["case"], pack["case"]["borrower"], pack["audit_chain"]
    pdf = Pdf("Evidence pack", f"{pack['pack']['label']} · Case {c['id']}")
    pdf.paragraph(
        f"Made {when(pack['pack']['made_at'])} for the role {pack['pack']['made_by_role']}. Case time"
        f" {when(pack['pack']['case_time'])}. All times are India time. Personal fields are masked (R16-BR1).")

    pdf.heading("Case")
    pdf.facts([
        ("Lender", f"{c['lender']['name']} ({c['lender']['type']})"),
        ("Portfolio and branch", f"{c['portfolio']['name']} · {c['branch'] or 'Unmapped'}"),
        ("Borrower", b["name"]), ("Phone", b["phone"]), ("Email", b["email"]), ("Address", b["address"]),
        ("City, state, pin code", f"{b['city'] or EMPTY}, {b['state'] or EMPTY}, {b['pincode']}"),
        ("Loan account", b.get("loan_account_no")),
        ("Status", f"{c['status']}" + (f" ({c['close_reason']})" if c["close_reason"] else "")),
        ("DPD and asset tag", f"{c['dpd']} · {c['asset_tag']}"), ("Default flag", _yes(c["default_flag"])),
        ("Overdue / outstanding / EMI",
         f"{money(c['overdue_amount'])} / {money(c['outstanding_total'])} / {money(c['emi_amount'])}"),
        ("Opened / paid / closed / reopened",
         " / ".join(when(c[k]) for k in ("opened_at", "paid_at", "closed_at", "reopened_at"))),
        ("Legal hold", _yes(c["legal_hold"])),
    ])

    pdf.heading("DPD history")
    pdf.rows(("Time", "DPD", "Asset tag", "Audit event"),
             [(when(h["at"]), f"{h['from_dpd']} → {h['to_dpd']}", f"{h['from_asset_tag']} → {h['to_asset_tag']}", h["seq"])
              for h in pack["dpd_history"]])

    pdf.heading("Allocations")
    pdf.rows(("Agent", "Method", "State", "Made", "Confirmed", "Ended", "Eligibility checks", "Reason"),
             [(a["agent"], a["method"], a["state"], when(a["created_at"]),
               f"{when(a['confirmed_at'])} {a['confirmed_by'] or ''}", f"{when(a['ended_at'])} {a['end_reason'] or ''}",
               _list([f"{k}: {'pass' if v else 'FAIL'}" for k, v in (a["eligibility"] or {}).items()]), a["reason"])
              for a in pack["allocations"]], widths=(3, 2, 2, 2.5, 3, 3, 5, 4), size=7)

    pdf.heading("Pre-visit notices")
    pdf.rows(("Agent", "Channel", "Sent", "Delivery status", "Letter posted", "Visits permitted from"),
             [(n["agent"], n["channel"], when(n["sent_at"]), n["delivery_status"], when(n["letter_posted_on"]),
               when(n["visitable_from"])) for n in pack["pre_visit_notices"]])

    pdf.heading("Contact attempts")
    pdf.rows(("Time", "Kind", "Channel", "Template", "Guard", "Rules", "Status", "By"),
             [(when(a["at"]), a["kind"], a["channel"], a["template_key"], a["guard_result"], _list(a["rule_ids"]),
               a["status"], a["requested_by"] or "System") for a in pack["contact_attempts"]], size=7)

    pdf.heading("Visits")
    pdf.rows(("Time", "Agent", "GPS", "Accuracy", "Clock difference", "Distance from pin centre", "Flags", "Review"),
             [(when(v["gps_time"] or v["device_time"]), v["agent"],
               EMPTY if v["lat"] is None else f"{v['lat']:.5f}, {v['lng']:.5f}",
               v["accuracy_band"] if v["accuracy_m"] is None else f"{v['accuracy_band']} ({round(v['accuracy_m'])} m)",
               EMPTY if v["clock_difference_s"] is None else f"{v['clock_difference_s']} s",
               EMPTY if v["distance_m"] is None else f"{v['distance_m'] / 1000:.1f} km", _list(v["flags"]),
               f"{v['review_state']} {v['review_note'] or ''}") for v in pack["visits"]], size=7)

    pdf.heading("Calls")
    pdf.paragraph("The pack gives the reference of each recording and not the audio (R15-BR8).")
    pdf.rows(("Time", "Agent", "Duration", "Recording", "SHA-256", "Kept until", "State"),
             [(when(k["at"]), k["agent"], f"{k['duration_s'] or 0} s", r.get("id"), r.get("sha256"),
               when(r.get("retain_until")), r.get("state") or k["status"])
              for k in pack["calls"] for r in [k["recording"] or {}]], widths=(3, 3, 2, 5, 6, 3, 2), size=7)

    pdf.heading("Notes and transcripts")
    notes = [(when(n["captured_at"]), n["agent"], f"{n['kind']} · {n['language']}", n["text"]) for n in pack["notes"]
             if n["kind"] == "TEXT"]
    notes += [(when(n["captured_at"]), n["agent"], f"VOICE · {n['language']} · consent {_yes(n['consent_given'])}",
               "\n".join(f"v{t['version']} ({t['source']}): {t['text']}" for t in n["transcripts"])
               or (f"Deleted {when(n['purged_at'])} (R16-BR2)" if n["purged_at"] else None))
              for n in pack["notes"] if n["kind"] == "VOICE"]
    pdf.rows(("Time", "Agent", "Kind", "Text"), notes, widths=(2, 2, 2.5, 8))
    pdf.paragraph("Outcomes", bold=True)
    pdf.rows(("Time", "Agent", "Reached", "Result", "Note"),
             [(when(o["at"]), o["agent"], o["who_reached"], o["result"], o["note"]) for o in pack["outcomes"]])

    pdf.heading("Promises")
    pdf.rows(("Made", "Amount", "Due", "State", "Judged", "Counted", "Words of the borrower"),
             [(when(x["created_at"]), money(x["amount"]), when(x["due_date"]), x["state"], when(x["judged_at"]),
               money(x["counted_amount"]), x["borrower_words"]) for x in pack["promises"]])

    pdf.heading("Payments and receipts")
    pdf.rows(("Time", "Source", "Amount", "State", "Gateway payment ID", "Link reference", "Bank reference", "Receipts"),
             [(when(y["confirmed_at"] or y["collected_at"]), y["source"], money(y["amount"]), y["state"],
               y["gateway_payment_id"], y["link_reference"], y["bank_ref"],
               _list([f"{r['kind']} {r['number']}" for r in y["receipts"]])) for y in pack["payments"]], size=7)

    pdf.heading("Disputes")
    pdf.rows(("Raised", "Type", "State", "Owner", "Due", "Resolved", "Note", "Resolution"),
             [(when(d["created_at"]), d["type"], d["state"], f"{d['owner'] or EMPTY} ({d['level']})", when(d["due_at"]),
               when(d["resolved_at"]), d["note"], d["resolution_note"]) for d in pack["disputes"]], size=7)

    pdf.heading("Escalations")
    pdf.rows(("Raised", "Cause", "State", "Owner", "Due", "Next action"),
             [(when(x["created_at"]), x["cause"], x["state"], f"{x['owner'] or EMPTY} ({x['level']})", when(x["due_at"]),
               x["next_action"]) for x in pack["escalations"]])

    pdf.heading("Audit chain")
    check = chain["check"]
    pdf.paragraph(
        f"Check of events {chain['from_seq']} to {chain['to_seq']}: "
        + ("PASSED" if check["ok"] else f"FAILED at event {check['first_broken_seq']}"), bold=True)
    pdf.paragraph("The JSON pack holds the full record of each event below. Use it to do this check again.")
    pdf.paragraph(HOW_TO_CHECK)
    pdf.rows(("Event", "Time (server)", "Action", "Role", "Result", "Payload hash", "Hash"),
             [(e["record"]["seq"], when(datetime.fromisoformat(e["record"]["real_time"])),
               e["record"]["action"] + (" (details erased)" if e["record"]["payload"].get("tombstone") else ""),
               e["record"]["actor_role"], e["record"]["result"], e["payload_hash"], e["hash"]) for e in chain["events"]],
             widths=(1.2, 3, 4.5, 1.5, 1.7, 6, 6), size=6)
    return pdf.to_bytes()
