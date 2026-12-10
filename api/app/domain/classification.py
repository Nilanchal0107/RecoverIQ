"""DPD calculation, RBI SMA/NPA asset tags, and configurable default-flag evaluation (R01-BR4, R18-BR1 to R18-BR5)."""

from copy import deepcopy
from datetime import date, datetime, time, timedelta
import json
from uuid import UUID
from zoneinfo import ZoneInfo

from . import audit, outbox
from ..core.errors import ApiError

IST = ZoneInfo("Asia/Kolkata")
UTC = ZoneInfo("UTC")
SYSTEM_ACTOR_ID = UUID("00000000-0000-0000-0000-000000000000")

DEFAULT_RULE_PARAMS = {
    "missed_emis_gte": {"on": True, "value": 3},
    "dpd_gt": {"on": True, "value": 90},
    "overdue_amount_gte": {"on": False, "value": None},
}


def effective_now(conn, lender_id: UUID) -> datetime:
    """Current business timestamp in UTC, applying `simulated_offset` when demo mode is active (Data Model §1)."""
    row = conn.execute(
        "SELECT now() + CASE WHEN demo_mode THEN coalesce(simulated_offset, '0') ELSE interval '0' END AS ts"
        " FROM lender WHERE id = %s",
        (lender_id,),
    ).fetchone()
    if row is None:
        raise ApiError(404, "NOT_FOUND", "Lender not found.")
    return row["ts"]


def effective_today(conn, lender_id: UUID) -> date:
    """Current business date in India time (Asia/Kolkata), respecting simulated time in demo mode (R01-BR4)."""
    return effective_now(conn, lender_id).astimezone(IST).date()


def end_of_ist_day(day: date) -> datetime:
    """Exclusive upper bound (next day 00:00 IST, in UTC) for payments confirmed after `day` (Data Model §3 E8)."""
    return datetime.combine(day + timedelta(days=1), time.min, tzinfo=IST).astimezone(UTC)


def calculate_dpd(due_date: date, as_of_date: date, overdue_amount: int) -> int:
    """RBI day-end DPD count: due date is day 1; 0 when nothing is overdue (R01-BR4, R18-BR2)."""
    if overdue_amount <= 0:
        return 0
    return max(0, (as_of_date - due_date).days + 1)


def bucket_for_dpd(
    dpd: int,
    *,
    current_asset_tag: str | None = None,
    overdue_amount: int = 0,
    cure_held: bool = False,
) -> str:
    """Map DPD to RBI asset tag; NPA stays sticky until arrears are genuinely cleared (R18-BR1, R18-BR3, R01-BR6)."""
    if cure_held and current_asset_tag == "NPA":
        return "NPA"
    if overdue_amount <= 0:
        return "STANDARD"
    if current_asset_tag == "NPA":
        return "NPA"
    if dpd <= 0:
        return "STANDARD"
    if dpd <= 30:
        return "SMA_0"
    if dpd <= 60:
        return "SMA_1"
    if dpd <= 90:
        return "SMA_2"
    return "NPA"


def validate_default_rule_params(params: object) -> dict:
    """Validate E24 DefaultRule parameters against R18-BR4 bounds (overdue_amount_gte stored in paise)."""
    if not isinstance(params, dict):
        raise ApiError(422, "OUT_OF_RANGE", "Default rule params must be an object.", rule_ids=["R18-BR4"])
    bounds = {
        "missed_emis_gte": (1, 24),
        "dpd_gt": (1, 720),
        "overdue_amount_gte": (100, None),  # R18-BR4: >= ₹1 (100 paise)
    }
    if set(params) != set(bounds):
        raise ApiError(
            422,
            "OUT_OF_RANGE",
            "Default rule must specify missed_emis_gte, dpd_gt, and overdue_amount_gte.",
            rule_ids=["R18-BR4"],
        )
    cleaned: dict = {}
    for key, (minimum, maximum) in bounds.items():
        entry = params[key]
        if not isinstance(entry, dict) or set(entry) != {"on", "value"} or type(entry["on"]) is not bool:
            raise ApiError(422, "OUT_OF_RANGE", f"{key} must have boolean 'on' and integer 'value'.", rule_ids=["R18-BR4"])
        value = entry["value"]
        if entry["on"] or value is not None:
            if type(value) is not int or value < minimum or (maximum is not None and value > maximum):
                raise ApiError(422, "OUT_OF_RANGE", f"{key} is outside allowed bounds.", rule_ids=["R18-BR4"])
        cleaned[key] = {"on": entry["on"], "value": value}
    return cleaned


