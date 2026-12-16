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
from . import (
    audit,
    case_state,
    classification,
    guard,
    notes_service,
    outbox,
    pii,
    rules_service,
    scoring,
    settings_service,
)
from .auth import Principal

SCHEMA_VERSION = 6  # bump when the pulled tables change shape: phones then resync in full (R07-BR7)
CURSOR_MAX_AGE = timedelta(days=30)  # R07-BR7
MAX_ROWS = 50  # R07-BR5
ActionType = Literal[
    "VISIT_CHECKIN", "OUTCOME", "PROMISE", "DISPUTE", "CASH", "NOTE_TEXT", "NOTE_VOICE", "MFI_MEETING", "CALL_REMINDER",
]
# Action types whose tables arrive with a later ticket (Build Plan §3.2). Until then the row is rejected
# with this reason and stays under "Failed" on the phone (R07-BR5).
NOT_BUILT = {
    "CASH": "TK-19",
}
# R04-BR13: captured before the reassignment, these stay on the case for the new owner.
KEPT_AFTER_REASSIGN = {"VISIT_CHECKIN", "NOTE_TEXT", "NOTE_VOICE"}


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


class VisitCheckinPayload(_Payload):
    lat: float | None = Field(default=None, ge=-90, le=90)
    lng: float | None = Field(default=None, ge=-180, le=180)
    accuracy_m: float | None = Field(default=None, ge=0)
    fix_source: Literal["FRESH", "LAST_KNOWN", "NONE"]
    mocked: bool = False


class NoteTextPayload(_Payload):
    language: str = Field(min_length=2, max_length=16)  # typed notes: any language and script (R20-BR1)
    text: str = Field(min_length=1, max_length=5000)
    captured_at: AwareDatetime


class NoteVoicePayload(_Payload):
    language: Literal["en", "hi", "mr"]  # R20-BR1
    consent_given: bool
    audio_sha256: str = Field(pattern=r"^[0-9a-f]{64}$")
    audio_bytes: int = Field(gt=0, le=notes_service.MAX_AUDIO_BYTES)  # R20-BR3
    duration_s: int = Field(gt=0, le=notes_service.MAX_DURATION_S)  # R20-BR3
    captured_at: AwareDatetime


class MfiMeetingPayload(_Payload):
    meeting_date: date
    attended: bool


def _parse(model: type[_Payload], payload: dict):
    try:
        return model.model_validate(payload)
    except ValidationError as exc:
        first = exc.errors()[0]
        raise Rejected(f"payload.{'.'.join(map(str, first['loc']))}: {first['msg']}") from None


