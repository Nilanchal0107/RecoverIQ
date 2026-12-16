"""Authoritative Case State Machine and payment/dispute/escalation transitions (R21-BR1 to BR10, R18-BR3, State Machines §1)."""

from dataclasses import dataclass
from datetime import datetime, timedelta
from uuid import UUID

import psycopg

from ..core.errors import ApiError
from . import audit, classification, outbox, scoring

SYSTEM_ACTOR_ID = classification.SYSTEM_ACTOR_ID
OPEN_STATUSES = frozenset({"OPEN", "IN_PROGRESS", "PTP", "DISPUTED"})
TERMINAL_STATUSES = frozenset({"PAID", "CLOSED"})


@dataclass(frozen=True)
class TransitionRule:
    from_statuses: frozenset[str]
    to_statuses: frozenset[str]
    roles: frozenset[str]
    requires_reason: bool = False
    permission: str | None = None


# Every allowed R21-BR2 status transition, its listed cause, and its permitted actor roles (State Machines §1).
CAUSE_RULES: dict[str, TransitionRule] = {
    "FIRST_CONTACT": TransitionRule(frozenset({"OPEN"}), frozenset({"IN_PROGRESS"}), frozenset({"SYSTEM"})),
    "PROMISE_RECORDED": TransitionRule(frozenset({"OPEN", "IN_PROGRESS"}), frozenset({"PTP"}), frozenset({"AGENT", "L2"})),
    "PROMISE_BROKEN": TransitionRule(frozenset({"PTP"}), frozenset({"IN_PROGRESS"}), frozenset({"SYSTEM"})),
    "PROMISE_KEPT": TransitionRule(frozenset({"PTP"}), frozenset({"IN_PROGRESS"}), frozenset({"SYSTEM"})),
    "PROMISE_PARTIALLY_KEPT": TransitionRule(frozenset({"PTP"}), frozenset({"IN_PROGRESS"}), frozenset({"SYSTEM"})),
    "PROMISE_CANCELLED": TransitionRule(frozenset({"PTP"}), frozenset({"IN_PROGRESS"}), frozenset({"SYSTEM", "L2"})),
    "DISPUTE_RAISED": TransitionRule(frozenset({"OPEN", "IN_PROGRESS", "PTP"}), frozenset({"DISPUTED"}), frozenset({"AGENT", "L2"})),
    "DISPUTE_RESOLVED": TransitionRule(frozenset({"DISPUTED"}), frozenset({"OPEN", "IN_PROGRESS", "PTP"}), frozenset({"L2", "L1"})),
    "PAYMENT_CONFIRMED": TransitionRule(OPEN_STATUSES, frozenset({"PAID"}), frozenset({"SYSTEM"})),
    "CURED_PER_LENDER_FILE": TransitionRule(OPEN_STATUSES - frozenset({"DISPUTED"}), frozenset({"CLOSED"}), frozenset({"SYSTEM"})),
    "SETTLED": TransitionRule(OPEN_STATUSES, frozenset({"CLOSED"}), frozenset({"L1"}), requires_reason=True, permission="O51"),
    "WRITTEN_OFF": TransitionRule(OPEN_STATUSES, frozenset({"CLOSED"}), frozenset({"L1"}), requires_reason=True, permission="O51"),
    "REIMPORT_OVERDUE": TransitionRule(TERMINAL_STATUSES, frozenset({"OPEN"}), frozenset({"SYSTEM"})),
}

ALLOWED_EXTRA_COLUMNS = frozenset({
    "borrower_id",
    "portfolio_id",
    "dpd",
    "asset_tag",
    "default_flag",
    "default_rule_version_id",
    "overdue_amount",
    "pending_amount",
    "is_synthetic",
})


def _unrouted_track_updates(now: datetime) -> dict:
    """Clear active track & pin fields when a case enters or leaves terminal status (R03-BR5, R21-BR6)."""
    return {
        "track": "UNROUTED",
        "track_since": now,
        "track_pinned_until": None,
        "track_pin_reason": None,
        "track_pin_text": None,
        "track_pinned_by": None,
    }


