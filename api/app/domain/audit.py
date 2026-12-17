"""The audit chain: write one event and check a chain (R15-BR1 to R15-BR4, E22, Architecture AD-6).

Each lender has one chain. Each event has a sequence number `seq`. The numbers start at 1 and have no gaps.

How the hashes are made (Decision Log 2026-12-09):
- `canonical(x)`: x as JSON, keys in sorted order, no spaces, UTF-8.
- `payload_hash = SHA-256(canonical(record))`. The record is all the fields of the event, the payload
  included, but not the three hash fields. Thus a change to any field (for example `action`) breaks the chain.
- `hash = SHA-256(prev_hash || payload_hash || seq)`. `seq` is 8 bytes, big-endian (R15-BR3).
- The first event of a chain has `prev_hash` = 32 zero bytes.

Tombstones (R15-BR4). The purge replaces the payload of an event and keeps its three hashes. The fields then do not
agree with `payload_hash`. Thus the purge writes one RETENTION_PURGED event that holds the record hash of each
tombstone, and `verify` compares the tombstone with that hash. A later edit of a tombstone breaks the chain.

Rules for the code that calls `record`:
- Call it in the same transaction as the change that it records (R15-BR3). If the change rolls back,
  the event rolls back too.
- The payload holds IDs and masked values only. Never put raw personal data in it (R15-BR2).
- Do not put floats in the payload. Use integers (money is in paise) or text.
"""

import hashlib
import json
from datetime import UTC, datetime
from uuid import UUID

GENESIS = bytes(32)
RESULTS = ("OK", "BLOCKED", "FLAGGED", "REJECTED")
PURGE_ACTION = "RETENTION_PURGED"

# The fields that the record hash covers, in the sequence that the table stores them.
RECORD_FIELDS = (
    "lender_id",
    "seq",
    "real_time",
    "device_time",
    "gps_time",
    "simulated_time",
    "actor_id",
    "actor_role",
    "device_id",
    "action",
    "entity",
    "entity_id",
    "result",
    "rule_ids",
    "reason",
    "payload",
    "branch_id",
    "region_id",
)


def _plain(value):
    """Change one field value to a JSON value that is the same after a round trip through PostgreSQL."""
    if isinstance(value, datetime):
        return value.astimezone(UTC).isoformat(timespec="microseconds")
    if isinstance(value, UUID):
        return str(value)
    return value


def canonical(value) -> bytes:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False, default=_plain).encode()


def record_hash(row: dict) -> bytes:
    return hashlib.sha256(canonical({f: _plain(row[f]) for f in RECORD_FIELDS})).digest()


def chain_hash(prev_hash: bytes, payload_hash: bytes, seq: int) -> bytes:
    return hashlib.sha256(bytes(prev_hash) + bytes(payload_hash) + seq.to_bytes(8, "big")).digest()


def unit_scope(conn, org_unit_id) -> tuple[UUID | None, UUID | None]:
    """The (branch_id, region_id) of an org unit. A reader sees events in their scope (R17-BR3, R17-BR4)."""
    if org_unit_id is None:
        return None, None
    unit = conn.execute("SELECT id, kind, parent_id FROM org_unit WHERE id = %s", (org_unit_id,)).fetchone()
    if unit is None:
        return None, None
    return (unit["id"], unit["parent_id"]) if unit["kind"] == "BRANCH" else (None, unit["id"])


