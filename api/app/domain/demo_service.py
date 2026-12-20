"""Demo controls business logic, including scoped simulated time (R23-AC3, O44)."""

import os
from datetime import datetime, timezone

from ..core.errors import ApiError
from . import audit
from .auth import Principal


def set_simulated_time(conn, p: Principal, simulated_now: datetime | None) -> dict:
    """Set or clear the lender's simulated clock in demo mode and audit the change."""
    lender = conn.execute(
        "SELECT demo_mode, simulated_offset FROM lender WHERE id = %s",
        (p.lender_id,),
    ).fetchone()

    if not lender or not lender["demo_mode"]:
        raise ApiError(403, "DEMO_MODE_ONLY", "This action is available only in demo mode.")

    if simulated_now is None:
        conn.execute(
            "UPDATE lender SET simulated_offset = NULL WHERE id = %s",
            (p.lender_id,),
        )
        new_simulated_now = None
        offset_seconds = None
    else:
        if simulated_now.tzinfo is None:
            raise ApiError(400, "VALIDATION_FAILED", "simulated_now must include a timezone.")

        target = simulated_now.astimezone(timezone.utc)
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
        new_simulated_now = row["simulated_now"]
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
            "simulated_now": new_simulated_now.isoformat() if new_simulated_now else None,
            "offset_seconds": offset_seconds,
        },
    )

    return {"simulated_now": new_simulated_now, "offset": offset_seconds}


DEMO_ACCOUNT_KEYS = (("L2", "l2.alpha"), ("L1", "l1.north"), ("EXEC", "exec"))  # Seed Data Spec, demo accounts


def demo_accounts(conn) -> dict:
    """W01's demo panel (O108): the judges' accounts of the seeded `demo` lender, only while it is in demo mode."""
    password = os.environ.get("SEED_PASSWORD")
    lender = conn.execute(
        "SELECT l.id FROM lender l JOIN app_user u ON u.lender_id = l.id WHERE u.email = 'exec@demo.example' AND l.demo_mode"
    ).fetchone()
    if not (password and lender):
        return {"accounts": [], "judge_agent_phone": None}
    agent = conn.execute(
        "SELECT u.phone FROM app_user u JOIN agent_profile p ON p.user_id = u.id"
        " WHERE u.lender_id = %s AND u.role = 'AGENT' AND p.id_card_no = 'ID-AG-11'", (lender["id"],)
    ).fetchone()
    return {
        "accounts": [{"role": role, "email": f"{key}@demo.example", "password": password} for role, key in DEMO_ACCOUNT_KEYS],
        "judge_agent_phone": agent and agent["phone"],
    }
