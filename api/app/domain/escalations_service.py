"""Escalations: open, list, act, close and move up (E20; R11-BR5, R11-BR6; O14, O15, O72; W07)."""

from datetime import timedelta
from uuid import UUID

from ..core.errors import ApiError
from . import audit, classification, outbox, worklist_query
from .auth import Principal
from .scope import case_in_scope

SYSTEM_ACTOR_ID = classification.SYSTEM_ACTOR_ID
ACT_WITHIN = timedelta(days=3)  # R11-BR6

_SELECT = """
    SELECT e.*, c.status AS case_status, c.version AS case_version, c.branch_id, c.overdue_amount, c.dpd,
           l.loan_account_last4, b.name AS borrower_name, u.name AS owner_name
    FROM escalation e
    JOIN collection_case c ON c.id = e.case_id AND c.lender_id = e.lender_id
    JOIN loan_account l ON l.id = c.loan_account_id
    JOIN borrower b ON b.id = c.borrower_id
    JOIN app_user u ON u.id = e.owner_user_id
"""


def _view(row: dict, now, rank: int | None) -> dict:
    return {
        **worklist_query.case_fields(row, rank),
        "id": row["id"],
        "cause": row["cause"],
        "level": row["level"],
        "owner": {"id": row["owner_user_id"], "name": row["owner_name"]},
        "next_action": row["next_action"],
        "state": row["state"],
        "due_at": row["due_at"],
        "created_at": row["created_at"],
        "overdue": row["state"] == "OPEN" and row["due_at"] < now,
    }


def _record(conn, esc: dict, *, action: str, event_type: str, payload: dict, actor_id=SYSTEM_ACTOR_ID,
            actor_role="SYSTEM", reason: str | None = None, rule_ids: list[str] | None = None) -> None:
    case = conn.execute("SELECT branch_id, version FROM collection_case WHERE id = %s", (esc["case_id"],)).fetchone()
    seq = audit.record(
        conn, lender_id=esc["lender_id"], actor_id=actor_id, actor_role=actor_role, action=action,
        entity="escalation", entity_id=esc["id"], reason=reason, rule_ids=rule_ids, org_unit_id=case["branch_id"],
        payload={"case_id": esc["case_id"], "cause": esc["cause"], **payload},
    )
    outbox.emit(
        conn, lender_id=esc["lender_id"], event_type=event_type, entity="escalation", entity_id=esc["id"],
        case_id=esc["case_id"], case_version=case["version"], actor_id=actor_id, actor_role=actor_role,
        audit_seq=seq, payload={"cause": esc["cause"], **payload},
    )


def open_escalation(conn, *, case: dict, cause: str, next_action: str, source_entity: str, source_id: UUID,
                    reuse: tuple[str, ...] = (), level: str = "L2") -> dict | None:
    """Open an escalation for a manager of the case, due in 3 days (R11-BR5, R11-BR6). A rejected deposit starts at L1.

    `reuse` gives the states in which an escalation of the same cause is used again, so that W07 does not show the
    same problem two times. The result is None if the lender has no active manager."""
    from . import case_state  # local: case_state imports this module

    if reuse:
        existing = conn.execute(
            "SELECT * FROM escalation WHERE case_id = %s AND lender_id = %s AND cause = %s AND state = ANY(%s) LIMIT 1",
            (case["id"], case["lender_id"], cause, list(reuse)),
        ).fetchone()
        if existing is not None:
            return existing
    owner, level = case_state.manager_for(
        conn, lender_id=case["lender_id"], branch_id=case["branch_id"], level=level)
    if owner is None:
        return None
    now = classification.effective_now(conn, case["lender_id"])
    esc = conn.execute(
        """INSERT INTO escalation (lender_id, case_id, cause, source_entity, source_id, owner_user_id, level,
               next_action, due_at, state, created_at)
           VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, 'OPEN', %s) RETURNING *""",
        (case["lender_id"], case["id"], cause, source_entity, source_id, owner, level, next_action,
         now + ACT_WITHIN, now),
    ).fetchone()
    _record(conn, esc, action="ESCALATION_OPENED", event_type="escalation.opened", payload={
        "level": level, "owner_user_id": owner, "due_at": esc["due_at"].isoformat(),
        "source_entity": source_entity, "source_id": source_id})
    return esc


