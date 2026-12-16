"""Versioned per-lender settings: unit costs, dispute owners, far-visit distance, cash limit (W19), channel switches (W10)
(O93, O18; E40, R12-BR1, R11-BR8, R08-BR1, R06-BR5, CR-19)."""

import json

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
    audit.record(
        conn, lender_id=p.lender_id, actor_id=p.user_id, actor_role=p.role, action="SETTING_CHANGED",
        entity="lender_setting", entity_id=p.lender_id, rule_ids=["R17-BR2"],
        payload={"key": key, "version": version, "from": old["value"] if old else None, "to": new},
    )
    warnings = [CR12_WARNING] if key == "channel_switches" and new["whatsapp"] else []
    return {"key": key, "version": version, "value": new, "warnings": warnings}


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
