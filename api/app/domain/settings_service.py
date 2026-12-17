"""Versioned per-lender settings: unit costs, dispute owners, far-visit distance, cash limit, fair score weights (W19, W13), channel switches (W10)
(O93, O18; E40, R12-BR1, R13-BR1, R11-BR8, R08-BR1, R06-BR5, CR-19)."""

import json
import math

from ..core.errors import ApiError
from . import audit
from .auth import Principal

# R11-BR8 default owners. Until an L1 saves the setting, this is the active value (version 0).
DEFAULT_DISPUTE_OWNERS = {
    "PAID_CLAIM": "L2", "AMOUNT_WRONG": "L2", "NOT_MY_LOAN": "L1", "AGENT_CONDUCT": "L1", "OTHER": "L2",
}
UNIT_COST_KEYS = ("sms", "email", "whatsapp", "call_per_minute", "visit")  # R12-BR1, in rupees
# R08-BR1, CR-12: WhatsApp is off until an L1 switches it on.
DEFAULT_CHANNEL_SWITCHES = {"sms": True, "email": True, "whatsapp": False}
# R06-BR5, Business Rules Catalogue §6.1: default 5 km, allowed 1–50 km.
DEFAULT_FAR_VISIT_KM = {"km": 5}
# CR-19: cash of ₹2,00,000 or more from one borrower in one day is refused. A lender can set a lower limit.
DEFAULT_CASH_LIMIT = {"inr": 200_000}
# R16-BR2: the shortest periods, in months. A lender can only make them longer.
DEFAULT_RETENTION = {"recording_months": 6, "voice_note_months": 6, "borrower_months": 12}
MAX_RETENTION_MONTHS = 1200  # a limit for typing errors, not a rule
# R13-BR1, Business Rules §5.6 & §6.1: default difficulty weights (0.0-5.0) and penalties (0-100).
FAIR_SCORE_BUCKET_KEYS = ("STANDARD", "SMA_0", "SMA_1", "SMA_2", "NPA")
FAIR_SCORE_PENALTY_KEYS = ("flagged_violation", "agent_conduct_dispute")
DEFAULT_FAIR_SCORE_WEIGHTS = {
    "weights": {"STANDARD": 1.0, "SMA_0": 1.0, "SMA_1": 1.3, "SMA_2": 1.6, "NPA": 2.0},
    "penalties": {"flagged_violation": 5, "agent_conduct_dispute": 10},
}
CR12_WARNING = (
    "CR-12: WhatsApp's policy lists debt collection as prohibited. Only UTILITY reminders go, to borrowers "
    "who opted in."
)


def _out_of_range(message: str, rule: str) -> ApiError:
    return ApiError(422, "OUT_OF_RANGE", message, rule_ids=[rule])


