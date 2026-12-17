"""Telephony bridge interface, mock provider, and recording store (O29, O55, O56; R15-AC8, CR-02).

Calls never reveal the borrower's raw phone number to the agent (R16-BR1). Every call goes
through the Compliance Guard (`guard.py`) before dialling and records E27 retention (`call + 6 months`).
"""

import hashlib
import uuid
from datetime import datetime
from pathlib import Path
from typing import Protocol
from uuid import UUID

from ..core.errors import ApiError
from . import audit, classification, guard, outbox, pii, rules_service, settings_service
from .auth import Principal
from .permissions import DEFAULT_RANKS
from .scope import case_in_scope

RECORDING_ASSET = Path(__file__).resolve().parents[1] / "assets" / "synthetic-call-recording.wav"


class TelephonyProvider(Protocol):
    """Pluggable bridge adapter (`Integration - Telephony.md`). Swap in TK-22 without touching callers."""

    def start_call(self, *, session_id: str, case_id: UUID, masked_number: str, started_at: datetime) -> dict: ...

    def end_call(self, *, session_id: str, duration_s: int, started_at: datetime, ended_at: datetime) -> dict: ...

    def read_recording(self, storage_ref: str) -> bytes: ...

    def delete_recording(self, storage_ref: str) -> None: ...


class MockTelephony:
    """In-repo mock telephony bridge shipping a deterministic synthetic sample recording (CR-02, R15-AC8)."""

    def start_call(self, *, session_id: str, case_id: UUID, masked_number: str, started_at: datetime) -> dict:
        return {
            "call_session_id": session_id,
            "case_id": case_id,
            "masked_number": masked_number,
            "notice_played_at": started_at,
            "recording_notice": True,
            "simulated": True,
        }

    def end_call(self, *, session_id: str, duration_s: int, started_at: datetime, ended_at: datetime) -> dict:
        wav_bytes = RECORDING_ASSET.read_bytes()
        sha256 = hashlib.sha256(wav_bytes).hexdigest()
        return {
            "storage_ref": f"mock://calls/{session_id}.wav",
            "sha256": sha256,
            "duration_s": duration_s,
            "started_at": started_at,
            "ended_at": ended_at,
        }

    def read_recording(self, storage_ref: str) -> bytes:
        return RECORDING_ASSET.read_bytes()

    def delete_recording(self, storage_ref: str) -> None:
        """Nothing to delete: each mock call plays the same sample file, and that file holds no borrower data."""


_PROVIDER: TelephonyProvider = MockTelephony()


def delete_recording(storage_ref: str) -> None:
    """Delete the audio at the provider when its period ends (R16-BR2, CR-02)."""
    _PROVIDER.delete_recording(storage_ref)


