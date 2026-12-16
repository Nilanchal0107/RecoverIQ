"""The shared page query of the two W07 lists, escalations and disputes (O14, O71)."""

import base64
import json
from datetime import UTC, datetime
from uuid import UUID

from ..core.errors import field_error
from . import classification, pii
from .auth import Principal
from .scope import case_scope_sql


def case_fields(row: dict, rank: int | None) -> dict:
    """The case columns of a W07 row. The name is masked for the role (R16-BR1)."""
    rule, name = pii.how("name", rank), row["borrower_name"]
    return {
        "case_id": row["case_id"],
        "case_version": row["case_version"],
        "case_status": row["case_status"],
        "borrower_name": name if rule == pii.FULL else pii.mask_name(name) if rule == pii.INITIALS else None,
        "loan_account_last4": row["loan_account_last4"],
        "overdue_amount": row["overdue_amount"],
        "dpd": row["dpd"],
    }


def _encode(rank: int, due_at: datetime, row_id: UUID) -> str:
    raw = json.dumps([rank, due_at.astimezone(UTC).isoformat(), str(row_id)], separators=(",", ":")).encode()
    return base64.urlsafe_b64encode(raw).decode("ascii").rstrip("=")


def _decode(cursor: str) -> tuple[int, datetime, UUID]:
    try:
        padded = cursor + "=" * (-len(cursor) % 4)
        rank, due, row_id = json.loads(base64.urlsafe_b64decode(padded.encode("ascii")))
        return int(rank), datetime.fromisoformat(due), UUID(row_id)
    except Exception:
        raise field_error("cursor", "INVALID", "Use the next_cursor of the previous page.") from None


def page(conn, p: Principal, *, select: str, alias: str, view, limit: int, cursor: str | None, state: str | None,
         mine: bool, extra: str, params: dict) -> dict:
    """One page in scope. Open rows come first, then the oldest due time, so the overdue rows are at the top.

    The sort does not use the clock, so a page boundary stays correct while time passes."""
    rank = f"CASE {alias}.state WHEN 'OPEN' THEN 0 WHEN 'ACTIONED' THEN 1 ELSE 2 END"
    scope_sql, scope_params = case_scope_sql(conn, p)
    values = {**params, **scope_params, "lender": p.lender_id, "state": state, "take": limit + 1,
              "me": p.user_id if mine else None}
    after = ""
    if cursor is not None:
        values["c_rank"], values["c_due"], values["c_id"] = _decode(cursor)
        after = f"AND ({rank}, {alias}.due_at, {alias}.id) > (%(c_rank)s, %(c_due)s, %(c_id)s)"
    rows = conn.execute(
        f"""SELECT *, {rank} AS sort_rank FROM ({select}) {alias}
            WHERE {alias}.lender_id = %(lender)s {after}
              AND (%(state)s::text IS NULL OR {alias}.state = %(state)s)
              AND (%(me)s::uuid IS NULL OR {alias}.owner_user_id = %(me)s)
              AND EXISTS (SELECT 1 FROM collection_case c WHERE c.id = {alias}.case_id AND {scope_sql})
              AND {extra}
            ORDER BY sort_rank, {alias}.due_at, {alias}.id LIMIT %(take)s""",
        values,
    ).fetchall()
    now = classification.effective_now(conn, p.lender_id)
    last = rows[limit - 1] if len(rows) > limit else None
    return {
        "items": [view(r, now, p.rank) for r in rows[:limit]],
        "next_cursor": _encode(last["sort_rank"], last["due_at"], last["id"]) if last else None,
    }