def _close_open_escalations(conn, *, lender_id: UUID, case_id: UUID) -> None:
    conn.execute(
        "UPDATE escalation SET state = 'CLOSED' WHERE case_id = %s AND lender_id = %s AND state IN ('OPEN', 'ACTIONED')",
        (case_id, lender_id),
    )


def _settle_open_promises(conn, *, lender_id: UUID, case_id: UUID, state: str, judged_at: datetime) -> None:
    """Close any open promise in the same transaction when a case moves to PAID or CLOSED (R10-BR1, R11-BR3, C9)."""
    conn.execute(
        "UPDATE promise_to_pay SET state = %s, judged_at = %s WHERE case_id = %s AND lender_id = %s AND state = 'CREATED'",
        (state, judged_at, case_id, lender_id),
    )


def _ensure_cure_unblocked(conn, *, lender_id: UUID, case_id: UUID) -> None:
    """Reject CURED_PER_LENDER_FILE if provisional cash or an open dispute holds the cure (R01-BR6, C11)."""
    held_cash = conn.execute(
        "SELECT 1 FROM payment WHERE case_id = %s AND lender_id = %s AND source = 'CASH' AND state = 'PROVISIONAL' LIMIT 1",
        (case_id, lender_id),
    ).fetchone()
    held_dispute = conn.execute(
        "SELECT 1 FROM dispute WHERE case_id = %s AND lender_id = %s AND state = 'OPEN' LIMIT 1",
        (case_id, lender_id),
    ).fetchone()
    if held_cash or held_dispute:
        raise ApiError(
            422,
            "RULE_BLOCKED",
            "Pending cash receipt or open dispute holds cure for this case.",
            rule_ids=["R01-BR6"],
        )


def _resolve_dispute_target(conn, *, lender_id: UUID, case: dict, dispute_id: UUID | None, actor_id: UUID) -> tuple[str | None, bool]:
    """Validate dispute ownership and compute post-dispute target status (R21-BR2 C8, R11-BR8)."""
    if dispute_id is None:
        raise ApiError(422, "RULE_BLOCKED", "dispute_id is required to resolve a dispute.", rule_ids=["R21-BR2"])
    dispute = conn.execute(
        "SELECT * FROM dispute WHERE id = %s AND case_id = %s AND lender_id = %s FOR UPDATE",
        (dispute_id, case["id"], lender_id),
    ).fetchone()
    if dispute is None:
        raise ApiError(404, "NOT_FOUND", "No such dispute on this case.")
    if dispute["owner_user_id"] != actor_id:
        raise ApiError(403, "NOT_OWNER", "Only the dispute owner can resolve this dispute.")
    if dispute["state"] != "OPEN":
        raise ApiError(409, "ALREADY_DONE", "This dispute is already resolved.")
    other_open = conn.execute(
        "SELECT 1 FROM dispute WHERE case_id = %s AND lender_id = %s AND id <> %s AND state = 'OPEN' LIMIT 1",
        (case["id"], lender_id, dispute_id),
    ).fetchone()
    if other_open:
        return None, True
    open_promise = conn.execute(
        "SELECT 1 FROM promise_to_pay WHERE case_id = %s AND lender_id = %s AND state = 'CREATED' LIMIT 1",
        (case["id"], lender_id),
    ).fetchone()
    target = "PTP" if open_promise else (case["status_before_dispute"] or "IN_PROGRESS")
    return target, False


