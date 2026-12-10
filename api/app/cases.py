"""Case routes. TK-03 adds unmask (O9); TK-06 adds close (O51). TK-07 adds case reads (O3, O4).

Unmask rules:
- Only a rank that holds O9 (L2 and L1) can unmask, and only a case in their scope (R17-BR3).
- The request needs a reason. The audit event keeps the reason and the field name, never the value
  (R15-BR2).
- A refused unmask attempt is also an audit event, unlike other refusals (R17-BR4).
- The response tells the client not to keep a copy (API Contracts O9).
"""

from typing import Annotated, Literal
from uuid import UUID

from fastapi import APIRouter, Depends, Response
from pydantic import BaseModel, ConfigDict, StringConstraints

from . import audit, case_state, pii
from .db import get_db
from .errors import ApiError
from .scope import case_in_scope
from .security import Principal, current_principal, require

router = APIRouter(prefix="/api")

CASE_SUMMARY_FIELDS = (
    "id", "version", "status", "close_reason", "dpd", "asset_tag", "default_flag",
    "default_rule_version_id", "track", "overdue_amount", "pending_amount",
    "opened_at", "paid_at", "closed_at", "reopened_at", "is_synthetic",
)


class UnmaskRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    field: Literal["PHONE", "EMAIL", "LOAN_ACCOUNT_NO"]
    reason: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=500)]


class CloseCaseRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    version: int
    close_reason: Literal["SETTLED", "WRITTEN_OFF"]
    reason: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=500)]


def _refused(conn, p: Principal, case_id: UUID, cause: str, field: str | None = None) -> ApiError:
    """Write the audit event of a refused unmask attempt, keep it, and return the 403 to raise."""
    if p.lender_id:
        audit.record(
            conn, lender_id=p.lender_id, actor_id=p.user_id, actor_role=p.role, action="PII_UNMASK_REFUSED",
            entity="collection_case", entity_id=case_id, result="REJECTED",
            payload={"case_id": case_id, "field": field, "cause": cause}, org_unit_id=p.org_unit_id,
        )
        conn.commit()  # keep the event: the 403 rolls back the rest of the request
    return ApiError(403, "FORBIDDEN", "You do not have access to this.")


def require_unmask(case_id: UUID, p: Principal = Depends(current_principal), conn=Depends(get_db)) -> Principal:
    """The permission check of O9. Unlike `require`, it audits a refusal (R17-BR4)."""
    if "O9" not in p.permissions:
        raise _refused(conn, p, case_id, "NO_PERMISSION")
    return p


require_unmask.permission = "O9"  # the R17-AC1 test reads it


@router.post("/cases/{case_id}/unmask", operation_id="O9")  # W04 (the button arrives in TK-07)
def unmask(case_id: UUID, body: UnmaskRequest, response: Response,
           p: Principal = Depends(require_unmask), conn=Depends(get_db)):
    case = conn.execute("SELECT * FROM collection_case WHERE id = %s", (case_id,)).fetchone()
    if case is None:
        raise ApiError(404, "NOT_FOUND", "No such case.")
    if case["lender_id"] != p.lender_id or not case_in_scope(conn, p, case["branch_id"]):
        raise _refused(conn, p, case_id, "OUT_OF_SCOPE", body.field)
    borrower = conn.execute("SELECT * FROM borrower WHERE id = %s", (case["borrower_id"],)).fetchone()
    loan = conn.execute("SELECT * FROM loan_account WHERE id = %s", (case["loan_account_id"],)).fetchone()
    value = pii.unmask(borrower, loan, body.field)
    audit.record(
        conn, lender_id=p.lender_id, actor_id=p.user_id, actor_role=p.role, action="PII_UNMASKED",
        entity="collection_case", entity_id=case_id, reason=body.reason,
        payload={"case_id": case_id, "borrower_id": borrower["id"], "field": body.field},
        org_unit_id=case["branch_id"],
    )
    response.headers["Cache-Control"] = "no-store"
    return {"field": body.field, "value": value}


@router.post("/cases/{case_id}/close", operation_id="O51")  # W04 (R21-BR2 C13, R21-BR5, R21-BR9)
def close_case(
    case_id: UUID,
    body: CloseCaseRequest,
    p: Principal = Depends(require("O51")),
    conn=Depends(get_db),
):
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
        cause=body.close_reason,
        actor_id=p.user_id,
        actor_role=p.role,
        expected_version=body.version,
        reason=body.reason,
        verified_permission="O51",
    )
    return {field: updated[field] for field in CASE_SUMMARY_FIELDS}
