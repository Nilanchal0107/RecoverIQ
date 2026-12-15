"""Offline sync: push applies each phone row once, pull sends server changes since a cursor
(O30, O28; Offline Sync Spec §2–§4; R07-BR3 to R07-BR7, R21-BR8, R21-BR11, R04-BR13).

Each pushed row is applied in its own transaction, so a 5xx never loses the rows before it, and the
phone's resend gets DUPLICATE for those.
"""

from datetime import date, datetime, time, timedelta
from typing import Literal
from uuid import UUID

from pydantic import AwareDatetime, BaseModel, ConfigDict, Field, ValidationError

from ..core.errors import ApiError
from . import audit, case_state, classification, outbox, pii, settings_service
from .auth import Principal

SCHEMA_VERSION = 1  # bump when the pulled tables change shape: phones then resync in full (R07-BR7)
CURSOR_MAX_AGE = timedelta(days=30)  # R07-BR7
MAX_ROWS = 50  # R07-BR5
ActionType = Literal[
    "VISIT_CHECKIN", "OUTCOME", "PROMISE", "DISPUTE", "CASH", "NOTE_TEXT", "NOTE_VOICE", "MFI_MEETING", "CALL_REMINDER",
]
# Action types whose tables arrive with a later ticket (Build Plan §3.2). Until then the row is rejected
# with this reason and stays under "Failed" on the phone (R07-BR5).
NOT_BUILT = {
    "VISIT_CHECKIN": "TK-16", "OUTCOME": "TK-15", "CASH": "TK-19", "NOTE_TEXT": "TK-21", "NOTE_VOICE": "TK-21",
    "MFI_MEETING": "TK-17",
}


class Rejected(Exception):
    """The row is invalid: answered REJECTED_INVALID with this reason."""


def _require_device(p: Principal) -> None:
    if p.device_id is None:
        raise ApiError(401, "UNAUTHENTICATED", "Sync needs a registered device.")


def _touch(conn, p: Principal, unsent: int | None = None) -> None:
    """Record the device's last contact; `unsent` drives the L2 warning when it is revoked (R07-BR6)."""
    conn.execute(
        "UPDATE agent_device SET last_contact_at = now(),"
        " unsent_rows_at_last_contact = coalesce(%s, unsent_rows_at_last_contact) WHERE id = %s",
        (unsent, p.device_id),
    )


# Push -----------------------------------------------------------------------------------------------------


class _Payload(BaseModel):
    model_config = ConfigDict(extra="forbid")


class PromisePayload(_Payload):
    amount: int = Field(gt=0)  # paise
    due_date: date
    borrower_words: str | None = Field(default=None, max_length=1000)


class DisputePayload(_Payload):
    type: Literal["PAID_CLAIM", "AMOUNT_WRONG", "NOT_MY_LOAN", "AGENT_CONDUCT", "OTHER"]
    note: str | None = Field(default=None, max_length=2000)


class CallReminderPayload(_Payload):
    due_at: AwareDatetime


def _parse(model: type[_Payload], payload: dict):
    try:
        return model.model_validate(payload)
    except ValidationError as exc:
        first = exc.errors()[0]
        raise Rejected(f"payload.{'.'.join(map(str, first['loc']))}: {first['msg']}") from None


def _record(conn, p: Principal, case: dict, action: str, entity: str, entity_id: UUID, payload: dict) -> int:
    return audit.record(
        conn, lender_id=p.lender_id, actor_id=p.user_id, actor_role=p.role, action=action, entity=entity,
        entity_id=entity_id, payload={"case_id": case["id"], **payload}, org_unit_id=case["branch_id"],
    )


def _transition_if_allowed(conn, p: Principal, case: dict, to_status: str, cause: str) -> None:
    """An event never forces a status: if the move is no longer allowed, the status stays (R21-BR11)."""
    if case["status"] not in case_state.CAUSE_RULES[cause].from_statuses:
        return
    case_state.transition_case(
        conn, lender_id=p.lender_id, case_id=case["id"], to_status=to_status, cause=cause,
        actor_id=p.user_id, actor_role=p.role,
    )


