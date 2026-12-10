"""Case operations, audited PII unmasking (O9), and manager close (O51; R21-BR2 C13, R21-BR5, R21-BR9)."""

from uuid import UUID

from ..core.errors import ApiError
from . import audit, case_state, pii
from .auth import Principal
from .scope import case_in_scope

CASE_SUMMARY_FIELDS = (
    "id",
    "version",
    "status",
    "close_reason",
    "dpd",
    "asset_tag",
    "default_flag",
    "default_rule_version_id",
    "track",
    "overdue_amount",
    "pending_amount",
    "opened_at",
    "paid_at",
    "closed_at",
    "reopened_at",
    "is_synthetic",
)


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


def close_case(
    conn,
    p: Principal,
    *,
    case_id: UUID,
    version: int,
    close_reason: str,
    reason: str,
) -> dict:
    """Close an in-scope case as SETTLED or WRITTEN_OFF via the Case State Machine (O51, R21-BR2 C13)."""
    case = conn.execute(
        "SELECT * FROM collection_case WHERE id = %s AND lender_id = %s FOR UPDATE",
        (case_id, p.lender_id),
    ).fetchone()
    if case is None:
        raise ApiError(404, "NOT_FOUND", "No such case.")
    if not case_in_scope(conn, p, case["branch_id"]):
        raise ApiError(403, "FORBIDDEN", "You do not have access to this.")
    updated = case_state.transition_case(
        conn,
        lender_id=p.lender_id,
        case_id=case_id,
        to_status="CLOSED",
        cause=close_reason,
        actor_id=p.user_id,
        actor_role=p.role,
        expected_version=version,
        reason=reason,
        verified_permission="O51",
    )
    return {field: updated[field] for field in CASE_SUMMARY_FIELDS}