def start_call(conn, p: Principal, *, case_id: UUID, provider: TelephonyProvider | None = None) -> dict:
    """Dial a borrower via the mock bridge after running Compliance Guard (O29, CR-02, R15-BR5, R15-AC8)."""
    prov = provider or _PROVIDER
    case_probe = conn.execute("SELECT id, lender_id, borrower_id, branch_id FROM collection_case WHERE id = %s", (case_id,)).fetchone()
    if case_probe is None:
        raise ApiError(404, "NOT_FOUND", "No such case.")
    if case_probe["lender_id"] != p.lender_id:
        raise ApiError(403, "FORBIDDEN", "You do not have access to this case.")

    alloc_probe = conn.execute(
        "SELECT id FROM allocation WHERE case_id = %s AND lender_id = %s AND agent_id = %s AND state = 'ACTIVE'",
        (case_id, p.lender_id, p.user_id),
    ).fetchone()
    if alloc_probe is None:
        raise ApiError(403, "FORBIDDEN", "You do not have an active allocation for this case.")

    # Lock borrower before case (same lock order as imports/messages) to prevent cap races under concurrent dials.
    borrower = conn.execute(
        "SELECT * FROM borrower WHERE id = %s AND lender_id = %s FOR NO KEY UPDATE",
        (case_probe["borrower_id"], p.lender_id),
    ).fetchone()
    case = conn.execute(
        "SELECT * FROM collection_case WHERE id = %s AND lender_id = %s FOR UPDATE",
        (case_id, p.lender_id),
    ).fetchone()
    alloc = conn.execute(
        "SELECT * FROM allocation WHERE case_id = %s AND lender_id = %s AND agent_id = %s AND state = 'ACTIVE'",
        (case_id, p.lender_id, p.user_id),
    ).fetchone()
    if alloc is None:
        raise ApiError(403, "FORBIDDEN", "You do not have an active allocation for this case.")

    rules = rules_service.ensure_portfolio_rules(conn, lender_id=p.lender_id, portfolio_id=case["portfolio_id"])
    now = classification.effective_now(conn, p.lender_id)
    window = rules["CONTACT_WINDOW"]["params"]
    caps = rules["CONTACT_CAPS"]["params"]

    blocks = guard.call_blocks(conn, case=case, allocation=alloc, window=window, caps=caps, now=now)
    if blocks:
        rule_ids = list(dict.fromkeys([rule for rule, _ in blocks] + ["R15-BR5"]))
        attempt = conn.execute(
            """
            INSERT INTO contact_attempt
                (lender_id, case_id, borrower_id, kind, channel, requested_by, status, guard_result,
                 rule_ids, created_at)
            VALUES (%s, %s, %s, 'CALL', 'BRIDGE', %s, 'BLOCKED', 'BLOCK', %s, %s)
            RETURNING id
            """,
            (p.lender_id, case_id, borrower["id"], p.user_id, rule_ids, now),
        ).fetchone()
        seq = audit.record(
            conn,
            lender_id=p.lender_id,
            actor_id=p.user_id,
            actor_role=p.role,
            action="GUARD_DECISION",
            entity="collection_case",
            entity_id=case_id,
            result="BLOCKED",
            rule_ids=rule_ids,
            org_unit_id=case["branch_id"],
            payload={"contact_attempt_id": attempt["id"], "kind": "CALL", "channel": "BRIDGE"},
        )
        outbox.emit(
            conn,
            lender_id=p.lender_id,
            event_type="guard.blocked",
            entity="contact_attempt",
            entity_id=attempt["id"],
            case_id=case_id,
            case_version=case["version"],
            actor_id=p.user_id,
            actor_role=p.role,
            audit_seq=seq,
            payload={"kind": "CALL", "channel": "BRIDGE", "rule_ids": rule_ids},
        )
        conn.commit()
        raise ApiError(
            422,
            "RULE_BLOCKED",
            " ".join(msg for _, msg in blocks),
            rule_ids=rule_ids,
            errors=[{"field": "contact_attempt_id", "code": "BLOCKED", "message": str(attempt["id"])}],
        )

    warnings = guard.outbound_warnings(
        conn,
        lender_id=p.lender_id,
        borrower=borrower,
        caps=caps,
        now=now,
        actor_id=p.user_id,
        actor_role=p.role,
        will_add_contact=True,
    )
    masked_number = pii.borrower_view(borrower, None, DEFAULT_RANKS["L2"])["phone"] or "Hidden"
    session_id = f"mock-call-{uuid.uuid4().hex[:12]}"
    prov.start_call(session_id=session_id, case_id=case_id, masked_number=masked_number, started_at=now)

    attempt = conn.execute(
        """
        INSERT INTO contact_attempt
            (lender_id, case_id, borrower_id, kind, channel, requested_by, status, guard_result,
             call_session_id, sent_at, created_at)
        VALUES (%s, %s, %s, 'CALL', 'BRIDGE', %s, 'STARTED', 'ALLOW', %s, %s, %s)
        RETURNING id
        """,
        (p.lender_id, case_id, borrower["id"], p.user_id, session_id, now, now),
    ).fetchone()
    warn_rules = list(dict.fromkeys([w["rule_id"] for w in warnings])) or None
    audit.record(
        conn,
        lender_id=p.lender_id,
        actor_id=p.user_id,
        actor_role=p.role,
        action="GUARD_DECISION",
        entity="collection_case",
        entity_id=case_id,
        result="OK",
        rule_ids=warn_rules,
        org_unit_id=case["branch_id"],
        payload={
            "contact_attempt_id": attempt["id"],
            "kind": "CALL",
            "channel": "BRIDGE",
            "warnings": warnings,
        },
    )
    audit.record(
        conn,
        lender_id=p.lender_id,
        actor_id=p.user_id,
        actor_role=p.role,
        action="CALL_STARTED",
        entity="contact_attempt",
        entity_id=attempt["id"],
        result="OK",
        rule_ids=list(dict.fromkeys(["CR-02", *(warn_rules or [])])),
        org_unit_id=case["branch_id"],
        payload={
            "case_id": case_id,
            "call_session_id": session_id,
            "masked_number": masked_number,
            "recording_notice": True,
            "warnings": warnings,
        },
    )
    return {
        "call_session_id": session_id,
        "contact_attempt_id": attempt["id"],
        "masked_number": masked_number,
        "recording_notice": True,
        "recording_notice_text": guard.RECORDING_NOTICE_TEXT,
        "simulated": True,
        "warnings": warnings,
    }


