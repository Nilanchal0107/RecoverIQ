"""Borrower notes: audio upload (O31), playback (O57), transcript versions (O58, O59) (R20, R07-BR8)."""

from uuid import UUID

from fastapi import APIRouter, Depends, Header, Request, Response
from pydantic import BaseModel, ConfigDict, Field

from ..core.db import get_db
from ..core.errors import ApiError
from ..domain import notes_service
from ..domain.auth import Principal, require

router = APIRouter(prefix="/api")


async def audio_body(request: Request, content_length: int | None = Header(default=None)) -> bytes:
    """The raw request body, refused before it is read when it says it is over 2 MB (R20-BR3)."""
    if content_length is not None and content_length > notes_service.MAX_AUDIO_BYTES:
        raise ApiError(413, "TOO_LARGE", "Audio must be under 2 MB.", rule_ids=["R20-BR3"])
    return await request.body()


@router.put("/notes/{note_id}/audio", operation_id="O31")  # M07 (R07-BR8, R20-BR5)
def upload_audio(
    note_id: UUID,
    body: bytes = Depends(audio_body),
    x_content_sha256: str | None = Header(default=None),
    p: Principal = Depends(require("O31")),
    conn=Depends(get_db),
):
    return notes_service.upload_audio(conn, p, note_id=note_id, claimed_sha256=x_content_sha256, body=body)


@router.get("/notes/{note_id}/audio", operation_id="O57")  # W04, M03 (R16-BR1, R20-BR5)
def play_audio(note_id: UUID, p: Principal = Depends(require("O57")), conn=Depends(get_db)):
    audio = notes_service.play_audio(conn, p, note_id=note_id)
    return Response(content=audio, media_type="audio/aac", headers={"Cache-Control": "no-store"})


@router.get("/notes/{note_id}/transcript-versions", operation_id="O58")  # W04 (R20-BR7)
def list_versions(note_id: UUID, p: Principal = Depends(require("O58")), conn=Depends(get_db)):
    return notes_service.list_versions(conn, p, note_id=note_id)


class Correction(BaseModel):
    model_config = ConfigDict(extra="forbid")
    text: str = Field(min_length=1, max_length=5000)


@router.post("/notes/{note_id}/transcript-versions", status_code=201, operation_id="O59")  # M07 (R20-BR7)
def correct(note_id: UUID, body: Correction, p: Principal = Depends(require("O59")), conn=Depends(get_db)):
    return notes_service.correct_transcript(conn, p, note_id=note_id, text=body.text)
