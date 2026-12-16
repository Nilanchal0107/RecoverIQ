"""Promises to pay: record, cancel and judge them, and give the follow-up work (E14, E34; R11-BR1 to R11-BR5).

The phone (sync), the web (O52, O53), the payments and the hourly job all use this module, so a promise follows the
same rules from each of them. Each function that changes a promise locks the case first."""

from datetime import date, datetime, time, timedelta
from uuid import UUID, uuid4

from ..core.errors import ApiError
from . import audit, case_state, classification, escalations_service, outbox, scoring
from .auth import Principal
from .scope import load_scoped_case

SYSTEM_ACTOR_ID = classification.SYSTEM_ACTOR_ID
MIN_AMOUNT = 100  # paise: 1 rupee (R11-BR1)
MAX_DAYS_AHEAD = 30  # R11-BR1
KEPT_PERCENT = 99  # R11-BR3
REPEAT_WITHIN = timedelta(days=60)  # R11-BR5
FOLLOW_UP_WITHIN = timedelta(days=1)  # R11-BR5


def _record(conn, case: dict, promise_id: UUID, *, action: str, event_type: str, payload: dict, actor_id, actor_role,
            reason: str | None = None) -> None:
    seq = audit.record(
        conn, lender_id=case["lender_id"], actor_id=actor_id, actor_role=actor_role, action=action,
        entity="promise_to_pay", entity_id=promise_id, reason=reason, org_unit_id=case["branch_id"],
        payload={"case_id": case["id"], **payload},
    )
    outbox.emit(
        conn, lender_id=case["lender_id"], event_type=event_type, entity="promise_to_pay", entity_id=promise_id,
        case_id=case["id"], case_version=case["version"], actor_id=actor_id, actor_role=actor_role, audit_seq=seq,
        payload=payload,
    )


def _finish(conn, case: dict, promise: dict, state: str, *, now: datetime, counted: int = 0, actor_id=SYSTEM_ACTOR_ID,
            actor_role="SYSTEM", reason: str | None = None) -> None:
    """Put an open promise in its last state. The caller moves the case."""
    conn.execute("UPDATE promise_to_pay SET state = %s, judged_at = %s, counted_amount = %s WHERE id = %s",
                 (state, now, counted, promise["id"]))
    _record(conn, case, promise["id"], action=f"PROMISE_{state}", event_type=f"promise.{state.lower()}", reason=reason,
            actor_id=actor_id, actor_role=actor_role,
            payload={"amount": promise["amount"], "due_date": promise["due_date"].isoformat(), "counted_amount": counted})


def _leave_ptp(conn, case: dict, state: str, *, actor_id=SYSTEM_ACTOR_ID, actor_role="SYSTEM",
               reason: str | None = None) -> None:
    """The case had an open promise and now has none (C4 to C6).

    A DISPUTED case stays DISPUTED, but it must not go back to PTP when the dispute ends."""
    if case["status"] == "PTP":
        case_state.transition_case(
            conn, lender_id=case["lender_id"], case_id=case["id"], to_status="IN_PROGRESS", cause=f"PROMISE_{state}",
            actor_id=actor_id, actor_role=actor_role, reason=reason)
        return
    conn.execute(
        """UPDATE collection_case SET version = version + 1,
               status_before_dispute = CASE WHEN status_before_dispute = 'PTP' THEN 'IN_PROGRESS' ELSE status_before_dispute END
           WHERE id = %s""",
        (case["id"],))
    if state in ("KEPT", "BROKEN"):
        scoring.score_case(conn, lender_id=case["lender_id"], case_id=case["id"], trigger=f"PROMISE_{state}")


def _open_promise(conn, case: dict) -> dict | None:
    return conn.execute("SELECT * FROM promise_to_pay WHERE case_id = %s AND lender_id = %s AND state = 'CREATED'",
                        (case["id"], case["lender_id"])).fetchone()


def _counted(conn, promise: dict) -> int:
    """Confirmed money made between the creation and the deadline (R11-BR2). For cash, the time of the collection counts."""
    return conn.execute(
        """SELECT coalesce(sum(amount), 0)::bigint AS paid FROM payment
           WHERE case_id = %s AND state = 'CONFIRMED' AND deleted_at IS NULL
             AND coalesce(collected_at, confirmed_at) BETWEEN %s AND %s""",
        (promise["case_id"], promise["created_at"], promise["deadline_at"]),
    ).fetchone()["paid"]


