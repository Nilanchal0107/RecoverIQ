"""W02 Executive, Regional, and Branch Dashboard routes (O2, O49; R12-BR1 to R12-BR4)."""

from datetime import date
from uuid import UUID

from fastapi import APIRouter, Depends, Header, Query, Request
from fastapi.sse import EventSourceResponse, ServerSentEvent

from ..core.db import get_db
from ..domain import dashboards_service
from ..domain.auth import Principal, require

router = APIRouter(prefix="/api")


@router.get("/dashboards/summary", operation_id="O2")  # W02 (R12-BR1 – BR4)
def dashboard_summary(
    from_: date | None = Query(default=None, alias="from"),
    to: date | None = None,
    org_unit_id: UUID | None = None,
    portfolio_id: UUID | None = None,
    p: Principal = Depends(require("O2")),
    conn=Depends(get_db),
):
    """Return scoped collection rate, resolution rate, ageing, roll rate, unit cost, R13 summary, and today's pins."""
    return dashboards_service.get_summary(
        conn,
        p,
        from_date=from_,
        to_date=to,
        org_unit_id=org_unit_id,
        portfolio_id=portfolio_id,
    )


def _live_context(
    org_unit_id: UUID | None = None,
    last_event_id: str | None = Header(default=None, alias="Last-Event-ID"),
    p: Principal = Depends(require("O49")),
    conn=Depends(get_db),
) -> dashboards_service.LiveStreamContext:
    return dashboards_service.prepare_live_stream(
        conn,
        p,
        org_unit_id=org_unit_id,
        last_event_id=last_event_id,
    )


_live_context.permission = "O49"


@router.get("/dashboards/live", operation_id="O49", response_class=EventSourceResponse)  # W02 (R12-BR2, R12-BR3)
async def dashboard_live(
    request: Request,
    ctx: dashboards_service.LiveStreamContext = Depends(_live_context),
):
    """Stream scoped after-commit visit pins (or EXEC branch counts), confirmed payments, and completed calls."""
    async for event in dashboards_service.stream_live_events(ctx, is_disconnected=request.is_disconnected):
        if event is None:
            yield ServerSentEvent(comment="connected")
        else:
            yield ServerSentEvent(id=event["id"], event=event["event"], raw_data=event["data"])
