"""Track decision engine and manager overrides (R03-BR1 to R03-BR5, R18-BR5, State Machines §4)."""

from datetime import datetime, timedelta
from uuid import UUID

from ..core.errors import ApiError
from . import audit, classification, outbox, rules_service
from .auth import Principal
from .scope import load_scoped_case

SYSTEM_ACTOR_ID = classification.SYSTEM_ACTOR_ID
DEFAULT_TRACK_THRESHOLD = rules_service.DEFAULT_TRACK_THRESHOLD
OVERRIDE_PIN_DAYS = 30
DIGITAL_SELF_CURE_DAYS = 14
BROKEN_PROMISE_WINDOW_DAYS = 60
TERMINAL_STATUSES = frozenset({"PAID", "CLOSED"})
OVERRIDE_REASON_CODES = frozenset({"HARDSHIP", "RELATIONSHIP", "WRONG_SCORE", "OTHER"})


def get_track_threshold(conn, *, lender_id: UUID, portfolio_id: UUID) -> int:
    """Return the active TRACK_THRESHOLD integer (default 70) for a portfolio (R03-BR2)."""
    row = conn.execute(
        """
        SELECT params FROM portfolio_rule
        WHERE lender_id = %s AND portfolio_id = %s AND kind = 'TRACK_THRESHOLD' AND active AND deleted_at IS NULL
        """,
        (lender_id, portfolio_id),
    ).fetchone()
    if row is None:
        row = rules_service.ensure_portfolio_rules(conn, lender_id=lender_id, portfolio_id=portfolio_id)[
            "TRACK_THRESHOLD"
        ]
    return int(row["params"]["threshold"])


def _enabled_channels(conn, *, lender_id: UUID) -> list[str]:
    """Return channel keys currently enabled for the lender (R08-BR1, Business Rules §6.1)."""
    setting = conn.execute(
        "SELECT value FROM lender_setting WHERE lender_id = %s AND key = 'channel_switches' AND active",
        (lender_id,),
    ).fetchone()
    if setting is not None and isinstance(setting["value"], dict):
        switches = setting["value"]
    else:
        lender = conn.execute("SELECT demo_mode FROM lender WHERE id = %s", (lender_id,)).fetchone()
        demo = bool(lender and lender["demo_mode"])
        switches = {"sms": True, "email": True, "whatsapp": demo}
    return [ch for ch in ("sms", "email", "whatsapp") if bool(switches.get(ch, False))]


def _all_enabled_channels_opted_out(conn, *, lender_id: UUID, borrower_id: UUID) -> bool:
    """Return True if the borrower opted out of every channel enabled for the lender (R03-BR3, R08-BR6)."""
    enabled = _enabled_channels(conn, lender_id=lender_id)
    if not enabled:
        return False
    borrower = conn.execute(
        """
        SELECT sms_opt_out_at, email_opt_out_at, whatsapp_opt_out_at
        FROM borrower
        WHERE id = %s AND lender_id = %s
        """,
        (borrower_id, lender_id),
    ).fetchone()
    if borrower is None:
        return False
    return all(borrower[f"{ch}_opt_out_at"] is not None for ch in enabled)


