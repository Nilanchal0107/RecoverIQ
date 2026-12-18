"""Portfolio rules, track threshold, and default-rule preview/confirm service (O94, O17, O73, O21)."""

import json
import re
from uuid import UUID

from ..core.errors import ApiError
from . import audit, classification, outbox, scoring
from .auth import Principal

_HHMM_RE = re.compile(r"^([01]\d|2[0-3]):([0-5]\d)$")
DEFAULT_TRACK_THRESHOLD = 70
PORTFOLIO_RULE_KINDS = frozenset({"TRACK_THRESHOLD", "CONTACT_WINDOW", "CONTACT_CAPS", "MFI_MEETING_GATE"})
PORTFOLIO_RULE_META = {
    "TRACK_THRESHOLD": (["R03-BR2"], lambda _product: {"threshold": DEFAULT_TRACK_THRESHOLD}),
    "CONTACT_WINDOW": (
        ["CR-01", "R15-BR5"],
        lambda product: {"start": "09:00", "end": "18:00"} if product == "MFI" else {"start": "08:00", "end": "19:00"},
    ),
    "CONTACT_CAPS": (["CR-06", "R15-BR5"], lambda _product: {"daily": 3, "weekly": 10}),
    "MFI_MEETING_GATE": (["R15-BR6"], lambda product: {"enabled": product == "MFI"}),
}


def ensure_portfolio_rules(conn, *, lender_id: UUID, portfolio_id: UUID) -> dict[str, dict]:
    """Ensure active v1 PortfolioRule rows (E21) exist for one portfolio and return them keyed by kind."""
    portfolio = conn.execute(
        "SELECT id, product FROM portfolio WHERE id = %s AND lender_id = %s",
        (portfolio_id, lender_id),
    ).fetchone()
    if portfolio is None:
        raise ApiError(404, "NOT_FOUND", "Portfolio not found.")

    rows = conn.execute(
        """
        SELECT * FROM portfolio_rule
        WHERE lender_id = %s AND portfolio_id = %s AND active AND deleted_at IS NULL
        """,
        (lender_id, portfolio_id),
    ).fetchall()
    by_kind = {row["kind"]: row for row in rows}
    if len(by_kind) == len(PORTFOLIO_RULE_META):
        return by_kind

    for kind, (rule_ids, default_fn) in PORTFOLIO_RULE_META.items():
        if kind in by_kind:
            continue
        params = default_fn(portfolio["product"])
        inserted = conn.execute(
            """
            INSERT INTO portfolio_rule (lender_id, portfolio_id, kind, version, params, rule_ids, active, created_by)
            VALUES (%s, %s, %s, 1, %s::jsonb, %s, true, NULL)
            ON CONFLICT (portfolio_id, kind, version) DO NOTHING
            RETURNING *
            """,
            (lender_id, portfolio_id, kind, json.dumps(params, sort_keys=True), rule_ids),
        ).fetchone()
        if inserted is not None:
            by_kind[kind] = inserted

    if len(by_kind) < len(PORTFOLIO_RULE_META):
        refreshed = conn.execute(
            """
            SELECT * FROM portfolio_rule
            WHERE lender_id = %s AND portfolio_id = %s AND active AND deleted_at IS NULL
            """,
            (lender_id, portfolio_id),
        ).fetchall()
        by_kind = {row["kind"]: row for row in refreshed}
    return by_kind


def _parse_hhmm_minutes(raw: object, *, field: str) -> int:
    if not isinstance(raw, str) or not _HHMM_RE.match(raw):
        raise ApiError(
            422,
            "OUT_OF_RANGE",
            f"Contact window {field} must be HH:MM inside 08:00-19:00.",
            rule_ids=["CR-01", "R15-BR5"],
        )
    hh, mm = raw.split(":")
    return int(hh) * 60 + int(mm)


