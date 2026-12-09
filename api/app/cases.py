"""Case routes. TK-03 has only the unmask (O9; R16-BR1, R15-BR1). TK-07 adds the case reads (O3, O4).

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

from . import audit, pii
from .db import get_db
from .errors import ApiError
from .scope import case_in_scope
from .security import Principal, current_principal

router = APIRouter(prefix="/api")


class UnmaskRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    field: Literal["PHONE", "EMAIL", "LOAN_ACCOUNT_NO"]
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
