"""Audit log querying, CSV export, and chain verification service (O24, O25; R15-BR1 to R15-BR3)."""

import csv
import io
import json
import uuid
from datetime import datetime

from ..core.errors import ApiError, field_error
from . import audit
from .auth import Principal
from .scope import audit_scope_sql

COLUMNS = (
    "seq",
    "real_time",
    "simulated_time",
    "device_time",
    "gps_time",
    "actor_id",
    "actor_name",
    "actor_role",
    "device_id",
    "action",
    "entity",
    "entity_id",
    "result",
    "rule_ids",
    "reason",
    "payload",
    "payload_hash",
    "prev_hash",
    "hash",
)


def _format_event(row: dict) -> dict:
    out = {k: row[k] for k in COLUMNS}
    for key in ("payload_hash", "prev_hash", "hash"):
        out[key] = bytes(row[key]).hex()
    return out


def _build_query(
    conn,
    p: Principal,
    *,
    entity: str | None,
    entity_id: uuid.UUID | None,
    actor_id: uuid.UUID | None,
    action: str | None,
    result: str | None,
    from_: datetime | None,
    to: datetime | None,
) -> tuple[str, dict]:
    scope, params = audit_scope_sql(conn, p)
    params |= {
        "lender": p.lender_id,
        "entity": entity,
        "entity_id": entity_id,
        "actor_id": actor_id,
        "action": action,
        "result": result,
        "from": from_,
        "to": to,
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
    select = (
        "SELECT e.*, u.name AS actor_name "
        "FROM audit_event e LEFT JOIN app_user u ON u.id = e.actor_id "
        f"WHERE {where}"
    )
    return select, params


def export_audit_csv(
    conn,
    p: Principal,
    *,
    entity: str | None,
    entity_id: uuid.UUID | None,
    actor_id: uuid.UUID | None,
    action: str | None,
    result: str | None,
    from_: datetime | None,
    to: datetime | None,
) -> str:
    select, params = _build_query(
        conn,
        p,
        entity=entity,
        entity_id=entity_id,
        actor_id=actor_id,
        action=action,
        result=result,
        from_=from_,
        to=to,
    )
    rows = conn.execute(select + " ORDER BY e.seq", params).fetchall()
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(COLUMNS)
    for row in rows:
        item = _format_event(row)
        item["payload"] = json.dumps(item["payload"], sort_keys=True)
        item["rule_ids"] = " ".join(item["rule_ids"] or [])
        writer.writerow(item[col] for col in COLUMNS)
    filters = {k: v for k, v in params.items() if k not in ("lender", "unit") and v is not None}
    # Each audit export is itself an audit event (R15-BR1, R15-BR9).
    audit.record(
        conn,
        lender_id=p.lender_id,
        actor_id=p.user_id,
        actor_role=p.role,
        action="AUDIT_EXPORTED",
        entity="audit_export",
        entity_id=uuid.uuid4(),
        payload={"format": "csv", "rows": len(rows), "filters": filters},
        org_unit_id=p.org_unit_id,
    )
    return buf.getvalue()


def list_audit_events(
    conn,
    p: Principal,
    *,
    entity: str | None,
    entity_id: uuid.UUID | None,
    actor_id: uuid.UUID | None,
    action: str | None,
    result: str | None,
    from_: datetime | None,
    to: datetime | None,
    limit: int,
    cursor: str | None,
) -> dict:
    select, params = _build_query(
        conn,
        p,
        entity=entity,
        entity_id=entity_id,
        actor_id=actor_id,
        action=action,
        result=result,
        from_=from_,
        to=to,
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
        "items": [_format_event(r) for r in page],
        "next_cursor": str(page[-1]["seq"]) if len(rows) > limit else None,
    }


def verify_audit_chain(conn, p: Principal, *, from_seq: int | None, to_seq: int | None) -> dict:
    if from_seq and to_seq and from_seq > to_seq:
        raise field_error("from_seq", "OUT_OF_ORDER", "from_seq must not be after to_seq.")
    if p.lender_id is None:
        raise ApiError(403, "FORBIDDEN", "You do not have access to this.")
    return audit.verify(conn, p.lender_id, from_seq, to_seq)