def validate_portfolio_rule_params(kind: str, params: object) -> dict:
    """Validate E21 PortfolioRule parameters per Business Rules Catalogue §6.1."""
    if kind not in PORTFOLIO_RULE_KINDS:
        raise ApiError(404, "NOT_FOUND", f"Unknown portfolio rule kind {kind}.")
    if not isinstance(params, dict):
        raise ApiError(422, "OUT_OF_RANGE", "Rule params must be an object.")

    if kind == "TRACK_THRESHOLD":
        if set(params) != {"threshold"}:
            raise ApiError(
                422,
                "OUT_OF_RANGE",
                "TRACK_THRESHOLD requires exactly {threshold}.",
                rule_ids=["R03-BR2"],
            )
        threshold = params["threshold"]
        if isinstance(threshold, bool) or not isinstance(threshold, int) or threshold < 0 or threshold > 100:
            raise ApiError(
                422,
                "OUT_OF_RANGE",
                "TRACK_THRESHOLD threshold must be an integer between 0 and 100.",
                rule_ids=["R03-BR2"],
            )
        return {"threshold": threshold}

    if kind == "CONTACT_WINDOW":
        if set(params) != {"start", "end"}:
            raise ApiError(
                422,
                "OUT_OF_RANGE",
                "CONTACT_WINDOW requires start and end.",
                rule_ids=["CR-01", "R15-BR5"],
            )
        start_m = _parse_hhmm_minutes(params["start"], field="start")
        end_m = _parse_hhmm_minutes(params["end"], field="end")
        if start_m < 8 * 60 or end_m > 19 * 60 or start_m >= end_m:
            raise ApiError(
                422,
                "OUT_OF_RANGE",
                "Contact window must stay within 08:00-19:00 with start before end.",
                rule_ids=["CR-01", "R15-BR5"],
            )
        return {"start": params["start"], "end": params["end"]}

    if kind == "CONTACT_CAPS":
        if set(params) != {"daily", "weekly"}:
            raise ApiError(
                422,
                "OUT_OF_RANGE",
                "CONTACT_CAPS requires daily and weekly.",
                rule_ids=["CR-06", "R15-BR5"],
            )
        daily = params["daily"]
        weekly = params["weekly"]
        if (
            isinstance(daily, bool)
            or isinstance(weekly, bool)
            or not isinstance(daily, int)
            or not isinstance(weekly, int)
            or not (1 <= daily <= 3)
            or not (1 <= weekly <= 10)
            or daily > weekly
        ):
            raise ApiError(
                422,
                "OUT_OF_RANGE",
                "CONTACT_CAPS must satisfy 1 <= daily <= 3, 1 <= weekly <= 10, and daily <= weekly.",
                rule_ids=["CR-06", "R15-BR5"],
            )
        return {"daily": daily, "weekly": weekly}

    if set(params) != {"enabled"} or not isinstance(params["enabled"], bool):
        raise ApiError(
            422,
            "OUT_OF_RANGE",
            "MFI_MEETING_GATE requires boolean enabled.",
            rule_ids=["R15-BR6"],
        )
    return {"enabled": params["enabled"]}


def _load_portfolio(conn, *, lender_id: UUID, portfolio_id: UUID, for_update: bool = False) -> dict:
    suffix = " FOR UPDATE" if for_update else ""
    portfolio = conn.execute(
        f"SELECT id, code, name, product FROM portfolio WHERE id = %s AND lender_id = %s{suffix}",
        (portfolio_id, lender_id),
    ).fetchone()
    if portfolio is None:
        raise ApiError(404, "NOT_FOUND", "Portfolio not found.")
    return portfolio


def _user_name(conn, user_id: UUID | None) -> str | None:
    if user_id is None:
        return None
    u = conn.execute("SELECT name FROM app_user WHERE id = %s", (user_id,)).fetchone()
    return u["name"] if u else None


def create_portfolio(conn, p: Principal, *, code: str, name: str, product: str) -> dict:
    """Add a portfolio with its v1 rule rows, default rule and scorecard: no code change, no deploy (O104,
    R22-AC2, R22-BR2). Lender-wide, so any L1 adds it, and it is audited (R17-BR2)."""
    portfolio = conn.execute(
        """
        INSERT INTO portfolio (lender_id, code, name, product) VALUES (%s, %s, %s, %s)
        ON CONFLICT (lender_id, code) DO NOTHING
        RETURNING id, code, name, product
        """,
        (p.lender_id, code, name, product),
    ).fetchone()
    if portfolio is None:
        raise ApiError(409, "ALREADY_DONE", f"A portfolio with code {code} already exists.")
    ensure_portfolio_rules(conn, lender_id=p.lender_id, portfolio_id=portfolio["id"])
    classification.ensure_default_rule(conn, lender_id=p.lender_id, portfolio_id=portfolio["id"])
    scoring.ensure_scorecard_model(conn, lender_id=p.lender_id, portfolio_id=portfolio["id"])
    audit.record(
        conn, lender_id=p.lender_id, actor_id=p.user_id, actor_role=p.role, action="PORTFOLIO_CREATED",
        entity="portfolio", entity_id=portfolio["id"], rule_ids=["R22-BR2"],
        payload={"code": code, "name": name, "product": product},
    )
    return portfolio