def transition_case(
    conn,
    *,
    lender_id: UUID,
    case_id: UUID,
    to_status: str,
    cause: str,
    actor_id: UUID,
    actor_role: str,
    expected_version: int | None = None,
    reason: str | None = None,
    dispute_id: UUID | None = None,
    extra_updates: dict | None = None,
    verified_permission: str | None = None,
) -> dict:
    """Apply one State Machines §1 transition to `collection_case`, checking actor, cause, version, and terminal guards."""
    rule = CAUSE_RULES.get(cause)
    if rule is None:
        raise ApiError(422, "RULE_BLOCKED", f"Unknown transition cause {cause}.", rule_ids=["R21-BR2"])

    case = conn.execute(
        "SELECT * FROM collection_case WHERE id = %s AND lender_id = %s FOR UPDATE",
        (case_id, lender_id),
    ).fetchone()
    if case is None:
        raise ApiError(404, "NOT_FOUND", "No such case.")

    actor_allowed = actor_role in rule.roles or (rule.permission is not None and verified_permission == rule.permission)
    if not actor_allowed:
        raise ApiError(403, "FORBIDDEN", "This actor cannot perform that case transition.")

    if expected_version is not None and case["version"] != expected_version:
        raise ApiError(409, "STALE_VERSION", "This case changed before your edit. Reload and try again.")

    if case["status"] in TERMINAL_STATUSES:
        if actor_role != "SYSTEM":
            raise ApiError(
                422,
                "STATUS_LOCKED",
                "Paid and closed cases cannot be changed by user actions.",
                rule_ids=["R21-BR5"],
            )
        if (to_status, cause) != ("OPEN", "REIMPORT_OVERDUE"):
            raise ApiError(422, "RULE_BLOCKED", "Only re-import can reopen a paid or closed case.", rule_ids=["R21-BR5"])

    if case["status"] not in rule.from_statuses or to_status not in rule.to_statuses:
        raise ApiError(
            422,
            "RULE_BLOCKED",
            f"Cannot transition from {case['status']} to {to_status} for {cause}.",
            rule_ids=["R21-BR2"],
        )
    cleaned_reason = reason.strip() if isinstance(reason, str) else reason
    needs_reason = rule.requires_reason or (cause == "PROMISE_CANCELLED" and actor_role != "SYSTEM")
    if needs_reason and not cleaned_reason:
        raise ApiError(400, "VALIDATION_FAILED", "A reason is required for this case action.")

    now = classification.effective_now(conn, lender_id)
    updates: dict = {"status": to_status}

    if cause == "DISPUTE_RAISED":
        updates["status_before_dispute"] = case["status"]
        updates["legal_hold"] = True
    elif cause == "DISPUTE_RESOLVED":
        resolved_target, still_held = _resolve_dispute_target(
            conn, lender_id=lender_id, case=case, dispute_id=dispute_id, actor_id=actor_id,
        )
        if still_held:
            return case
        if to_status != resolved_target:
            raise ApiError(
                422,
                "RULE_BLOCKED",
                f"Resolved dispute must restore case to {resolved_target}.",
                rule_ids=["R21-BR2"],
            )
        updates["status_before_dispute"] = None
        updates["legal_hold"] = False
    elif cause == "PAYMENT_CONFIRMED":
        updates.update({
            "paid_at": now,
            "close_reason": None,
            "status_before_dispute": None,
            "default_flag": False,
            **_unrouted_track_updates(now),
        })
        _close_open_escalations(conn, lender_id=lender_id, case_id=case_id)
        _settle_open_promises(conn, lender_id=lender_id, case_id=case_id, state="KEPT", judged_at=now)
    elif cause in ("CURED_PER_LENDER_FILE", "SETTLED", "WRITTEN_OFF"):
        if cause == "CURED_PER_LENDER_FILE":
            _ensure_cure_unblocked(conn, lender_id=lender_id, case_id=case_id)
            updates.update({"dpd": 0, "asset_tag": "STANDARD", "overdue_amount": 0})
        updates.update({
            "close_reason": cause,
            "closed_at": now,
            "status_before_dispute": None,
            "default_flag": False,
            **_unrouted_track_updates(now),
        })
        _close_open_escalations(conn, lender_id=lender_id, case_id=case_id)
        _settle_open_promises(conn, lender_id=lender_id, case_id=case_id, state="CANCELLED", judged_at=now)
    elif cause == "REIMPORT_OVERDUE":
        updates.update({
            "close_reason": None,
            "paid_at": None,
            "closed_at": None,
            "reopened_at": now,
            "status_before_dispute": None,
            **_unrouted_track_updates(now),
        })

    if extra_updates:
        disallowed = set(extra_updates) - ALLOWED_EXTRA_COLUMNS
        if disallowed:
            raise ValueError(f"Unsupported extra_updates columns: {sorted(disallowed)}")
        updates.update(extra_updates)

    assignments = ", ".join(f"{col} = %s" for col in updates)
    params = [*updates.values(), case_id, lender_id, case["version"]]
    updated = conn.execute(
        f"UPDATE collection_case SET {assignments}, version = version + 1 WHERE id = %s AND lender_id = %s AND version = %s RETURNING *",
        params,
    ).fetchone()
    if updated is None:
        raise ApiError(409, "STALE_VERSION", "This case changed concurrently. Reload and try again.")

    if updated["status"] in TERMINAL_STATUSES:
        # Every nudge that waits stops now (R08-BR6, R10-BR1).
        conn.execute(
            "UPDATE contact_attempt SET status = 'CANCELLED' WHERE case_id = %s AND lender_id = %s"
            " AND kind = 'NUDGE' AND status IN ('SCHEDULED', 'DEFERRED')",
            (case_id, lender_id),
        )
        from . import allocation_service  # local: allocation_service imports the message modules

        allocation_service.end_for_case(
            conn, lender_id=lender_id, case_id=case_id, reason=updated["status"], now=now,
            actor_id=actor_id, actor_role=actor_role,
        )

    action = "CASE_REOPENED" if cause == "REIMPORT_OVERDUE" else "CASE_STATUS_CHANGED"
    payload = {
        "case_id": case_id,
        "from": case["status"],
        "to": updated["status"],
        "cause": cause,
        "version": updated["version"],
    }
    if updated["close_reason"]:
        payload["close_reason"] = updated["close_reason"]
    seq = audit.record(
        conn,
        lender_id=case["lender_id"],
        actor_id=actor_id,
        actor_role=actor_role,
        action=action,
        entity="collection_case",
        entity_id=case_id,
        reason=cleaned_reason,
        payload=payload,
        org_unit_id=case["branch_id"],
    )
    outbox.emit(
        conn,
        lender_id=case["lender_id"],
        event_type="case.reopened" if cause == "REIMPORT_OVERDUE" else "case.status_changed",
        entity="collection_case",
        entity_id=case_id,
        case_id=case_id,
        case_version=updated["version"],
        actor_id=actor_id,
        actor_role=actor_role,
        audit_seq=seq,
        payload={
            "from": case["status"],
            "to": updated["status"],
            "cause": cause,
            **({"close_reason": updated["close_reason"]} if updated["close_reason"] else {}),
        },
    )
    promise_trigger = {
        "PROMISE_RECORDED": "PROMISE_CREATED",
        "PROMISE_KEPT": "PROMISE_KEPT",
        "PROMISE_BROKEN": "PROMISE_BROKEN",
    }.get(cause)
    if promise_trigger is not None:
        score_row = scoring.score_case(
            conn,
            lender_id=case["lender_id"],
            case_id=case_id,
            trigger=promise_trigger,
            actor_id=actor_id,
            actor_role=actor_role,
        )
        updated["latest_score_id"] = score_row["id"]
        updated["latest_score_value"] = score_row["value"]
    return updated


