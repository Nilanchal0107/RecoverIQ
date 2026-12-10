"""The audit log screen W14: list events (O24) and check the chain (O25)."""

import uuid
from datetime import datetime
from typing import Literal

from fastapi import APIRouter, Depends, Query, Response
from pydantic import BaseModel, ConfigDict, Field

from ..core.db import get_db
from ..domain import audit_service
from ..domain.auth import Principal, require

router = APIRouter(prefix="/api")


class VerifyRange(BaseModel):
    model_config = ConfigDict(extra="forbid")
    from_seq: int | None = Field(None, ge=1)
    to_seq: int | None = Field(None, ge=1)


@router.get("/audit-events", operation_id="O24")  # W14
def list_events(
    entity: str | None = None,
    entity_id: uuid.UUID | None = None,
    actor_id: uuid.UUID | None = None,
    action: str | None = None,
    result: Literal["OK", "BLOCKED", "FLAGGED", "REJECTED"] | None = None,
    from_: datetime | None = Query(None, alias="from"),
    to: datetime | None = None,
    format: Literal["json", "csv"] = "json",
    limit: int = Query(50, ge=1, le=200),
    cursor: str | None = None,
    p: Principal = Depends(require("O24")),
    conn=Depends(get_db),
):
    if format == "csv":
        content = audit_service.export_audit_csv(
            conn,
            p,
            entity=entity,
            entity_id=entity_id,
            actor_id=actor_id,
            action=action,
            result=result,
            from_=from_,
            to=to,
        )
        return Response(
            content,
            media_type="text/csv",
            headers={"Content-Disposition": 'attachment; filename="audit-events.csv"'},
        )
    return audit_service.list_audit_events(
        conn,
        p,
        entity=entity,
        entity_id=entity_id,
        actor_id=actor_id,
        action=action,
        result=result,
        from_=from_,
        to=to,
        limit=limit,
        cursor=cursor,
    )


@router.post("/audit-events/verify", operation_id="O25")  # W14
def verify_chain(
    body: VerifyRange | None = None,
    p: Principal = Depends(require("O25")),
    conn=Depends(get_db),
):
    body = body or VerifyRange()
    return audit_service.verify_audit_chain(conn, p, from_seq=body.from_seq, to_seq=body.to_seq)