def _apply_promise(conn, p: Principal, case: dict, row: dict) -> UUID:
    """R11-BR1: ₹ up to the overdue amount, due within 30 days; a new promise replaces the open one."""
    body = _parse(PromisePayload, row["payload"])
    now = classification.effective_now(conn, p.lender_id)
    # Judged on the day it was captured, by GPS time where there was a fix, not the day it synced.
    captured = row["gps_time"] or row["device_time"]
    today = min(now, captured).astimezone(classification.IST).date()
    is_open = case["status"] not in case_state.TERMINAL_STATUSES
    if is_open and body.amount > case["overdue_amount"]:
        raise Rejected("amount is more than the overdue amount (R11-BR1)")
    if not today <= body.due_date <= today + timedelta(days=30):
        raise Rejected("due_date must be from today to 30 days ahead (R11-BR1)")
    deadline = datetime.combine(body.due_date + timedelta(days=1), time(23, 59), classification.IST)  # R11-BR2 grace
    old = None
    if is_open:
        old = conn.execute(
            "UPDATE promise_to_pay SET state = 'CANCELLED', judged_at = %s"
            " WHERE case_id = %s AND lender_id = %s AND state = 'CREATED' RETURNING id",
            (now, case["id"], p.lender_id),
        ).fetchone()
    # A promise for a case already PAID or CLOSED goes into the timeline only (R21-BR11): it is never judged.
    conn.execute(
        """INSERT INTO promise_to_pay (id, lender_id, case_id, amount, due_date, deadline_at, borrower_words, state,
               created_by, judged_at)
           VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)""",
        (row["client_uuid"], p.lender_id, case["id"], body.amount, body.due_date, deadline, body.borrower_words,
         "CREATED" if is_open else "CANCELLED", p.user_id, None if is_open else now),
    )
    if old is not None:
        conn.execute("UPDATE promise_to_pay SET replaced_by_id = %s WHERE id = %s", (row["client_uuid"], old["id"]))
    event = {"amount": body.amount, "due_date": body.due_date.isoformat(), "replaced_id": old and old["id"]}
    seq = _record(conn, p, case, "PROMISE_RECORDED", "promise_to_pay", row["client_uuid"], event)
    outbox.emit(
        conn, lender_id=p.lender_id, event_type="promise.created", entity="promise_to_pay",
        entity_id=row["client_uuid"], case_id=case["id"], actor_id=p.user_id, actor_role=p.role, audit_seq=seq,
        payload=event,
    )
    _transition_if_allowed(conn, p, case, "PTP", "PROMISE_RECORDED")
    return row["client_uuid"]


def _apply_dispute(conn, p: Principal, case: dict, row: dict) -> UUID:
    """R11-BR7, R11-BR8: owned at the level the lender set for its type; the case becomes DISPUTED."""
    body = _parse(DisputePayload, row["payload"])
    note = (body.note or "").strip() or None
    if body.type == "OTHER" and note is None:
        raise Rejected("payload.note is required for OTHER (R11-BR8)")
    level = settings_service.dispute_owners(conn, p.lender_id)[body.type]
    owner, level = case_state.manager_for(conn, lender_id=p.lender_id, branch_id=case["branch_id"], level=level)
    if owner is None:
        raise Rejected("no active manager can own this dispute (R11-BR8)")
    now = classification.effective_now(conn, p.lender_id)
    conn.execute(
        """INSERT INTO dispute (id, lender_id, case_id, type, note, raised_by, owner_user_id, level, state, due_at)
           VALUES (%s, %s, %s, %s, %s, %s, %s, %s, 'OPEN', %s)""",
        (row["client_uuid"], p.lender_id, case["id"], body.type, note, p.user_id, owner, level, now + timedelta(days=7)),
    )
    seq = _record(conn, p, case, "DISPUTE_OPENED", "dispute", row["client_uuid"], {"type": body.type, "level": level})
    outbox.emit(
        conn, lender_id=p.lender_id, event_type="dispute.opened", entity="dispute", entity_id=row["client_uuid"],
        case_id=case["id"], actor_id=p.user_id, actor_role=p.role, audit_seq=seq,
        payload={"type": body.type, "level": level, "owner_user_id": owner},
    )
    _transition_if_allowed(conn, p, case, "DISPUTED", "DISPUTE_RAISED")
    return row["client_uuid"]


def _apply_call_reminder(conn, p: Principal, case: dict, row: dict) -> UUID:
    """R07-BR1: the agent's "call when online" reminder, pushed so managers see it."""
    body = _parse(CallReminderPayload, row["payload"])
    conn.execute(
        "INSERT INTO agent_task (id, lender_id, case_id, agent_id, kind, due_at, state)"
        " VALUES (%s, %s, %s, %s, 'CALL_REMINDER', %s, 'OPEN')",
        (row["client_uuid"], p.lender_id, case["id"], p.user_id, body.due_at),
    )
    _record(conn, p, case, "CALL_REMINDER_SET", "agent_task", row["client_uuid"], {"due_at": body.due_at.isoformat()})
    return row["client_uuid"]


HANDLERS = {"PROMISE": _apply_promise, "DISPUTE": _apply_dispute, "CALL_REMINDER": _apply_call_reminder}


