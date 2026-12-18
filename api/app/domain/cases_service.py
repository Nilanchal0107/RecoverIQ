"""Case queries, queue ranking (O3), case detail with timeline (O4), unmask (O9), and close (O51)."""

import base64
import json
from datetime import datetime
from uuid import UUID

from ..core import db
from ..core.errors import ApiError, field_error
from . import audit, case_state, classification, notes_service, outbox, pii, routing, scoring, sentiment_service
from .auth import Principal
from .scope import case_in_scope, case_scope_sql, load_scoped_case, managed_unit_ids

CASE_SUMMARY_FIELDS = (
    "id",
    "version",
    "status",
    "close_reason",
    "dpd",
    "asset_tag",
    "default_flag",
    "default_rule_version_id",
    "track",
    "overdue_amount",
    "pending_amount",
    "opened_at",
    "paid_at",
    "closed_at",
    "reopened_at",
    "is_synthetic",
)


def _encode_cursor(score_val: int | None, dpd: int, overdue_amount: int, case_id: UUID) -> str:
    raw = json.dumps([score_val, dpd, overdue_amount, str(case_id)], separators=(",", ":")).encode("utf-8")
    return base64.urlsafe_b64encode(raw).decode("ascii").rstrip("=")


def _decode_cursor(cursor: str) -> tuple[int | None, int, int, UUID]:
    try:
        padded = cursor + "=" * (-len(cursor) % 4)
        data = json.loads(base64.urlsafe_b64decode(padded.encode("ascii")).decode("utf-8"))
        if not isinstance(data, list) or len(data) != 4:
            raise ValueError("invalid cursor shape")
        score_val, dpd, overdue_amount, case_id_str = data
        if (score_val is not None and type(score_val) is not int) or type(dpd) is not int or type(overdue_amount) is not int:
            raise ValueError("invalid cursor numbers")
        return score_val, dpd, overdue_amount, UUID(case_id_str)
    except Exception:
        raise field_error("cursor", "INVALID", "Use the next_cursor of the previous page.") from None


def _format_inr_label(paise: int) -> str:
    return f"₹{scoring.format_inr(paise)}"


def _caller_unit_kind(conn, p: Principal) -> str | None:
    if p.org_unit_id is None:
        return None
    unit = conn.execute("SELECT kind FROM org_unit WHERE id = %s", (p.org_unit_id,)).fetchone()
    return unit["kind"] if unit is not None else None


def _check_unit_filter(conn, p: Principal, unit_id: UUID | None, *, kind: str) -> None:
    if unit_id is None:
        return
    unit = conn.execute("SELECT lender_id FROM org_unit WHERE id = %s", (unit_id,)).fetchone()
    if unit is not None and unit["lender_id"] != p.lender_id:
        raise ApiError(403, "FORBIDDEN", f"You do not have access to this {kind}.")
    if p.org_unit_id is not None:
        allowed = p.org_unit_id == unit_id if kind == "region" else unit_id in managed_unit_ids(conn, p)
        if not allowed:
            raise ApiError(403, "FORBIDDEN", f"You do not have access to this {kind}.")


