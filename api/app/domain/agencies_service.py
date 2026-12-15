"""The agency master list, its CSV export and the 7-day reminder (O85–O88; CR-13, R15-BR10, E36)."""

import csv
import io
from datetime import date, timedelta
from uuid import UUID

from ..core.errors import ApiError
from . import audit
from .auth import Principal
from .classification import effective_now

REMINDER_DAYS = 7  # CR-13 `agency_list_website_update_max_days`
FIELDS = ("name", "type", "correspondence_address", "engagement_start", "engagement_end", "purpose")
EXPORT_HEADER = ["name", "type", "correspondence_address", "engagement_period", "purpose"]  # CR-13 export fields


def _view(row: dict, now) -> dict:
    out = {k: row[k] for k in ("id", *FIELDS, "changed_at")}
    # shortcut: E36 has no "published" mark, so the reminder stays on after day 7 until the agency changes again.
    out["reminder_due"] = now - row["changed_at"] >= timedelta(days=REMINDER_DAYS)
    return out


def _clean(body: dict, current: dict | None = None) -> dict:
    """Validate the E36 fields of a create or a patch (a patch holds only the fields that change)."""
    merged = {**(current or {}), **body}
    required = ("name", "type", "correspondence_address", "engagement_start", "purpose")
    bad = [f for f in required if not str(merged.get(f) or "").strip()]
    if bad:
        raise ApiError(400, "VALIDATION_FAILED", "The request is not valid.",
                       errors=[{"field": f, "code": "REQUIRED", "message": "Required."} for f in bad])
    start, end = merged.get("engagement_start"), merged.get("engagement_end")
    if end is not None and end < start:
        raise ApiError(422, "OUT_OF_RANGE", "The engagement cannot end before it starts.", rule_ids=["CR-13"])
    return {k: v.strip() if isinstance(v, str) else v for k, v in body.items()}


def list_agencies(conn, p: Principal) -> list[dict]:
    now = effective_now(conn, p.lender_id)
    rows = conn.execute("SELECT * FROM agency WHERE lender_id = %s ORDER BY name, id", (p.lender_id,)).fetchall()
    return [_view(r, now) for r in rows]


def create_agency(conn, p: Principal, *, body: dict) -> dict:
    values = _clean(body)
    now = effective_now(conn, p.lender_id)
    row = conn.execute(
        f"INSERT INTO agency (lender_id, {', '.join(FIELDS)}, changed_at)"
        f" VALUES (%s, {', '.join(['%s'] * len(FIELDS))}, %s) RETURNING *",
        (p.lender_id, *(values.get(f) for f in FIELDS), now),
    ).fetchone()
    _audit(conn, p, "AGENCY_CREATED", row["id"], {"name": row["name"]})
    return _view(row, now)


def update_agency(conn, p: Principal, *, agency_id: UUID, body: dict) -> dict:
    current = conn.execute(
        "SELECT * FROM agency WHERE id = %s AND lender_id = %s FOR UPDATE", (agency_id, p.lender_id)
    ).fetchone()
    if current is None:
        raise ApiError(404, "NOT_FOUND", "No such agency.")
    values = _clean(body, current)
    changed = {k: v for k, v in values.items() if current[k] != v}
    now = effective_now(conn, p.lender_id)
    if not changed:
        return _view(current, now)
    row = conn.execute(
        f"UPDATE agency SET {', '.join(f'{k} = %s' for k in changed)}, changed_at = %s"
        " WHERE id = %s AND lender_id = %s RETURNING *",
        (*changed.values(), now, agency_id, p.lender_id),
    ).fetchone()
    _audit(conn, p, "AGENCY_CHANGED", agency_id, {"fields": sorted(changed)})
    return _view(row, now)


def _csv_cell(value: str) -> str:
    """Stop a spreadsheet from running a typed name as a formula."""
    return "'" + value if value[:1] in ("=", "+", "-", "@", "\t", "\r") else value


def export_csv(conn, p: Principal) -> str:
    rows = conn.execute("SELECT * FROM agency WHERE lender_id = %s ORDER BY name, id", (p.lender_id,)).fetchall()
    out = io.StringIO(newline="")
    writer = csv.writer(out, lineterminator="\n")
    writer.writerow(EXPORT_HEADER)
    for r in rows:
        end: date | None = r["engagement_end"]
        period = f"{r['engagement_start']} to {end or 'present'}"
        writer.writerow([_csv_cell(r["name"]), r["type"], _csv_cell(r["correspondence_address"]), period,
                         _csv_cell(r["purpose"])])
    _audit(conn, p, "AGENCY_LIST_EXPORTED", p.lender_id, {"rows": len(rows)})
    return out.getvalue()


def _audit(conn, p: Principal, action: str, entity_id, payload: dict) -> None:
    # Lender-wide event: no org unit (R17-BR4).
    audit.record(conn, lender_id=p.lender_id, actor_id=p.user_id, actor_role=p.role, action=action,
                 entity="agency", entity_id=entity_id, rule_ids=["CR-13", "R15-BR10"], payload=payload)
