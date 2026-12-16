"""Bridged calls and recording playback (O29, O55, O56; CR-02, R15-AC8, R16-BR1)."""

from uuid import UUID

from fastapi import APIRouter, Depends, Response
from pydantic import BaseModel, ConfigDict, Field

from ..core.db import get_db
from ..domain import telephony_service
from ..domain.auth import Principal, require

router = APIRouter(prefix="/api")


class StartCallBody(BaseModel):
    model_config = ConfigDict(extra="forbid")
    case_id: UUID


class EndCallBody(BaseModel):
    model_config = ConfigDict(extra="forbid")
    duration_s: int | None = Field(None, ge=0, le=86400)


@router.post("/calls", status_code=201, operation_id="O29")  # M05 (CR-02, R15-AC8)
def start_call(body: StartCallBody, p: Principal = Depends(require("O29")), conn=Depends(get_db)):
    return telephony_service.start_call(conn, p, case_id=body.case_id)


@router.post("/calls/{call_id}/end", operation_id="O55")  # M05 (CR-02, R15-AC8)
def end_call(
    call_id: str,
    body: EndCallBody | None = None,
    p: Principal = Depends(require("O55")),
    conn=Depends(get_db),
):
    return telephony_service.end_call(
        conn, p, call_id=call_id, duration_s=body.duration_s if body else None
    )


@router.get("/recordings/{recording_id}/audio", operation_id="O56")  # M03, W04 (R15-BR1, R16-BR1)
def get_recording_audio(
    recording_id: UUID,
    p: Principal = Depends(require("O56")),
    conn=Depends(get_db),
):
    wav_bytes = telephony_service.get_recording_audio(conn, p, recording_id=recording_id)
    return Response(
        content=wav_bytes,
        media_type="audio/wav",
        headers={"Cache-Control": "no-store"},
    )
