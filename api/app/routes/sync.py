"""Offline sync (O30, O28; Offline Sync Spec, R07-BR5, R07-BR7). Both need an agent device token."""

from datetime import datetime
from uuid import UUID

from fastapi import APIRouter, Depends
from pydantic import AwareDatetime, BaseModel, ConfigDict

from ..core.db import get_db
from ..domain import sync_service
from ..domain.auth import Principal, require

router = APIRouter(prefix="/api")


class PushRow(BaseModel):
    model_config = ConfigDict(extra="forbid")
    client_uuid: UUID
    action_type: sync_service.ActionType
    case_id: UUID
    device_time: AwareDatetime
    gps_time: AwareDatetime | None = None
    uptime_ms: int | None = None
    payload: dict  # checked per action type, so a bad payload fails its row only (REJECTED_INVALID)


class PushBody(BaseModel):
    model_config = ConfigDict(extra="forbid")
    rows: list[PushRow]


@router.post("/sync/push", operation_id="O30")  # M12 (R07-BR5)
def push(body: PushBody, p: Principal = Depends(require("O30")), conn=Depends(get_db)):
    return sync_service.push(conn, p, [r.model_dump() for r in body.rows])


@router.get("/sync/pull", operation_id="O28")  # M12 (R07-BR7, R21-BR8)
def pull(
    schema_version: int,
    last_pulled_at: datetime | None = None,
    p: Principal = Depends(require("O28")),
    conn=Depends(get_db),
):
    return sync_service.pull(conn, p, last_pulled_at=last_pulled_at, schema_version=schema_version)
