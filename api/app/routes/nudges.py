"""Manual nudge and demo inbox (O6, O91)."""

from typing import Literal
from uuid import UUID

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel, ConfigDict

from ..core.db import get_db
from ..domain import messages_service
from ..domain.auth import Principal, require

router = APIRouter(prefix="/api")

Channel = Literal["SMS", "EMAIL", "WHATSAPP"]


class NudgeBody(BaseModel):
    model_config = ConfigDict(extra="forbid")
    template_key: Literal["OVERDUE_NOTICE", "REMINDER", "PTP_DUE", "PAYMENT_RECEIVED", "AGENT_ASSIGNED"]
    channel: Channel | None = None


@router.post("/cases/{case_id}/nudges", status_code=201, operation_id="O6")  # W04 (R08-BR1, R15-BR5)
def send_nudge(case_id: UUID, body: NudgeBody, p: Principal = Depends(require("O6")), conn=Depends(get_db)):
    return messages_service.send_nudge(conn, p, case_id=case_id, template_key=body.template_key, channel=body.channel)


@router.get("/demo/inbox", operation_id="O91")  # W18 (R08-BR8)
def demo_inbox(
    channel: Channel | None = None,
    case_id: UUID | None = None,
    limit: int = Query(50, ge=1, le=200),
    cursor: UUID | None = None,
    p: Principal = Depends(require("O91")),
    conn=Depends(get_db),
):
    return messages_service.list_demo_inbox(
        conn, p, channel=channel, case_id=case_id, limit=limit, cursor=cursor
    )
