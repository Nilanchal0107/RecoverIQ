"""Disputes: raise, list, resolve and move up (E19; R11-BR7, R11-BR8; O54, O71, O16; W04, W07)."""

from datetime import timedelta
from uuid import UUID, uuid4

from ..core.errors import ApiError, field_error
from . import audit, case_state, classification, outbox, settings_service, worklist_query
from .auth import Principal
from .scope import case_in_scope, load_scoped_case

SYSTEM_ACTOR_ID = classification.SYSTEM_ACTOR_ID
RESOLVE_WITHIN = timedelta(days=7)  # R11-BR8

_SELECT = """
    SELECT d.*, c.status AS case_status, c.version AS case_version, c.branch_id, c.overdue_amount, c.dpd,
           l.loan_account_last4, b.name AS borrower_name, o.name AS owner_name, r.name AS raised_by_name
    FROM dispute d
    JOIN collection_case c ON c.id = d.case_id AND c.lender_id = d.lender_id
    JOIN loan_account l ON l.id = c.loan_account_id
    JOIN borrower b ON b.id = c.borrower_id
    JOIN app_user o ON o.id = d.owner_user_id
    JOIN app_user r ON r.id = d.raised_by
    WHERE d.deleted_at IS NULL
"""


def _view(row: dict, now, rank: int | None) -> dict:
    return {
        **worklist_query.case_fields(row, rank),
        "id": row["id"],
        "type": row["type"],
        "note": row["note"],
        "raised_by": {"id": row["raised_by"], "name": row["raised_by_name"]},
        "owner": {"id": row["owner_user_id"], "name": row["owner_name"]},
        "level": row["level"],
        "state": row["state"],
        "due_at": row["due_at"],
        "created_at": row["created_at"],
        "resolution_note": row["resolution_note"],
        "resolved_at": row["resolved_at"],
        "overdue": row["state"] == "OPEN" and row["due_at"] < now,
    }


def _one(conn, dispute_id: UUID, lender_id: UUID, rank: int | None) -> dict:
    row = conn.execute(f"{_SELECT} AND d.id = %s", (dispute_id,)).fetchone()
    return _view(row, classification.effective_now(conn, lender_id), rank)


def _record(conn, dispute: dict, case: dict, *, action: str, event_type: str, payload: dict, actor_id=SYSTEM_ACTOR_ID,
            actor_role="SYSTEM", rule_ids: list[str] | None = None) -> None:
    # The notes are free text, so they stay in the table and do not go into an event (R15-BR2, R16-BR2).
    seq = audit.record(
        conn, lender_id=dispute["lender_id"], actor_id=actor_id, actor_role=actor_role, action=action, entity="dispute",
        entity_id=dispute["id"], org_unit_id=case["branch_id"], rule_ids=rule_ids,
        payload={"case_id": case["id"], "type": dispute["type"], **payload})
    outbox.emit(
        conn, lender_id=dispute["lender_id"], event_type=event_type, entity="dispute", entity_id=dispute["id"],
        case_id=case["id"], case_version=case["version"], actor_id=actor_id, actor_role=actor_role, audit_seq=seq,
        payload={"type": dispute["type"], **payload})


def _legal_hold(conn, case: dict, held: bool, *, actor_id: UUID, actor_role: str) -> None:
    """An open dispute stops every deletion of the data of the case, also on a paid case (R16-BR2)."""
    if case["legal_hold"] == held:
        return
    updated = conn.execute("UPDATE collection_case SET legal_hold = %s, version = version + 1 WHERE id = %s"
                           " RETURNING version", (held, case["id"])).fetchone()
    # The call recordings of the case follow the hold (State Machines, Recording). A purged recording stays purged.
    conn.execute(
        """UPDATE recording r SET state = %s FROM contact_attempt a
           WHERE a.id = r.contact_attempt_id AND a.case_id = %s AND r.state = %s""",
        ("HELD" if held else "KEPT", case["id"], "KEPT" if held else "HELD"))
    outbox.emit(
        conn, lender_id=case["lender_id"], event_type="legal_hold.changed", entity="collection_case",
        entity_id=case["id"], case_id=case["id"], case_version=updated["version"], actor_id=actor_id,
        actor_role=actor_role, payload={"legal_hold": held})


def record(conn, *, lender_id: UUID, case_id: UUID, actor_id: UUID, actor_role: str, kind: str, note: str | None,
           dispute_id: UUID | None = None, expected_version: int | None = None) -> UUID:
    """Open a dispute. The lender setting gives the level of its owner, and the case becomes DISPUTED (C7)."""
    note = (note or "").strip() or None
    if kind == "OTHER" and note is None:
        raise field_error("note", "REQUIRED", "A note is required for OTHER (R11-BR8).")
    case = conn.execute("SELECT * FROM collection_case WHERE id = %s AND lender_id = %s FOR UPDATE",
                        (case_id, lender_id)).fetchone()
    if expected_version is not None:
        case_state.check_editable(case, expected_version)
    level = settings_service.dispute_owners(conn, lender_id)[kind]
    owner, level = case_state.manager_for(conn, lender_id=lender_id, branch_id=case["branch_id"], level=level)
    if owner is None:
        raise ApiError(422, "RULE_BLOCKED", "No active manager can own this dispute (R11-BR8).", rule_ids=["R11-BR8"])
    now = classification.effective_now(conn, lender_id)
    dispute = conn.execute(
        """INSERT INTO dispute (id, lender_id, case_id, type, note, raised_by, owner_user_id, level, state, due_at,
               created_at)
           VALUES (%s, %s, %s, %s, %s, %s, %s, %s, 'OPEN', %s, %s) RETURNING *""",
        (dispute_id or uuid4(), lender_id, case_id, kind, note, actor_id, owner, level, now + RESOLVE_WITHIN, now),
    ).fetchone()
    _record(conn, dispute, case, action="DISPUTE_OPENED", event_type="dispute.opened", actor_id=actor_id,
            actor_role=actor_role, payload={"level": level, "owner_user_id": owner})
    _legal_hold(conn, case, True, actor_id=actor_id, actor_role=actor_role)
    # On a case that is paid, closed or already disputed, the status stays (R21-BR11).
    if case["status"] in case_state.CAUSE_RULES["DISPUTE_RAISED"].from_statuses:
        case_state.transition_case(conn, lender_id=lender_id, case_id=case_id, to_status="DISPUTED",
                                   cause="DISPUTE_RAISED", actor_id=actor_id, actor_role=actor_role)
    else:
        conn.execute("UPDATE collection_case SET version = version + 1 WHERE id = %s", (case_id,))
    return dispute["id"]


