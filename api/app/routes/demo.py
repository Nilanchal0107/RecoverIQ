"""Demo controls, including scoped simulated time (R23-AC3, O44)."""

from datetime import datetime

from fastapi import APIRouter, Depends
from pydantic import BaseModel, ConfigDict

from ..core.db import get_db
from ..domain import demo_service
from ..domain.auth import Principal, require

router = APIRouter(prefix="/api")


class SimulatedTimeRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    simulated_now: datetime | None


@router.put("/demo/simulated-time", operation_id="O44")
def set_simulated_time(
    body: SimulatedTimeRequest,
    p: Principal = Depends(require("O44")),
    conn=Depends(get_db),
):
    return demo_service.set_simulated_time(conn, p, body.simulated_now)
