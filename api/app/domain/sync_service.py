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
from . import audit, case_state, classification, outbox, pii, rules_service, scoring, settings_service
from .auth import Principal

SCHEMA_VERSION = 2  # bump when the pulled tables change shape: phones then resync in full (R07-BR7)
CURSOR_MAX_AGE = timedelta(days=30)  # R07-BR7
MAX_ROWS = 50  # R07-BR5
ActionType = Literal[
    "VISIT_CHECKIN", "OUTCOME", "PROMISE", "DISPUTE", "CASH", "NOTE_TEXT", "NOTE_VOICE", "MFI_MEETING", "CALL_REMINDER",
]
# Action types whose tables arrive with a later ticket (Build Plan §3.2). Until then the row is rejected
# with this reason and stays under "Failed" on the phone (R07-BR5).
NOT_BUILT = {
    "VISIT_CHECKIN": "TK-16", "CASH": "TK-19", "NOTE_TEXT": "TK-21", "NOTE_VOICE": "TK-21", "MFI_MEETING": "TK-17",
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


class OutcomePayload(_Payload):
    contact_attempt_id: UUID | None = None
    visit_id: UUID | None = None
    who_reached: Literal[
        "BORROWER", "GUARANTOR", "OTHER_PERSON", "NO_ANSWER", "UNREACHABLE",
        "WRONG_NUMBER", "NOBODY_HOME", "ADDRESS_NOT_FOUND", "SHIFTED",
    ]
    result: Literal[
        "PROMISED", "PAID_NOW", "CLAIMS_PAID", "DISPUTE", "CALLBACK", "REFUSED", "HARDSHIP",
    ] | None = None
    callback_at: AwareDatetime | None = None
    note: str | None = Field(default=None, max_length=2000)


def _parse(model: type[_Payload], payload: dict):
    try:
        return model.model_validate(payload)
    except ValidationError as exc:
        first = exc.errors()[0]
        raise Rejected(f"payload.{'.'.join(map(str, first['loc']))}: {first['msg']}") from None


def _record(
    conn, p: Principal, case: dict, action: str, entity: str, entity_id: UUID, payload: dict,
    *, row: dict | None = None,
) -> int:
    return audit.record(
        conn, lender_id=p.lender_id, actor_id=p.user_id, actor_role=p.role, action=action, entity=entity,
        entity_id=entity_id, payload={"case_id": case["id"], **payload}, org_unit_id=case["branch_id"],
        device_id=p.device_id if row is not None else None,
        device_time=row["device_time"] if row is not None else None,
        gps_time=row["gps_time"] if row is not None else None,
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


def _ensure_no_conduct_block(conn, lender_id: UUID, case: dict) -> None:
    """R11-BR7: agent cannot make contact or schedule calls while an AGENT_CONDUCT dispute is open."""
    if case["status"] in case_state.TERMINAL_STATUSES:
        return
    conduct_block = conn.execute(
        "SELECT 1 FROM dispute WHERE case_id = %s AND lender_id = %s AND type = 'AGENT_CONDUCT' AND state = 'OPEN' LIMIT 1",
        (case["id"], lender_id),
    ).fetchone()
    if conduct_block is not None:
        raise Rejected("agent conduct dispute is open (R11-BR7)")


def _apply_call_reminder(conn, p: Principal, case: dict, row: dict) -> UUID:
    """R07-BR1: the agent's "call when online" reminder, pushed so managers see it."""
    body = _parse(CallReminderPayload, row["payload"])
    _ensure_no_conduct_block(conn, p.lender_id, case)
    conn.execute(
        "INSERT INTO agent_task (id, lender_id, case_id, agent_id, kind, due_at, state)"
        " VALUES (%s, %s, %s, %s, 'CALL_REMINDER', %s, 'OPEN')",
        (row["client_uuid"], p.lender_id, case["id"], p.user_id, body.due_at),
    )
    _record(conn, p, case, "CALL_REMINDER_SET", "agent_task", row["client_uuid"], {"due_at": body.due_at.isoformat()})
    return row["client_uuid"]


def _apply_outcome(conn, p: Principal, case: dict, row: dict) -> UUID:
    """E33, R05-BR7: validate who_reached/result, CR-01 callback window, complete tasks, update status/score."""
    body = _parse(OutcomePayload, row["payload"])
    if (body.contact_attempt_id is not None) == (body.visit_id is not None):
        raise Rejected("exactly one of contact_attempt_id or visit_id is required (E33)")

    answered = body.who_reached in ("BORROWER", "GUARANTOR")
    if answered and body.result is None:
        raise Rejected("payload.result is required when borrower or guarantor was reached (R05-BR7)")
    if not answered and body.result is not None:
        raise Rejected("payload.result is allowed only when borrower or guarantor was reached (R05-BR7)")

    if body.result == "CALLBACK":
        if body.callback_at is None:
            raise Rejected("payload.callback_at is required for CALLBACK (R05-BR7)")
        window = rules_service.ensure_portfolio_rules(
            conn, lender_id=p.lender_id, portfolio_id=case["portfolio_id"],
        )["CONTACT_WINDOW"]["params"]
        hhmm = body.callback_at.astimezone(classification.IST).strftime("%H:%M")
        if not window["start"] <= hhmm < window["end"]:
            raise Rejected(
                f"callback_at must fall within the contact window {window['start']}-{window['end']} IST (CR-01)"
            )
    elif body.callback_at is not None:
        raise Rejected("payload.callback_at is allowed only for CALLBACK (R05-BR7)")

    note = (body.note or "").strip() or None
    if body.result == "HARDSHIP" and note is None:
        raise Rejected("payload.note is required for HARDSHIP (R05-BR7)")

    _ensure_no_conduct_block(conn, p.lender_id, case)
    conn.execute(
        """INSERT INTO contact_outcome (
               id, lender_id, case_id, agent_id, contact_attempt_id, visit_id,
               who_reached, result, callback_at, note, device_time, gps_time
           )
           VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)""",
        (
            row["client_uuid"], p.lender_id, case["id"], p.user_id, body.contact_attempt_id, body.visit_id,
            body.who_reached, body.result, body.callback_at, note, row["device_time"], row["gps_time"],
        ),
    )

    # Never put raw free-text notes into the audit chain or event outbox (R15-BR2, R16-BR2).
    event = {
        "who_reached": body.who_reached,
        "via": "CALL" if body.contact_attempt_id is not None else "VISIT",
        **({"result": body.result} if body.result is not None else {}),
        **({"callback_at": body.callback_at.isoformat()} if body.callback_at is not None else {}),
    }
    seq = _record(conn, p, case, "OUTCOME_LOGGED", "contact_outcome", row["client_uuid"], event, row=row)
    outbox.emit(
        conn, lender_id=p.lender_id, event_type="outcome.logged", entity="contact_outcome",
        entity_id=row["client_uuid"], case_id=case["id"], case_version=case["version"],
        actor_id=p.user_id, actor_role=p.role, audit_seq=seq, payload=event,
    )

    # Paid or closed while offline: outcome still enters timeline without moving terminal state (R21-BR11).
    if case["status"] not in case_state.TERMINAL_STATUSES:
        done_tasks = conn.execute(
            """UPDATE agent_task SET state = 'DONE', done_by_outcome_id = %s
               WHERE case_id = %s AND lender_id = %s AND state = 'OPEN'
               RETURNING id, kind""",
            (row["client_uuid"], case["id"], p.lender_id),
        ).fetchall()
        for task in done_tasks:
            outbox.emit(
                conn, lender_id=p.lender_id, event_type="task.done", entity="agent_task",
                entity_id=task["id"], case_id=case["id"], actor_id=p.user_id, actor_role=p.role,
                payload={"outcome_id": row["client_uuid"], "kind": task["kind"]},
            )
        if (answered or body.visit_id is not None) and case["status"] == "OPEN":
            case_state.transition_case(
                conn, lender_id=p.lender_id, case_id=case["id"], to_status="IN_PROGRESS",
                cause="FIRST_CONTACT", actor_id=case_state.SYSTEM_ACTOR_ID, actor_role="SYSTEM",
            )
        scoring.score_case(
            conn, lender_id=p.lender_id, case_id=case["id"], trigger="CONTACT_OUTCOME",
            actor_id=p.user_id, actor_role=p.role,
        )
    return row["client_uuid"]


HANDLERS = {
    "OUTCOME": _apply_outcome,
    "PROMISE": _apply_promise,
    "DISPUTE": _apply_dispute,
    "CALL_REMINDER": _apply_call_reminder,
}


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
# only, and never a borrower phone or internal rendered text (R05-BR2, R05-BR4, R07-BR4, R16-BR1).
_TABLES = {
    "cases": """SELECT c.id, c.borrower_id, c.loan_account_id, c.portfolio_id, c.status, c.dpd, c.asset_tag, c.track,
                       c.overdue_amount, c.pending_amount, c.latest_score_id, c.latest_score_value, c.default_flag,
                       c.close_reason, c.opened_at, c.paid_at, c.closed_at, c.reopened_at,
                       c.version, c.is_synthetic, c.updated_at, c.deleted_at,
                       round((ST_Distance(pc_a.centroid, pc_c.centroid) / 1000.0)::numeric, 1)::float AS distance_km,
                       c.id AS _case_id,
                       GREATEST(c.updated_at, b.updated_at, coalesce(ap.updated_at, c.updated_at)) AS _changed_at
                FROM collection_case c
                JOIN borrower b ON b.id = c.borrower_id AND b.lender_id = c.lender_id
                LEFT JOIN agent_profile ap ON ap.user_id = %(me)s AND ap.lender_id = c.lender_id
                LEFT JOIN pincode pc_a ON pc_a.pincode = ap.home_pincode
                LEFT JOIN pincode pc_c ON pc_c.pincode = b.pincode""",
    "loan_accounts": """SELECT l.id, l.borrower_id, 'XXXX' || l.loan_account_last4 AS loan_account_no, l.emi_amount,
                               l.overdue_principal, l.overdue_interest, l.penal_charges, l.penal_reason,
                               l.outstanding_total, l.oldest_unpaid_due_date, l.missed_emis, l.updated_at, l.deleted_at,
                               c.id AS case_id, c.id AS _case_id, l.updated_at AS _changed_at
                        FROM loan_account l JOIN collection_case c ON c.loan_account_id = l.id""",
    "allocations": """SELECT id, case_id, state, end_reason, ended_at, confirmed_at,
                             (state = 'ACTIVE' AND agent_id = %(me)s) AS is_mine,
                             CASE WHEN state = 'ACTIVE' AND agent_id = %(me)s THEN visitable_from ELSE NULL END AS visitable_from,
                             (state = 'ACTIVE' AND agent_id = %(me)s AND notice_channel = 'POST' AND visitable_from IS NULL) AS awaiting_post_date,
                             updated_at, NULL::timestamptz AS deleted_at,
                             case_id AS _case_id, updated_at AS _changed_at
                      FROM allocation WHERE state IN ('ACTIVE', 'ENDED')""",
    "scores": """SELECT s.id, s.case_id, s.value, s.band, s.reasons, s.model_version_id,
                        mv.version AS model_version, mv.kind AS model_kind, s.source,
                        s.computed_at, s.updated_at, s.deleted_at,
                        s.case_id AS _case_id, s.updated_at AS _changed_at
                 FROM score s
                 JOIN model_version mv ON mv.id = s.model_version_id AND mv.lender_id = s.lender_id""",
    "promises": """SELECT id, case_id, amount, due_date, deadline_at, state,
                          CASE WHEN created_by = %(me)s THEN borrower_words ELSE NULL END AS borrower_words,
                          counted_amount, judged_at, created_at, updated_at, deleted_at,
                          case_id AS _case_id, updated_at AS _changed_at
                   FROM promise_to_pay""",
    "disputes": """SELECT id, case_id, type,
                          CASE WHEN raised_by = %(me)s THEN note ELSE NULL END AS note,
                          state, created_at, updated_at, deleted_at,
                          case_id AS _case_id, updated_at AS _changed_at
                   FROM dispute""",
    "payments": """SELECT id, case_id, source, amount, state, collected_at, confirmed_at, created_at, updated_at,
                          deleted_at, case_id AS _case_id, updated_at AS _changed_at
                   FROM payment""",
    # The phone shows the link as "Payment pending" (R10-BR6). The receipt goes without its public token.
    "payment_links": """SELECT id, case_id, amount, short_url, purpose, status, expire_by, created_at, updated_at,
                               NULL::timestamptz AS deleted_at, case_id AS _case_id, updated_at AS _changed_at
                        FROM payment_link""",
    "receipts": """SELECT r.id, y.case_id, r.payment_id, r.number, r.kind, r.language, r.content, r.sent_via, r.sent_at,
                          r.created_at, r.updated_at, NULL::timestamptz AS deleted_at,
                          y.case_id AS _case_id, r.updated_at AS _changed_at
                   FROM receipt r JOIN payment y ON y.id = r.payment_id""",
    "contact_attempts": """SELECT id, case_id, kind, channel, template_key, language, status, guard_result, rule_ids,
                                  sent_at, created_at, NULL::timestamptz AS deleted_at,
                                  case_id AS _case_id, created_at AS _changed_at
                           FROM contact_attempt""",
    "contact_outcomes": """SELECT id, case_id, contact_attempt_id, visit_id, who_reached, result, callback_at,
                                  CASE WHEN agent_id = %(me)s THEN note ELSE NULL END AS note,
                                  received_at, updated_at, deleted_at,
                                  case_id AS _case_id, updated_at AS _changed_at
                           FROM contact_outcome""",
    "agent_tasks": """SELECT id, case_id, kind, promise_id, due_at, state, created_at, updated_at,
                             deleted_at, case_id AS _case_id, updated_at AS _changed_at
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
    params = {"me": p.user_id, "lender": p.lender_id, "scope": scope, "new": new, "since": since}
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
        view["sentiment_band"] = b["sentiment_band"]
        views.append({**view, "case_id": b["case_id"]})  # the phone drops it with its case
    changes["borrowers"] = {"created": [], "updated": views, "deleted": []}

    # Out of scope since the cursor (reassigned, paid, closed): a delete for this device (R07-BR3). The phone
    # keeps a case read-only instead while it still holds unsent rows for it (R04-BR13).
    if since is not None:
        left = {a["case_id"] for a in allocs if a["state"] == "ENDED" and a["updated_at"] > since} - set(scope)
        changes["cases"]["deleted"].extend(left)

    portfolios = conn.execute(
        """SELECT id, code, name, product FROM portfolio
           WHERE lender_id = %(lender)s
             AND (%(since)s::timestamptz IS NULL
                  OR EXISTS (SELECT 1 FROM collection_case c
                             WHERE c.portfolio_id = portfolio.id AND c.id = ANY(%(new)s)))""",
        params,
    ).fetchall()
    changes["portfolios"] = {"created": [], "updated": portfolios, "deleted": []}

    rules = conn.execute(
        """SELECT id, portfolio_id, kind, version, params, rule_ids, active, updated_at, deleted_at
           FROM portfolio_rule
           WHERE lender_id = %(lender)s
             AND (%(since)s::timestamptz IS NULL OR updated_at > %(since)s
                  OR EXISTS (SELECT 1 FROM collection_case c
                             WHERE c.portfolio_id = portfolio_rule.portfolio_id AND c.id = ANY(%(new)s)))""",
        params,
    ).fetchall()
    changes["portfolio_rules"] = {
        "created": [],
        "updated": [r for r in rules if r["active"] and r["deleted_at"] is None],
        "deleted": [r["id"] for r in rules if not r["active"] or r["deleted_at"] is not None],
    }

    profile = conn.execute(
        """SELECT ap.user_id AS id, u.name AS agent_name,
                  coalesce(ag.name, lr.name) AS agency_name,
                  coalesce(ag.correspondence_address, lr.gro_address) AS agency_address,
                  lr.name AS lender_name, lr.type AS lender_type,
                  lr.gro_name, lr.gro_phone, lr.gro_email, lr.gro_address,
                  ap.id_card_no, ap.auth_letter_ref, ap.authorised_from, ap.authorised_until,
                  ap.photo_ref, ap.home_pincode, ap.iibf_cert_no, ap.iibf_valid_until,
                  ap.updated_at
           FROM agent_profile ap
           JOIN app_user u ON u.id = ap.user_id AND u.lender_id = ap.lender_id
           JOIN lender lr ON lr.id = ap.lender_id
           LEFT JOIN agency ag ON ag.id = ap.agency_id AND ag.lender_id = ap.lender_id
           WHERE ap.user_id = %(me)s AND ap.lender_id = %(lender)s
             AND (%(since)s::timestamptz IS NULL OR ap.updated_at > %(since)s OR ag.updated_at > %(since)s)""",
        params,
    ).fetchall()
    changes["agent_profile"] = {"created": [], "updated": profile, "deleted": []}

    lender = conn.execute("SELECT demo_mode, simulated_offset FROM lender WHERE id = %s", (p.lender_id,)).fetchone()
    demo_mode = bool(lender and lender["demo_mode"])
    eff_now = (now + lender["simulated_offset"]) if (demo_mode and lender["simulated_offset"]) else now
    return {"changes": changes, "timestamp": now, "effective_now": eff_now, "demo_mode": demo_mode}