def list_cases(
    conn,
    p: Principal,
    *,
    status: str | None = None,
    track: str | None = None,
    band: str | None = None,
    asset_tag: str | None = None,
    default_flag: bool | None = None,
    branch_id: UUID | None = None,
    region_id: UUID | None = None,
    portfolio_id: UUID | None = None,
    agent_id: UUID | None = None,
    q: str | None = None,
    unmapped: bool = False,
    limit: int = 50,
    cursor: str | None = None,
    language: str = "en",
) -> dict:
    """Return ranked open cases in the caller's scope ordered by score, DPD, overdue DESC (O3, R02-BR7)."""
    _check_unit_filter(conn, p, branch_id, kind="branch")
    _check_unit_filter(conn, p, region_id, kind="region")
    unit_kind = _caller_unit_kind(conn, p)
    if unmapped and unit_kind != "REGION":
        raise ApiError(403, "FORBIDDEN", "Only regional managers can view unmapped cases.")

    # PAID and CLOSED cases never appear in the work queue (R02-BR7, R02-AC3).
    if status in ("PAID", "CLOSED") or agent_id is not None:
        return {"items": [], "next_cursor": None}

    scope_sql, params = case_scope_sql(conn, p)
    params.update(
        {
            "lender": p.lender_id,
            "status": status,
            "track": track,
            "band": band,
            "asset_tag": asset_tag,
            "default_flag": default_flag,
            "branch_id": branch_id,
            "region_id": region_id,
            "portfolio_id": portfolio_id,
            "q": f"%{q.strip()}%" if q and q.strip() else None,
            "unmapped": unmapped,
        }
    )

    cursor_clause = ""
    if cursor is not None:
        c_score, c_dpd, c_overdue, c_id = _decode_cursor(cursor)
        params.update({"c_score": c_score, "c_dpd": c_dpd, "c_overdue": c_overdue, "c_id": c_id})
        if c_score is None:
            cursor_clause = (
                " AND (c.latest_score_value IS NULL"
                " AND (c.dpd, c.overdue_amount, c.id) < (%(c_dpd)s, %(c_overdue)s, %(c_id)s::uuid))"
            )
        else:
            cursor_clause = (
                " AND (c.latest_score_value IS NULL"
                " OR (c.latest_score_value, c.dpd, c.overdue_amount, c.id)"
                " < (%(c_score)s, %(c_dpd)s, %(c_overdue)s, %(c_id)s::uuid))"
            )

    params["take"] = limit + 1
    name_rule = pii.how("name", p.rank)

    rows = conn.execute(
        f"""
        SELECT c.id, c.version, c.status, c.track, c.dpd, c.asset_tag, c.default_flag,
               c.overdue_amount, c.pending_amount, c.is_synthetic, c.branch_id,
               c.latest_score_value AS sort_score,
               b.name AS borrower_name, b.pincode, b.state, b.sentiment_band,
               l.loan_account_last4,
               pf.code AS portfolio_code,
               ou.name AS branch_name,
               s.id AS score_id, s.value AS score_value, s.band AS score_band,
               s.source AS score_source, s.reasons AS score_reasons,
               al.visitable_from, al.agent_id, au.name AS agent_name,
               (
                 SELECT ptp.due_date FROM promise_to_pay ptp
                 WHERE ptp.case_id = c.id AND ptp.lender_id = c.lender_id AND ptp.state = 'CREATED'
                 LIMIT 1
               ) AS open_promise_due
        FROM collection_case c
        JOIN borrower b ON b.id = c.borrower_id AND b.lender_id = c.lender_id
        JOIN loan_account l ON l.id = c.loan_account_id AND l.lender_id = c.lender_id
        JOIN portfolio pf ON pf.id = c.portfolio_id AND pf.lender_id = c.lender_id
        LEFT JOIN org_unit ou ON ou.id = c.branch_id AND ou.lender_id = c.lender_id
        LEFT JOIN score s ON s.id = c.latest_score_id AND s.lender_id = c.lender_id
        LEFT JOIN allocation al ON al.case_id = c.id AND al.lender_id = c.lender_id AND al.state = 'ACTIVE'
        LEFT JOIN app_user au ON au.id = al.agent_id
        WHERE c.lender_id = %(lender)s
          AND c.status IN ('OPEN', 'IN_PROGRESS', 'PTP', 'DISPUTED')
          AND {scope_sql}
          AND (%(status)s::text IS NULL OR c.status = %(status)s)
          AND (%(track)s::text IS NULL OR c.track = %(track)s)
          AND (%(band)s::text IS NULL OR s.band = %(band)s)
          AND (%(asset_tag)s::text IS NULL OR c.asset_tag = %(asset_tag)s)
          AND (%(default_flag)s::boolean IS NULL OR c.default_flag = %(default_flag)s)
          AND (%(branch_id)s::uuid IS NULL OR c.branch_id = %(branch_id)s)
          AND (%(region_id)s::uuid IS NULL OR ou.parent_id = %(region_id)s)
          AND (%(portfolio_id)s::uuid IS NULL OR c.portfolio_id = %(portfolio_id)s)
          AND (NOT %(unmapped)s OR c.branch_id IS NULL)
          AND (%(q)s::text IS NULL OR b.name ILIKE %(q)s OR l.loan_account_last4 ILIKE %(q)s)
          {cursor_clause}
        ORDER BY c.latest_score_value DESC NULLS LAST, c.dpd DESC, c.overdue_amount DESC, c.id DESC
        LIMIT %(take)s
        """,
        params,
    ).fetchall()

    page = rows[:limit]
    items = []
    for row in page:
        borrower_name = (
            row["borrower_name"]
            if name_rule == pii.FULL
            else pii.mask_name(row["borrower_name"])
            if name_rule == pii.INITIALS
            else None
        )
        reasons = row["score_reasons"] or []
        score_block = (
            {
                "value": row["score_value"],
                "band": row["score_band"],
                "source": row["score_source"],
                "first_reason": scoring.render_reason(reasons[0], language) if reasons else None,
            }
            if row["score_id"] is not None
            else None
        )
        items.append(
            {
                "id": row["id"],
                "version": row["version"],
                "status": row["status"],
                "track": row["track"],
                "borrower": {
                    "name": borrower_name,
                    "pincode": row["pincode"],
                    "state": row["state"],
                },
                "loan_account_last4": row["loan_account_last4"],
                "portfolio_code": row["portfolio_code"],
                "branch_id": row["branch_id"],
                "branch_name": row["branch_name"],
                "dpd": row["dpd"],
                "asset_tag": row["asset_tag"],
                "default_flag": row["default_flag"],
                "overdue_amount": row["overdue_amount"],
                "pending_amount": row["pending_amount"],
                "score": score_block,
                "agent": {"id": row["agent_id"], "name": row["agent_name"]} if row["agent_id"] else None,
                "visitable_from": row["visitable_from"].isoformat() if row["visitable_from"] else None,
                "open_promise_due": row["open_promise_due"].isoformat() if row["open_promise_due"] else None,
                "sentiment_band": None if p.role == "EXEC" else row["sentiment_band"],  # R19-BR5: aggregates only
                "is_synthetic": row["is_synthetic"],
            }
        )

    next_cursor = (
        _encode_cursor(
            page[-1]["sort_score"],
            page[-1]["dpd"],
            page[-1]["overdue_amount"],
            page[-1]["id"],
        )
        if len(rows) > limit
        else None
    )
    return {"items": items, "next_cursor": next_cursor}


