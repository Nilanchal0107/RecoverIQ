"""Transactional domain event outbox and SSE streaming (E42, Event Catalogue §1, R21-BR7)."""

from collections.abc import AsyncIterator
from datetime import UTC, datetime
import json
from uuid import UUID

import psycopg
from psycopg.rows import dict_row

SYSTEM_ACTOR_ID = UUID("00000000-0000-0000-0000-000000000000")


def _json_default(value):
    if isinstance(value, datetime):
        return value.astimezone(UTC).isoformat()
    if isinstance(value, UUID):
        return str(value)
    raise TypeError(f"Object of type {type(value).__name__} is not JSON serializable")


def emit(
    conn,
    *,
    lender_id: UUID,
    event_type: str,
    entity: str,
    entity_id: UUID,
    actor_id: UUID = SYSTEM_ACTOR_ID,
    actor_role: str = "SYSTEM",
    case_id: UUID | None = None,
    case_version: int | None = None,
    audit_seq: int | None = None,
    payload: dict | None = None,
) -> dict:
    """Insert an after-commit domain event row in the caller's transaction.

    The database AFTER INSERT trigger fires `pg_notify('case_events', ...)` upon commit,
    so SSE subscribers never see uncommitted changes. Payloads must hold IDs, codes,
    and masked values only — never raw personal data (Event Catalogue §1, R15-BR2).
    """
    lender = conn.execute(
        "SELECT demo_mode, simulated_offset FROM lender WHERE id = %s",
        (lender_id,),
    ).fetchone()
    now = datetime.now(UTC)
    simulated_time = (
        now + lender["simulated_offset"]
        if lender and lender["demo_mode"] and lender["simulated_offset"]
        else now
        if lender and lender["demo_mode"]
        else None
    )
    return conn.execute(
        """
        INSERT INTO event_outbox (
            type, lender_id, entity, entity_id, case_id, case_version,
            actor_id, actor_role, real_time, simulated_time, audit_seq, payload
        )
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s::jsonb)
        RETURNING *
        """,
        (
            event_type,
            lender_id,
            entity,
            entity_id,
            case_id,
            case_version,
            actor_id,
            actor_role,
            now,
            simulated_time,
            audit_seq,
            json.dumps(payload or {}, sort_keys=True, default=_json_default),
        ),
    ).fetchone()


def resolve_resume_seq(conn, *, lender_id: UUID, case_id: UUID, last_event_id: str | None) -> int | None:
    """Look up the outbox sequence number for a valid Last-Event-ID UUID on the case."""
    if not last_event_id:
        return None
    try:
        event_uuid = UUID(last_event_id.strip())
    except ValueError:
        return None
    row = conn.execute(
        "SELECT seq FROM event_outbox WHERE event_id = %s AND case_id = %s AND lender_id = %s",
        (event_uuid, case_id, lender_id),
    ).fetchone()
    return int(row["seq"]) if row is not None else None


async def _fetch_case_events_after(aconn, *, lender_id: UUID, case_id: UUID, after_seq: int) -> list[dict]:
    cur = await aconn.execute(
        "SELECT * FROM event_outbox WHERE case_id = %s AND lender_id = %s AND seq > %s ORDER BY seq",
        (case_id, lender_id, after_seq),
    )
    return await cur.fetchall()


def serialize_case_event(row: dict) -> dict:
    """Format an outbox row into its JSON-serializable SSE envelope (Event Catalogue §1)."""
    return {
        "id": str(row["event_id"]),
        "event": row["type"],
        "data": json.dumps(
            {
                "event_id": str(row["event_id"]),
                "type": row["type"],
                "schema_version": row["schema_version"],
                "case_id": str(row["case_id"]),
                "case_version": row["case_version"],
                "actor_role": row["actor_role"],
                "real_time": row["real_time"].isoformat(),
                "simulated_time": row["simulated_time"].isoformat() if row["simulated_time"] else None,
                "audit_seq": row["audit_seq"],
                "payload": row["payload"],
            },
            separators=(",", ":"),
        ),
    }


async def stream_case_events(
    *,
    dsn: str,
    lender_id: UUID,
    case_id: UUID,
    resume_seq: int | None,
    is_disconnected,
) -> AsyncIterator[dict | None]:
    """Listen on PostgreSQL NOTIFY and yield serialized case events after commit (O10, R21-BR7).

    Yields `None` once immediately after LISTEN is active so the route can emit an initial comment,
    then yields serialized event dicts as rows commit.
    """
    async with await psycopg.AsyncConnection.connect(dsn, autocommit=True, row_factory=dict_row) as aconn:
        await aconn.execute("LISTEN case_events")
        if resume_seq is None:
            row = await (
                await aconn.execute(
                    "SELECT coalesce(max(seq), 0) AS max_seq FROM event_outbox WHERE case_id = %s AND lender_id = %s",
                    (case_id, lender_id),
                )
            ).fetchone()
            last_seq = int(row["max_seq"])
            yield None
        else:
            last_seq = resume_seq
            yield None
            for item in await _fetch_case_events_after(aconn, lender_id=lender_id, case_id=case_id, after_seq=last_seq):
                last_seq = item["seq"]
                yield serialize_case_event(item)

        while not await is_disconnected():
            should_fetch = False
            async for notify in aconn.notifies(timeout=1.0):
                if notify.payload.startswith(f"{case_id}:"):
                    should_fetch = True
                    break
            if await is_disconnected():
                break
            if should_fetch:
                for item in await _fetch_case_events_after(
                    aconn, lender_id=lender_id, case_id=case_id, after_seq=last_seq,
                ):
                    last_seq = item["seq"]
                    yield serialize_case_event(item)

