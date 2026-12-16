"""Cash: the limit, the PROVISIONAL payment from the phone, and its deposit (O107, O32, O67; R09-BR3 to R09-BR5,
R10-BR5, CR-19).

An agent records cash only through sync, because the phone can be offline. The server never drops cash that the
agent took: if it breaks the limit, the server keeps it, flags it and tells the L2 manager (R15-BR5).

Lock order: borrower, then case, then payment. The borrower lock also makes sure that two agents cannot pass the
limit of the same borrower together."""

from datetime import datetime, time, timedelta
from uuid import UUID

from ..core.errors import ApiError, field_error
from . import (
    audit,
    case_state,
    classification,
    escalations_service,
    outbox,
    payments_service,
    receipts_service,
    settings_service,
)
from .auth import Principal
from .classification import IST
from .scope import load_scoped_case

DEPOSIT_BY = time(12, 0)  # R10-BR5
SUNDAY = 6  # working days are Monday to Saturday; v1 has no list of holidays (Business Rules Catalogue §7 Q12)
_VIEW = ("id", "case_id", "source", "amount", "excess_amount", "state", "collected_at", "deposit_due_at", "bank_ref",
         "reject_reason", "decided_at", "confirmed_at")


def deposit_due(collected_at: datetime) -> datetime:
    """12:00 India time on the next working day (R10-BR5)."""
    day = collected_at.astimezone(IST).date() + timedelta(days=1)
    if day.weekday() == SUNDAY:
        day += timedelta(days=1)
    return datetime.combine(day, DEPOSIT_BY, IST)


def _over_limit(conn, case: dict, amount: int, at: datetime) -> bool:
    """CR-19: this cash plus the other cash of the borrower on that day, from all the agents and on all the loans.

    The caller holds the borrower lock. Rejected cash does not count: the agent records it again (R10-BR5)."""
    start = datetime.combine(at.astimezone(IST).date(), time(0), IST)
    taken = conn.execute(
        """SELECT coalesce(sum(amount), 0)::bigint AS paise FROM payment
           WHERE borrower_id = %s AND lender_id = %s AND source = 'CASH' AND state <> 'REJECTED'
             AND deleted_at IS NULL AND collected_at >= %s AND collected_at < %s""",
        (case["borrower_id"], case["lender_id"], start, start + timedelta(days=1)),
    ).fetchone()["paise"]
    return taken + amount >= settings_service.cash_limit(conn, case["lender_id"])


def check(conn, p: Principal, *, case_id: UUID, amount: int) -> dict:
    """O107: the phone asks before the agent takes the cash. It records no money. A refusal goes into the audit chain."""
    payments_service.check_own_case(conn, p, case_id)
    case = payments_service.lock_case(conn, p.lender_id, case_id)
    if case["status"] in case_state.TERMINAL_STATUSES:
        raise ApiError(422, "STATUS_LOCKED", f"The case is {case['status']}.", rule_ids=["R21-BR5"])
    if not 0 < amount <= case["overdue_amount"]:
        raise ApiError(422, "OUT_OF_RANGE", "Cash must be more than ₹0 and not more than the overdue amount.",
                       rule_ids=["R09-BR3"])
    if _over_limit(conn, case, amount, classification.effective_now(conn, p.lender_id)):
        audit.record(
            conn, lender_id=p.lender_id, actor_id=p.user_id, actor_role=p.role, action="CASH_REFUSED",
            entity="collection_case", entity_id=case_id, result="BLOCKED", rule_ids=["CR-19"],
            org_unit_id=case["branch_id"], payload={"case_id": case_id, "amount": amount})
        conn.commit()  # the refusal stays on record after the 422
        # The text gives no other amount: the agent must not learn about the cash of another agent.
        raise ApiError(422, "RULE_BLOCKED", "Do not take this cash. It reaches the legal cash limit of the borrower"
                       " for today. Use a payment link.", rule_ids=["CR-19", "R15-BR5"])
    return {"allowed": True}