def _serialize_portfolio_rule(conn, row: dict) -> dict:
    return {
        "id": row["id"],
        "portfolio_id": row["portfolio_id"],
        "kind": row["kind"],
        "version": row["version"],
        "params": row["params"],
        "rule_ids": row["rule_ids"],
        "active": row["active"],
        "created_by": row["created_by"],
        "created_by_name": _user_name(conn, row["created_by"]),
        "created_at": row["created_at"],
    }


def _serialize_default_rule(conn, row: dict, *, changed: int | None = None) -> dict:
    out = {
        "id": row["id"],
        "portfolio_id": row["portfolio_id"],
        "version": row["version"],
        "params": row["params"],
        "preview": row["preview"],
        "rule_ids": ["R18-BR4"],
        "active": row["active"],
        "created_by": row["created_by"],
        "created_by_name": _user_name(conn, row["created_by"]),
        "created_at": row["created_at"],
    }
    if changed is not None:
        out["changed"] = changed
    return out


def get_portfolio_rules(conn, p: Principal, *, portfolio_id: UUID) -> dict:
    """Return active PortfolioRules, active DefaultRule, and read-only scorecard info (O94, W10, W11)."""
    portfolio = _load_portfolio(conn, lender_id=p.lender_id, portfolio_id=portfolio_id)
    by_kind = ensure_portfolio_rules(conn, lender_id=p.lender_id, portfolio_id=portfolio_id)
    default_rule = classification.ensure_default_rule(conn, lender_id=p.lender_id, portfolio_id=portfolio_id)
    from . import learning_service  # learning_service imports this module

    v1_model = scoring.ensure_scorecard_model(conn, lender_id=p.lender_id, portfolio_id=portfolio_id)
    v2_model = conn.execute(
        """
        SELECT id, version, state, updated_at
        FROM model_version
        WHERE lender_id = %s AND portfolio_id = %s AND kind = 'V2_MODEL' AND state = 'ACTIVE'
        LIMIT 1
        """,
        (p.lender_id, portfolio_id),
    ).fetchone()

    return {
        "portfolio": portfolio,
        "rules": [
            _serialize_portfolio_rule(conn, by_kind[kind])
            for kind in ("TRACK_THRESHOLD", "CONTACT_WINDOW", "CONTACT_CAPS", "MFI_MEETING_GATE")
        ],
        "default_rule": _serialize_default_rule(conn, default_rule),
        "scorecard": {
            "model_version_id": v1_model["id"],
            "version": v1_model["version"],
            "source": "AI" if v2_model is not None else "RULES",
            "v2_active": v2_model is not None,
            "v2_version": v2_model["version"] if v2_model else None,
            "params": v1_model["params"],
            "rule_ids": ["R02-BR2", "R02-BR8"],
        },
        "holdout": learning_service.holdout_counts(conn, p.lender_id, portfolio_id),  # W11 (R14-BR6)
    }


def update_portfolio_rule(
    conn,
    p: Principal,
    *,
    portfolio_id: UUID,
    kind: str,
    params: object,
) -> dict:
    """Create a new active version of one PortfolioRule and emit an audit event (O17, R03-BR2, R15-BR5)."""
    from . import routing

    cleaned = validate_portfolio_rule_params(kind, params)
    _load_portfolio(conn, lender_id=p.lender_id, portfolio_id=portfolio_id, for_update=True)
    by_kind = ensure_portfolio_rules(conn, lender_id=p.lender_id, portfolio_id=portfolio_id)
    current = by_kind[kind]

    conn.execute(
        """
        UPDATE portfolio_rule
        SET active = false
        WHERE lender_id = %s AND portfolio_id = %s AND kind = %s AND active
        """,
        (p.lender_id, portfolio_id, kind),
    )
    new_rule = conn.execute(
        """
        INSERT INTO portfolio_rule (lender_id, portfolio_id, kind, version, params, rule_ids, active, created_by)
        VALUES (%s, %s, %s, %s, %s::jsonb, %s, true, %s)
        RETURNING *
        """,
        (
            p.lender_id,
            portfolio_id,
            kind,
            current["version"] + 1,
            json.dumps(cleaned, sort_keys=True),
            current["rule_ids"],
            p.user_id,
        ),
    ).fetchone()

    seq = audit.record(
        conn,
        lender_id=p.lender_id,
        actor_id=p.user_id,
        actor_role=p.role,
        action="PORTFOLIO_RULE_CHANGED",
        entity="portfolio_rule",
        entity_id=new_rule["id"],
        rule_ids=new_rule["rule_ids"],
        payload={
            "portfolio_id": portfolio_id,
            "kind": kind,
            "old_version": current["version"],
            "new_version": new_rule["version"],
            "from": current["params"],
            "to": cleaned,
        },
    )
    outbox.emit(
        conn,
        lender_id=p.lender_id,
        event_type="portfolio_rule.changed",
        entity="portfolio_rule",
        entity_id=new_rule["id"],
        actor_id=p.user_id,
        actor_role=p.role,
        audit_seq=seq,
        payload={
            "portfolio_id": str(portfolio_id),
            "kind": kind,
            "version": new_rule["version"],
        },
    )

    if kind == "TRACK_THRESHOLD":
        open_cases = conn.execute(
            """
            SELECT id FROM collection_case
            WHERE lender_id = %s AND portfolio_id = %s
              AND status IN ('OPEN', 'IN_PROGRESS', 'PTP', 'DISPUTED')
            ORDER BY id
            """,
            (p.lender_id, portfolio_id),
        ).fetchall()
        for row in open_cases:
            routing.evaluate_track(
                conn,
                lender_id=p.lender_id,
                case_id=row["id"],
                actor_id=p.user_id,
                actor_role=p.role,
                trigger_cause="THRESHOLD_CHANGED",
                bump_version=True,
            )

    return _serialize_portfolio_rule(conn, new_rule)


