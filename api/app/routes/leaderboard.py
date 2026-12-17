"""Agent Leaderboard W13 & My Progress M13 routes (O23, O79; R13-BR1 to R13-BR6)."""

from typing import Literal
from uuid import UUID

from fastapi import APIRouter, Depends

from ..core.db import get_db
from ..domain import leaderboard_service
from ..domain.auth import Principal, require

router = APIRouter(prefix="/api")


@router.get("/leaderboard", operation_id="O23")  # W13, M13 (R13-BR1 – BR6)
def leaderboard(
    period: Literal["CURRENT", "LAST_MONTH"] = "CURRENT",
    branch_id: UUID | None = None,
    region_id: UUID | None = None,
    p: Principal = Depends(require("O23")),
    conn=Depends(get_db),
):
    """Fair score leaderboard for managers, or anonymised self-progress view for an agent."""
    return leaderboard_service.get_leaderboard(
        conn,
        p,
        period=period,
        branch_id=branch_id,
        region_id=region_id,
    )


@router.get("/leaderboard/agents/{agent_id}/events", operation_id="O79")  # W13, M13 (R13-BR5, R13-AC3)
def leaderboard_agent_events(
    agent_id: UUID,
    period: Literal["CURRENT", "LAST_MONTH"] = "CURRENT",
    p: Principal = Depends(require("O79")),
    conn=Depends(get_db),
):
    """Return confirmed payments and penalty events with audit hashes behind an agent's Fair Score row."""
    return leaderboard_service.get_agent_events(
        conn,
        p,
        agent_id=agent_id,
        period=period,
    )