def _self_cure_failure_cause(conn, *, lender_id: UUID, case: dict, now: datetime) -> str | None:
    """Check R03-BR3 automatic DIGITAL -> FIELD triggers."""
    window_60d = now - timedelta(days=BROKEN_PROMISE_WINDOW_DAYS)
    broken_row = conn.execute(
        """
        SELECT count(*) AS cnt
        FROM promise_to_pay
        WHERE case_id = %s AND lender_id = %s AND state = 'BROKEN' AND deleted_at IS NULL
          AND coalesce(judged_at, created_at) >= %s
          AND coalesce(judged_at, created_at) <= %s
        """,
        (case["id"], lender_id, window_60d, now),
    ).fetchone()
    if int(broken_row["cnt"] or 0) >= 2:
        return "SECOND_BROKEN_PROMISE"

    if _all_enabled_channels_opted_out(conn, lender_id=lender_id, borrower_id=case["borrower_id"]):
        return "OPTOUT"

    if (
        case["track"] == "DIGITAL"
        and case["track_since"] is not None
        and (now - case["track_since"]) >= timedelta(days=DIGITAL_SELF_CURE_DAYS)
    ):
        has_confirmed_payment = (
            conn.execute(
                """
                SELECT 1 FROM payment
                WHERE case_id = %s AND lender_id = %s AND state = 'CONFIRMED'
                  AND confirmed_at >= %s
                LIMIT 1
                """,
                (case["id"], lender_id, case["track_since"]),
            ).fetchone()
            is not None
        )
        has_open_promise = (
            conn.execute(
                """
                SELECT 1 FROM promise_to_pay
                WHERE case_id = %s AND lender_id = %s AND state = 'CREATED' AND deleted_at IS NULL
                LIMIT 1
                """,
                (case["id"], lender_id),
            ).fetchone()
            is not None
        )
        if not has_confirmed_payment and not has_open_promise:
            return "DAY_14"

    return None


def _record_track_change(
    conn,
    *,
    lender_id: UUID,
    case: dict,
    from_track: str,
    to_track: str,
    new_version: int,
    cause: str,
    actor_id: UUID,
    actor_role: str,
    rule_ids: list[str],
    emit_audit: bool = True,
) -> None:
    audit_seq = None
    if emit_audit:
        audit_seq = audit.record(
            conn,
            lender_id=lender_id,
            actor_id=actor_id,
            actor_role=actor_role,
            action="CASE_TRACK_CHANGED",
            entity="collection_case",
            entity_id=case["id"],
            rule_ids=rule_ids,
            payload={
                "case_id": case["id"],
                "from": from_track,
                "to": to_track,
                "cause": cause,
                "version": new_version,
            },
            org_unit_id=case["branch_id"],
        )
    outbox.emit(
        conn,
        lender_id=lender_id,
        event_type="case.track_changed",
        entity="collection_case",
        entity_id=case["id"],
        case_id=case["id"],
        case_version=new_version,
        actor_id=actor_id,
        actor_role=actor_role,
        audit_seq=audit_seq,
        payload={"from": from_track, "to": to_track, "cause": cause},
    )