def _validate(key: str, value: object) -> dict:
    if key == "unit_costs":
        if not isinstance(value, dict) or set(value) != set(UNIT_COST_KEYS):
            raise _out_of_range(f"unit_costs needs exactly: {', '.join(UNIT_COST_KEYS)}.", "R12-BR1")
        if any(isinstance(v, bool) or not isinstance(v, int | float) or not 0 <= v < 1e9 for v in value.values()):
            raise _out_of_range("Each unit cost must be a number of rupees, 0 or more.", "R12-BR1")
        return dict(value)
    if key == "channel_switches":
        if (not isinstance(value, dict) or set(value) != set(DEFAULT_CHANNEL_SWITCHES)
                or any(type(v) is not bool for v in value.values())):
            raise _out_of_range("channel_switches needs sms, email and whatsapp, each true or false.", "R08-BR1")
        return dict(value)
    if key == "far_visit_km":
        if not isinstance(value, dict) or set(value) != {"km"}:
            raise _out_of_range("far_visit_km needs exactly: km.", "R06-BR5")
        km = value["km"]
        if isinstance(km, bool) or not isinstance(km, int | float) or not 1 <= km <= 50:
            raise _out_of_range("far_visit_km.km must be between 1 and 50 km.", "R06-BR5")
        return {"km": km}
    if key == "cash_limit":
        inr = value.get("inr") if isinstance(value, dict) and set(value) == {"inr"} else None
        if type(inr) is not int or not 1 <= inr <= DEFAULT_CASH_LIMIT["inr"]:
            raise _out_of_range("cash_limit needs inr: a whole number of rupees from 1 to 2,00,000.", "CR-19")
        return {"inr": inr}
    if key == "fair_score_weights":
        if not isinstance(value, dict) or set(value) != {"weights", "penalties"}:
            raise _out_of_range("fair_score_weights needs exactly: weights and penalties.", "R13-BR1")
        weights = value["weights"]
        penalties = value["penalties"]
        if not isinstance(weights, dict) or set(weights) != set(FAIR_SCORE_BUCKET_KEYS):
            raise _out_of_range(
                f"fair_score_weights.weights needs exactly: {', '.join(FAIR_SCORE_BUCKET_KEYS)}.", "R13-BR1"
            )
        if not isinstance(penalties, dict) or set(penalties) != set(FAIR_SCORE_PENALTY_KEYS):
            raise _out_of_range(
                f"fair_score_weights.penalties needs exactly: {', '.join(FAIR_SCORE_PENALTY_KEYS)}.", "R13-BR1"
            )
        if any(
            isinstance(v, bool) or not isinstance(v, int | float) or not math.isfinite(v) or not 0.0 <= float(v) <= 5.0
            for v in weights.values()
        ):
            raise _out_of_range("Each fair score bucket weight must be between 0.0 and 5.0.", "R13-BR1")
        if any(
            isinstance(v, bool) or not isinstance(v, int | float) or not math.isfinite(v) or not 0 <= float(v) <= 100
            for v in penalties.values()
        ):
            raise _out_of_range("Each fair score penalty must be between 0 and 100.", "R13-BR1")
        return {
            "weights": {k: float(weights[k]) for k in FAIR_SCORE_BUCKET_KEYS},
            "penalties": {k: float(penalties[k]) for k in FAIR_SCORE_PENALTY_KEYS},
        }
    if key == "retention_overrides":
        if not isinstance(value, dict) or set(value) != set(DEFAULT_RETENTION):
            raise _out_of_range(f"retention_overrides needs exactly: {', '.join(DEFAULT_RETENTION)}.", "R16-BR2")
        for k, shortest in DEFAULT_RETENTION.items():
            if type(value[k]) is not int or not shortest <= value[k] <= MAX_RETENTION_MONTHS:
                raise _out_of_range(
                    f"{k} must be a whole number of months from {shortest} to {MAX_RETENTION_MONTHS}.", "R16-BR2")
        return dict(value)
    if not isinstance(value, dict) or set(value) != set(DEFAULT_DISPUTE_OWNERS):
        raise _out_of_range(f"dispute_owners needs exactly: {', '.join(DEFAULT_DISPUTE_OWNERS)}.", "R11-BR8")
    if any(v not in ("L2", "L1") for v in value.values()):
        raise _out_of_range("Each dispute owner must be L2 or L1.", "R11-BR8")
    return dict(value)


def get_settings(conn, p: Principal) -> dict:
    """The active E40 rows of the lender by key, with the defaults where none is saved (O93)."""
    rows = conn.execute(
        "SELECT key, version, value FROM lender_setting WHERE lender_id = %s AND active", (p.lender_id,)
    ).fetchall()
    out = {r["key"]: {"version": r["version"], "value": r["value"]} for r in rows}
    out.setdefault("dispute_owners", {"version": 0, "value": DEFAULT_DISPUTE_OWNERS})
    out.setdefault("channel_switches", {"version": 0, "value": DEFAULT_CHANNEL_SWITCHES})
    out.setdefault("far_visit_km", {"version": 0, "value": DEFAULT_FAR_VISIT_KM})
    out.setdefault("cash_limit", {"version": 0, "value": DEFAULT_CASH_LIMIT})
    out.setdefault("retention_overrides", {"version": 0, "value": DEFAULT_RETENTION})
    out.setdefault("fair_score_weights", {"version": 0, "value": DEFAULT_FAIR_SCORE_WEIGHTS})
    return out


def channel_switches(conn, lender_id) -> dict:
    """The lender's active channel switches (R08-BR1)."""
    row = conn.execute(
        "SELECT value FROM lender_setting WHERE lender_id = %s AND key = 'channel_switches' AND active", (lender_id,)
    ).fetchone()
    return row["value"] if row else DEFAULT_CHANNEL_SWITCHES