def _emit_and_score_payment(
    conn,
    *,
    lender_id: UUID,
    case_id: UUID,
    payment: dict,
    updated_case: dict,
    audit_seq: int,
    effective_amount: int,
    source: str,
    partial: bool,
    post_terminal: bool = False,
) -> dict:
    """Emit `payment.confirmed` and rescore the case in the same transaction (R02-BR6, R21-BR7)."""
    payload = {"amount": effective_amount, "source": source, "partial": partial}
    if post_terminal:
        payload["post_terminal"] = True
    else:
        payload["remaining_overdue"] = updated_case["overdue_amount"]
    outbox.emit(
        conn,
        lender_id=lender_id,
        event_type="payment.confirmed",
        entity="payment",
        entity_id=payment["id"],
        case_id=case_id,
        case_version=updated_case["version"],
        audit_seq=audit_seq,
        payload=payload,
    )
    score_row = scoring.score_case(
        conn, lender_id=lender_id, case_id=case_id, trigger="PAYMENT_CONFIRMED",
    )
    updated_case["latest_score_id"] = score_row["id"]
    updated_case["latest_score_value"] = score_row["value"]
    return {"payment": payment, "case": updated_case}


def apply_confirmed_payment(
    conn,
    *,
    lender_id: UUID,
    case_id: UUID,
    amount: int,
    source: str,
    gateway_payment_id: str | None = None,
    payment_id: UUID | None = None,
    bank_ref: str | None = None,
    decided_by: UUID | None = None,
    confirmed_at: datetime | None = None,
    credited_agent_id: UUID | None = None,
    payment_link_id: UUID | None = None,
) -> dict:
    """Confirm one digital or cash payment, lowering overdue_amount and checking sticky NPA & PAID transition (R10-BR1, R18-BR3, R21-BR5)."""
    if amount <= 0:
        raise ApiError(422, "OUT_OF_RANGE", "Confirmed payment amount must be positive.", rule_ids=["R10-BR1"])

    case = conn.execute(
        "SELECT * FROM collection_case WHERE id = %s AND lender_id = %s FOR UPDATE",
        (case_id, lender_id),
    ).fetchone()
    if case is None:
        raise ApiError(404, "NOT_FOUND", "No such case.")
    loan = conn.execute(
        "SELECT * FROM loan_account WHERE id = %s AND lender_id = %s",
        (case["loan_account_id"], lender_id),
    ).fetchone()
    now = confirmed_at or classification.effective_now(conn, lender_id)

    if payment_id is not None:
        existing = conn.execute(
            "SELECT * FROM payment WHERE id = %s AND case_id = %s AND lender_id = %s FOR UPDATE",
            (payment_id, case_id, lender_id),
        ).fetchone()
        if existing is None:
            raise ApiError(404, "NOT_FOUND", "No such payment.")
        if existing["source"] != "CASH":
            raise ApiError(422, "RULE_BLOCKED", "Only provisional cash receipts can be manually confirmed.", rule_ids=["R10-BR1"])
        if existing["state"] != "PROVISIONAL":
            raise ApiError(409, "ALREADY_DONE", "This payment has already been decided.")
        cleaned_ref = bank_ref.strip() if isinstance(bank_ref, str) else ""
        if not cleaned_ref or decided_by is None:
            raise ApiError(400, "VALIDATION_FAILED", "Cash confirmation requires bank_ref and decided_by.")
        payment = conn.execute(
            """
            UPDATE payment
            SET state = 'CONFIRMED', bank_ref = %s, decided_by = %s, decided_at = %s, confirmed_at = %s
            WHERE id = %s AND lender_id = %s
            RETURNING *
            """,
            (cleaned_ref, decided_by, now, now, payment_id, lender_id),
        ).fetchone()
        pending_delta = existing["amount"]
        effective_amount = existing["amount"]
    else:
        if source not in ("WEBHOOK", "POLL"):
            raise ApiError(422, "RULE_BLOCKED", "Cash payments must confirm a provisional receipt.", rule_ids=["R10-BR1"])
        cleaned_gid = gateway_payment_id.strip() if isinstance(gateway_payment_id, str) else ""
        if not cleaned_gid:
            raise ApiError(400, "VALIDATION_FAILED", "Digital payment confirmation requires gateway_payment_id.")
        try:
            payment = conn.execute(
                """
                INSERT INTO payment
                   (lender_id, case_id, borrower_id, source, amount, state, gateway_payment_id,
                    credited_agent_id, payment_link_id, bank_ref, decided_by, decided_at, confirmed_at)
                VALUES (%s, %s, %s, %s, %s, 'CONFIRMED', %s, %s, %s, %s, %s, %s, %s)
                RETURNING *
                """,
                (
                    lender_id,
                    case_id,
                    case["borrower_id"],
                    source,
                    amount,
                    cleaned_gid,
                    credited_agent_id,
                    payment_link_id,
                    bank_ref,
                    decided_by,
                    now if decided_by else None,
                    now,
                ),
            ).fetchone()
        except psycopg.errors.UniqueViolation:
            raise ApiError(409, "ALREADY_DONE", "This gateway payment was already posted.") from None
        pending_delta = 0
        effective_amount = amount

    new_pending = max(0, case["pending_amount"] - pending_delta)

    if case["status"] in TERMINAL_STATUSES:
        updated = conn.execute(
            "UPDATE collection_case SET pending_amount = %s, version = version + 1 WHERE id = %s AND lender_id = %s RETURNING *",
            (new_pending, case_id, lender_id),
        ).fetchone()
        seq = audit.record(
            conn,
            lender_id=lender_id,
            actor_id=SYSTEM_ACTOR_ID,
            actor_role="SYSTEM",
            action="PAYMENT_CONFIRMED",
            entity="payment",
            entity_id=payment["id"],
            result="FLAGGED",
            rule_ids=["R21-BR5"],
            payload={
                "case_id": case_id,
                "payment_id": payment["id"],
                "amount": effective_amount,
                "source": source,
                "case_status": case["status"],
                "flag": "POST_TERMINAL_PAYMENT",
                "version": updated["version"],
            },
            org_unit_id=case["branch_id"],
        )
        return _emit_and_score_payment(
            conn,
            lender_id=lender_id,
            case_id=case_id,
            payment=payment,
            updated_case=updated,
            audit_seq=seq,
            effective_amount=effective_amount,
            source=source,
            partial=False,
            post_terminal=True,
        )

    new_overdue = max(0, case["overdue_amount"] - effective_amount)
    overpaid = effective_amount > case["overdue_amount"]

    if new_overdue == 0:
        updated_case = transition_case(
            conn,
            lender_id=lender_id,
            case_id=case_id,
            to_status="PAID",
            cause="PAYMENT_CONFIRMED",
            actor_id=SYSTEM_ACTOR_ID,
            actor_role="SYSTEM",
            extra_updates={
                "dpd": 0,
                "asset_tag": "STANDARD",
                "overdue_amount": 0,
                "pending_amount": new_pending,
            },
        )
    else:
        rule = classification.ensure_default_rule(conn, lender_id=lender_id, portfolio_id=case["portfolio_id"])
        new_tag = classification.bucket_for_dpd(
            case["dpd"], current_asset_tag=case["asset_tag"], overdue_amount=new_overdue,
        )
        new_flag = classification.evaluate_default_flag(
            rule["params"], dpd=case["dpd"], missed_emis=loan["missed_emis"], overdue_amount=new_overdue,
        )
        target_rule_id = rule["id"] if (new_flag != case["default_flag"] or case["default_rule_version_id"] is None) else case["default_rule_version_id"]
        updated_case = conn.execute(
            """
            UPDATE collection_case
            SET overdue_amount = %s, pending_amount = %s, asset_tag = %s, default_flag = %s,
                default_rule_version_id = %s, version = version + 1
            WHERE id = %s AND lender_id = %s
            RETURNING *
            """,
            (new_overdue, new_pending, new_tag, new_flag, target_rule_id, case_id, lender_id),
        ).fetchone()
        classification.record_default_flag_change(
            conn, lender_id=lender_id, case=case, new_flag=new_flag, rule=rule, new_version=updated_case["version"],
        )

    seq = audit.record(
        conn,
        lender_id=lender_id,
        actor_id=SYSTEM_ACTOR_ID,
        actor_role="SYSTEM",
        action="PAYMENT_CONFIRMED",
        entity="payment",
        entity_id=payment["id"],
        result="FLAGGED" if overpaid else "OK",
        rule_ids=["R21-BR5"] if overpaid else None,
        payload={
            "case_id": case_id,
            "payment_id": payment["id"],
            "amount": effective_amount,
            "source": source,
            "remaining_overdue": new_overdue,
            "overpaid": overpaid,
            "version": updated_case["version"],
        },
        org_unit_id=case["branch_id"],
    )
    return _emit_and_score_payment(
        conn,
        lender_id=lender_id,
        case_id=case_id,
        payment=payment,
        updated_case=updated_case,
        audit_seq=seq,
        effective_amount=effective_amount,
        source=source,
        partial=new_overdue > 0,
    )