def close_for_case(conn, *, lender_id: UUID, case_id: UUID) -> None:
    """Close the escalations of a case that is PAID or CLOSED (R11 §4)."""
    for esc in conn.execute(
        "UPDATE escalation SET state = 'CLOSED' WHERE case_id = %s AND lender_id = %s AND state IN ('OPEN', 'ACTIONED')"
        " RETURNING *",
        (case_id, lender_id),
    ).fetchall():
        _record(conn, esc, action="ESCALATION_CLOSED", event_type="escalation.closed", payload={"closed_by": "SYSTEM"})


def move_up(conn, lender_id: UUID, escalation_id: UUID) -> None:
    """Give an escalation that L2 did not act on in 3 days to the L1 manager (R11-BR6). L1 is the last level."""
    from . import case_state

    now = classification.effective_now(conn, lender_id)
    ref = conn.execute("SELECT case_id FROM escalation WHERE id = %s", (escalation_id,)).fetchone()
    case = conn.execute("SELECT branch_id FROM collection_case WHERE id = %s FOR UPDATE", (ref["case_id"],)).fetchone()
    esc = conn.execute(
        "SELECT * FROM escalation WHERE id = %s AND state = 'OPEN' AND level = 'L2' AND due_at < %s FOR UPDATE",
        (escalation_id, now),
    ).fetchone()
    if esc is None:
        return
    owner, level = case_state.manager_for(conn, lender_id=lender_id, branch_id=case["branch_id"], level="L1")
    if owner is None:
        return
    due = now + ACT_WITHIN
    conn.execute("UPDATE escalation SET owner_user_id = %s, level = %s, due_at = %s WHERE id = %s",
                 (owner, level, due, escalation_id))
    _record(conn, esc, action="ESCALATION_MOVED_UP", event_type="escalation.moved_up", rule_ids=["R11-BR6"], payload={
        "level": level, "from_owner_user_id": esc["owner_user_id"], "owner_user_id": owner, "due_at": due.isoformat()})


def list_escalations(conn, p: Principal, *, state: str | None, mine: bool, cause: str | None, case_id: UUID | None,
                     limit: int, cursor: str | None) -> dict:
    """O14: the escalations in scope. The open ones are first, with the oldest due time at the top."""
    return worklist_query.page(
        conn, p, select=_SELECT, alias="e", view=_view, limit=limit, cursor=cursor, state=state, mine=mine,
        extra="(%(cause)s::text IS NULL OR e.cause = %(cause)s) AND (%(case)s::uuid IS NULL OR e.case_id = %(case)s)",
        params={"cause": cause, "case": case_id},
    )


def _load_own(conn, p: Principal, escalation_id: UUID) -> dict:
    # The case lock comes first, as in all the other writers.
    ref = conn.execute("SELECT case_id, lender_id FROM escalation WHERE id = %s", (escalation_id,)).fetchone()
    if ref is None or ref["lender_id"] != p.lender_id:
        raise ApiError(404, "NOT_FOUND", "No such escalation.")
    case = conn.execute("SELECT branch_id FROM collection_case WHERE id = %s FOR UPDATE", (ref["case_id"],)).fetchone()
    if not case_in_scope(conn, p, case["branch_id"]):
        raise ApiError(403, "FORBIDDEN", "You do not have access to this escalation.")
    esc = conn.execute("SELECT * FROM escalation WHERE id = %s FOR UPDATE", (escalation_id,)).fetchone()
    if esc["owner_user_id"] != p.user_id:
        raise ApiError(403, "NOT_OWNER", "Only the owner can act on this escalation.")
    return esc