def ensure_default_rule(conn, *, lender_id: UUID, portfolio_id: UUID) -> dict:
    """Return the portfolio's active DefaultRule, inserting v1 defaults if none exists yet (R18-BR4)."""
    rule = conn.execute(
        "SELECT * FROM default_rule WHERE lender_id = %s AND portfolio_id = %s AND active",
        (lender_id, portfolio_id),
    ).fetchone()
    if rule is not None:
        return rule
    inserted = conn.execute(
        """
        INSERT INTO default_rule (lender_id, portfolio_id, version, params, active, created_by)
        VALUES (%s, %s, 1, %s::jsonb, true, NULL)
        ON CONFLICT (portfolio_id, version) DO NOTHING
        RETURNING *
        """,
        (lender_id, portfolio_id, json.dumps(deepcopy(DEFAULT_RULE_PARAMS), sort_keys=True)),
    ).fetchone()
    if inserted is not None:
        return inserted
    return conn.execute(
        "SELECT * FROM default_rule WHERE lender_id = %s AND portfolio_id = %s AND active",
        (lender_id, portfolio_id),
    ).fetchone()


def evaluate_default_flag(params: dict, *, dpd: int, missed_emis: int | None, overdue_amount: int) -> bool:
    """Evaluate ORed DefaultRule conditions; zero overdue never sets default_flag (R18-BR4, R18-BR5)."""
    if overdue_amount <= 0:
        return False
    missed_rule = params.get("missed_emis_gte") or {}
    if missed_rule.get("on") and missed_emis is not None and missed_emis >= missed_rule["value"]:
        return True
    dpd_rule = params.get("dpd_gt") or {}
    if dpd_rule.get("on") and dpd > dpd_rule["value"]:
        return True
    amount_rule = params.get("overdue_amount_gte") or {}
    if amount_rule.get("on") and overdue_amount >= amount_rule["value"]:
        return True
    return False


def record_default_flag_change(
    conn,
    *,
    lender_id: UUID,
    case: dict,
    new_flag: bool,
    rule: dict,
    new_version: int,
) -> None:
    """Write CASE_DEFAULT_FLAG_CHANGED audit event when a case's default_flag changes (R18-BR4)."""
    if new_flag == case["default_flag"]:
        return
    seq = audit.record(
        conn,
        lender_id=lender_id,
        actor_id=SYSTEM_ACTOR_ID,
        actor_role="SYSTEM",
        action="CASE_DEFAULT_FLAG_CHANGED",
        entity="collection_case",
        entity_id=case["id"],
        payload={
            "case_id": case["id"],
            "from": case["default_flag"],
            "to": new_flag,
            "default_rule_version_id": rule["id"],
            "default_rule_version": rule["version"],
            "version": new_version,
        },
        org_unit_id=case["branch_id"],
    )
    outbox.emit(
        conn,
        lender_id=lender_id,
        event_type="case.default_flag_changed",
        entity="collection_case",
        entity_id=case["id"],
        case_id=case["id"],
        case_version=new_version,
        audit_seq=seq,
        payload={
            "rule_version": rule["version"],
            "default_flag": new_flag,
        },
    )


