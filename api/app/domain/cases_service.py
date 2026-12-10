"""Case operations and audited PII unmasking (O9; R16-BR1, R15-BR1, R17-BR3)."""

from uuid import UUID

from ..core.errors import ApiError
from . import audit, pii
from .auth import Principal
from .scope import case_in_scope


def record_refused_unmask(
    conn,
    p: Principal,
    case_id: UUID,
    cause: str,
    field: str | None = None,
) -> ApiError:
    """Write the audit event of a refused unmask attempt, commit it, and return the 403 to raise."""
    if p.lender_id:
        audit.record(
            conn,
            lender_id=p.lender_id,
            actor_id=p.user_id,
            actor_role=p.role,
            action="PII_UNMASK_REFUSED",
            entity="collection_case",
            entity_id=case_id,
            result="REJECTED",
            payload={"case_id": case_id, "field": field, "cause": cause},
            org_unit_id=p.org_unit_id,
        )
        conn.commit()  # keep the event: the 403 rolls back the rest of the request
    return ApiError(403, "FORBIDDEN", "You do not have access to this.")


def unmask_case_field(
    conn,
    p: Principal,
    *,
    case_id: UUID,
    field: str,
    reason: str,
) -> dict:
    case = conn.execute("SELECT * FROM collection_case WHERE id = %s", (case_id,)).fetchone()
    if case is None:
        raise ApiError(404, "NOT_FOUND", "No such case.")
    if case["lender_id"] != p.lender_id or not case_in_scope(conn, p, case["branch_id"]):
        raise record_refused_unmask(conn, p, case_id, "OUT_OF_SCOPE", field)
    borrower = conn.execute("SELECT * FROM borrower WHERE id = %s", (case["borrower_id"],)).fetchone()
    loan = conn.execute("SELECT * FROM loan_account WHERE id = %s", (case["loan_account_id"],)).fetchone()
    value = pii.unmask(borrower, loan, field)
    audit.record(
        conn,
        lender_id=p.lender_id,
        actor_id=p.user_id,
        actor_role=p.role,
        action="PII_UNMASKED",
        entity="collection_case",
        entity_id=case_id,
        reason=reason,
        payload={"case_id": case_id, "borrower_id": borrower["id"], "field": field},
        org_unit_id=case["branch_id"],
    )
    return {"field": field, "value": value}
