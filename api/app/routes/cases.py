"""Case routes: queue (O3), detail (O4), live SSE (O10), unmask (O9), and close (O51)."""

from typing import Annotated, Literal
from uuid import UUID

from fastapi import APIRouter, Depends, Header, Query, Request, Response
from fastapi.sse import EventSourceResponse, ServerSentEvent
from pydantic import BaseModel, ConfigDict, StringConstraints

from ..core.db import get_db
from ..domain import cases_service, outbox, scoring
from ..domain.auth import Principal, current_principal, require

router = APIRouter(prefix="/api")


class TrackOverrideRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    version: int
    track: Literal["DIGITAL", "FIELD"]
    reason_code: Literal["HARDSHIP", "RELATIONSHIP", "WRONG_SCORE", "OTHER"]
    reason_text: str | None = None


class TrackOverrideClearRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    version: int


class UnmaskRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    field: Literal["PHONE", "EMAIL", "LOAN_ACCOUNT_NO"]
    reason: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=500)]


class CloseCaseRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    version: int
    close_reason: Literal["SETTLED", "WRITTEN_OFF"]
    reason: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=500)]


def require_unmask(
    case_id: UUID,
    p: Principal = Depends(current_principal),
    conn=Depends(get_db),
) -> Principal:
    """The permission check of O9. Unlike `require`, it audits a refusal (R17-BR4)."""
    if "O9" not in p.permissions:
        raise cases_service.record_refused_unmask(conn, p, case_id, "NO_PERMISSION")
    return p


require_unmask.permission = "O9"  # the R17-AC1 test reads it


@router.get("/cases", operation_id="O3")  # W03, W06 (R02-BR7, R17-BR3)
def list_cases(
    status: Literal["OPEN", "IN_PROGRESS", "PTP", "DISPUTED", "PAID", "CLOSED"] | None = None,
    track: Literal["UNROUTED", "DIGITAL", "FIELD"] | None = None,
    band: Literal["HIGH", "MEDIUM", "LOW"] | None = None,
    asset_tag: Literal["STANDARD", "SMA_0", "SMA_1", "SMA_2", "NPA"] | None = None,
    default_flag: bool | None = None,
    branch_id: UUID | None = None,
    region_id: UUID | None = None,
    portfolio_id: UUID | None = None,
    agent_id: UUID | None = None,
    q: str | None = None,
    unmapped: bool = False,
    limit: int = Query(50, ge=1, le=200),
    cursor: str | None = None,
    accept_language: str | None = Header(default=None, alias="Accept-Language"),
    p: Principal = Depends(require("O3")),
    conn=Depends(get_db),
):
    return cases_service.list_cases(
        conn,
        p,
        status=status,
        track=track,
        band=band,
        asset_tag=asset_tag,
        default_flag=default_flag,
        branch_id=branch_id,
        region_id=region_id,
        portfolio_id=portfolio_id,
        agent_id=agent_id,
        q=q,
        unmapped=unmapped,
        limit=limit,
        cursor=cursor,
        language=scoring.parse_language(accept_language),
    )


@router.get("/cases/{case_id}", operation_id="O4")  # W04 (R02-BR5, R21)
def get_case(
    case_id: UUID,
    accept_language: str | None = Header(default=None, alias="Accept-Language"),
    p: Principal = Depends(require("O4")),
    conn=Depends(get_db),
):
    return cases_service.get_case_detail(
        conn,
        p,
        case_id=case_id,
        language=scoring.parse_language(accept_language),
    )


def _sse_context(
    case_id: UUID,
    last_event_id: str | None = Header(default=None, alias="Last-Event-ID"),
    p: Principal = Depends(require("O10")),
    conn=Depends(get_db),
) -> tuple[UUID, UUID, int | None, str]:
    return cases_service.prepare_case_event_stream(
        conn,
        p,
        case_id=case_id,
        last_event_id=last_event_id,
    )


_sse_context.permission = "O10"


@router.get("/cases/{case_id}/events", operation_id="O10", response_class=EventSourceResponse)  # W04 (R21-BR7)
async def case_events(
    request: Request,
    ctx: tuple[UUID, UUID, int | None, str] = Depends(_sse_context),
):
    """Stream after-commit domain events for one case via PostgreSQL LISTEN/NOTIFY (R21-BR7, Event Catalogue §1)."""
    lender_id, case_id, resume_seq, dsn = ctx
    async for event in outbox.stream_case_events(
        dsn=dsn,
        lender_id=lender_id,
        case_id=case_id,
        resume_seq=resume_seq,
        is_disconnected=request.is_disconnected,
    ):
        if event is None:
            yield ServerSentEvent(comment="connected")
        else:
            yield ServerSentEvent(id=event["id"], event=event["event"], raw_data=event["data"])


@router.post("/cases/{case_id}/unmask", operation_id="O9")  # W04
def unmask(
    case_id: UUID,
    body: UnmaskRequest,
    response: Response,
    p: Principal = Depends(require_unmask),
    conn=Depends(get_db),
):
    result = cases_service.unmask_case_field(
        conn,
        p,
        case_id=case_id,
        field=body.field,
        reason=body.reason,
    )
    response.headers["Cache-Control"] = "no-store"
    return result


@router.post("/cases/{case_id}/close", operation_id="O51")  # W04 (R21-BR2 C13, R21-BR5, R21-BR9)
def close_case(
    case_id: UUID,
    body: CloseCaseRequest,
    p: Principal = Depends(require("O51")),
    conn=Depends(get_db),
):
    return cases_service.close_case(
        conn,
        p,
        case_id=case_id,
        version=body.version,
        close_reason=body.close_reason,
        reason=body.reason,
    )


@router.post("/cases/{case_id}/track-override", operation_id="O5")  # W04 (R03-BR4)
def override_case_track(
    case_id: UUID,
    body: TrackOverrideRequest,
    accept_language: str | None = Header(default=None, alias="Accept-Language"),
    p: Principal = Depends(require("O5")),
    conn=Depends(get_db),
):
    return cases_service.override_case_track(
        conn,
        p,
        case_id=case_id,
        version=body.version,
        track=body.track,
        reason_code=body.reason_code,
        reason_text=body.reason_text,
        language=scoring.parse_language(accept_language),
    )


@router.post("/cases/{case_id}/track-override/clear", operation_id="O50")  # W04 (R03-BR4)
def clear_case_track_override(
    case_id: UUID,
    body: TrackOverrideClearRequest,
    accept_language: str | None = Header(default=None, alias="Accept-Language"),
    p: Principal = Depends(require("O50")),
    conn=Depends(get_db),
):
    return cases_service.clear_case_track_override(
        conn,
        p,
        case_id=case_id,
        version=body.version,
        language=scoring.parse_language(accept_language),
    )