def evaluate_track(
    conn,
    *,
    lender_id: UUID,
    case_id: UUID,
    actor_id: UUID = SYSTEM_ACTOR_ID,
    actor_role: str = "SYSTEM",
    trigger_cause: str | None = None,
    bump_version: bool = False,
) -> bool:
    """Re-evaluate automatic track routing for one case (R03-BR2, R03-BR3, R03-BR5, R18-BR5).

    Returns True when `collection_case.track` changed. Callers inside a status/rule mutation pass
    `bump_version=False` so a single operation advances `version` once; standalone jobs pass `True`.
    """
    case = conn.execute(
        "SELECT * FROM collection_case WHERE id = %s AND lender_id = %s FOR UPDATE",
        (case_id, lender_id),
    ).fetchone()
    if case is None:
        raise ApiError(404, "NOT_FOUND", "No such case.")

    now = classification.effective_now(conn, lender_id)

    # R03-BR5: PAID and CLOSED cases leave both tracks; DISPUTED keeps its current track.
    if case["status"] in TERMINAL_STATUSES:
        if case["track"] == "UNROUTED":
            return False
        version_sql = ", version = version + 1" if bump_version else ""
        updated = conn.execute(
            f"""
            UPDATE collection_case
            SET track = 'UNROUTED', track_since = %s,
                track_pinned_until = NULL, track_pin_reason = NULL,
                track_pin_text = NULL, track_pinned_by = NULL{version_sql}
            WHERE id = %s AND lender_id = %s
            RETURNING version
            """,
            (now, case_id, lender_id),
        ).fetchone()
        _record_track_change(
            conn,
            lender_id=lender_id,
            case=case,
            from_track=case["track"],
            to_track="UNROUTED",
            new_version=updated["version"],
            cause="TERMINAL",
            actor_id=actor_id,
            actor_role=actor_role,
            rule_ids=["R03-BR5"],
        )
        return True

    if case["status"] == "DISPUTED":
        return False

    # R03-BR4: active override pin suspends automatic moves; clear expired pin columns once 30 days pass.
    if case["track_pinned_until"] is not None:
        if case["track_pinned_until"] > now:
            return False
        conn.execute(
            """
            UPDATE collection_case
            SET track_pinned_until = NULL, track_pin_reason = NULL,
                track_pin_text = NULL, track_pinned_by = NULL
            WHERE id = %s AND lender_id = %s
            """,
            (case_id, lender_id),
        )

    # R03-BR3: FIELD never moves back to DIGITAL automatically.
    if case["track"] == "FIELD":
        return False

    threshold = get_track_threshold(conn, lender_id=lender_id, portfolio_id=case["portfolio_id"])
    score_val = case["latest_score_value"]
    field_cause: str | None = None
    rule_ids = ["R03-BR2"]

    if case["default_flag"]:
        field_cause = trigger_cause or "DEFAULT_FLAG"
        rule_ids = ["R03-BR2", "R18-BR5"]
    elif score_val is not None and int(score_val) >= threshold:
        field_cause = trigger_cause or "AUTO"
    else:
        sc_cause = _self_cure_failure_cause(conn, lender_id=lender_id, case=case, now=now)
        if sc_cause is not None:
            field_cause = sc_cause
            rule_ids = ["R03-BR3"]

    if field_cause is not None:
        target_track = "FIELD"
        cause = field_cause
    elif case["track"] == "UNROUTED" and score_val is not None:
        target_track = "DIGITAL"
        cause = trigger_cause or "AUTO"
    else:
        return False

    if target_track == case["track"]:
        return False

    version_sql = ", version = version + 1" if bump_version else ""
    updated = conn.execute(
        f"""
        UPDATE collection_case
        SET track = %s, track_since = %s{version_sql}
        WHERE id = %s AND lender_id = %s
        RETURNING version
        """,
        (target_track, now, case_id, lender_id),
    ).fetchone()
    _record_track_change(
        conn,
        lender_id=lender_id,
        case=case,
        from_track=case["track"],
        to_track=target_track,
        new_version=updated["version"],
        cause=cause,
        actor_id=actor_id,
        actor_role=actor_role,
        rule_ids=rule_ids,
    )
    return True


def _guard_writable_case(conn, p: Principal, case_id: UUID, expected_version: int) -> dict:
    case = load_scoped_case(conn, p, case_id, for_update=True)
    if case["version"] != expected_version:
        raise ApiError(409, "STALE_VERSION", "This case changed before your edit. Reload and try again.")
    if case["status"] in TERMINAL_STATUSES:
        raise ApiError(
            422,
            "STATUS_LOCKED",
            "Paid and closed cases cannot change track.",
            rule_ids=["R03-BR5", "R21-BR5"],
        )
    return case


