"""The audit log screen W14: list events (O24) and check the chain (O25).

Who sees which events (R17-BR4; Decision Log 2026-12-09):
- A user with no org unit (the Executive) sees all events of the lender.
- A user with a region (L1) sees the events of the region and its branches, and the lender-wide events.
- A user with a branch (L2) sees the events of the branch.
The chain check (O25) always checks the full chain of the caller's lender.
"""

import csv
import io
import json
import uuid
from datetime import datetime
from typing import Literal

from fastapi import APIRouter, Depends, Query, Response
from pydantic import BaseModel, ConfigDict, Field

from . import audit
from .db import get_db
from .errors import ApiError, field_error
from .security import Principal, require

router = APIRouter(prefix="/api")

COLUMNS = (
    "seq", "real_time", "simulated_time", "device_time", "gps_time", "actor_id", "actor_name", "actor_role",
    "device_id", "action", "entity", "entity_id", "result", "rule_ids", "reason", "payload",
    "payload_hash", "prev_hash", "hash",
)


class VerifyRange(BaseModel):
    model_config = ConfigDict(extra="forbid")
    from_seq: int | None = Field(None, ge=1)
    to_seq: int | None = Field(None, ge=1)


def _scope_sql(conn, p: Principal) -> tuple[str, dict]:
    if p.org_unit_id is None:
        return "TRUE", {}
    kind = conn.execute("SELECT kind FROM org_unit WHERE id = %s", (p.org_unit_id,)).fetchone()["kind"]
    if kind == "REGION":
        return "(e.region_id = %(unit)s OR (e.region_id IS NULL AND e.branch_id IS NULL))", {"unit": p.org_unit_id}
    return "e.branch_id = %(unit)s", {"unit": p.org_unit_id}


def _out(row: dict) -> dict:
    out = {k: row[k] for k in COLUMNS}
    for k in ("payload_hash", "prev_hash", "hash"):
        out[k] = bytes(row[k]).hex()
    return out


@router.get("/audit-events", operation_id="O24")  # W14
def list_events(
    entity: str | None = None,
    entity_id: uuid.UUID | None = None,
    actor_id: uuid.UUID | None = None,
    action: str | None = None,
    result: Literal["OK", "BLOCKED", "FLAGGED", "REJECTED"] | None = None,
    from_: datetime | None = Query(None, alias="from"),
    to: datetime | None = None,
    format: Literal["json", "csv"] = "json",
    limit: int = Query(50, ge=1, le=200),
    cursor: str | None = None,
    p: Principal = Depends(require("O24")),
    conn=Depends(get_db),
):
    scope, params = _scope_sql(conn, p)
    params |= {
        "lender": p.lender_id, "entity": entity, "entity_id": entity_id, "actor_id": actor_id, "action": action,
        "result": result, "from": from_, "to": to,
    }
    where = f"""
        e.lender_id = %(lender)s AND {scope}
        AND (%(entity)s::text IS NULL OR e.entity = %(entity)s)
        AND (%(entity_id)s::uuid IS NULL OR e.entity_id = %(entity_id)s)
        AND (%(actor_id)s::uuid IS NULL OR e.actor_id = %(actor_id)s)
        AND (%(action)s::text IS NULL OR e.action = %(action)s)
        AND (%(result)s::text IS NULL OR e.result = %(result)s)
        AND (%(from)s::timestamptz IS NULL OR e.real_time >= %(from)s)
        AND (%(to)s::timestamptz IS NULL OR e.real_time <= %(to)s)
    """
    select = f"SELECT e.*, u.name AS actor_name FROM audit_event e LEFT JOIN app_user u ON u.id = e.actor_id WHERE {where}"

    if format == "csv":
        rows = conn.execute(select + " ORDER BY e.seq", params).fetchall()
        buf = io.StringIO()
        writer = csv.writer(buf)
        writer.writerow(COLUMNS)
        for row in rows:
            item = _out(row)
            item["payload"] = json.dumps(item["payload"], sort_keys=True)
            item["rule_ids"] = " ".join(item["rule_ids"] or [])
            writer.writerow(item[c] for c in COLUMNS)
        filters = {k: v for k, v in params.items() if k not in ("lender", "unit") and v is not None}
        # Each audit export is itself an audit event (R15-BR1, R15-BR9).
        audit.record(
            conn, lender_id=p.lender_id, actor_id=p.user_id, actor_role=p.role, action="AUDIT_EXPORTED",
            entity="audit_export", entity_id=uuid.uuid4(),
            payload={"format": "csv", "rows": len(rows), "filters": filters}, org_unit_id=p.org_unit_id,
        )
        return Response(
            buf.getvalue(), media_type="text/csv",
            headers={"Content-Disposition": 'attachment; filename="audit-events.csv"'},
        )

    if cursor is not None:
        try:
            params["before"] = int(cursor)
        except ValueError:
            raise field_error("cursor", "INVALID", "Use the next_cursor of the page before.") from None
        select += " AND e.seq < %(before)s"
    params["take"] = limit + 1
    rows = conn.execute(select + " ORDER BY e.seq DESC LIMIT %(take)s", params).fetchall()
    page = rows[:limit]
    return {
        "items": [_out(r) for r in page],
        "next_cursor": str(page[-1]["seq"]) if len(rows) > limit else None,
    }


@router.post("/audit-events/verify", operation_id="O25")  # W14
def verify_chain(body: VerifyRange | None = None, p: Principal = Depends(require("O25")), conn=Depends(get_db)):
    body = body or VerifyRange()
    if body.from_seq and body.to_seq and body.from_seq > body.to_seq:
        raise field_error("from_seq", "OUT_OF_ORDER", "from_seq must not be after to_seq.")
    if p.lender_id is None:
        raise ApiError(403, "FORBIDDEN", "You do not have access to this.")
    return audit.verify(conn, p.lender_id, body.from_seq, body.to_seq)