def _one(conn, p: Principal, escalation_id: UUID) -> dict:
    row = conn.execute(f"{_SELECT} WHERE e.id = %s", (escalation_id,)).fetchone()
    return _view(row, classification.effective_now(conn, p.lender_id), p.rank)


def act(conn, p: Principal, *, escalation_id: UUID, next_action: str) -> dict:
    """O15: the owner records the next action. The escalation then stops ageing (R11-BR6)."""
    esc = _load_own(conn, p, escalation_id)
    if esc["state"] != "OPEN":
        raise ApiError(409, "ALREADY_DONE", "The next action is already recorded, or the escalation is closed.")
    conn.execute("UPDATE escalation SET state = 'ACTIONED', next_action = %s WHERE id = %s", (next_action, escalation_id))
    # The text of the owner stays in the table. The event says only that it is there (R15-BR2).
    _record(conn, esc, action="ESCALATION_ACTIONED", event_type="escalation.actioned", actor_id=p.user_id,
            actor_role=p.role, payload={"level": esc["level"]})
    return _one(conn, p, escalation_id)


def _cause_remains(conn, esc: dict) -> str | None:
    """Say why the escalation cannot close yet, or None (R11 §4; Decision Log 2026-12-16).

    LATE_VIOLATION and DEPOSIT_REJECTED have nothing that the server can check, so the owner decides."""
    cause = esc["cause"]
    if cause in ("PTP_BROKEN_REPEAT", "TASK_OVERDUE"):
        # `seq` gives the true sequence of the events, also when the demo clock moves.
        later = conn.execute(
            """SELECT 1 FROM event_outbox
               WHERE case_id = %(case)s AND type IN ('outcome.logged', 'promise.created', 'dispute.opened')
                 AND seq > coalesce((SELECT max(seq) FROM event_outbox
                                     WHERE entity_id = %(id)s AND type = 'escalation.opened'), 0) LIMIT 1""",
            {"case": esc["case_id"], "id": esc["id"]},
        ).fetchone()
        return None if later else "There is no contact outcome, promise or dispute on the case after this escalation."
    if cause == "FLAGGED_VISIT":
        waiting = conn.execute("SELECT 1 FROM visit WHERE id = %s AND review_state = 'FLAGGED'", (esc["source_id"],)).fetchone()
        return "Review the flagged visit first." if waiting else None
    if cause == "DEPOSIT_OVERDUE":
        waiting = conn.execute("SELECT 1 FROM payment WHERE id = %s AND state = 'PROVISIONAL'", (esc["source_id"],)).fetchone()
        return "Confirm or reject the cash deposit first." if waiting else None
    if cause == "CURE_HELD":
        held = conn.execute(
            """SELECT 1 FROM payment WHERE case_id = %(case)s AND source = 'CASH' AND state = 'PROVISIONAL'
               UNION ALL SELECT 1 FROM dispute WHERE case_id = %(case)s AND state = 'OPEN' LIMIT 1""",
            {"case": esc["case_id"]},
        ).fetchone()
        return "Pending cash or an open dispute still holds the cure." if held else None
    return None


def close(conn, p: Principal, *, escalation_id: UUID, note: str | None) -> dict:
    """O72: the owner closes an escalation that has a next action and whose cause is gone (R11 §4)."""
    esc = _load_own(conn, p, escalation_id)
    if esc["state"] == "CLOSED":
        raise ApiError(409, "ALREADY_DONE", "This escalation is already closed.")
    if esc["state"] == "OPEN":
        raise ApiError(422, "RULE_BLOCKED", "Record the next action first.", rule_ids=["R11-BR6"])
    remains = _cause_remains(conn, esc)
    if remains:
        raise ApiError(422, "RULE_BLOCKED", remains, rule_ids=["R11-BR6"])
    conn.execute("UPDATE escalation SET state = 'CLOSED' WHERE id = %s", (escalation_id,))
    _record(conn, esc, action="ESCALATION_CLOSED", event_type="escalation.closed", actor_id=p.user_id,
            actor_role=p.role, reason=note, payload={"closed_by": p.role})
    return _one(conn, p, escalation_id)