def _record(
    conn, p: Principal, case: dict, action: str, entity: str, entity_id: UUID, payload: dict,
    *, row: dict | None = None, result: str = "OK", rule_ids: list[str] | None = None,
) -> int:
    return audit.record(
        conn, lender_id=p.lender_id, actor_id=p.user_id, actor_role=p.role, action=action, entity=entity,
        entity_id=entity_id, result=result, rule_ids=rule_ids, payload={"case_id": case["id"], **payload},
        org_unit_id=case["branch_id"],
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


def _accuracy_band(fix_source: str, accuracy_m: float | None) -> str:
    """R06-BR2: GOOD <= 50 m, WEAK 51-200 m, POOR > 200 m, NONE when fix_source = NONE."""
    if fix_source == "NONE" or accuracy_m is None:
        return "NONE"
    if accuracy_m <= 50:
        return "GOOD"
    if accuracy_m <= 200:
        return "WEAK"
    return "POOR"


def _open_visit_escalation(
    conn, p: Principal, case: dict, *, cause: str, visit_id: UUID, next_action: str,
) -> None:
    """Open an L2 escalation for a mocked visit (R06-BR4) or offline guard violation (R15-BR5)."""
    owner, level = case_state.manager_for(conn, lender_id=p.lender_id, branch_id=case["branch_id"], level="L2")
    if owner is None:
        return
    now = classification.effective_now(conn, p.lender_id)
    esc = conn.execute(
        """INSERT INTO escalation (
               lender_id, case_id, cause, source_entity, source_id, owner_user_id, level, next_action, due_at, state
           )
           VALUES (%s, %s, %s, 'visit', %s, %s, %s, %s, %s, 'OPEN')
           RETURNING *""",
        (p.lender_id, case["id"], cause, visit_id, owner, level, next_action, now + timedelta(days=3)),
    ).fetchone()
    seq = audit.record(
        conn, lender_id=p.lender_id, actor_id=case_state.SYSTEM_ACTOR_ID, actor_role="SYSTEM",
        action="ESCALATION_OPENED", entity="escalation", entity_id=esc["id"],
        payload={"case_id": case["id"], "cause": cause, "level": level, "owner_user_id": owner, "visit_id": visit_id},
        org_unit_id=case["branch_id"],
    )
    outbox.emit(
        conn, lender_id=p.lender_id, event_type="escalation.opened", entity="escalation", entity_id=esc["id"],
        case_id=case["id"], actor_id=case_state.SYSTEM_ACTOR_ID, actor_role="SYSTEM", audit_seq=seq,
        payload={"cause": cause, "level": level, "owner_user_id": owner, "visit_id": visit_id},
    )


def _apply_visit_checkin(
    conn, p: Principal, case: dict, row: dict, *, alloc: dict | None = None,
) -> tuple[UUID, str, list[str], list[dict]]:
    """E12, R06-BR1 to R06-BR7, R15-BR6/7: validate payload, flag anomalies, re-check CR-01/CR-03/CR-14."""
    body = _parse(VisitCheckinPayload, row["payload"])
    if row["uptime_ms"] is None or row["uptime_ms"] < 0:
        raise Rejected("uptime_ms is required and must be >= 0 (R06-BR1)")
    has_fix = body.fix_source in ("FRESH", "LAST_KNOWN")
    if has_fix:
        if body.lat is None or body.lng is None or body.accuracy_m is None or row["gps_time"] is None:
            raise Rejected("lat, lng, accuracy_m and gps_time are required when a GPS fix is present (R06-BR1)")
    elif any(v is not None for v in (body.lat, body.lng, body.accuracy_m, row["gps_time"])):
        raise Rejected("lat, lng, accuracy_m and gps_time must be omitted when fix_source is NONE (E12)")

    _ensure_no_conduct_block(conn, p.lender_id, case)
    band = _accuracy_band(body.fix_source, body.accuracy_m)
    distance_m = None
    if has_fix:
        dist_row = conn.execute(
            """SELECT round(ST_Distance(ST_SetSRID(ST_MakePoint(%s, %s), 4326)::geography, pc.centroid))::int AS d
               FROM borrower b LEFT JOIN pincode pc ON pc.pincode = b.pincode
               WHERE b.id = %s AND b.lender_id = %s""",
            (body.lng, body.lat, case["borrower_id"], p.lender_id),
        ).fetchone()
        distance_m = dist_row["d"] if dist_row is not None else None

    flags: list[str] = []
    if body.fix_source == "NONE":
        flags.append("NO_FIX")
    else:
        far_m = settings_service.far_visit_km(conn, p.lender_id) * 1000.0
        if distance_m is not None and (distance_m - float(body.accuracy_m)) > far_m:
            flags.append("FAR")
        if abs((row["gps_time"] - row["device_time"]).total_seconds()) > 300:
            flags.append("CLOCK_MISMATCH")
    if body.mocked:
        flags.append("MOCK_LOCATION")

    check_at = row["gps_time"] if has_fix else row["device_time"]
    rule_ids: list[str] = []
    rules = rules_service.ensure_portfolio_rules(
        conn, lender_id=p.lender_id, portfolio_id=case["portfolio_id"],
    )
    window = rules["CONTACT_WINDOW"]["params"]
    if not window["start"] <= check_at.astimezone(classification.IST).strftime("%H:%M") < window["end"]:
        rule_ids.append("CR-01")
    active_alloc = alloc or conn.execute(
        """SELECT visitable_from, notice_channel, notice_sent_at, posted_on
           FROM allocation WHERE case_id = %s AND lender_id = %s AND agent_id = %s AND state = 'ACTIVE' LIMIT 1""",
        (case["id"], p.lender_id, p.user_id),
    ).fetchone()
    if active_alloc is not None:
        if active_alloc.get("notice_channel") == "POST" and active_alloc.get("posted_on") is None and active_alloc.get("visitable_from") is None:
            rule_ids.append("CR-03")
        elif active_alloc.get("visitable_from") is not None and check_at < active_alloc["visitable_from"]:
            rule_ids.append("CR-03")
    if guard.mfi_visit_blocked(conn, rules=rules, lender_id=p.lender_id, borrower_id=case["borrower_id"]):
        rule_ids.extend(["R15-BR6", "CR-14"])

    borrower_row = conn.execute(
        "SELECT id, state FROM borrower WHERE id = %s AND lender_id = %s",
        (case["borrower_id"], p.lender_id),
    ).fetchone()
    warnings = guard.outbound_warnings(
        conn, lender_id=p.lender_id, borrower=borrower_row, caps=None, now=check_at,
        actor_id=p.user_id, actor_role=p.role, will_add_contact=False,
    )
    if band in ("WEAK", "POOR"):
        warnings.append({"rule_id": "R06-BR4", "message": f"GPS accuracy is {band} ({round(float(body.accuracy_m))} m)."})
    if "FAR" in flags:
        warnings.append({"rule_id": "R06-BR5", "message": f"Visit is {distance_m} m from pin-code centroid."})
    if "CLOCK_MISMATCH" in flags:
        warnings.append({"rule_id": "R06-BR6", "message": "GPS time and phone time differ by more than 5 minutes."})
    if "NO_FIX" in flags:
        warnings.append({"rule_id": "R06-BR3", "message": "No GPS fix captured for visit."})

    sync_result = "FLAGGED_VIOLATION" if rule_ids else "APPLIED"
    review_state = "FLAGGED" if flags else "NOT_FLAGGED"

    conn.execute(
        """INSERT INTO visit (
               id, lender_id, case_id, agent_id, lat, lng, geog, accuracy_m, accuracy_band,
               fix_source, mocked, gps_time, device_time, uptime_ms, distance_m,
               flags, sync_result, rule_ids, review_state
           )
           VALUES (
               %s, %s, %s, %s, %s, %s,
               CASE WHEN %s THEN ST_SetSRID(ST_MakePoint(%s, %s), 4326)::geography ELSE NULL END,
               %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s
           )""",
        (
            row["client_uuid"], p.lender_id, case["id"], p.user_id, body.lat, body.lng,
            has_fix, body.lng, body.lat,
            body.accuracy_m, band, body.fix_source, body.mocked, row["gps_time"], row["device_time"], row["uptime_ms"],
            distance_m, flags, sync_result, rule_ids, review_state,
        ),
    )

    event = {
        "fix_source": body.fix_source,
        "accuracy_band": band,
        "flags": flags,
        "distance_m": distance_m,
        **({"warnings": warnings} if warnings else {}),
    }
    audit_rules = list(dict.fromkeys([*rule_ids, *[w["rule_id"] for w in warnings]])) or None
    audit_result = "FLAGGED" if (flags or rule_ids) else "OK"
    seq = _record(
        conn, p, case, "VISIT_RECORDED", "visit", row["client_uuid"], event,
        row=row, result=audit_result, rule_ids=audit_rules,
    )
    outbox.emit(
        conn, lender_id=p.lender_id, event_type="visit.recorded", entity="visit", entity_id=row["client_uuid"],
        case_id=case["id"], case_version=case["version"], actor_id=p.user_id, actor_role=p.role,
        audit_seq=seq, payload=event,
    )
    if flags:
        outbox.emit(
            conn, lender_id=p.lender_id, event_type="visit.flagged", entity="visit", entity_id=row["client_uuid"],
            case_id=case["id"], case_version=case["version"], actor_id=p.user_id, actor_role=p.role,
            audit_seq=seq, payload={"flags": flags, "distance_m": distance_m, "accuracy_band": band, "fix_source": body.fix_source},
        )
    if "MOCK_LOCATION" in flags:
        _open_visit_escalation(
            conn, p, case, cause="FLAGGED_VISIT", visit_id=row["client_uuid"],
            next_action="Review mock-location check-in (R06-BR4)",
        )
    if rule_ids:
        outbox.emit(
            conn, lender_id=p.lender_id, event_type="guard.flagged_violation", entity="visit", entity_id=row["client_uuid"],
            case_id=case["id"], case_version=case["version"], actor_id=p.user_id, actor_role=p.role,
            audit_seq=seq, payload={"rule_ids": rule_ids, "action": "VISIT_CHECKIN"},
        )
        _open_visit_escalation(
            conn, p, case, cause="LATE_VIOLATION", visit_id=row["client_uuid"],
            next_action=f"Review offline visit check-in rule violation ({', '.join(rule_ids)})",
        )
    if case["status"] not in case_state.TERMINAL_STATUSES:
        if case["status"] == "OPEN":
            case_state.transition_case(
                conn, lender_id=p.lender_id, case_id=case["id"], to_status="IN_PROGRESS",
                cause="FIRST_CONTACT", actor_id=case_state.SYSTEM_ACTOR_ID, actor_role="SYSTEM",
            )
        scoring.score_case(
            conn, lender_id=p.lender_id, case_id=case["id"], trigger="VISIT_LOGGED",
            actor_id=p.user_id, actor_role=p.role,
        )
    return row["client_uuid"], sync_result, rule_ids, warnings


def _apply_mfi_meeting(conn, p: Principal, case: dict, row: dict) -> UUID:
    """E35, R15-BR6: record microfinance group-meeting attendance from M11."""
    body = _parse(MfiMeetingPayload, row["payload"])
    eff_today = classification.effective_today(conn, p.lender_id)
    cap_date = (row["gps_time"] or row["device_time"]).astimezone(classification.IST).date()
    if body.meeting_date > max(eff_today, cap_date):
        raise Rejected("meeting_date cannot be in the future (E35)")
    if conn.execute(
        "SELECT 1 FROM mfi_meeting WHERE borrower_id = %s AND meeting_date = %s AND deleted_at IS NULL",
        (case["borrower_id"], body.meeting_date),
    ).fetchone():
        raise Rejected("attendance for this borrower and date is already recorded (E35)")
    conn.execute(
        """INSERT INTO mfi_meeting
               (id, lender_id, case_id, borrower_id, agent_id, meeting_date, attended, device_time, gps_time)
           VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)""",
        (
            row["client_uuid"], p.lender_id, case["id"], case["borrower_id"], p.user_id,
            body.meeting_date, body.attended, row["device_time"], row["gps_time"],
        ),
    )
    event = {
        "borrower_id": case["borrower_id"],
        "meeting_date": body.meeting_date.isoformat(),
        "attended": body.attended,
    }
    seq = _record(
        conn, p, case, "MFI_MEETING_RECORDED", "mfi_meeting", row["client_uuid"], event,
        row=row, rule_ids=["R15-BR6"],
    )
    outbox.emit(
        conn, lender_id=p.lender_id, event_type="mfi_meeting.recorded", entity="mfi_meeting",
        entity_id=row["client_uuid"], case_id=case["id"], case_version=case["version"],
        actor_id=p.user_id, actor_role=p.role, audit_seq=seq, payload=event,
    )
    return row["client_uuid"]


def _apply_note(conn, p: Principal, case: dict, row: dict) -> UUID:
    """E13, R20-BR4, R20-BR8: a typed note is final; a voice note waits for its audio (O31, R07-BR8)."""
    voice = row["action_type"] == "NOTE_VOICE"
    body = _parse(NoteVoicePayload if voice else NoteTextPayload, row["payload"])
    if voice and not body.consent_given:
        raise Rejected("a voice note needs the borrower's consent; type the note instead (R20-BR4)")
    text = None if voice else body.text.strip()
    if not voice and not text:
        raise Rejected("payload.text is empty")
    if voice and conn.execute("SELECT 1 FROM note WHERE audio_sha256 = %s", (body.audio_sha256,)).fetchone():
        raise Rejected("this audio already belongs to another note (R07-BR8)")
    conn.execute(
        """INSERT INTO note (id, lender_id, case_id, agent_id, kind, language, text, consent_given, audio_sha256,
               audio_bytes, duration_s, state, captured_at, gps_time, retain_until)
           VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)""",
        (row["client_uuid"], p.lender_id, case["id"], p.user_id, "VOICE" if voice else "TEXT", body.language, text,
         True if voice else None, body.audio_sha256 if voice else None, body.audio_bytes if voice else None,
         body.duration_s if voice else None, "CAPTURED" if voice else "SYNCED", body.captured_at, row["gps_time"],
         guard.add_months(body.captured_at, 6) if voice else None),
    )
    # Never the note text in the audit chain or the event (R15-BR2).
    event = {"kind": "VOICE" if voice else "TEXT", "language": body.language, **({"consent_given": True} if voice else {})}
    seq = _record(conn, p, case, "NOTE_CAPTURED", "note", row["client_uuid"], event, row=row)
    outbox.emit(
        conn, lender_id=p.lender_id, event_type="note.captured", entity="note", entity_id=row["client_uuid"],
        case_id=case["id"], actor_id=p.user_id, actor_role=p.role, audit_seq=seq, payload=event,
    )
    return row["client_uuid"]


HANDLERS = {
    "NOTE_TEXT": _apply_note,
    "NOTE_VOICE": _apply_note,
    "VISIT_CHECKIN": _apply_visit_checkin,
    "OUTCOME": _apply_outcome,
    "PROMISE": _apply_promise,
    "DISPUTE": _apply_dispute,
    "MFI_MEETING": _apply_mfi_meeting,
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
    entity_id, reason, rule_ids, warnings = None, None, [], []
    reassigned_at, preserved = None, False
    allocation = case and conn.execute(
        """SELECT state, end_reason, ended_at, visitable_from, notice_channel, notice_sent_at, posted_on
           FROM allocation WHERE case_id = %s AND agent_id = %s AND state IN ('ACTIVE', 'ENDED')
           ORDER BY (state = 'ACTIVE') DESC, ended_at DESC NULLS LAST, updated_at DESC LIMIT 1""",
        (case["id"], p.user_id),
    ).fetchone()
    if allocation is None:
        result, reason = "REJECTED_INVALID", "the case is not allocated to you"
    # Paid or closed while the phone was offline: the event still goes into the timeline (R21-BR11).
    elif allocation["state"] != "ACTIVE" and allocation["end_reason"] not in ("PAID", "CLOSED"):
        result = "REJECTED_REASSIGNED"
        reassigned_at = allocation["ended_at"]
        if reassigned_at is not None:
            reason = f"Reassigned by your manager on {reassigned_at.astimezone(classification.IST).strftime('%d %b %Y')} (R04-BR13)"
        else:
            reason = "the case was reassigned (R04-BR13)"
        # R04-BR13: visits and notes captured before reassignment stay on the case for the new owner.
        capture_at = row["gps_time"] if row["gps_time"] is not None else row["device_time"]
        if (
            allocation["end_reason"] == "REASSIGNED"
            and row["action_type"] in KEPT_AFTER_REASSIGN
            and reassigned_at is not None
            and capture_at < reassigned_at
        ):
            try:
                with conn.transaction():
                    if row["action_type"] == "VISIT_CHECKIN":
                        entity_id, _visit_res, rule_ids, warnings = _apply_visit_checkin(
                            conn, p, case, row, alloc=allocation
                        )
                    else:
                        entity_id = HANDLERS[row["action_type"]](conn, p, case, row)
                preserved = True
            except Rejected as exc:
                result, reason = "REJECTED_INVALID", str(exc)
    elif row["action_type"] in NOT_BUILT:
        result, reason = "REJECTED_INVALID", f"{row['action_type']} is not accepted yet ({NOT_BUILT[row['action_type']]})"
    else:
        try:
            with conn.transaction():  # a savepoint: a rejected row leaves nothing behind
                outcome = HANDLERS[row["action_type"]](conn, p, case, row)
            if isinstance(outcome, tuple):
                if len(outcome) == 4:
                    entity_id, result, rule_ids, warnings = outcome
                else:
                    entity_id, result, rule_ids = outcome
            else:
                entity_id, result = outcome, "APPLIED"
        except Rejected as exc:
            result, reason = "REJECTED_INVALID", str(exc)

    conn.execute(
        """INSERT INTO sync_change (idempotency_key, lender_id, device_id, user_id, action_type, case_id, entity_id,
               result, reason)
           VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)""",
        (key, p.lender_id, p.device_id, p.user_id, row["action_type"], case and case["id"], entity_id, result, reason),
    )
    return {
        **out,
        "result": result,
        **({"entity_id": entity_id} if entity_id else {}),
        **({"reason": reason} if reason else {}),
        **({"rule_ids": rule_ids} if rule_ids else {}),
        **({"warnings": warnings} if warnings else {}),
        **({"reassigned_at": reassigned_at} if reassigned_at else {}),
        **({"preserved": True} if preserved else {}),
    }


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
                       ST_Y(pc_c.centroid::geometry)::float AS pin_lat,
                       ST_X(pc_c.centroid::geometry)::float AS pin_lng,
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
    "contact_attempts": """SELECT a.id, a.case_id, a.kind, a.channel, a.template_key, a.language, a.status,
                                  a.guard_result, a.rule_ids, a.call_duration_s, r.id AS recording_id,
                                  r.retain_until, a.sent_at, a.created_at, NULL::timestamptz AS deleted_at,
                                  a.case_id AS _case_id,
                                  GREATEST(a.created_at, coalesce(r.updated_at, a.created_at)) AS _changed_at
                           FROM contact_attempt a
                           LEFT JOIN recording r ON r.contact_attempt_id = a.id AND r.lender_id = a.lender_id""",
    "contact_outcomes": """SELECT id, case_id, contact_attempt_id, visit_id, who_reached, result, callback_at,
                                  CASE WHEN agent_id = %(me)s THEN note ELSE NULL END AS note,
                                  received_at, updated_at, deleted_at,
                                  case_id AS _case_id, updated_at AS _changed_at
                           FROM contact_outcome""",
    "visits": """SELECT id, case_id, (agent_id = %(me)s) AS is_mine,
                        lat::float AS lat, lng::float AS lng, accuracy_m::float AS accuracy_m,
                        accuracy_band, fix_source, mocked, gps_time, device_time, uptime_ms,
                        received_at, distance_m, flags, sync_result, rule_ids, updated_at, deleted_at,
                        case_id AS _case_id, updated_at AS _changed_at
                 FROM visit""",
    # Notes on the agent's cases with the latest transcript only: the history is L2 and above (R20-BR7).
    # The audio itself is never pulled (R07-BR3).
    "notes": """SELECT n.id, n.case_id, (n.agent_id = %(me)s) AS is_mine, n.kind, n.language, n.text, n.state,
                       n.transcribe_attempts, n.duration_s, n.captured_at, n.gps_time, n.uploaded_at,
                       (n.audio_ref IS NOT NULL) AS audio_uploaded, v.text AS transcript,
                       v.version AS transcript_version, n.updated_at, n.deleted_at,
                       n.case_id AS _case_id, GREATEST(n.updated_at, coalesce(v.created_at, n.updated_at)) AS _changed_at
                FROM note n
                LEFT JOIN LATERAL (SELECT text, version, created_at FROM transcript_version
                                   WHERE note_id = n.id ORDER BY version DESC LIMIT 1) v ON true""",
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
        "SELECT case_id, state, end_reason, ended_at, updated_at FROM allocation"
        " WHERE agent_id = %s AND lender_id = %s AND state IN ('ACTIVE', 'ENDED')",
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

    mfi_rows = conn.execute(
        """SELECT DISTINCT ON (m.id)
                  m.id, m.case_id, m.borrower_id, m.meeting_date, m.attended,
                  m.device_time, m.gps_time, m.created_at, m.updated_at, m.deleted_at
           FROM mfi_meeting m
           JOIN collection_case c ON c.borrower_id = m.borrower_id AND c.lender_id = m.lender_id
           WHERE c.id = ANY(%(scope)s)
             AND (%(since)s::timestamptz IS NULL OR m.updated_at > %(since)s OR c.id = ANY(%(new)s))
           ORDER BY m.id""",
        params,
    ).fetchall()
    changes["mfi_meetings"] = _split(mfi_rows)

    # Out of scope since the cursor (reassigned, paid, closed): a delete for this device (R07-BR3). The phone
    # keeps a case read-only instead while it still holds unsent rows for it (R04-BR13).
    reassigned_dates: dict[str, datetime] = {}
    if since is not None:
        left = {a["case_id"] for a in allocs if a["state"] == "ENDED" and a["updated_at"] > since} - set(scope)
        changes["cases"]["deleted"].extend(left)
        for a in allocs:
            if a["case_id"] in left and a["end_reason"] == "REASSIGNED" and a["ended_at"] is not None:
                reassigned_dates[str(a["case_id"])] = a["ended_at"]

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
                  ap.engaged_before_effective_date, ap.updated_at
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
    far_visit_km = settings_service.far_visit_km(conn, p.lender_id)
    return {
        "changes": changes,
        "timestamp": now,
        "effective_now": eff_now,
        "demo_mode": demo_mode,
        "far_visit_km": far_visit_km,
        **({"reassigned_dates": reassigned_dates} if reassigned_dates else {}),
    }