def ensure_case_in_scope(conn, p: Principal, case_id: UUID) -> dict:
    """Validate case existence, lender, and org-unit scope for O4 and O10 (R17-BR3)."""
    return load_scoped_case(conn, p, case_id)


def prepare_case_event_stream(
    conn,
    p: Principal,
    *,
    case_id: UUID,
    last_event_id: str | None,
) -> tuple[UUID, UUID, int | None, str]:
    """Validate O10 scope and return stream parameters (lender_id, case_id, resume_seq, dsn)."""
    ensure_case_in_scope(conn, p, case_id)
    resume_seq = outbox.resolve_resume_seq(conn, lender_id=p.lender_id, case_id=case_id, last_event_id=last_event_id)
    return p.lender_id, case_id, resume_seq, db.listener_dsn(conn)


# The words for the status of a message (State Machines, Nudge).
_MESSAGE_WORDS = {
    "SCHEDULED": "waits to go", "DEFERRED": "waits for the contact window", "BLOCKED": "blocked",
    "CANCELLED": "cancelled", "SIMULATED": "simulated, not sent", "UNKNOWN": "no answer from the channel",
    "SENT": "sent", "DELIVERED": "delivered", "READ": "read", "FAILED": "failed",
}


# What the timeline shows for an event whose payload is a tombstone (R15-BR4).
_ERASED_EVENTS = {
    "CASE_STATUS_CHANGED": ("STATUS", "Status changed"),
    "CASE_REOPENED": ("STATUS", "Case reopened"),
    "CASE_AGED": ("STATUS", "DPD aged"),
    "CASE_DEFAULT_FLAG_CHANGED": ("STATUS", "Default flag changed"),
    "CASE_TRACK_CHANGED": ("TRACK", "Track changed"),
    "TRACK_OVERRIDE_SET": ("TRACK", "Track pinned"),
    "TRACK_OVERRIDE_CLEARED": ("TRACK", "Track override cleared"),
    "GUARD_DECISION": ("NUDGE", "Contact decision"),
}