def _enough(counted: int, amount: int) -> bool:
    return counted * 100 >= amount * KEPT_PERCENT


# Record and cancel ------------------------------------------------------------------------------------------


def record(conn, *, lender_id: UUID, case_id: UUID, actor_id: UUID, actor_role: str, amount: int, due_date: date,
           borrower_words: str | None, promise_id: UUID | None = None, captured_at: datetime | None = None,
           made_at: datetime | None = None, expected_version: int | None = None) -> UUID:
    """Record a promise and cancel the open one (R11-BR1, T1, T7).

    `captured_at` is the time on the phone: the due date is judged on that day, not on the day of the sync.
    `made_at` is the same moment on the business clock: payments count from it."""
    case = conn.execute("SELECT * FROM collection_case WHERE id = %s AND lender_id = %s FOR UPDATE",
                        (case_id, lender_id)).fetchone()
    is_open = case["status"] not in case_state.TERMINAL_STATUSES
    if expected_version is not None:
        case_state.check_editable(case, expected_version)
    now = classification.effective_now(conn, lender_id)
    today = min(now, captured_at or now).astimezone(classification.IST).date()
    # A late promise for a paid case is for the timeline only, so the overdue amount (now 0) does not limit it (R21-BR11).
    if amount < MIN_AMOUNT or (is_open and amount > case["overdue_amount"]):
        raise ApiError(422, "OUT_OF_RANGE", "The amount must be from ₹1 to the overdue amount (R11-BR1).",
                       rule_ids=["R11-BR1"])
    if not today <= due_date <= today + timedelta(days=MAX_DAYS_AHEAD):
        raise ApiError(422, "OUT_OF_RANGE", "The due date must be from today to 30 days ahead (R11-BR1).",
                       rule_ids=["R11-BR1"])

    promise_id = promise_id or uuid4()
    old = _open_promise(conn, case) if is_open else None
    if old is not None:
        _finish(conn, case, old, "CANCELLED", now=now, counted=_counted(conn, old), actor_id=actor_id,
                actor_role=actor_role, reason="replaced")
    deadline = datetime.combine(due_date + timedelta(days=1), time(23, 59), classification.IST)  # R11-BR2 grace
    conn.execute(
        """INSERT INTO promise_to_pay (id, lender_id, case_id, amount, due_date, deadline_at, borrower_words, state,
               created_by, judged_at, created_at)
           VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)""",
        (promise_id, lender_id, case_id, amount, due_date, deadline, borrower_words,
         "CREATED" if is_open else "CANCELLED", actor_id, None if is_open else now, min(now, made_at or now)))
    if old is not None:
        conn.execute("UPDATE promise_to_pay SET replaced_by_id = %s WHERE id = %s", (promise_id, old["id"]))
    _record(conn, case, promise_id, action="PROMISE_RECORDED", event_type="promise.created", actor_id=actor_id,
            actor_role=actor_role, payload={"amount": amount, "due_date": due_date.isoformat(),
                                            "replaced_id": old and old["id"]})
    if not is_open:
        return promise_id
    if case["status"] in case_state.CAUSE_RULES["PROMISE_RECORDED"].from_statuses:
        case_state.transition_case(conn, lender_id=lender_id, case_id=case_id, to_status="PTP",
                                   cause="PROMISE_RECORDED", actor_id=actor_id, actor_role=actor_role)
    else:  # PTP (replaced) or DISPUTED: the status stays (R21-BR11)
        conn.execute("UPDATE collection_case SET version = version + 1 WHERE id = %s", (case_id,))
        scoring.score_case(conn, lender_id=lender_id, case_id=case_id, trigger="PROMISE_CREATED",
                           actor_id=actor_id, actor_role=actor_role)
    check_kept(conn, lender_id=lender_id, case_id=case_id)  # the money can come while the promise waits on the phone
    return promise_id