def age_open_cases(conn, *, lender_id: UUID, as_of_date: date | None = None) -> int:
    """Recompute DPD, sticky RBI asset tag, and default flag for all open cases of a lender (R01-BR4, R18-BR1 to BR5)."""
    today = as_of_date or effective_today(conn, lender_id)
    rows = conn.execute(
        """
        SELECT c.*, l.oldest_unpaid_due_date, l.missed_emis,
               (
                 EXISTS (
                   SELECT 1 FROM payment p
                   WHERE p.case_id = c.id AND p.lender_id = c.lender_id
                     AND p.source = 'CASH' AND p.state = 'PROVISIONAL'
                 )
                 OR EXISTS (
                   SELECT 1 FROM dispute d
                   WHERE d.case_id = c.id AND d.lender_id = c.lender_id AND d.state = 'OPEN'
                 )
               ) AS cure_held
        FROM collection_case c
        JOIN loan_account l ON l.id = c.loan_account_id
        WHERE c.lender_id = %s
          AND c.status IN ('OPEN', 'IN_PROGRESS', 'PTP', 'DISPUTED')
        ORDER BY c.id
        FOR UPDATE OF c
        """,
        (lender_id,),
    ).fetchall()
    rules: dict[UUID, dict] = {}
    changed = 0
    for row in rows:
        if row["oldest_unpaid_due_date"] > today:
            continue
        pid = row["portfolio_id"]
        if pid not in rules:
            rules[pid] = ensure_default_rule(conn, lender_id=lender_id, portfolio_id=pid)
        rule = rules[pid]
        new_dpd = calculate_dpd(row["oldest_unpaid_due_date"], today, row["overdue_amount"])
        new_tag = bucket_for_dpd(
            new_dpd,
            current_asset_tag=row["asset_tag"],
            overdue_amount=row["overdue_amount"],
            cure_held=row["cure_held"],
        )
        new_flag = evaluate_default_flag(
            rule["params"], dpd=new_dpd, missed_emis=row["missed_emis"], overdue_amount=row["overdue_amount"],
        )
        flag_changed = new_flag != row["default_flag"]
        target_rule_id = rule["id"] if (flag_changed or row["default_rule_version_id"] is None) else row["default_rule_version_id"]
        if (new_dpd, new_tag, new_flag, target_rule_id) == (
            row["dpd"], row["asset_tag"], row["default_flag"], row["default_rule_version_id"],
        ):
            continue
        updated = conn.execute(
            """
            UPDATE collection_case
            SET dpd = %s, asset_tag = %s, default_flag = %s, default_rule_version_id = %s, version = version + 1
            WHERE id = %s AND lender_id = %s
            RETURNING version
            """,
            (new_dpd, new_tag, new_flag, target_rule_id, row["id"], lender_id),
        ).fetchone()
        seq = audit.record(
            conn,
            lender_id=lender_id,
            actor_id=SYSTEM_ACTOR_ID,
            actor_role="SYSTEM",
            action="CASE_AGED",
            entity="collection_case",
            entity_id=row["id"],
            payload={
                "case_id": row["id"],
                "as_of_date": today.isoformat(),
                "from_dpd": row["dpd"],
                "to_dpd": new_dpd,
                "from_asset_tag": row["asset_tag"],
                "to_asset_tag": new_tag,
                "version": updated["version"],
            },
            org_unit_id=row["branch_id"],
        )
        if new_tag != row["asset_tag"]:
            outbox.emit(
                conn,
                lender_id=lender_id,
                event_type="case.asset_tag_changed",
                entity="collection_case",
                entity_id=row["id"],
                case_id=row["id"],
                case_version=updated["version"],
                audit_seq=seq,
                payload={"from": row["asset_tag"], "to": new_tag},
            )
        record_default_flag_change(
            conn, lender_id=lender_id, case=row, new_flag=new_flag, rule=rule, new_version=updated["version"],
        )
        from . import scoring

        scoring.score_case(conn, lender_id=lender_id, case_id=row["id"], trigger="NIGHTLY_AGEING")
        changed += 1
    return changed