def manager_for(conn, *, lender_id: UUID, branch_id: UUID | None, level: str) -> tuple[UUID | None, str]:
    """The owner at `level` for a case's branch: its L2, else the L1 of its region, else any L1 (R17-BR3)."""
    if level == "L2" and branch_id is not None:
        row = conn.execute(
            "SELECT id FROM app_user WHERE lender_id = %s AND org_unit_id = %s AND role = 'L2' AND state = 'ACTIVE' ORDER BY id LIMIT 1",
            (lender_id, branch_id),
        ).fetchone()
        if row is not None:
            return row["id"], "L2"
    row = None
    if branch_id is not None:
        row = conn.execute(
            """SELECT u.id FROM app_user u
               JOIN org_unit b ON b.id = %s AND b.lender_id = u.lender_id
               WHERE u.lender_id = %s AND u.org_unit_id = b.parent_id AND u.role = 'L1' AND u.state = 'ACTIVE'
               ORDER BY u.id LIMIT 1""",
            (branch_id, lender_id),
        ).fetchone()
    if row is None:
        row = conn.execute(
            "SELECT id FROM app_user WHERE lender_id = %s AND role = 'L1' AND state = 'ACTIVE' ORDER BY id LIMIT 1",
            (lender_id,),
        ).fetchone()
    return (row["id"] if row else None), "L1"