def record(conn, p: Principal, *, case: dict, payment_id: UUID, amount: int, captured_at: datetime,
           gps_time: datetime | None, device_time: datetime | None = None, lat: float | None = None,
           lng: float | None = None, accuracy_m: float | None = None) -> tuple[UUID, str, list[str]]:
    """Store cash from the phone and issue its PROVISIONAL receipt (P1, P2).

    The status of the case does not change (R21-BR4). The caller holds the borrower lock and the case lock.
    `captured_at` is on the clock of the phone. The demo offset gives the same moment on the business clock."""
    lender_id = case["lender_id"]
    now = classification.effective_now(conn, lender_id)
    offset = now - conn.execute("SELECT now() AS t").fetchone()["t"]
    collected_at = min(now, captured_at + offset)
    rule_ids = ["CR-19"] if _over_limit(conn, case, amount, collected_at) else []
    result = "FLAGGED_VIOLATION" if rule_ids else "APPLIED"
    payment = conn.execute(
        """INSERT INTO payment (id, lender_id, case_id, borrower_id, source, amount, state, credited_agent_id,
               collected_at, gps_time, lat, lng, accuracy_m, sync_result, deposit_due_at)
           VALUES (%s, %s, %s, %s, 'CASH', %s, 'PROVISIONAL', %s, %s, %s, %s, %s, %s, %s, %s) RETURNING *""",
        (payment_id, lender_id, case["id"], case["borrower_id"], amount, p.user_id, collected_at, gps_time, lat, lng,
         accuracy_m, result, deposit_due(collected_at)),
    ).fetchone()
    updated = conn.execute(
        "UPDATE collection_case SET pending_amount = pending_amount + %s, version = version + 1 WHERE id = %s RETURNING *",
        (amount, case["id"]),
    ).fetchone()
    event = {"amount": amount, "deposit_due_at": payment["deposit_due_at"].isoformat()}
    seq = _record(conn, updated, payment, p, action="CASH_RECORDED", event_type="payment.provisional_recorded",
                  payload=event, rule_ids=rule_ids, device_time=device_time, gps_time=gps_time)
    receipts_service.issue(conn, payment=payment, case_before=case, kind="PROVISIONAL", method=None, label="")
    if rule_ids:
        outbox.emit(
            conn, lender_id=lender_id, event_type="guard.flagged_violation", entity="payment", entity_id=payment_id,
            case_id=case["id"], case_version=updated["version"], actor_id=p.user_id, actor_role=p.role, audit_seq=seq,
            payload={"rule_ids": rule_ids, "action": "CASH"})
        escalations_service.open_escalation(
            conn, case=case, cause="LATE_VIOLATION", source_entity="payment", source_id=payment_id,
            next_action="Review the cash that reaches the legal cash limit (CR-19)")
    return payment_id, result, rule_ids


def _record(conn, case: dict, payment: dict, p: Principal, *, action: str, event_type: str, payload: dict,
            rule_ids: list[str] | None = None, reason: str | None = None, device_time: datetime | None = None,
            gps_time: datetime | None = None) -> int:
    seq = audit.record(
        conn, lender_id=case["lender_id"], actor_id=p.user_id, actor_role=p.role, action=action, entity="payment",
        entity_id=payment["id"], result="FLAGGED" if rule_ids else "OK", rule_ids=rule_ids or None, reason=reason,
        org_unit_id=case["branch_id"], payload={"case_id": case["id"], **payload}, device_id=p.device_id,
        device_time=device_time, gps_time=gps_time)
    outbox.emit(
        conn, lender_id=case["lender_id"], event_type=event_type, entity="payment", entity_id=payment["id"],
        case_id=case["id"], case_version=case["version"], actor_id=p.user_id, actor_role=p.role, audit_seq=seq,
        payload=payload)
    return seq


# --- Deposit (O32, O67, R10-BR5) ----------------------------------------------------------------------


def _load_cash(conn, p: Principal, payment_id: UUID) -> tuple[dict, dict]:
    """Lock the case and its cash payment. Only PROVISIONAL cash can go on; the second manager gets a 409."""
    ref = conn.execute("SELECT case_id, lender_id FROM payment WHERE id = %s AND deleted_at IS NULL", (payment_id,)).fetchone()
    if ref is None or ref["lender_id"] != p.lender_id:
        raise ApiError(404, "NOT_FOUND", "No such payment.")
    load_scoped_case(conn, p, ref["case_id"])  # the branch of the L2 manager
    case = payments_service.lock_case(conn, p.lender_id, ref["case_id"])
    payment = conn.execute("SELECT * FROM payment WHERE id = %s FOR UPDATE", (payment_id,)).fetchone()
    if payment["source"] != "CASH":
        raise ApiError(422, "RULE_BLOCKED", "Only cash has a deposit. The gateway confirms online payments.",
                       rule_ids=["R10-BR1"])
    if payment["state"] != "PROVISIONAL":
        raise ApiError(409, "ALREADY_DONE", f"This cash payment is already {payment['state'].lower()}.")
    return case, payment


