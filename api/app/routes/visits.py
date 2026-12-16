"""Visit review endpoints (O69, O70; W09, R06-BR9)."""

from datetime import date, datetime
from typing import Annotated, Literal
from uuid import UUID

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel, ConfigDict, StringConstraints

from ..core.db import get_db
from ..domain import visits_service
from ..domain.auth import Principal, require

router = APIRouter(prefix="/api")


class VisitReviewRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    result: Literal["ACCEPTED", "QUERIED"]
    note: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=1000)]


@router.get("/visits", operation_id="O69")  # W09 (R06-BR9)
def list_visits(
    review_state: Literal["FLAGGED", "ACCEPTED", "QUERIED", "NOT_FLAGGED", "ALL"] = "FLAGGED",
    agent_id: UUID | None = None,
    from_dt: datetime | date | None = Query(default=None, alias="from"),
    to_dt: datetime | date | None = Query(default=None, alias="to"),
    limit: int = Query(50, ge=1, le=200),
    cursor: str | None = None,
    p: Principal = Depends(require("O69")),
    conn=Depends(get_db),
):
    return visits_service.list_visits(
        conn,
        p,
        review_state=review_state,
        agent_id=agent_id,
        from_dt=from_dt,
        to_dt=to_dt,
        limit=limit,
        cursor=cursor,
    )


@router.post("/visits/{visit_id}/review", operation_id="O70")  # W09 (R06-BR9)
def review_visit(
    visit_id: UUID,
    body: VisitReviewRequest,
    p: Principal = Depends(require("O70")),
    conn=Depends(get_db),
):
    return visits_service.review_visit(
        conn,
        p,
        visit_id=visit_id,
        result=body.result,
        note=body.note,
    )
