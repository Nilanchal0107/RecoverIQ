"""W11 Learning: proposals, hand drafts, decisions and "Run learning job now" (O19, O76, O20, O77; R14-BR2 – BR6)."""

from typing import Any, Literal
from uuid import UUID

from fastapi import APIRouter, Depends
from pydantic import BaseModel, ConfigDict, Field

from ..core.db import get_db
from ..domain import learning_service
from ..domain.auth import Principal, require

router = APIRouter(prefix="/api")


class HandDraftRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    portfolio_id: UUID
    kind: Literal["SCORECARD", "TRACK_THRESHOLD"]
    params: dict[str, Any]


class DecisionRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    decision: Literal["APPROVE", "REJECT"]
    reason: str = Field(min_length=1, max_length=500)  # R14-BR5: with a reason


@router.get("/learning/proposals", operation_id="O19")
def list_proposals(state: Literal["PROPOSED", "APPROVED", "ACTIVE", "REJECTED", "EXPIRED", "RETIRED"] | None = None,
                   portfolio_id: UUID | None = None, p: Principal = Depends(require("O19")), conn=Depends(get_db)):
    return learning_service.list_proposals(conn, p, state=state, portfolio_id=portfolio_id)


@router.post("/learning/proposals", status_code=201, operation_id="O76")
def hand_draft(body: HandDraftRequest, p: Principal = Depends(require("O76")), conn=Depends(get_db)):
    return learning_service.hand_draft(conn, p, portfolio_id=body.portfolio_id, kind=body.kind, params=body.params)


@router.post("/learning/proposals/{proposal_id}/decision", operation_id="O20")
def decide(proposal_id: UUID, body: DecisionRequest, p: Principal = Depends(require("O20")), conn=Depends(get_db)):
    return learning_service.decide(conn, p, proposal_id=proposal_id, decision=body.decision, reason=body.reason)


@router.post("/learning/run", status_code=202, operation_id="O77")
def run(p: Principal = Depends(require("O77")), conn=Depends(get_db)):
    return learning_service.run_now(conn, p)