def override_track(
    conn,
    p: Principal,
    *,
    case_id: UUID,
    expected_version: int,
    track: str,
    reason_code: str,
    reason_text: str | None = None,
) -> dict:
    """Pin a case's track for 30 days with an audited reason code (O5, R03-BR4)."""
    if track not in ("DIGITAL", "FIELD"):
        raise ApiError(400, "VALIDATION_FAILED", "track must be DIGITAL or FIELD.")
    if reason_code not in OVERRIDE_REASON_CODES:
        raise ApiError(400, "VALIDATION_FAILED", "Invalid track override reason code.")
    cleaned_text = reason_text.strip() if isinstance(reason_text, str) and reason_text.strip() else None
    if reason_code == "OTHER" and not cleaned_text:
        raise ApiError(400, "VALIDATION_FAILED", "reason_text is required when reason_code is OTHER.")

    case = _guard_writable_case(conn, p, case_id, expected_version)
    now = classification.effective_now(conn, p.lender_id)
    pinned_until = now + timedelta(days=OVERRIDE_PIN_DAYS)
    prev_track = case["track"]

    updated = conn.execute(
        """
        UPDATE collection_case
        SET track = %s,
            track_since = CASE WHEN track IS DISTINCT FROM %s THEN %s ELSE track_since END,
            track_pinned_until = %s,
            track_pin_reason = %s,
            track_pin_text = %s,
            track_pinned_by = %s,
            version = version + 1
        WHERE id = %s AND lender_id = %s
        RETURNING *
        """,
        (
            track,
            track,
            now,
            pinned_until,
            reason_code,
            cleaned_text,
            p.user_id,
            case_id,
            p.lender_id,
        ),
    ).fetchone()

    seq = audit.record(
        conn,
        lender_id=p.lender_id,
        actor_id=p.user_id,
        actor_role=p.role,
        action="TRACK_OVERRIDE_SET",
        entity="collection_case",
        entity_id=case_id,
        rule_ids=["R03-BR4"],
        reason=cleaned_text or reason_code,
        payload={
            "case_id": case_id,
            "from": prev_track,
            "to": track,
            "reason_code": reason_code,
            "pinned_until": pinned_until.isoformat(),
            "version": updated["version"],
        },
        org_unit_id=case["branch_id"],
    )
    outbox.emit(
        conn,
        lender_id=p.lender_id,
        event_type="track.override_set",
        entity="collection_case",
        entity_id=case_id,
        case_id=case_id,
        case_version=updated["version"],
        actor_id=p.user_id,
        actor_role=p.role,
        audit_seq=seq,
        payload={
            "track": track,
            "reason_code": reason_code,
            "pinned_until": pinned_until.isoformat(),
        },
    )
    if prev_track != track:
        _record_track_change(
            conn,
            lender_id=p.lender_id,
            case=case,
            from_track=prev_track,
            to_track=track,
            new_version=updated["version"],
            cause="OVERRIDE",
            actor_id=p.user_id,
            actor_role=p.role,
            rule_ids=["R03-BR4"],
            emit_audit=False,
        )
    return updated


def clear_track_override(conn, p: Principal, *, case_id: UUID, expected_version: int) -> dict:
    """Clear a manager track pin and immediately resume automatic routing (O50, R03-BR4)."""
    case = _guard_writable_case(conn, p, case_id, expected_version)
    prev_reason = case["track_pin_reason"]
    updated = conn.execute(
        """
        UPDATE collection_case
        SET track_pinned_until = NULL,
            track_pin_reason = NULL,
            track_pin_text = NULL,
            track_pinned_by = NULL,
            version = version + 1
        WHERE id = %s AND lender_id = %s
        RETURNING *
        """,
        (case_id, p.lender_id),
    ).fetchone()

    seq = audit.record(
        conn,
        lender_id=p.lender_id,
        actor_id=p.user_id,
        actor_role=p.role,
        action="TRACK_OVERRIDE_CLEARED",
        entity="collection_case",
        entity_id=case_id,
        rule_ids=["R03-BR4"],
        payload={
            "case_id": case_id,
            "track": updated["track"],
            "previous_reason_code": prev_reason,
            "version": updated["version"],
        },
        org_unit_id=case["branch_id"],
    )

    # Clear first so evaluate_track sees an unpinned case and resumes R03-BR2/BR3 rules (R03-AC3).
    evaluate_track(
        conn,
        lender_id=p.lender_id,
        case_id=case_id,
        actor_id=p.user_id,
        actor_role=p.role,
        trigger_cause="CLEAR_OVERRIDE",
        bump_version=False,
    )
    final_case = conn.execute(
        "SELECT * FROM collection_case WHERE id = %s AND lender_id = %s",
        (case_id, p.lender_id),
    ).fetchone()

    outbox.emit(
        conn,
        lender_id=p.lender_id,
        event_type="track.override_cleared",
        entity="collection_case",
        entity_id=case_id,
        case_id=case_id,
        case_version=final_case["version"],
        actor_id=p.user_id,
        actor_role=p.role,
        audit_seq=seq,
        payload={
            "track": final_case["track"],
            "previous_reason_code": prev_reason,
        },
    )
    return final_case
