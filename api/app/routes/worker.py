"""The AI worker pulls jobs with its own token (O95–O98; Architecture AD-13; R20-BR6, R24-BR1)."""

from typing import Literal
from uuid import UUID

from fastapi import APIRouter, Depends, Header, Response
from pydantic import BaseModel, ConfigDict, Field

from ..core.db import get_db
from ..domain import notes_service

router = APIRouter(prefix="/api")


def worker(authorization: str | None = Header(default=None)) -> None:
    notes_service.check_worker_token(authorization)


class Claim(BaseModel):
    model_config = ConfigDict(extra="forbid")
    kinds: list[Literal["SCORE_V2", "TRANSCRIBE", "SENTIMENT_BATCH", "LEARNING_LABELS", "LEARNING_PROPOSAL"]]


class Result(BaseModel):
    model_config = ConfigDict(extra="forbid")
    output: dict
    model_name: str = Field(min_length=1, max_length=100)
    model_version: str = Field(min_length=1, max_length=100)


class Failure(BaseModel):
    model_config = ConfigDict(extra="forbid")
    error: str = Field(max_length=2000)


@router.post("/worker/jobs/claim", operation_id="O95", dependencies=[Depends(worker)])
def claim(body: Claim, conn=Depends(get_db)):
    job = notes_service.claim(conn, body.kinds)
    return job if job is not None else Response(status_code=204)


@router.get("/worker/jobs/{job_id}/audio", operation_id="O98", dependencies=[Depends(worker)])
def audio(job_id: UUID, conn=Depends(get_db)):
    return Response(content=notes_service.job_audio(conn, job_id), media_type="audio/aac")


@router.post("/worker/jobs/{job_id}/result", status_code=204, operation_id="O96", dependencies=[Depends(worker)])
def result(job_id: UUID, body: Result, conn=Depends(get_db)):
    notes_service.job_result(conn, job_id, output=body.output, model_name=body.model_name,
                             model_version=body.model_version)


@router.post("/worker/jobs/{job_id}/failure", status_code=204, operation_id="O97", dependencies=[Depends(worker)])
def failure(job_id: UUID, body: Failure, conn=Depends(get_db)):
    notes_service.job_failure(conn, job_id, error=body.error)
