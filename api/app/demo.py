"""Demo controls, including scoped simulated time (R23-AC3, O44)."""

from datetime import datetime, timezone

from fastapi import APIRouter, Depends
from pydantic import BaseModel, ConfigDict

from . import audit
from .db import get_db
from .errors import ApiError
from .security import Principal, require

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
    lender = conn.execute(
        "SELECT demo_mode, simulated_offset FROM lender WHERE id = %s",
        (p.lender_id,),
    ).fetchone()

    if not lender or not lender["demo_mode"]:
        raise ApiError(403, "DEMO_MODE_ONLY", "This action is available only in demo mode.")

    if body.simulated_now is None:
        conn.execute(
            "UPDATE lender SET simulated_offset = NULL WHERE id = %s",
            (p.lender_id,),
        )
        simulated_now = None
        offset_seconds = None
    else:
        target = body.simulated_now
        if target.tzinfo is None:
            raise ApiError(400, "VALIDATION_FAILED", "simulated_now must include a timezone.")

        target = target.astimezone(timezone.utc)
        row = conn.execute(
            """
            UPDATE lender
            SET simulated_offset = %s * interval '1 second'
            WHERE id = %s
            RETURNING now() + simulated_offset AS simulated_now,
                      EXTRACT(EPOCH FROM simulated_offset)::bigint AS offset_seconds
            """,
            ((target - datetime.now(timezone.utc)).total_seconds(), p.lender_id),
        ).fetchone()
        simulated_now = row["simulated_now"]
        offset_seconds = row["offset_seconds"]

    # audit.record stores the server's real_time and the lender's current simulated_time.
    audit.record(
        conn,
        lender_id=p.lender_id,
        actor_id=p.user_id,
        actor_role=p.role,
        action="SIMULATED_TIME_CHANGED",
        entity="lender",
        entity_id=p.lender_id,
        payload={
            "simulated_now": simulated_now.isoformat() if simulated_now else None,
            "offset_seconds": offset_seconds,
        },
    )

    return {"simulated_now": simulated_now, "offset": offset_seconds}