"""Escalation inbox queries for W07 / O14 (R15-AC2, CR-04, R11-BR6, R17-BR3)."""

from typing import Literal
from uuid import UUID

from ..core import db
from . import pii
from .auth import Principal
from .scope import case_scope_sql


def list_escalations(
    conn,
    p: Principal,
    *,
    state: Literal["OPEN", "ACTIONED", "CLOSED"] | None = None,
    case_id: UUID | None = None,
    limit: int = 50,
    cursor: str | None = None,
) -> dict:
    """List in-scope escalations for L2/L1, masked per R16-BR1 and paginated cleanly (O14)."""
    scope_sql, scope_params = case_scope_sql(conn, p)
    cursor_created = cursor_id = None
    if cursor:
        cursor_created, cursor_id = db.decode_cursor(cursor)

    rows = conn.execute(
        f"""
        SELECT e.id, e.case_id, e.cause, e.source_entity, e.source_id, e.owner_user_id,
               e.level, e.next_action, e.due_at, e.state, e.created_at, e.updated_at,
               u.name AS owner_name,
               c.status AS case_status, c.dpd, c.overdue_amount,
               pf.name AS portfolio_name, pf.product AS portfolio_product,
               b.id AS borrower_id, b.name AS b_name, b.phone_enc, b.phone_key_id, b.email_enc, b.email_key_id,
               b.address_enc, b.address_key_id, b.city, b.state AS b_state, b.pincode, b.preferred_language,
               b.erased_at,
               la.loan_account_last4
        FROM escalation e
        JOIN collection_case c ON c.id = e.case_id AND c.lender_id = e.lender_id
        JOIN borrower b ON b.id = c.borrower_id AND b.lender_id = c.lender_id
        JOIN loan_account la ON la.id = c.loan_account_id AND la.lender_id = c.lender_id
        JOIN portfolio pf ON pf.id = c.portfolio_id AND pf.lender_id = c.lender_id
        LEFT JOIN app_user u ON u.id = e.owner_user_id AND u.lender_id = e.lender_id
        WHERE e.lender_id = %(lender)s
          AND {scope_sql}
          AND (%(state)s::text IS NULL OR e.state = %(state)s)
          AND (%(case_id)s::uuid IS NULL OR e.case_id = %(case_id)s)
          AND (%(cursor_id)s::uuid IS NULL
               OR (e.created_at, e.id) < (%(cursor_created)s, %(cursor_id)s))
        ORDER BY (e.state = 'OPEN') DESC, e.created_at DESC, e.id DESC
        LIMIT %(limit)s
        """,
        {
            "lender": p.lender_id,
            **scope_params,
            "state": state,
            "case_id": case_id,
            "cursor_created": cursor_created,
            "cursor_id": cursor_id,
            "limit": limit + 1,
        },
    ).fetchall()

    page = rows[:limit]
    items = []
    for r in page:
        borrower_stub = {
            "id": r["borrower_id"],
            "lender_id": p.lender_id,
            "name": r["b_name"],
            "phone_enc": r["phone_enc"],
            "phone_key_id": r["phone_key_id"],
            "email_enc": r["email_enc"],
            "email_key_id": r["email_key_id"],
            "address_enc": r["address_enc"],
            "address_key_id": r["address_key_id"],
            "city": r["city"],
            "state": r["b_state"],
            "pincode": r["pincode"],
            "preferred_language": r["preferred_language"],
            "erased_at": r["erased_at"],
        }
        loan_stub = {"loan_account_last4": r["loan_account_last4"]}
        items.append(
            {
                "id": r["id"],
                "case_id": r["case_id"],
                "cause": r["cause"],
                "source_entity": r["source_entity"],
                "source_id": r["source_id"],
                "owner_user_id": r["owner_user_id"],
                "owner_name": r["owner_name"],
                "level": r["level"],
                "next_action": r["next_action"],
                "due_at": r["due_at"],
                "state": r["state"],
                "created_at": r["created_at"],
                "updated_at": r["updated_at"],
                "case_status": r["case_status"],
                "dpd": r["dpd"],
                "overdue_amount": r["overdue_amount"],
                "portfolio_name": r["portfolio_name"],
                "portfolio_product": r["portfolio_product"],
                "borrower": pii.borrower_view(borrower_stub, loan_stub, p.rank),
            }
        )
    next_cursor = db.encode_cursor(page[-1]["created_at"], page[-1]["id"]) if len(rows) > limit else None
    return {"items": items, "next_cursor": next_cursor}