def preview_default_rule(conn, p: Principal, *, portfolio_id: UUID, params: object) -> dict:
    """Compute and persist a DefaultRule impact preview without mutating cases (O73, R18-BR4)."""
    cleaned = classification.validate_default_rule_params(params)
    _load_portfolio(conn, lender_id=p.lender_id, portfolio_id=portfolio_id)
    current = classification.ensure_default_rule(conn, lender_id=p.lender_id, portfolio_id=portfolio_id)
    _, preview = classification.evaluate_default_preview(
        conn,
        lender_id=p.lender_id,
        portfolio_id=portfolio_id,
        cleaned_params=cleaned,
        for_update=False,
    )
    inserted = conn.execute(
        """
        INSERT INTO default_rule_preview (lender_id, portfolio_id, base_rule_id, params, preview, created_by)
        VALUES (%s, %s, %s, %s::jsonb, %s::jsonb, %s)
        RETURNING id
        """,
        (
            p.lender_id,
            portfolio_id,
            current["id"],
            json.dumps(cleaned, sort_keys=True),
            json.dumps(preview, sort_keys=True),
            p.user_id,
        ),
    ).fetchone()

    return {"preview_id": inserted["id"], **preview}


def apply_default_rule_with_preview(
    conn,
    p: Principal,
    *,
    portfolio_id: UUID,
    params: object,
    preview_id: UUID,
) -> dict:
    """Confirm a previewed DefaultRule change, re-evaluating open cases in one job (O21, R18-BR4)."""
    cleaned = classification.validate_default_rule_params(params)
    _load_portfolio(conn, lender_id=p.lender_id, portfolio_id=portfolio_id, for_update=True)
    current = classification.ensure_default_rule(conn, lender_id=p.lender_id, portfolio_id=portfolio_id)

    preview_row = conn.execute(
        """
        SELECT * FROM default_rule_preview
        WHERE id = %s AND lender_id = %s AND portfolio_id = %s
        """,
        (preview_id, p.lender_id, portfolio_id),
    ).fetchone()
    if preview_row is None or preview_row["base_rule_id"] != current["id"]:
        raise ApiError(
            409,
            "STALE_VERSION",
            "This preview is older than the active default rule. Generate a fresh preview first.",
            rule_ids=["R18-BR4"],
        )
    if preview_row["params"] != cleaned:
        raise ApiError(
            409,
            "STALE_VERSION",
            "Parameters changed since the preview was generated. Preview again before confirming.",
            rule_ids=["R18-BR4"],
        )

    new_rule, changed = classification.apply_default_rule(
        conn,
        lender_id=p.lender_id,
        portfolio_id=portfolio_id,
        actor_id=p.user_id,
        actor_role=p.role,
        params=cleaned,
    )
    outbox.emit(
        conn,
        lender_id=p.lender_id,
        event_type="default_rule.changed",
        entity="default_rule",
        entity_id=new_rule["id"],
        actor_id=p.user_id,
        actor_role=p.role,
        payload={
            "portfolio_id": str(portfolio_id),
            "version": new_rule["version"],
            "changed": changed,
            "preview": new_rule["preview"],
        },
    )
    return _serialize_default_rule(conn, new_rule, changed=changed)