def _view(conn, promise_id: UUID) -> dict:
    return conn.execute(
        """SELECT id, case_id, amount, due_date, deadline_at, borrower_words, state, counted_amount, judged_at,
                  replaced_by_id, created_by, created_at FROM promise_to_pay WHERE id = %s""", (promise_id,)).fetchone()


def create(conn, p: Principal, *, case_id: UUID, version: int, amount: int, due_date: date,
           borrower_words: str | None) -> dict:
    """O52: the L2 manager records a promise on W04."""
    load_scoped_case(conn, p, case_id, for_update=True)
    return _view(conn, record(
        conn, lender_id=p.lender_id, case_id=case_id, actor_id=p.user_id, actor_role=p.role, amount=amount,
        due_date=due_date, borrower_words=borrower_words, expected_version=version))


def cancel(conn, p: Principal, *, promise_id: UUID, version: int, reason: str) -> dict:
    """O53: the L2 manager cancels an open promise and gives a reason (T8)."""
    ref = conn.execute("SELECT case_id, lender_id FROM promise_to_pay WHERE id = %s", (promise_id,)).fetchone()
    if ref is None or ref["lender_id"] != p.lender_id:
        raise ApiError(404, "NOT_FOUND", "No such promise.")
    case = load_scoped_case(conn, p, ref["case_id"], for_update=True)
    promise = conn.execute("SELECT * FROM promise_to_pay WHERE id = %s", (promise_id,)).fetchone()
    if promise["state"] != "CREATED":
        raise ApiError(409, "ALREADY_DONE", "This promise is already judged or cancelled.")
    case_state.check_editable(case, version)
    now = classification.effective_now(conn, p.lender_id)
    _finish(conn, case, promise, "CANCELLED", now=now, counted=_counted(conn, promise), actor_id=p.user_id,
            actor_role=p.role, reason=reason)
    _leave_ptp(conn, case, "CANCELLED", actor_id=p.user_id, actor_role=p.role, reason=reason)
    return _view(conn, promise_id)


# Judge ------------------------------------------------------------------------------------------------------


def check_kept(conn, *, lender_id: UUID, case_id: UUID) -> None:
    """After a payment or a new promise: at 99 % the open promise is KEPT at once (R11-BR3, T2)."""
    case = conn.execute("SELECT * FROM collection_case WHERE id = %s FOR UPDATE", (case_id,)).fetchone()
    promise = _open_promise(conn, case)
    if promise is None:
        return
    counted = _counted(conn, promise)
    if _enough(counted, promise["amount"]):
        _finish(conn, case, promise, "KEPT", now=classification.effective_now(conn, lender_id), counted=counted)
        _leave_ptp(conn, case, "KEPT")
    elif counted != promise["counted_amount"]:
        conn.execute("UPDATE promise_to_pay SET counted_amount = %s WHERE id = %s", (counted, promise["id"]))


def settle(conn, *, case: dict, state: str, now: datetime) -> None:
    """The case becomes PAID (the promise is KEPT, T3) or CLOSED (CANCELLED). Its follow-up tasks go away."""
    promise = _open_promise(conn, case)
    if promise is not None:
        _finish(conn, case, promise, state, now=now, counted=_counted(conn, promise),
                reason=None if state == "KEPT" else "case closed")
    conn.execute(
        "UPDATE agent_task SET deleted_at = now() WHERE case_id = %s AND lender_id = %s AND state = 'OPEN'"
        " AND kind <> 'CALL_REMINDER' AND deleted_at IS NULL", (case["id"], case["lender_id"]))


def judge(conn, lender_id: UUID, promise_id: UUID) -> None:
    """The breach job for one promise (R11-BR3 to R11-BR5; T4 to T6). It is safe to run it again."""
    ref = conn.execute("SELECT case_id FROM promise_to_pay WHERE id = %s", (promise_id,)).fetchone()
    case = conn.execute("SELECT * FROM collection_case WHERE id = %s FOR UPDATE", (ref["case_id"],)).fetchone()
    # Read again with the lock: a payment or a new promise can come after the job made its list.
    promise = conn.execute("SELECT * FROM promise_to_pay WHERE id = %s AND state = 'CREATED'", (promise_id,)).fetchone()
    now = classification.effective_now(conn, lender_id)
    if promise is None or promise["deadline_at"] >= now:
        return
    if conn.execute("SELECT 1 FROM payment WHERE case_id = %s AND source = 'CASH' AND state = 'PROVISIONAL' LIMIT 1",
                    (case["id"],)).fetchone():
        return  # wait for the deposit (R11-BR2, T6)
    counted = _counted(conn, promise)
    state = "KEPT" if _enough(counted, promise["amount"]) else "PARTIALLY_KEPT" if counted else "BROKEN"
    _finish(conn, case, promise, state, now=now, counted=counted)
    _leave_ptp(conn, case, state)
    if state != "KEPT":
        _follow_up(conn, case, promise, state, now)