def _apply_row(conn, p: Principal, row: dict) -> dict:
    key = row["client_uuid"]
    out = {"client_uuid": key}
    # Two pushes of the same row at once: the second waits here, then finds the first (R07-BR5).
    conn.execute("SELECT pg_advisory_xact_lock(hashtextextended(%s, 0))", (f"sync:{key}",))
    if conn.execute("SELECT 1 FROM sync_change WHERE idempotency_key = %s", (key,)).fetchone():
        return {**out, "result": "DUPLICATE"}

    case = conn.execute(
        "SELECT * FROM collection_case WHERE id = %s AND lender_id = %s", (row["case_id"], p.lender_id)
    ).fetchone()
    entity_id, reason = None, None
    allocation = case and conn.execute(
        "SELECT state, end_reason FROM allocation WHERE case_id = %s AND agent_id = %s AND state IN ('ACTIVE', 'ENDED')"
        " ORDER BY (state = 'ACTIVE') DESC LIMIT 1",
        (case["id"], p.user_id),
    ).fetchone()
    if allocation is None:
        result, reason = "REJECTED_INVALID", "the case is not allocated to you"
    # Paid or closed while the phone was offline: the event still goes into the timeline (R21-BR11).
    elif allocation["state"] != "ACTIVE" and allocation["end_reason"] not in ("PAID", "CLOSED"):
        result, reason = "REJECTED_REASSIGNED", "the case was reassigned (R04-BR13)"
    elif row["action_type"] in NOT_BUILT:
        result, reason = "REJECTED_INVALID", f"{row['action_type']} is not accepted yet ({NOT_BUILT[row['action_type']]})"
    else:
        try:
            with conn.transaction():  # a savepoint: a rejected row leaves nothing behind
                entity_id = HANDLERS[row["action_type"]](conn, p, case, row)
            result = "APPLIED"
        except Rejected as exc:
            result, reason = "REJECTED_INVALID", str(exc)

    conn.execute(
        """INSERT INTO sync_change (idempotency_key, lender_id, device_id, user_id, action_type, case_id, entity_id,
               result, reason)
           VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)""",
        (key, p.lender_id, p.device_id, p.user_id, row["action_type"], case and case["id"], entity_id, result, reason),
    )
    return {**out, "result": result, **({"entity_id": entity_id} if entity_id else {}), **({"reason": reason} if reason else {})}


def push(conn, p: Principal, rows: list[dict]) -> dict:
    """O30: apply rows in capture order, each in its own transaction (Offline Sync Spec §2)."""
    _require_device(p)
    if len(rows) > MAX_ROWS:
        raise ApiError(413, "TOO_LARGE", f"Push at most {MAX_ROWS} rows at a time.", rule_ids=["R07-BR5"])
    _touch(conn, p, unsent=len(rows))
    conn.commit()
    results = []
    for row in rows:
        results.append(_apply_row(conn, p, row))
        conn.commit()
    _touch(conn, p, unsent=0)
    return {"results": results}


# Pull -----------------------------------------------------------------------------------------------------

# Each pulled table as a query with `_case_id` (scope) and `_changed_at` (cursor). Agents get masked data
# only, and never a borrower phone (R07-BR4, R16-BR1). The rule table and templates come with TK-17.
_TABLES = {
    "cases": """SELECT id, borrower_id, loan_account_id, portfolio_id, status, dpd, asset_tag, track, overdue_amount,
                       pending_amount, latest_score_value, legal_hold, version, updated_at, deleted_at,
                       id AS _case_id, updated_at AS _changed_at
                FROM collection_case""",
    "loan_accounts": """SELECT l.id, l.borrower_id, 'XXXX' || l.loan_account_last4 AS loan_account_no, l.emi_amount,
                               l.overdue_principal, l.overdue_interest, l.penal_charges, l.outstanding_total,
                               l.oldest_unpaid_due_date, l.missed_emis, l.updated_at, l.deleted_at, c.id AS case_id,
                               c.id AS _case_id, l.updated_at AS _changed_at
                        FROM loan_account l JOIN collection_case c ON c.loan_account_id = l.id""",
    "allocations": """SELECT id, case_id, state, visitable_from, updated_at, NULL::timestamptz AS deleted_at,
                             case_id AS _case_id, updated_at AS _changed_at
                      FROM allocation WHERE agent_id = %(me)s AND state = 'ACTIVE'""",
    "promises": """SELECT id, case_id, amount, due_date, deadline_at, state, borrower_words, created_at, updated_at,
                          deleted_at, case_id AS _case_id, updated_at AS _changed_at
                   FROM promise_to_pay""",
    "disputes": """SELECT id, case_id, type, state, level, due_at, created_at, updated_at, deleted_at,
                          case_id AS _case_id, updated_at AS _changed_at
                   FROM dispute""",
    "payments": """SELECT id, case_id, source, amount, state, collected_at, confirmed_at, created_at, updated_at,
                          deleted_at, case_id AS _case_id, updated_at AS _changed_at
                   FROM payment""",
    "contact_outcomes": """SELECT id, case_id, who_reached, result, callback_at, received_at, updated_at, deleted_at,
                                  case_id AS _case_id, updated_at AS _changed_at
                           FROM contact_outcome""",
    "agent_tasks": """SELECT id, case_id, kind, due_at, state, created_at, updated_at, deleted_at,
                             case_id AS _case_id, updated_at AS _changed_at
                      FROM agent_task WHERE agent_id = %(me)s""",
}
# shortcut: a row written by a transaction that commits after the pull started but stamped before its cursor is
# caught by this overlap only if that transaction ran under a minute; upgrade to a commit sequence if that bites.
_OVERLAP = timedelta(minutes=1)