def _build_timeline(conn, *, lender_id: UUID, case: dict, show_note_text: bool) -> list[dict]:
    """Assemble newest-first case timeline without exposing raw personal data (R05-BR4, R15-BR2)."""
    case_id = case["id"]
    items: list[dict] = []

    audit_rows = conn.execute(
        """
        SELECT e.seq, e.real_time, e.simulated_time, e.actor_role, e.action, e.result,
               e.rule_ids, e.reason, e.payload, u.name AS actor_name
        FROM audit_event e
        LEFT JOIN app_user u ON u.id = e.actor_id
        WHERE e.lender_id = %s
          AND e.entity = 'collection_case'
          AND e.entity_id = %s
          AND e.action IN (
            'CASE_STATUS_CHANGED', 'CASE_REOPENED', 'CASE_AGED',
            'CASE_DEFAULT_FLAG_CHANGED', 'CASE_TRACK_CHANGED',
            'TRACK_OVERRIDE_SET', 'TRACK_OVERRIDE_CLEARED', 'GUARD_DECISION'
          )
        ORDER BY e.seq DESC
        """,
        (lender_id, case_id),
    ).fetchall()

    message_status = {str(m["id"]): m["status"] for m in conn.execute(
        "SELECT id, status FROM contact_attempt WHERE case_id = %s AND kind = 'NUDGE'", (case_id,))}
    for row in audit_rows:
        at = row["simulated_time"] or row["real_time"]
        actor = row["actor_name"] or row["actor_role"]
        payload = row["payload"] or {}
        action = row["action"]
        if payload.get("tombstone"):  # the purge erased the details of this event (R16-BR2)
            kind, label = _ERASED_EVENTS[action]
            items.append({"kind": kind, "id": f"audit-{row['seq']}", "at": at, "actor": actor,
                          "summary": f"{label} · details erased", "rule_ids": row["rule_ids"], "flags": None,
                          "seq": row["seq"]})
            continue
        if action in ("CASE_STATUS_CHANGED", "CASE_REOPENED"):
            summary = f"Status {payload.get('from')} → {payload.get('to')} ({payload.get('cause')})"
            kind = "STATUS"
        elif action == "CASE_AGED":
            summary = (
                f"DPD aged {payload.get('from_dpd')} → {payload.get('to_dpd')}"
                f" · {payload.get('to_asset_tag')}"
            )
            kind = "STATUS"
        elif action == "CASE_TRACK_CHANGED":
            summary = f"Track {payload.get('from')} → {payload.get('to')} ({payload.get('cause')})"
            kind = "TRACK"
        elif action == "TRACK_OVERRIDE_SET":
            summary = f"Track pinned to {payload.get('to')} ({payload.get('reason_code')})"
            kind = "TRACK"
        elif action == "TRACK_OVERRIDE_CLEARED":
            summary = f"Track override cleared ({payload.get('track')})"
            kind = "TRACK"
        elif action == "GUARD_DECISION":
            if payload.get("channel") == "BRIDGE" or payload.get("kind") == "CALL":
                if row["result"] != "BLOCKED":
                    continue
                summary = "Bridged call: blocked"
                kind = "CALL"
            else:
                status = payload.get("status") or ("BLOCKED" if row["result"] == "BLOCKED" else "SIMULATED")
                if status == "SCHEDULED":  # the decision was "send it": show what happened after that
                    status = message_status.get(payload.get("contact_attempt_id"), status)
                summary = f"{payload.get('template_key')} by {payload.get('channel')}: {_MESSAGE_WORDS[status]}"
                kind = "NUDGE"
        else:
            state_word = "set" if payload.get("to") else "cleared"
            summary = f"Default flag {state_word} (rule v{payload.get('default_rule_version')})"
            kind = "STATUS"
        if row["reason"]:
            summary += f" · {row['reason']}"
        items.append(
            {
                "kind": kind,
                "id": f"audit-{row['seq']}",
                "at": at,
                "actor": actor,
                "summary": summary,
                "rule_ids": row["rule_ids"],
                "flags": None,
                "seq": row["seq"],
            }
        )

    for pay in conn.execute(
        """
        SELECT p.*, u.name AS decided_by_name
        FROM payment p
        LEFT JOIN app_user u ON u.id = p.decided_by
        WHERE p.case_id = %s AND p.lender_id = %s AND p.deleted_at IS NULL
        """,
        (case_id, lender_id),
    ).fetchall():
        at = pay["confirmed_at"] or pay["decided_at"] or pay["collected_at"] or pay["created_at"]
        actor = pay["decided_by_name"] or pay["source"]
        items.append(
            {
                "kind": "PAYMENT",
                "id": str(pay["id"]),
                "at": at,
                "actor": actor,
                "summary": f"Payment {_format_inr_label(pay['amount'])} · {pay['state']} ({pay['source']})",
                "rule_ids": None,
                "flags": [pay["sync_result"]] if pay["sync_result"] == "FLAGGED_VIOLATION" else None,
            }
        )

    for link in conn.execute(
        """
        SELECT l.*, u.name AS created_by_name FROM payment_link l LEFT JOIN app_user u ON u.id = l.created_by
        WHERE l.case_id = %s AND l.lender_id = %s
        """,
        (case_id, lender_id),
    ).fetchall():
        items.append(
            {
                "kind": "PAYMENT",
                "id": str(link["id"]),
                "at": link["created_at"],
                "actor": link["created_by_name"] or "System",
                "summary": f"Payment link {_format_inr_label(link['amount'])} · {link['status']} ({link['purpose']})",
                "rule_ids": None,
                "flags": None,
            }
        )

    for rec in conn.execute(
        """
        SELECT r.id, r.number, r.kind,
               CASE WHEN r.kind = 'FINAL' THEN y.confirmed_at ELSE y.collected_at END AS at
        FROM receipt r JOIN payment y ON y.id = r.payment_id
        WHERE y.case_id = %s AND r.lender_id = %s
        """,
        (case_id, lender_id),
    ).fetchall():
        items.append(
            {
                "kind": "PAYMENT",
                "id": str(rec["id"]),
                "at": rec["at"],
                "actor": "System",
                "summary": f"{rec['kind']} receipt {rec['number']}",
                "rule_ids": None,
                "flags": None,
            }
        )

    for ptp in conn.execute(
        """
        SELECT ptp.*, u.name AS created_by_name
        FROM promise_to_pay ptp
        LEFT JOIN app_user u ON u.id = ptp.created_by
        WHERE ptp.case_id = %s AND ptp.lender_id = %s AND ptp.deleted_at IS NULL
        """,
        (case_id, lender_id),
    ).fetchall():
        at = ptp["judged_at"] or ptp["created_at"]
        items.append(
            {
                "kind": "PROMISE",
                "id": str(ptp["id"]),
                "at": at,
                "actor": ptp["created_by_name"] or "System",
                "summary": f"Promise {_format_inr_label(ptp['amount'])} due {ptp['due_date']} · {ptp['state']}"
                + (" (replaced)" if ptp["replaced_by_id"] else ""),
                "rule_ids": None,
                "flags": None,
            }
        )

    for disp in conn.execute(
        """
        SELECT d.*, u.name AS raised_by_name
        FROM dispute d
        LEFT JOIN app_user u ON u.id = d.raised_by
        WHERE d.case_id = %s AND d.lender_id = %s AND d.deleted_at IS NULL
        """,
        (case_id, lender_id),
    ).fetchall():
        at = disp["resolved_at"] or disp["created_at"]
        items.append(
            {
                "kind": "DISPUTE",
                "id": str(disp["id"]),
                "at": at,
                "actor": disp["raised_by_name"] or "System",
                "summary": f"Dispute {disp['type']} · {disp['state']}",
                "rule_ids": None,
                "flags": None,
            }
        )

    for esc in conn.execute(
        """
        SELECT e.*, u.name AS owner_name
        FROM escalation e
        LEFT JOIN app_user u ON u.id = e.owner_user_id
        WHERE e.case_id = %s AND e.lender_id = %s
        """,
        (case_id, lender_id),
    ).fetchall():
        items.append(
            {
                "kind": "ESCALATION",
                "id": str(esc["id"]),
                "at": esc["created_at"],
                "actor": esc["owner_name"] or esc["level"],
                "summary": f"Escalation {esc['cause']} · {esc['state']}",
                "rule_ids": None,
                "flags": None,
            }
        )

    for out in conn.execute(
        """
        SELECT o.*, u.name AS agent_name
        FROM contact_outcome o
        LEFT JOIN app_user u ON u.id = o.agent_id
        WHERE o.case_id = %s AND o.lender_id = %s AND o.deleted_at IS NULL
        """,
        (case_id, lender_id),
    ).fetchall():
        at = out["gps_time"] or out["device_time"] or out["received_at"]
        summary = f"Outcome: {out['who_reached']}" + (f" · {out['result']}" if out["result"] else "")
        items.append(
            {
                "kind": "OUTCOME",
                "id": str(out["id"]),
                "at": at,
                "actor": out["agent_name"] or "Agent",
                "summary": summary,
                "rule_ids": None,
                "flags": None,
            }
        )

    for v in conn.execute(
        """
        SELECT v.*, u.name AS agent_name
        FROM visit v
        LEFT JOIN app_user u ON u.id = v.agent_id
        WHERE v.case_id = %s AND v.lender_id = %s AND v.deleted_at IS NULL
        """,
        (case_id, lender_id),
    ).fetchall():
        at = v["gps_time"] or v["device_time"] or v["received_at"]
        dist_part = f" · {v['distance_m'] / 1000.0:.1f} km from pin centre" if v["distance_m"] is not None else ""
        acc_part = f" ({round(float(v['accuracy_m']))} m)" if v["accuracy_m"] is not None else ""
        rev_part = f" · {v['review_state']}" if v["review_state"] in ("ACCEPTED", "QUERIED") else ""
        viol_part = " · FLAGGED_VIOLATION" if v["sync_result"] == "FLAGGED_VIOLATION" else ""
        items.append(
            {
                "kind": "VISIT",
                "id": str(v["id"]),
                "at": at,
                "actor": v["agent_name"] or "Agent",
                "summary": f"Visit · {v['fix_source']} · {v['accuracy_band']}{acc_part}{dist_part}{rev_part}{viol_part}",
                "rule_ids": v["rule_ids"] or None,
                "flags": v["flags"] or None,
            }
        )

    for call in conn.execute(
        """
        SELECT a.id, a.status, a.sent_at, a.created_at, a.call_duration_s, a.call_session_id,
               r.id AS recording_id, r.retain_until, r.state AS recording_state,
               u.name AS agent_name
        FROM contact_attempt a
        LEFT JOIN recording r ON r.contact_attempt_id = a.id AND r.lender_id = a.lender_id AND r.deleted_at IS NULL
        LEFT JOIN app_user u ON u.id = a.requested_by
        WHERE a.case_id = %s AND a.lender_id = %s AND a.kind = 'CALL' AND a.status IN ('STARTED', 'COMPLETED')
        """,
        (case_id, lender_id),
    ).fetchall():
        at = call["sent_at"] or call["created_at"]
        if call["recording_id"]:
            ret_str = call["retain_until"].astimezone(classification.IST).strftime("%d %b %Y")
            summary = f"Bridged call ({call['call_duration_s'] or 0}s) · recorded · retain until {ret_str}"
            if call["recording_state"] == "PURGED":
                summary = f"Bridged call ({call['call_duration_s'] or 0}s) · recording deleted, its period ended {ret_str}"
        else:
            summary = "Bridged call · started"
        items.append(
            {
                "kind": "CALL",
                "id": str(call["id"]),
                "at": at,
                "actor": call["agent_name"] or "Agent",
                "summary": summary,
                "rule_ids": ["CR-02"],
                "flags": None,
                "recording_id": str(call["recording_id"]) if call["recording_id"] else None,
                "retain_until": call["retain_until"],
                "call_duration_s": call["call_duration_s"],
                "recording_state": call["recording_state"],
            }
        )

    for mtg in conn.execute(
        """
        SELECT m.*, u.name AS agent_name
        FROM mfi_meeting m
        LEFT JOIN app_user u ON u.id = m.agent_id
        WHERE m.case_id = %s AND m.lender_id = %s AND m.deleted_at IS NULL
        """,
        (case_id, lender_id),
    ).fetchall():
        at = mtg["gps_time"] or mtg["device_time"] or mtg["created_at"]
        outcome_word = "Attended" if mtg["attended"] else "Missed"
        items.append(
            {
                "kind": "MFI_MEETING",
                "id": str(mtg["id"]),
                "at": at,
                "actor": mtg["agent_name"] or "Agent",
                "summary": f"MFI meeting ({mtg['meeting_date'].isoformat()}) · {outcome_word}",
                "rule_ids": ["R15-BR6"],
                "flags": None,
            }
        )

    items.extend(notes_service.timeline_items(conn, lender_id=lender_id, case_id=case_id, show_text=show_note_text))

    if case["opened_at"] is not None:
        items.append(
            {
                "kind": "STATUS",
                "id": f"opened-{case_id}",
                "at": case["opened_at"],
                "actor": "Import",
                "summary": "Case opened from lender intake",
                "rule_ids": None,
                "flags": None,
            }
        )

    items.sort(key=lambda item: item["at"] if isinstance(item["at"], datetime) else datetime.min, reverse=True)
    return items


