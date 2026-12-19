"""Demo controls, including scoped simulated time (R23-AC3, O44)."""

from datetime import datetime

from fastapi import APIRouter, Depends
from pydantic import BaseModel, ConfigDict

from ..core.db import get_db
from ..domain import demo_service, jobs_service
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
    result = demo_service.set_simulated_time(conn, p, body.simulated_now)
    conn.commit()
    # The demo does not wait for the next hour: the new time breaks a late promise now (R11-BR4).
    jobs_service.run_for_lender(conn, p.lender_id)
    return result


@router.get("/demo/accounts", operation_id="O108")  # W01 demo panel, public (Seed Data Spec, demo accounts)
def demo_accounts(conn=Depends(get_db)):
    return demo_service.demo_accounts(conn)
