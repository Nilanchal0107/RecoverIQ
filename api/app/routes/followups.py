"""Promises, disputes and escalations (O52 to O54, O14, O15, O72, O71, O16; W04, W07; R11)."""

from datetime import date
from typing import Annotated, Literal
from uuid import UUID

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel, ConfigDict, Field, StringConstraints

from ..core.db import get_db
from ..domain import disputes_service, escalations_service, promises_service
from ..domain.auth import Principal, require

router = APIRouter(prefix="/api")

Text = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=1000)]
DisputeType = Literal["PAID_CLAIM", "AMOUNT_WRONG", "NOT_MY_LOAN", "AGENT_CONDUCT", "OTHER"]
EscalationCause = Literal[
    "PTP_BROKEN_REPEAT", "TASK_OVERDUE", "LATE_VIOLATION", "FLAGGED_VISIT", "DEPOSIT_OVERDUE", "DEPOSIT_REJECTED", "CURE_HELD",
]


class _Body(BaseModel):
    model_config = ConfigDict(extra="forbid")


class PromiseRequest(_Body):
    version: int
    amount: int = Field(description="paise")
    due_date: date
    borrower_words: Text | None = None


class CancelPromiseRequest(_Body):
    version: int
    reason: Text


class DisputeRequest(_Body):
    version: int
    type: DisputeType
    note: str | None = Field(default=None, max_length=2000)


class NextActionRequest(_Body):
    next_action: Text


class CloseEscalationRequest(_Body):
    note: Text | None = None


class ResolveDisputeRequest(_Body):
    outcome: Literal["RESOLVED_FOR_BORROWER", "RESOLVED_FOR_LENDER"]
    resolution_note: Text


@router.post("/cases/{case_id}/promises", status_code=201, operation_id="O52")  # W04 (R11-BR1)
def create_promise(case_id: UUID, body: PromiseRequest, p: Principal = Depends(require("O52")), conn=Depends(get_db)):
    return promises_service.create(conn, p, case_id=case_id, version=body.version, amount=body.amount,
                                   due_date=body.due_date, borrower_words=body.borrower_words)


@router.post("/promises/{promise_id}/cancel", operation_id="O53")  # W04 (R21-BR2)
def cancel_promise(promise_id: UUID, body: CancelPromiseRequest, p: Principal = Depends(require("O53")),
                   conn=Depends(get_db)):
    return promises_service.cancel(conn, p, promise_id=promise_id, version=body.version, reason=body.reason)


@router.post("/cases/{case_id}/disputes", status_code=201, operation_id="O54")  # W04 (R11-BR7, BR8)
def create_dispute(case_id: UUID, body: DisputeRequest, p: Principal = Depends(require("O54")), conn=Depends(get_db)):
    return disputes_service.create(conn, p, case_id=case_id, version=body.version, kind=body.type, note=body.note)


@router.get("/escalations", operation_id="O14")  # W07 (R11-BR5, BR6)
def list_escalations(
    state: Literal["OPEN", "ACTIONED", "CLOSED"] | None = None,
    owner: Literal["me"] | None = None,
    cause: EscalationCause | None = None,
    case_id: UUID | None = None,
    limit: int = Query(50, ge=1, le=200),
    cursor: str | None = None,
    p: Principal = Depends(require("O14")),
    conn=Depends(get_db),
):
    return escalations_service.list_escalations(conn, p, state=state, mine=owner == "me", cause=cause,
                                                case_id=case_id, limit=limit, cursor=cursor)


@router.post("/escalations/{escalation_id}/actions", operation_id="O15")  # W07 (R11-BR6)
def act_on_escalation(escalation_id: UUID, body: NextActionRequest, p: Principal = Depends(require("O15")),
                      conn=Depends(get_db)):
    return escalations_service.act(conn, p, escalation_id=escalation_id, next_action=body.next_action)


@router.post("/escalations/{escalation_id}/close", operation_id="O72")  # W07 (R11 §4)
def close_escalation(escalation_id: UUID, body: CloseEscalationRequest, p: Principal = Depends(require("O72")),
                     conn=Depends(get_db)):
    return escalations_service.close(conn, p, escalation_id=escalation_id, note=body.note)


@router.get("/disputes", operation_id="O71")  # W07 (R11-BR8)
def list_disputes(
    state: Literal["OPEN", "RESOLVED_FOR_BORROWER", "RESOLVED_FOR_LENDER"] | None = None,
    owner: Literal["me"] | None = None,
    type: DisputeType | None = None,
    limit: int = Query(50, ge=1, le=200),
    cursor: str | None = None,
    p: Principal = Depends(require("O71")),
    conn=Depends(get_db),
):
    return disputes_service.list_disputes(conn, p, state=state, mine=owner == "me", kind=type, limit=limit, cursor=cursor)


@router.post("/disputes/{dispute_id}/resolve", operation_id="O16")  # W07 (R11-BR8)
def resolve_dispute(dispute_id: UUID, body: ResolveDisputeRequest, p: Principal = Depends(require("O16")),
                    conn=Depends(get_db)):
    return disputes_service.resolve(conn, p, dispute_id=dispute_id, outcome=body.outcome, note=body.resolution_note)
