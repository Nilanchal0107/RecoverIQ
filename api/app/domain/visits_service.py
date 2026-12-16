"""Visit review queue and L2 review actions (O69, O70; W09, R06-BR9, Data Model E12)."""

import base64
from datetime import UTC, date, datetime, time, timedelta
import json
from uuid import UUID

from ..core.errors import ApiError, field_error
from . import audit, outbox, pii
from .auth import Principal
from .classification import IST
from .scope import case_in_scope, case_scope_sql


def _encode_cursor(received_at: datetime, visit_id: UUID) -> str:
    raw = json.dumps([received_at.astimezone(UTC).isoformat(), str(visit_id)], separators=(",", ":")).encode("utf-8")
    return base64.urlsafe_b64encode(raw).decode("ascii").rstrip("=")


def _decode_cursor(cursor: str) -> tuple[datetime, UUID]:
    try:
        padded = cursor + "=" * (-len(cursor) % 4)
        at_str, id_str = json.loads(base64.urlsafe_b64decode(padded.encode("ascii")).decode("utf-8"))
        return datetime.fromisoformat(at_str), UUID(id_str)
    except Exception:
        raise field_error("cursor", "INVALID", "Use the next_cursor of the previous page.") from None


def _parse_bound(raw: datetime | date | None, *, upper: bool) -> datetime | None:
    if raw is None:
        return None
    if isinstance(raw, datetime):
        return raw if raw.tzinfo is not None else raw.replace(tzinfo=IST)
    day = raw + timedelta(days=1) if upper else raw
    return datetime.combine(day, time.min, IST)


def _format_visit(row: dict, rank: int | None) -> dict:
    borrower_dict = {
        "id": row["borrower_id"],
        "lender_id": row["lender_id"],
        "name": row["borrower_name"],
        "phone_enc": row["phone_enc"],
        "phone_key_id": row["phone_key_id"],
        "email_enc": row["email_enc"],
        "email_key_id": row["email_key_id"],
        "address_enc": row["address_enc"],
        "address_key_id": row["address_key_id"],
        "pincode": row["pincode"],
        "city": row["city"],
        "state": row["state"],
        "preferred_language": row["preferred_language"],
    }
    b_view = pii.borrower_view(borrower_dict, None, rank)
    captured = row["gps_time"] or row["device_time"]
    sync_delay_s = max(0, int(round((row["received_at"] - captured).total_seconds()))) if captured else 0
    centroid = (
        {"lat": float(row["pin_lat"]), "lng": float(row["pin_lng"])}
        if row["pin_lat"] is not None and row["pin_lng"] is not None
        else None
    )
    outcome = (
        {"who_reached": row["outcome_who_reached"], "result": row["outcome_result"]}
        if row["outcome_who_reached"] is not None
        else None
    )
    return {
        "id": row["id"],
        "case_id": row["case_id"],
        "branch_id": row["branch_id"],
        "loan_account_last4": row["loan_account_last4"],
        "borrower": {
            "name": b_view["name"],
            "pincode": b_view["pincode"],
            "city": b_view["city"],
            "state": b_view["state"],
            "address": b_view["address"],
        },
        "agent": {"id": row["agent_id"], "name": row["agent_name"]},
        "lat": float(row["lat"]) if row["lat"] is not None else None,
        "lng": float(row["lng"]) if row["lng"] is not None else None,
        "centroid": centroid,
        "accuracy_m": float(row["accuracy_m"]) if row["accuracy_m"] is not None else None,
        "accuracy_band": row["accuracy_band"],
        "fix_source": row["fix_source"],
        "mocked": row["mocked"],
        "distance_m": row["distance_m"],
        "flags": row["flags"],
        "gps_time": row["gps_time"],
        "device_time": row["device_time"],
        "received_at": row["received_at"],
        "sync_delay_s": sync_delay_s,
        "sync_result": row["sync_result"],
        "rule_ids": row["rule_ids"],
        "review_state": row["review_state"],
        "reviewed_by": row["reviewed_by"],
        "reviewed_by_name": row["reviewed_by_name"],
        "reviewed_at": row["reviewed_at"],
        "review_note": row["review_note"],
        "outcome": outcome,
    }


_VISIT_SELECT = """
    SELECT v.*, c.branch_id, c.version AS case_version, l.loan_account_last4,
           b.id AS borrower_id, b.name AS borrower_name, b.phone_enc, b.phone_key_id,
           b.email_enc, b.email_key_id, b.address_enc, b.address_key_id,
           b.pincode, b.city, b.state, b.preferred_language,
           ag.name AS agent_name, rev.name AS reviewed_by_name,
           ST_Y(pc.centroid::geometry)::float AS pin_lat,
           ST_X(pc.centroid::geometry)::float AS pin_lng,
           o.who_reached AS outcome_who_reached, o.result AS outcome_result
    FROM visit v
    JOIN collection_case c ON c.id = v.case_id AND c.lender_id = v.lender_id
    JOIN loan_account l ON l.id = c.loan_account_id AND l.lender_id = c.lender_id
    JOIN borrower b ON b.id = c.borrower_id AND b.lender_id = c.lender_id
    LEFT JOIN pincode pc ON pc.pincode = b.pincode
    JOIN app_user ag ON ag.id = v.agent_id AND ag.lender_id = v.lender_id
    LEFT JOIN app_user rev ON rev.id = v.reviewed_by
    LEFT JOIN LATERAL (
        SELECT who_reached, result FROM contact_outcome
        WHERE visit_id = v.id AND lender_id = v.lender_id AND deleted_at IS NULL
        ORDER BY received_at DESC LIMIT 1
    ) o ON true
"""