def _view(payment: dict) -> dict:
    return {k: payment[k] for k in _VIEW}


def confirm_deposit(conn, p: Principal, *, payment_id: UUID, bank_ref: str) -> dict:
    """O32: the bank has the money. The ledger, the case, the promise and the FINAL receipt change together (P3)."""
    bank_ref = bank_ref.strip()
    if not bank_ref:
        raise field_error("bank_ref", "REQUIRED", "Enter the bank reference of the deposit.")
    case, payment = _load_cash(conn, p, payment_id)
    confirmed = case_state.apply_confirmed_payment(
        conn, lender_id=p.lender_id, case_id=case["id"], amount=payment["amount"], source="CASH",
        payment_id=payment_id, bank_ref=bank_ref, decided_by=p.user_id)["payment"]
    receipt = receipts_service.issue(conn, payment=confirmed, case_before=case, kind="FINAL", method=None, label="")
    return {"payment": _view(confirmed),
            "receipt": {k: receipt[k] for k in ("id", "number", "kind", "language", "sent_via", "sent_at")}}


def reject_deposit(conn, p: Principal, *, payment_id: UUID, reason: str) -> dict:
    """O67: the amounts differ. The rejection is final, the reminders start again, and L1 gets the case (P4)."""
    reason = reason.strip()
    if not reason:
        raise field_error("reason", "REQUIRED", "Give the reason.")
    case, payment = _load_cash(conn, p, payment_id)
    rejected = conn.execute(
        """UPDATE payment SET state = 'REJECTED', reject_reason = %s, decided_by = %s, decided_at = %s
           WHERE id = %s RETURNING *""",
        (reason, p.user_id, classification.effective_now(conn, p.lender_id), payment_id),
    ).fetchone()
    updated = conn.execute(
        """UPDATE collection_case SET pending_amount = greatest(0, pending_amount - %s), version = version + 1
           WHERE id = %s RETURNING *""",
        (payment["amount"], case["id"]),
    ).fetchone()
    # The event has no reason: it is free text and can hold personal data (R15-BR2).
    _record(conn, updated, payment, p, action="PAYMENT_REJECTED", event_type="payment.rejected", reason=reason,
            payload={"amount": payment["amount"]})
    escalations_service.open_escalation(
        conn, case=case, cause="DEPOSIT_REJECTED", source_entity="payment", source_id=payment_id, level="L1",
        next_action="Find out why the deposit is different from the cash receipt")
    return _view(rejected)


def escalate_deposit(conn, lender_id: UUID, payment_id: UUID) -> None:
    """The hourly job: cash with no confirmed deposit after its time goes to the L2 manager, once (P5)."""
    ref = conn.execute("SELECT case_id FROM payment WHERE id = %s", (payment_id,)).fetchone()
    case = conn.execute("SELECT * FROM collection_case WHERE id = %s FOR UPDATE", (ref["case_id"],)).fetchone()
    # Read again with the lock: a manager can decide after the job made its list.
    late = conn.execute(
        """SELECT 1 FROM payment y WHERE y.id = %s AND y.state = 'PROVISIONAL' AND y.deposit_due_at < %s
             AND NOT EXISTS (SELECT 1 FROM escalation e WHERE e.source_id = y.id AND e.cause = 'DEPOSIT_OVERDUE')""",
        (payment_id, classification.effective_now(conn, lender_id)),
    ).fetchone()
    if late is None:
        return
    esc = escalations_service.open_escalation(
        conn, case=case, cause="DEPOSIT_OVERDUE", source_entity="payment", source_id=payment_id,
        next_action="Ask the agent for the deposit, then confirm or reject it")
    if esc is not None:
        outbox.emit(conn, lender_id=lender_id, event_type="deposit.overdue", entity="payment", entity_id=payment_id,
                    case_id=case["id"], case_version=case["version"], payload={})