def open_cure_held_escalation(conn, *, case: dict) -> dict:
    """Create or reuse an open CURE_HELD escalation for branch L2, falling back to regional/lender L1 (R01-BR6, R17-BR3)."""
    lender_id = case["lender_id"]
    existing = conn.execute(
        "SELECT * FROM escalation WHERE case_id = %s AND lender_id = %s AND cause = 'CURE_HELD' AND state IN ('OPEN', 'ACTIONED') LIMIT 1",
        (case["id"], lender_id),
    ).fetchone()
    if existing is not None:
        return existing
    owner, level = manager_for(conn, lender_id=lender_id, branch_id=case["branch_id"], level="L2")
    if owner is None:
        raise ApiError(422, "RULE_BLOCKED", "No active L2 or L1 manager available to own CURE_HELD escalation.", rule_ids=["R01-BR6"])
    now = classification.effective_now(conn, case["lender_id"])
    escalation = conn.execute(
        """
        INSERT INTO escalation (lender_id, case_id, cause, source_entity, source_id, owner_user_id, level, next_action, due_at, state)
        VALUES (%s, %s, 'CURE_HELD', 'collection_case', %s, %s, %s, 'Review cured lender row against pending cash or open dispute', %s, 'OPEN')
        RETURNING *
        """,
        (case["lender_id"], case["id"], case["id"], owner, level, now + timedelta(days=3)),
    ).fetchone()
    audit.record(
        conn,
        lender_id=case["lender_id"],
        actor_id=SYSTEM_ACTOR_ID,
        actor_role="SYSTEM",
        action="ESCALATION_OPENED",
        entity="escalation",
        entity_id=escalation["id"],
        payload={
            "case_id": case["id"],
            "cause": "CURE_HELD",
            "level": level,
            "owner_user_id": owner,
        },
        org_unit_id=case["branch_id"],
    )
    return escalation