def _follow_up(conn, case: dict, promise: dict, state: str, now: datetime) -> None:
    """Give the agent a task for 1 day. A second broken promise in 60 days also goes to L2 (R11-BR5)."""
    agent = conn.execute(
        """SELECT agent_id FROM allocation a WHERE case_id = %(case)s AND state = 'ACTIVE' AND NOT EXISTS (
               SELECT 1 FROM dispute d WHERE d.case_id = a.case_id AND d.type = 'AGENT_CONDUCT' AND d.state = 'OPEN')""",
        {"case": case["id"]}).fetchone()
    if agent is not None:
        kind = "FOLLOW_UP_CALL" if state == "BROKEN" else "FOLLOW_UP_REST"
        task = conn.execute(
            "INSERT INTO agent_task (lender_id, case_id, agent_id, kind, promise_id, due_at, state)"
            " VALUES (%s, %s, %s, %s, %s, %s, 'OPEN') RETURNING id, due_at",
            (case["lender_id"], case["id"], agent["agent_id"], kind, promise["id"], now + FOLLOW_UP_WITHIN)).fetchone()
        outbox.emit(conn, lender_id=case["lender_id"], event_type="task.created", entity="agent_task",
                    entity_id=task["id"], case_id=case["id"],
                    payload={"kind": kind, "due_at": task["due_at"].isoformat(), "promise_id": promise["id"]})
    elif state == "BROKEN":  # a partly kept promise makes no escalation (R11-BR5, OQ-26)
        # No agent can do the task: the case has none, or the agent may not contact the borrower (R11-BR7).
        # Then the L2 manager gets the work (Decision Log 2026-12-16).
        escalations_service.open_escalation(
            conn, case=case, cause="TASK_OVERDUE", source_entity="promise_to_pay", source_id=promise["id"],
            next_action="No agent can follow up: assign an agent or call the borrower")
    if state != "BROKEN":
        return
    broken = conn.execute(
        "SELECT count(*) AS n FROM promise_to_pay WHERE case_id = %s AND state = 'BROKEN' AND judged_at >= %s",
        (case["id"], now - REPEAT_WITHIN)).fetchone()["n"]
    if broken >= 2:
        escalations_service.open_escalation(
            conn, case=case, cause="PTP_BROKEN_REPEAT", source_entity="promise_to_pay", source_id=promise["id"],
            next_action="Review the case: reallocate, restructure referral, or legal per lender policy", reuse=("OPEN",))


def escalate_task(conn, lender_id: UUID, task_id: UUID) -> None:
    """A follow-up task that is not done in 1 day goes to the L2 manager (R11-BR5)."""
    ref = conn.execute("SELECT case_id FROM agent_task WHERE id = %s", (task_id,)).fetchone()
    case = conn.execute("SELECT * FROM collection_case WHERE id = %s FOR UPDATE", (ref["case_id"],)).fetchone()
    task = conn.execute(
        "UPDATE agent_task SET state = 'ESCALATED' WHERE id = %s AND state = 'OPEN' AND deleted_at IS NULL"
        " AND due_at < %s RETURNING *", (task_id, classification.effective_now(conn, lender_id))).fetchone()
    if task is None:
        return
    outbox.emit(conn, lender_id=lender_id, event_type="task.escalated", entity="agent_task", entity_id=task_id,
                case_id=case["id"], payload={"kind": task["kind"]})
    escalations_service.open_escalation(
        conn, case=case, cause="TASK_OVERDUE", source_entity="agent_task", source_id=task_id,
        next_action="The agent did not follow up in 1 day: speak to the agent or reassign the case")