def evaluate_default_preview(
    conn,
    *,
    lender_id: UUID,
    portfolio_id: UUID,
    cleaned_params: dict,
    for_update: bool = False,
) -> tuple[list[tuple[dict, bool]], dict]:
    """Evaluate a cleaned DefaultRule parameter set over open cases in one portfolio (R18-BR4)."""
    now = effective_now(conn, lender_id)
    lock_sql = " FOR UPDATE OF c" if for_update else ""
    open_cases = conn.execute(
        f"""
        SELECT c.*, l.missed_emis
        FROM collection_case c
        JOIN loan_account l ON l.id = c.loan_account_id AND l.lender_id = c.lender_id
        WHERE c.lender_id = %s AND c.portfolio_id = %s
          AND c.status IN ('OPEN', 'IN_PROGRESS', 'PTP', 'DISPUTED')
        ORDER BY c.id{lock_sql}
        """,
        (lender_id, portfolio_id),
    ).fetchall()

    evaluated = [
        (
            row,
            evaluate_default_flag(
                cleaned_params,
                dpd=row["dpd"],
                missed_emis=row["missed_emis"],
                overdue_amount=row["overdue_amount"],
            ),
        )
        for row in open_cases
    ]
    would_set = 0
    would_clear = 0
    would_move_to_field = 0
    for row, new_flag in evaluated:
        if new_flag and not row["default_flag"]:
            would_set += 1
            is_pinned = row["track_pinned_until"] is not None and row["track_pinned_until"] > now
            if row["track"] != "FIELD" and row["status"] != "DISPUTED" and not is_pinned:
                would_move_to_field += 1
        elif not new_flag and row["default_flag"]:
            would_clear += 1

    preview = {"would_set": would_set, "would_clear": would_clear, "would_move_to_field": would_move_to_field}
    return evaluated, preview


def apply_default_rule(
    conn,
    *,
    lender_id: UUID,
    portfolio_id: UUID,
    actor_id: UUID,
    actor_role: str,
    params: dict,
) -> tuple[dict, int]:
    """Version a portfolio's DefaultRule and re-evaluate all open cases in the portfolio (R18-BR4, R18-BR5)."""
    from . import routing

    cleaned = validate_default_rule_params(params)
    portfolio = conn.execute(
        "SELECT id FROM portfolio WHERE id = %s AND lender_id = %s FOR UPDATE",
        (portfolio_id, lender_id),
    ).fetchone()
    if portfolio is None:
        raise ApiError(404, "NOT_FOUND", "Portfolio not found.")
    current = ensure_default_rule(conn, lender_id=lender_id, portfolio_id=portfolio_id)
    evaluated, preview = evaluate_default_preview(
        conn,
        lender_id=lender_id,
        portfolio_id=portfolio_id,
        cleaned_params=cleaned,
        for_update=True,
    )
    conn.execute(
        "UPDATE default_rule SET active = false WHERE portfolio_id = %s AND lender_id = %s AND active",
        (portfolio_id, lender_id),
    )
    new_rule = conn.execute(
        """
        INSERT INTO default_rule (lender_id, portfolio_id, version, params, preview, active, created_by)
        VALUES (%s, %s, %s, %s::jsonb, %s::jsonb, true, %s)
        RETURNING *
        """,
        (
            lender_id,
            portfolio_id,
            current["version"] + 1,
            json.dumps(cleaned, sort_keys=True),
            json.dumps(preview, sort_keys=True),
            actor_id,
        ),
    ).fetchone()
    audit.record(
        conn,
        lender_id=lender_id,
        actor_id=actor_id,
        actor_role=actor_role,
        action="DEFAULT_RULE_CHANGED",
        entity="default_rule",
        entity_id=new_rule["id"],
        payload={
            "portfolio_id": portfolio_id,
            "old_version": current["version"],
            "new_version": new_rule["version"],
            "preview": preview,
        },
    )

    changed = 0
    for row, new_flag in evaluated:
        if new_flag == row["default_flag"]:
            continue
        updated = conn.execute(
            """
            UPDATE collection_case
            SET default_flag = %s, default_rule_version_id = %s, version = version + 1
            WHERE id = %s AND lender_id = %s
            RETURNING version
            """,
            (new_flag, new_rule["id"], row["id"], lender_id),
        ).fetchone()
        record_default_flag_change(
            conn, lender_id=lender_id, case=row, new_flag=new_flag, rule=new_rule, new_version=updated["version"],
        )
        routing.evaluate_track(
            conn,
            lender_id=lender_id,
            case_id=row["id"],
            actor_id=SYSTEM_ACTOR_ID,
            actor_role="SYSTEM",
            trigger_cause="DEFAULT_FLAG",
            bump_version=False,
        )
        changed += 1
    return new_rule, changed