def get_case_detail(conn, p: Principal, *, case_id: UUID, language: str = "en") -> dict:
    """Return full masked CaseDetail with CR-16 amounts, localized score reasons, and timeline (O4)."""
    case = ensure_case_in_scope(conn, p, case_id)
    lender_id = case["lender_id"]
    borrower = conn.execute(
        "SELECT * FROM borrower WHERE id = %s AND lender_id = %s",
        (case["borrower_id"], lender_id),
    ).fetchone()
    loan = conn.execute(
        "SELECT * FROM loan_account WHERE id = %s AND lender_id = %s",
        (case["loan_account_id"], lender_id),
    ).fetchone()
    portfolio = conn.execute(
        "SELECT id, code, name, product FROM portfolio WHERE id = %s AND lender_id = %s",
        (case["portfolio_id"], lender_id),
    ).fetchone()
    branch = (
        conn.execute(
            "SELECT id, name FROM org_unit WHERE id = %s AND lender_id = %s",
            (case["branch_id"], lender_id),
        ).fetchone()
        if case["branch_id"]
        else None
    )
    score_row = (
        conn.execute(
            """
            SELECT s.*, mv.version AS model_version
            FROM score s
            JOIN model_version mv ON mv.id = s.model_version_id AND mv.lender_id = s.lender_id
            WHERE s.id = %s AND s.lender_id = %s
            """,
            (case["latest_score_id"], lender_id),
        ).fetchone()
        if case["latest_score_id"]
        else None
    )
    pinned_by = (
        conn.execute("SELECT name FROM app_user WHERE id = %s", (case["track_pinned_by"],)).fetchone()
        if case["track_pinned_by"]
        else None
    )
    open_promise = conn.execute(
        "SELECT id, amount, due_date, deadline_at, state, borrower_words FROM promise_to_pay "
        "WHERE case_id = %s AND lender_id = %s AND state = 'CREATED' AND deleted_at IS NULL LIMIT 1",
        (case_id, lender_id),
    ).fetchone()
    open_disputes = conn.execute(
        "SELECT id, type, note, level, state, due_at, created_at FROM dispute "
        "WHERE case_id = %s AND lender_id = %s AND state = 'OPEN' AND deleted_at IS NULL ORDER BY created_at DESC",
        (case_id, lender_id),
    ).fetchall()
    open_escalations = conn.execute(
        "SELECT id, cause, level, next_action, due_at, state, created_at FROM escalation "
        "WHERE case_id = %s AND lender_id = %s AND state IN ('OPEN', 'ACTIONED') ORDER BY created_at DESC",
        (case_id, lender_id),
    ).fetchall()
    active_alloc = conn.execute(
        """
        SELECT a.id, a.agent_id, u.name AS agent_name, a.confirmed_at AS assigned_at, a.notice_channel,
               a.notice_sent_at, a.posted_on, a.visitable_from
        FROM allocation a
        JOIN app_user u ON u.id = a.agent_id AND u.lender_id = a.lender_id
        WHERE a.case_id = %s AND a.lender_id = %s AND a.state = 'ACTIVE'
        LIMIT 1
        """,
        (case_id, lender_id),
    ).fetchone()

    payment_link = conn.execute(
        "SELECT id, amount, short_url, purpose, status, expire_by FROM payment_link "
        "WHERE case_id = %s AND lender_id = %s AND status = 'CREATED'",
        (case_id, lender_id),
    ).fetchone()

    excess = conn.execute(
        "SELECT coalesce(sum(excess_amount), 0)::bigint AS paise FROM payment WHERE case_id = %s AND lender_id = %s"
        " AND deleted_at IS NULL",
        (case_id, lender_id),
    ).fetchone()["paise"]

    borrower_masked = pii.borrower_view(borrower, loan, p.rank)
    if p.role != "EXEC":  # R19-BR4: the band and its reasons on the case; the Executive sees aggregates only (R19-BR5)
        borrower_masked["sentiment_band"] = borrower["sentiment_band"]
        borrower_masked["sentiment_signals"] = sentiment_service.person_signals(conn, lender_id, borrower["id"])
    state_warning = (
        {
            "rule_id": "CR-18",
            "state": borrower["state"],
            "message": (
                "Tamil Nadu coercive-recovery overlay applies."
                " Keep all contact respectful and within permitted hours."
            ),
        }
        if (borrower["state"] or "").strip().lower() == "tamil nadu"
        else None
    )

    now = classification.effective_now(conn, lender_id)
    active_pin = case["track_pinned_until"] is not None and case["track_pinned_until"] > now
    return {
        "id": case["id"],
        "version": case["version"],
        "status": case["status"],
        "close_reason": case["close_reason"],
        "track": case["track"],
        "track_since": case["track_since"],
        "track_pinned_until": case["track_pinned_until"] if active_pin else None,
        "track_pin_reason": case["track_pin_reason"] if active_pin else None,
        "track_pin_text": case["track_pin_text"] if active_pin else None,
        "track_pinned_by": pinned_by["name"] if (active_pin and pinned_by) else None,
        "dpd": case["dpd"],
        "asset_tag": case["asset_tag"],
        "default_flag": case["default_flag"],
        "overdue_amount": case["overdue_amount"],
        "pending_amount": case["pending_amount"],
        "excess_amount": excess,  # paid above the overdue amount: for a refund in the lender's books (R21-BR5)
        "overdue_principal": loan["overdue_principal"],
        "overdue_interest": loan["overdue_interest"],
        "penal_charges": loan["penal_charges"],
        "penal_reason": loan["penal_reason"],
        "emi_amount": loan["emi_amount"],
        "outstanding_total": loan["outstanding_total"],
        "oldest_unpaid_due_date": loan["oldest_unpaid_due_date"].isoformat(),
        "missed_emis": loan["missed_emis"],
        "bounce_count": loan["bounce_count"],
        "as_of_date": loan["as_of_date"].isoformat(),
        "loan_account_last4": loan["loan_account_last4"],
        "portfolio": portfolio,
        "branch": branch,
        "borrower": borrower_masked,
        "preferred_language": borrower["preferred_language"],
        "score": (
            {
                "id": score_row["id"],
                "value": score_row["value"],
                "band": score_row["band"],
                "source": score_row["source"],
                "model_version_id": score_row["model_version_id"],
                "model_version": score_row["model_version"],
                "trigger": score_row["trigger"],
                "computed_at": score_row["computed_at"],
                "reasons": scoring.render_reasons(score_row["reasons"], language),
            }
            if score_row
            else None
        ),
        "allocation": active_alloc,
        "open_promise": (
            {
                "id": open_promise["id"],
                "amount": open_promise["amount"],
                "due_date": open_promise["due_date"].isoformat(),
                "deadline_at": open_promise["deadline_at"],
                "state": open_promise["state"],
                "borrower_words": open_promise["borrower_words"],
            }
            if open_promise
            else None
        ),
        "payment_link": payment_link if "O7" in p.permissions else None,  # short_url: own and managers (E15)
        "open_disputes": open_disputes,
        "open_escalations": open_escalations,
        "state_warning": state_warning,
        "opened_at": case["opened_at"],
        "paid_at": case["paid_at"],
        "closed_at": case["closed_at"],
        "reopened_at": case["reopened_at"],
        "is_synthetic": case["is_synthetic"],
        # Transcripts and typed notes are hidden from the Executive (R16-BR1).
        "timeline": _build_timeline(conn, lender_id=lender_id, case=case, show_note_text=p.role != "EXEC"),
    }


