"""Case routes. TK-03 adds unmask (O9); TK-06 adds close (O51). TK-07 adds case reads (O3, O4)."""

from typing import Annotated, Literal
from uuid import UUID

from fastapi import APIRouter, Depends, Response
from pydantic import BaseModel, ConfigDict, StringConstraints

from ..core.db import get_db
from ..domain import cases_service
from ..domain.auth import Principal, current_principal, require

router = APIRouter(prefix="/api")


class UnmaskRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    field: Literal["PHONE", "EMAIL", "LOAN_ACCOUNT_NO"]
    reason: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=500)]


class CloseCaseRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    version: int
    close_reason: Literal["SETTLED", "WRITTEN_OFF"]
    reason: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=500)]


def require_unmask(
    case_id: UUID,
    p: Principal = Depends(current_principal),
    conn=Depends(get_db),
) -> Principal:
    """The permission check of O9. Unlike `require`, it audits a refusal (R17-BR4)."""
    if "O9" not in p.permissions:
        raise cases_service.record_refused_unmask(conn, p, case_id, "NO_PERMISSION")
    return p


require_unmask.permission = "O9"  # the R17-AC1 test reads it


@router.post("/cases/{case_id}/unmask", operation_id="O9")  # W04 (the button arrives in TK-07)
def unmask(
    case_id: UUID,
    body: UnmaskRequest,
    response: Response,
    p: Principal = Depends(require_unmask),
    conn=Depends(get_db),
):
    result = cases_service.unmask_case_field(
        conn,
        p,
        case_id=case_id,
        field=body.field,
        reason=body.reason,
    )
    response.headers["Cache-Control"] = "no-store"
    return result


@router.post("/cases/{case_id}/close", operation_id="O51")  # W04 (R21-BR2 C13, R21-BR5, R21-BR9)
def close_case(
    case_id: UUID,
    body: CloseCaseRequest,
    p: Principal = Depends(require("O51")),
    conn=Depends(get_db),
):
    return cases_service.close_case(
        conn,
        p,
        case_id=case_id,
        version=body.version,
        close_reason=body.close_reason,
        reason=body.reason,
    )