def record(
    conn,
    *,
    lender_id,
    actor_id,
    actor_role: str,
    action: str,
    entity: str,
    entity_id,
    payload: dict,
    result: str = "OK",
    rule_ids: list[str] | None = None,
    reason: str | None = None,
    device_id=None,
    device_time: datetime | None = None,
    gps_time: datetime | None = None,
    org_unit_id=None,
) -> int:
    """Add one event to the end of the lender's chain. Return its `seq`.

    `org_unit_id` is the unit of the thing that changed. It sets the event's branch and region,
    which control who can read the event. Give None for a lender-wide event.
    """
    if result not in RESULTS:
        raise ValueError(f"result must be one of {RESULTS}")
    # Only one transaction at a time can add to this lender's chain. PostgreSQL releases the lock
    # when the transaction ends (R15-BR3).
    conn.execute("SELECT pg_advisory_xact_lock(hashtextextended(%s, 0))", (f"audit_event:{lender_id}",))
    last = conn.execute(
        "SELECT seq, hash FROM audit_event WHERE lender_id = %s ORDER BY seq DESC LIMIT 1",
        (lender_id,),
    ).fetchone()
    lender = conn.execute(
        "SELECT demo_mode, simulated_offset FROM lender WHERE id = %s",
        (lender_id,),
    ).fetchone()
    now = datetime.now(UTC)
    branch_id, region_id = unit_scope(conn, org_unit_id)
    simulated_time = (
        now + lender["simulated_offset"]
        if lender["demo_mode"] and lender["simulated_offset"]
        else now
        if lender["demo_mode"]
        else None
    )
    row = {
        "lender_id": lender_id,
        "seq": (last["seq"] + 1) if last else 1,
        "real_time": now,
        "device_time": device_time,
        "gps_time": gps_time,
        # Demo mode only: the simulated clock of the lender (R23-AC3).
        "simulated_time": simulated_time,
        "actor_id": actor_id,
        "actor_role": actor_role,
        "device_id": device_id,
        "action": action,
        "entity": entity,
        "entity_id": entity_id,
        "result": result,
        "rule_ids": rule_ids,
        "reason": reason,
        "payload": payload,
        "branch_id": branch_id,
        "region_id": region_id,
    }
    row["payload_hash"] = record_hash(row)
    row["prev_hash"] = bytes(last["hash"]) if last else GENESIS
    row["hash"] = chain_hash(row["prev_hash"], row["payload_hash"], row["seq"])
    columns = (*RECORD_FIELDS, "payload_hash", "prev_hash", "hash")
    values = [row[c] if c != "payload" else json.dumps(row[c], default=_plain) for c in columns]
    conn.execute(
        f"INSERT INTO audit_event ({', '.join(columns)}) VALUES ({', '.join(['%s'] * len(columns))})",
        values,
    )
    return row["seq"]


def verify(conn, lender_id, from_seq: int | None = None, to_seq: int | None = None) -> dict:
    """Check the lender's chain from `from_seq` to `to_seq` (R15-BR3, O25).

    Return `{ok, checked, first_broken_seq}`. The check stops at the first event that fails.
    An event fails if its hashes do not agree with its fields, or if an event before it is missing.
    A tombstone has the kept `payload_hash`. Its fields must agree with the hash in the event of its purge (R15-BR4).
    """
    start = max(from_seq or 1, 1)
    expected_prev = GENESIS
    if start > 1:
        before = conn.execute(
            "SELECT hash FROM audit_event WHERE lender_id = %s AND seq = %s",
            (lender_id, start - 1),
        ).fetchone()
        if before is None:
            return {"ok": False, "checked": 0, "first_broken_seq": start}
        expected_prev = bytes(before["hash"])
    tombstones = {}
    for purge in conn.execute(
        "SELECT payload->'tombstones' AS t FROM audit_event WHERE lender_id = %s AND action = %s AND payload ? 'tombstones'",
        (lender_id, PURGE_ACTION),
    ):
        tombstones |= purge["t"]
    checked = 0
    expected_seq = start
    # A named (server-side) cursor reads the rows in batches, so a long chain does not fill the memory.
    with conn.cursor(name="audit_verify") as cur:
        cur.itersize = 2000
        cur.execute(
            "SELECT * FROM audit_event WHERE lender_id = %s AND seq >= %s AND (%s::bigint IS NULL OR seq <= %s)"
            " ORDER BY seq",
            (lender_id, start, to_seq, to_seq),
        )
        for row in cur:
            seq = row["seq"]
            body = record_hash(row)
            erased = tombstones.get(str(seq))
            if (
                seq != expected_seq
                or bytes(row["prev_hash"]) != expected_prev
                or (bytes(row["payload_hash"]) != body if erased is None else erased != body.hex())
                or bytes(row["hash"]) != chain_hash(expected_prev, row["payload_hash"], seq)
            ):
                return {"ok": False, "checked": checked, "first_broken_seq": min(seq, expected_seq)}
            expected_prev = bytes(row["hash"])
            expected_seq += 1
            checked += 1
    return {"ok": True, "checked": checked, "first_broken_seq": None}