def record_refused_unmask(
    conn,
    p: Principal,
    case_id: UUID,
    cause: str,
    field: str | None = None,
) -> ApiError:
    """Write the audit event of a refused unmask attempt, commit it, and return the 403 to raise."""
    if p.lender_id:
        audit.record(
            conn,
            lender_id=p.lender_id,
            actor_id=p.user_id,
            actor_role=p.role,
            action="PII_UNMASK_REFUSED",
            entity="collection_case",
            entity_id=case_id,
            result="REJECTED",
            payload={"case_id": case_id, "field": field, "cause": cause},
            org_unit_id=p.org_unit_id,
        )
        conn.commit()  # keep the event: the 403 rolls back the rest of the request
    return ApiError(403, "FORBIDDEN", "You do not have access to this.")


def unmask_case_field(
    conn,
    p: Principal,
    *,
    case_id: UUID,
    field: str,
    reason: str,
) -> dict:
    case = conn.execute("SELECT * FROM collection_case WHERE id = %s", (case_id,)).fetchone()
    if case is None:
        raise ApiError(404, "NOT_FOUND", "No such case.")
    if case["lender_id"] != p.lender_id or not case_in_scope(conn, p, case["branch_id"]):
        raise record_refused_unmask(conn, p, case_id, "OUT_OF_SCOPE", field)
    borrower = conn.execute("SELECT * FROM borrower WHERE id = %s", (case["borrower_id"],)).fetchone()
    loan = conn.execute("SELECT * FROM loan_account WHERE id = %s", (case["loan_account_id"],)).fetchone()
    value = pii.unmask(borrower, loan, field)
    audit.record(
        conn,
        lender_id=p.lender_id,
        actor_id=p.user_id,
        actor_role=p.role,
        action="PII_UNMASKED",
        entity="collection_case",
        entity_id=case_id,
        reason=reason,
        payload={"case_id": case_id, "borrower_id": borrower["id"], "field": field},
        org_unit_id=case["branch_id"],
    )
    return {"field": field, "value": value}