def create(conn, p: Principal, *, case_id: UUID, version: int, kind: str, note: str | None) -> dict:
    """O54: the L2 manager raises a dispute on W04."""
    load_scoped_case(conn, p, case_id, for_update=True)
    dispute_id = record(conn, lender_id=p.lender_id, case_id=case_id, actor_id=p.user_id, actor_role=p.role, kind=kind,
                        note=note, expected_version=version)
    return _one(conn, dispute_id, p.lender_id, p.rank)


def list_disputes(conn, p: Principal, *, state: str | None, mine: bool, kind: str | None, limit: int,
                  cursor: str | None) -> dict:
    """O71: the disputes in scope. The open ones are first, with the oldest due time at the top."""
    return worklist_query.page(
        conn, p, select=_SELECT, alias="d", view=_view, limit=limit, cursor=cursor, state=state, mine=mine,
        extra="(%(kind)s::text IS NULL OR d.type = %(kind)s)", params={"kind": kind})


def resolve(conn, p: Principal, *, dispute_id: UUID, outcome: str, note: str) -> dict:
    """O16: the owner resolves the dispute. The case leaves DISPUTED when no other dispute is open (C8)."""
    ref = conn.execute("SELECT case_id, lender_id FROM dispute WHERE id = %s AND deleted_at IS NULL", (dispute_id,)).fetchone()
    if ref is None or ref["lender_id"] != p.lender_id:
        raise ApiError(404, "NOT_FOUND", "No such dispute.")
    case = conn.execute("SELECT * FROM collection_case WHERE id = %s FOR UPDATE", (ref["case_id"],)).fetchone()
    if not case_in_scope(conn, p, case["branch_id"]):
        raise ApiError(403, "FORBIDDEN", "You do not have access to this dispute.")
    target, still_held = case_state.dispute_target(
        conn, lender_id=p.lender_id, case=case, dispute_id=dispute_id, actor_id=p.user_id)
    dispute = conn.execute("SELECT * FROM dispute WHERE id = %s", (dispute_id,)).fetchone()
    if not still_held:
        _legal_hold(conn, case, False, actor_id=p.user_id, actor_role=p.role)
        if case["status"] == "DISPUTED":
            case_state.transition_case(conn, lender_id=p.lender_id, case_id=case["id"], to_status=target,
                                       cause="DISPUTE_RESOLVED", actor_id=p.user_id, actor_role=p.role,
                                       dispute_id=dispute_id)
    conn.execute(
        "UPDATE dispute SET state = %s, resolution_note = %s, resolved_by = %s, resolved_at = %s WHERE id = %s",
        (outcome, note, p.user_id, classification.effective_now(conn, p.lender_id), dispute_id))
    _record(conn, dispute, case, action="DISPUTE_RESOLVED", event_type="dispute.resolved", actor_id=p.user_id,
            actor_role=p.role, payload={"outcome": outcome})
    return _one(conn, dispute_id, p.lender_id, p.rank)


def move_up(conn, lender_id: UUID, dispute_id: UUID) -> None:
    """A dispute that is open for more than 7 days moves from L2 to L1 (R11-BR8). L1 is the last level."""
    now = classification.effective_now(conn, lender_id)
    ref = conn.execute("SELECT case_id FROM dispute WHERE id = %s", (dispute_id,)).fetchone()
    case = conn.execute("SELECT * FROM collection_case WHERE id = %s FOR UPDATE", (ref["case_id"],)).fetchone()
    dispute = conn.execute(
        "SELECT * FROM dispute WHERE id = %s AND state = 'OPEN' AND level = 'L2' AND due_at < %s AND deleted_at IS NULL"
        " FOR UPDATE", (dispute_id, now)).fetchone()
    if dispute is None:
        return
    owner, level = case_state.manager_for(conn, lender_id=lender_id, branch_id=case["branch_id"], level="L1")
    if owner is None:
        return
    due = now + RESOLVE_WITHIN
    conn.execute("UPDATE dispute SET owner_user_id = %s, level = %s, due_at = %s WHERE id = %s",
                 (owner, level, due, dispute_id))
    _record(conn, dispute, case, action="DISPUTE_MOVED_UP", event_type="dispute.moved_up", rule_ids=["R11-BR8"],
            payload={"level": level, "from_owner_user_id": dispute["owner_user_id"], "owner_user_id": owner,
                     "due_at": due.isoformat()})
