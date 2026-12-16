"""Escalations inbox route (O14; W07, R15-AC2)."""

from typing import Literal
from uuid import UUID

from fastapi import APIRouter, Depends, Query

from ..core.db import get_db
from ..domain import escalations_service
from ..domain.auth import Principal, require

router = APIRouter(prefix="/api")


@router.get("/escalations", operation_id="O14")  # W07 (R15-AC2)
def list_escalations(
    state: Literal["OPEN", "ACTIONED", "CLOSED"] | None = None,
    case_id: UUID | None = None,
    limit: int = Query(50, ge=1, le=200),
    cursor: str | None = None,
    p: Principal = Depends(require("O14")),
    conn=Depends(get_db),
):
    return escalations_service.list_escalations(
        conn, p, state=state, case_id=case_id, limit=limit, cursor=cursor
    )