def close_case(
    conn,
    p: Principal,
    *,
    case_id: UUID,
    version: int,
    close_reason: str,
    reason: str,
) -> dict:
    """Close an in-scope case as SETTLED or WRITTEN_OFF via the Case State Machine (O51, R21-BR2 C13)."""
    case = conn.execute(
        "SELECT * FROM collection_case WHERE id = %s AND lender_id = %s FOR UPDATE",
        (case_id, p.lender_id),
    ).fetchone()
    if case is None:
        raise ApiError(404, "NOT_FOUND", "No such case.")
    if not case_in_scope(conn, p, case["branch_id"]):
        raise ApiError(403, "FORBIDDEN", "You do not have access to this.")
    updated = case_state.transition_case(
        conn,
        lender_id=p.lender_id,
        case_id=case_id,
        to_status="CLOSED",
        cause=close_reason,
        actor_id=p.user_id,
        actor_role=p.role,
        expected_version=version,
        reason=reason,
        verified_permission="O51",
    )
    return {field: updated[field] for field in CASE_SUMMARY_FIELDS}


def override_case_track(
    conn,
    p: Principal,
    *,
    case_id: UUID,
    version: int,
    track: str,
    reason_code: str,
    reason_text: str | None = None,
    language: str = "en",
) -> dict:
    """Override a case's track for 30 days and return full CaseDetail (O5, R03-BR4)."""
    routing.override_track(
        conn,
        p,
        case_id=case_id,
        expected_version=version,
        track=track,
        reason_code=reason_code,
        reason_text=reason_text,
    )
    return get_case_detail(conn, p, case_id=case_id, language=language)


def clear_case_track_override(
    conn,
    p: Principal,
    *,
    case_id: UUID,
    version: int,
    language: str = "en",
) -> dict:
    """Clear a case's track pin, resume auto-moves, and return full CaseDetail (O50, R03-BR4)."""
    routing.clear_track_override(conn, p, case_id=case_id, expected_version=version)
    return get_case_detail(conn, p, case_id=case_id, language=language)