def put_setting(conn, p: Principal, *, key: str, value: object) -> dict:
    """Save a new version of one setting; the old version stays, inactive. Every change is audited (O18, R17-BR2)."""
    new = _validate(key, value)
    # One writer per key, so two L1 managers cannot both claim the next version.
    conn.execute("SELECT pg_advisory_xact_lock(hashtextextended(%s, 0))", (f"setting:{p.lender_id}:{key}",))
    old = conn.execute(
        "SELECT version, value FROM lender_setting WHERE lender_id = %s AND key = %s AND active", (p.lender_id, key)
    ).fetchone()
    conn.execute("UPDATE lender_setting SET active = false WHERE lender_id = %s AND key = %s AND active", (p.lender_id, key))
    version = (old["version"] if old else 0) + 1
    conn.execute(
        "INSERT INTO lender_setting (lender_id, key, version, value, active, created_by)"
        " VALUES (%s, %s, %s, %s::jsonb, true, %s)",
        (p.lender_id, key, version, json.dumps(new), p.user_id),
    )
    if key == "retention_overrides":
        _move_end_dates(conn, p.lender_id, new)
    audit.record(
        conn, lender_id=p.lender_id, actor_id=p.user_id, actor_role=p.role, action="SETTING_CHANGED",
        entity="lender_setting", entity_id=p.lender_id, rule_ids=["R17-BR2"],
        payload={"key": key, "version": version, "from": old["value"] if old else None, "to": new},
    )
    warnings = [CR12_WARNING] if key == "channel_switches" and new["whatsapp"] else []
    return {"key": key, "version": version, "value": new, "warnings": warnings}


def _move_end_dates(conn, lender_id, months: dict) -> None:
    """Give each kept recording and voice note its new end date, so the date on W04 is the date of the purge."""
    later = "(({} AT TIME ZONE 'UTC') + make_interval(months => %s)) AT TIME ZONE 'UTC'"
    conn.execute(f"UPDATE recording SET retain_until = {later.format('notice_played_at')}"
                 " WHERE lender_id = %s AND state <> 'PURGED'", (months["recording_months"], lender_id))
    conn.execute(f"UPDATE note SET retain_until = {later.format('captured_at')}"
                 " WHERE lender_id = %s AND kind = 'VOICE' AND purged_at IS NULL", (months["voice_note_months"], lender_id))


def retention(conn, lender_id) -> dict:
    """The lender's active retention periods in months (R16-BR2)."""
    row = conn.execute(
        "SELECT value FROM lender_setting WHERE lender_id = %s AND key = 'retention_overrides' AND active", (lender_id,)
    ).fetchone()
    return row["value"] if row else DEFAULT_RETENTION


def dispute_owners(conn, lender_id) -> dict:
    """The lender's active dispute owner level per type (R11-BR8)."""
    row = conn.execute(
        "SELECT value FROM lender_setting WHERE lender_id = %s AND key = 'dispute_owners' AND active", (lender_id,)
    ).fetchone()
    return row["value"] if row else DEFAULT_DISPUTE_OWNERS


def far_visit_km(conn, lender_id) -> float:
    """The lender's active far-visit threshold in km, default 5 km (R06-BR5)."""
    row = conn.execute(
        "SELECT value FROM lender_setting WHERE lender_id = %s AND key = 'far_visit_km' AND active", (lender_id,)
    ).fetchone()
    return float((row["value"] if row else DEFAULT_FAR_VISIT_KM)["km"])


def cash_limit(conn, lender_id) -> int:
    """Cash is refused at this many paise or more, for one borrower in one day (CR-19)."""
    row = conn.execute(
        "SELECT value FROM lender_setting WHERE lender_id = %s AND key = 'cash_limit' AND active", (lender_id,)
    ).fetchone()
    return (row["value"] if row else DEFAULT_CASH_LIMIT)["inr"] * 100


def unit_costs(conn, lender_id) -> dict | None:
    """Active unit costs in rupees, or None if not configured yet (OQ-09, R12-BR1)."""
    row = conn.execute(
        "SELECT value FROM lender_setting WHERE lender_id = %s AND key = 'unit_costs' AND active", (lender_id,)
    ).fetchone()
    return row["value"] if row else None


def fair_score_weights(conn, lender_id, *, version: int | None = None) -> tuple[int, dict]:
    """Return (version, value) for fair_score_weights, defaulting to version 0 when unsaved (R13-BR1)."""
    if version is None:
        row = conn.execute(
            "SELECT version, value FROM lender_setting WHERE lender_id = %s AND key = 'fair_score_weights' AND active",
            (lender_id,),
        ).fetchone()
        if row:
            return int(row["version"]), row["value"]
        return 0, DEFAULT_FAIR_SCORE_WEIGHTS
    if version == 0:
        return 0, DEFAULT_FAIR_SCORE_WEIGHTS
    row = conn.execute(
        "SELECT version, value FROM lender_setting WHERE lender_id = %s AND key = 'fair_score_weights' AND version = %s",
        (lender_id, version),
    ).fetchone()
    if row is None:
        raise ApiError(404, "NOT_FOUND", "No such fair_score_weights version.")
    return int(row["version"]), row["value"]