def end_call(
    conn,
    p: Principal,
    *,
    call_id: str,
    duration_s: int | None = None,
    provider: TelephonyProvider | None = None,
) -> dict:
    """Complete a bridged call and store its E27 Recording with 6-month retention (O55, CR-02, R15-AC8)."""
    prov = provider or _PROVIDER
    parsed_uuid: UUID | None = None
    try:
        parsed_uuid = UUID(call_id)
    except ValueError:
        parsed_uuid = None

    attempt = conn.execute(
        """
        SELECT * FROM contact_attempt
        WHERE kind = 'CALL' AND (call_session_id = %s OR (%s::uuid IS NOT NULL AND id = %s::uuid))
        FOR UPDATE
        """,
        (call_id, parsed_uuid, parsed_uuid),
    ).fetchone()
    if attempt is None:
        raise ApiError(404, "NOT_FOUND", "No such call session.")
    if attempt["lender_id"] != p.lender_id or attempt["requested_by"] != p.user_id:
        raise ApiError(403, "FORBIDDEN", "You do not have access to this call.")
    if attempt["status"] == "BLOCKED":
        raise ApiError(409, "CALL_BLOCKED", "A blocked call attempt cannot be ended.")

    existing_rec = conn.execute(
        "SELECT id, retain_until, state FROM recording WHERE contact_attempt_id = %s AND lender_id = %s",
        (attempt["id"], p.lender_id),
    ).fetchone()
    if attempt["status"] == "COMPLETED" and existing_rec is not None:
        return {
            "call_duration_s": attempt["call_duration_s"] or 0,
            "recording_id": existing_rec["id"],
            "retain_until": existing_rec["retain_until"],
            "contact_attempt_id": attempt["id"],
            "call_session_id": attempt["call_session_id"],
            "state": existing_rec["state"],
        }

    ended_at = classification.effective_now(conn, p.lender_id)
    started_at = attempt["sent_at"] or attempt["created_at"]
    final_duration = (
        duration_s
        if duration_s is not None
        else max(1, int((ended_at - started_at).total_seconds()))
    )
    # CR-02, R16-BR2: 6 months from the call, or the longer period of the lender.
    retain_until = guard.add_months(started_at, settings_service.retention(conn, p.lender_id)["recording_months"])
    case = conn.execute(
        "SELECT id, version, branch_id, legal_hold FROM collection_case WHERE id = %s AND lender_id = %s",
        (attempt["case_id"], p.lender_id),
    ).fetchone()
    rec_state = "HELD" if case["legal_hold"] else "KEPT"
    rec_meta = prov.end_call(
        session_id=attempt["call_session_id"] or str(attempt["id"]),
        duration_s=final_duration,
        started_at=started_at,
        ended_at=ended_at,
    )

    conn.execute(
        "UPDATE contact_attempt SET status = 'COMPLETED', call_duration_s = %s WHERE id = %s AND lender_id = %s",
        (final_duration, attempt["id"], p.lender_id),
    )
    rec = conn.execute(
        """
        INSERT INTO recording
            (lender_id, contact_attempt_id, storage_ref, sha256, notice_played_at, retain_until, state)
        VALUES (%s, %s, %s, %s, %s, %s, %s)
        RETURNING id, retain_until, state
        """,
        (
            p.lender_id,
            attempt["id"],
            rec_meta["storage_ref"],
            rec_meta["sha256"],
            started_at,
            retain_until,
            rec_state,
        ),
    ).fetchone()
    seq = audit.record(
        conn,
        lender_id=p.lender_id,
        actor_id=p.user_id,
        actor_role=p.role,
        action="CALL_COMPLETED",
        entity="contact_attempt",
        entity_id=attempt["id"],
        result="OK",
        rule_ids=["CR-02", "R16-BR2"],
        org_unit_id=case["branch_id"],
        payload={
            "case_id": case["id"],
            "call_session_id": attempt["call_session_id"],
            "call_duration_s": final_duration,
            "recording_id": rec["id"],
            "retain_until": rec["retain_until"].isoformat(),
            "sha256": rec_meta["sha256"],
            "state": rec_state,
        },
    )
    outbox.emit(
        conn,
        lender_id=p.lender_id,
        event_type="call.completed",
        entity="contact_attempt",
        entity_id=attempt["id"],
        case_id=case["id"],
        case_version=case["version"],
        actor_id=p.user_id,
        actor_role=p.role,
        audit_seq=seq,
        payload={
            "recording_id": rec["id"],
            "call_duration_s": final_duration,
            "retain_until": rec["retain_until"].isoformat(),
        },
    )
    return {
        "call_duration_s": final_duration,
        "recording_id": rec["id"],
        "retain_until": rec["retain_until"],
        "contact_attempt_id": attempt["id"],
        "call_session_id": attempt["call_session_id"],
        "state": rec["state"],
    }