def list_visits(
    conn,
    p: Principal,
    *,
    review_state: str = "FLAGGED",
    agent_id: UUID | None = None,
    from_dt: datetime | date | None = None,
    to_dt: datetime | date | None = None,
    limit: int = 50,
    cursor: str | None = None,
) -> dict:
    """List in-scope visits for W09 review queue (O69, R06-BR9)."""
    scope_sql, scope_params = case_scope_sql(conn, p)
    cursor_clause = ""
    params: dict = {
        "lender": p.lender_id,
        "review_state": None if review_state == "ALL" else review_state,
        "agent_id": agent_id,
        "from_ts": _parse_bound(from_dt, upper=False),
        "to_ts": _parse_bound(to_dt, upper=True),
        "take": limit + 1,
        **scope_params,
    }
    if cursor is not None:
        c_at, c_id = _decode_cursor(cursor)
        params["c_at"], params["c_id"] = c_at, c_id
        cursor_clause = "AND (v.received_at, v.id) < (%(c_at)s, %(c_id)s)"

    rows = conn.execute(
        f"""
        {_VISIT_SELECT}
        WHERE v.lender_id = %(lender)s
          AND v.deleted_at IS NULL
          AND {scope_sql}
          AND (%(review_state)s::text IS NULL OR v.review_state = %(review_state)s)
          AND (%(agent_id)s::uuid IS NULL OR v.agent_id = %(agent_id)s)
          AND (%(from_ts)s::timestamptz IS NULL OR v.received_at >= %(from_ts)s)
          AND (%(to_ts)s::timestamptz IS NULL OR v.received_at < %(to_ts)s)
          {cursor_clause}
        ORDER BY v.received_at DESC, v.id DESC
        LIMIT %(take)s
        """,
        params,
    ).fetchall()

    page = rows[:limit]
    items = [_format_visit(r, p.rank) for r in page]
    next_cursor = _encode_cursor(page[-1]["received_at"], page[-1]["id"]) if len(rows) > limit else None
    return {"items": items, "next_cursor": next_cursor}


def review_visit(
    conn,
    p: Principal,
    *,
    visit_id: UUID,
    result: str,
    note: str,
) -> dict:
    """Mark a FLAGGED visit ACCEPTED or QUERIED with a note (O70, R06-BR9)."""
    row = conn.execute(
        """SELECT v.*, c.branch_id, c.version AS case_version
           FROM visit v
           JOIN collection_case c ON c.id = v.case_id AND c.lender_id = v.lender_id
           WHERE v.id = %s AND v.deleted_at IS NULL
           FOR UPDATE OF v""",
        (visit_id,),
    ).fetchone()
    if row is None or row["lender_id"] != p.lender_id:
        raise ApiError(404, "NOT_FOUND", "No such visit.")
    if not case_in_scope(conn, p, row["branch_id"]):
        raise ApiError(403, "FORBIDDEN", "You do not have access to this visit.")
    if row["review_state"] != "FLAGGED":
        raise ApiError(409, "ALREADY_DONE", "This visit is not awaiting review.")

    conn.execute(
        """UPDATE visit
           SET review_state = %s, reviewed_by = %s, reviewed_at = now(), review_note = %s
           WHERE id = %s AND lender_id = %s""",
        (result, p.user_id, note, visit_id, p.lender_id),
    )
    seq = audit.record(
        conn,
        lender_id=p.lender_id,
        actor_id=p.user_id,
        actor_role=p.role,
        action="VISIT_REVIEWED",
        entity="visit",
        entity_id=visit_id,
        reason=note,
        payload={"case_id": row["case_id"], "result": result, "flags": row["flags"]},
        org_unit_id=row["branch_id"],
    )
    outbox.emit(
        conn,
        lender_id=p.lender_id,
        event_type="visit.reviewed",
        entity="visit",
        entity_id=visit_id,
        case_id=row["case_id"],
        case_version=row["case_version"],
        actor_id=p.user_id,
        actor_role=p.role,
        audit_seq=seq,
        payload={"result": result, "note": note},
    )
    refreshed = conn.execute(
        f"{_VISIT_SELECT} WHERE v.id = %s AND v.lender_id = %s",
        (visit_id, p.lender_id),
    ).fetchone()
    return _format_visit(refreshed, p.rank)