def _split(rows: list[dict]) -> dict:
    """WatermelonDB shape: the phone upserts `updated` (it treats unknown IDs as new) and drops `deleted`."""
    updated, deleted = [], []
    for r in rows:
        if r.pop("deleted_at", None) is not None:
            deleted.append(r["id"])
        else:
            updated.append({k: v for k, v in r.items() if not k.startswith("_")})
    return {"created": [], "updated": updated, "deleted": deleted}


def pull(conn, p: Principal, *, last_pulled_at: datetime | None, schema_version: int) -> dict:
    """O28: changes since the cursor for cases in the agent's ACTIVE allocations (Offline Sync Spec §3)."""
    _require_device(p)
    now = conn.execute("SELECT now() AS t").fetchone()["t"]
    if schema_version != SCHEMA_VERSION or (last_pulled_at is not None and last_pulled_at < now - CURSOR_MAX_AGE):
        raise ApiError(410, "CURSOR_EXPIRED", "Push your outbox, then sync in full.", rule_ids=["R07-BR7"])
    _touch(conn, p)
    since = last_pulled_at - _OVERLAP if last_pulled_at is not None else None
    allocs = conn.execute(
        "SELECT case_id, state, updated_at FROM allocation WHERE agent_id = %s AND lender_id = %s AND state IN ('ACTIVE', 'ENDED')",
        (p.user_id, p.lender_id),
    ).fetchall()
    scope = [a["case_id"] for a in allocs if a["state"] == "ACTIVE"]
    # A newly allocated case arrives with its whole timeline, whatever the cursor.
    new = [a["case_id"] for a in allocs if a["state"] == "ACTIVE" and (since is None or a["updated_at"] > since)]
    params = {"me": p.user_id, "scope": scope, "new": new, "since": since}
    changes = {}
    for name, sql in _TABLES.items():
        rows = conn.execute(
            f"SELECT * FROM ({sql}) t WHERE _case_id = ANY(%(scope)s)"
            " AND (%(since)s::timestamptz IS NULL OR _changed_at > %(since)s OR _case_id = ANY(%(new)s))",
            params,
        ).fetchall()
        changes[name] = _split(rows)

    borrowers = conn.execute(
        """SELECT b.*, c.id AS case_id FROM borrower b JOIN collection_case c ON c.borrower_id = b.id
           WHERE c.id = ANY(%(scope)s) AND (%(since)s::timestamptz IS NULL OR b.updated_at > %(since)s OR c.id = ANY(%(new)s))""",
        params,
    ).fetchall()
    views = []
    for b in borrowers:
        view = pii.borrower_view(b, None, p.rank)
        view.pop("phone", None)  # never on the phone, whatever the rank (R07-BR4)
        views.append({**view, "case_id": b["case_id"]})  # the phone drops it with its case
    changes["borrowers"] = {"created": [], "updated": views, "deleted": []}

    # Out of scope since the cursor (reassigned, paid, closed): a delete for this device (R07-BR3). The phone
    # keeps a case read-only instead while it still holds unsent rows for it (R04-BR13).
    if since is not None:
        left = {a["case_id"] for a in allocs if a["state"] == "ENDED" and a["updated_at"] > since} - set(scope)
        changes["cases"]["deleted"].extend(left)

    profile = conn.execute(
        """SELECT user_id AS id, id_card_no, auth_letter_ref, authorised_from, authorised_until, photo_ref, updated_at
           FROM agent_profile WHERE user_id = %(me)s AND (%(since)s::timestamptz IS NULL OR updated_at > %(since)s)""",
        params,
    ).fetchall()
    changes["agent_profile"] = {"created": [], "updated": profile, "deleted": []}
    return {"changes": changes, "timestamp": now}