def get_recording_audio(
    conn, p: Principal, *, recording_id: UUID, provider: TelephonyProvider | None = None
) -> bytes:
    """Return synthetic recording audio after checking scope and writing playback audit (O56, R15-BR1)."""
    prov = provider or _PROVIDER
    row = conn.execute(
        """
        SELECT r.id, r.lender_id, r.storage_ref, r.state, a.id AS attempt_id, a.requested_by,
               c.id AS case_id, c.branch_id
        FROM recording r
        JOIN contact_attempt a ON a.id = r.contact_attempt_id AND a.lender_id = r.lender_id
        JOIN collection_case c ON c.id = a.case_id AND c.lender_id = a.lender_id
        WHERE r.id = %s AND r.deleted_at IS NULL
        """,
        (recording_id,),
    ).fetchone()
    if row is None:
        raise ApiError(404, "NOT_FOUND", "No such recording.")
    if row["lender_id"] != p.lender_id or not case_in_scope(conn, p, row["branch_id"]):
        raise ApiError(403, "FORBIDDEN", "You do not have access to this recording.")
    if p.role == "AGENT" and row["requested_by"] != p.user_id:
        raise ApiError(403, "FORBIDDEN", "Agents can play back only their own recordings.")
    if row["state"] == "PURGED":
        raise ApiError(410, "RECORDING_PURGED", "This recording has been purged per retention rules.")

    audit.record(
        conn,
        lender_id=p.lender_id,
        actor_id=p.user_id,
        actor_role=p.role,
        action="RECORDING_PLAYED",
        entity="recording",
        entity_id=row["id"],
        result="OK",
        rule_ids=["R15-BR1", "R16-BR1"],
        org_unit_id=row["branch_id"],
        payload={"case_id": row["case_id"], "contact_attempt_id": row["attempt_id"]},
    )
    conn.commit()
    return prov.read_recording(row["storage_ref"])
