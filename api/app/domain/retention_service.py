"""The retention purge: delete what is past its period, and leave a tombstone (R16-BR2, R15-BR4; Data Model §5).

The purge has no endpoint. It runs with the hourly jobs (AD-13), and when an L1 manager moves the demo clock (O44).
A legal hold stops every deletion of its case. Each function below checks the rules again with a lock, because the
list of due rows can be old. What the purge deletes cannot come back.
"""

from uuid import UUID

from psycopg.types.json import Jsonb

from ..core.masking import ERASED, ERASED_LAST4
from . import audit, classification, notes_service, outbox, telephony_service
from .settings_service import DEFAULT_RETENTION

RECORDINGS_DUE = """
    SELECT r.id FROM recording r
    JOIN contact_attempt a ON a.id = r.contact_attempt_id
    JOIN collection_case c ON c.id = a.case_id
    WHERE r.lender_id = %(lender)s AND r.state = 'KEPT' AND r.retain_until < %(now)s AND NOT c.legal_hold
    ORDER BY r.retain_until, r.id"""

VOICE_NOTES_DUE = """
    SELECT n.id FROM note n JOIN collection_case c ON c.id = n.case_id
    WHERE n.lender_id = %(lender)s AND n.kind = 'VOICE' AND n.purged_at IS NULL AND n.retain_until < %(now)s
      AND NOT c.legal_hold
    ORDER BY n.retain_until, n.id"""

# An open case has no end date, so it is never due. A reopened case has none either: the clock stops.
_CASE_DUE = f"""
    FROM collection_case c JOIN loan_account a ON a.id = c.loan_account_id
    WHERE c.lender_id = %(lender)s AND a.erased_at IS NULL AND NOT c.legal_hold
      AND CASE c.status WHEN 'PAID' THEN c.paid_at WHEN 'CLOSED' THEN c.closed_at END
          + make_interval(months => coalesce((SELECT (s.value->>'borrower_months')::int FROM lender_setting s
              WHERE s.lender_id = %(lender)s AND s.key = 'retention_overrides' AND s.active),
              {DEFAULT_RETENTION['borrower_months']})) < %(now)s"""
CASES_DUE = f"SELECT c.id {_CASE_DUE} ORDER BY c.id"

# Free text with a name in it, by case. A sentiment excerpt (E37.reason) is erased below (R19-BR1).
_CASE_TEXT = (
    ("note", "text"), ("contact_outcome", "note"), ("promise_to_pay", "borrower_words"),
    ("contact_attempt", "rendered_text"), ("visit", "review_note"), ("dispute", "note"),
    ("dispute", "resolution_note"), ("escalation", "next_action"), ("allocation", "reason"),
    ("payment", "reject_reason"),
)


def _tombstone(conn, *, case: dict, kind: str, entity: str, entity_id: UUID, rule_ids: list[str],
               facts: dict | None = None) -> None:
    """One audit event for one deletion. It holds IDs only."""
    seq = audit.record(
        conn, lender_id=case["lender_id"], actor_id=outbox.SYSTEM_ACTOR_ID, actor_role="SYSTEM",
        action=audit.PURGE_ACTION, entity=entity, entity_id=entity_id, org_unit_id=case["branch_id"], rule_ids=rule_ids,
        payload={"case_id": case["id"], "type": kind, **(facts or {})})
    outbox.emit(
        conn, lender_id=case["lender_id"], event_type="retention.purged", entity=entity, entity_id=entity_id,
        case_id=case["id"], case_version=case["version"], audit_seq=seq, payload={"type": kind, "count": 1})


def _lock_case(conn, lender_id: UUID, case_id: UUID) -> dict:
    return conn.execute("SELECT * FROM collection_case WHERE id = %s AND lender_id = %s FOR UPDATE",
                        (case_id, lender_id)).fetchone()


def purge_recording(conn, lender_id: UUID, recording_id: UUID) -> None:
    """Delete one call recording 6 months after the call (CR-02). The row keeps its times and its hash."""
    ref = conn.execute("SELECT a.case_id FROM recording r JOIN contact_attempt a ON a.id = r.contact_attempt_id"
                       " WHERE r.id = %s", (recording_id,)).fetchone()
    case = _lock_case(conn, lender_id, ref["case_id"])
    now = classification.effective_now(conn, lender_id)
    recording = conn.execute("SELECT * FROM recording WHERE id = %s FOR UPDATE", (recording_id,)).fetchone()
    if case["legal_hold"] or recording["state"] != "KEPT" or recording["retain_until"] >= now:
        return
    conn.execute("UPDATE recording SET state = 'PURGED' WHERE id = %s", (recording_id,))
    _tombstone(conn, case=case, kind="RECORDING", entity="recording", entity_id=recording_id,
               rule_ids=["R16-BR2", "CR-02"])
    # Last, so a database error deletes nothing. A commit that fails after this line runs again in the next hour.
    telephony_service.delete_recording(recording["storage_ref"])


def purge_voice_note(conn, lender_id: UUID, note_id: UUID) -> None:
    """Delete the audio and every transcript version of one voice note, 6 months after its capture."""
    ref = conn.execute("SELECT case_id FROM note WHERE id = %s", (note_id,)).fetchone()
    case = _lock_case(conn, lender_id, ref["case_id"])
    now = classification.effective_now(conn, lender_id)
    note = conn.execute("SELECT * FROM note WHERE id = %s FOR UPDATE", (note_id,)).fetchone()
    if case["legal_hold"] or note["purged_at"] is not None or note["retain_until"] >= now:
        return
    conn.execute("UPDATE transcript_version SET text = %s WHERE note_id = %s", (ERASED, note_id))
    conn.execute("UPDATE note SET purged_at = %s WHERE id = %s", (now, note_id))
    # A transcription that waits or runs stops here, so it cannot add a transcript later.
    conn.execute("UPDATE worker_job SET state = 'FAILED', lease_until = NULL, last_error = 'the note was purged'"
                 " WHERE kind = 'TRANSCRIBE' AND entity_id = %s AND state IN ('QUEUED', 'RUNNING')", (note_id,))
    _tombstone(conn, case=case, kind="VOICE_NOTE", entity="note", entity_id=note_id, rule_ids=["R16-BR2"])
    notes_service.delete_audio(note["audio_ref"])


def purge_case(conn, lender_id: UUID, case_id: UUID) -> None:
    """Erase the personal data of one case, 1 year after it is PAID or CLOSED. IDs, amounts and history stay.

    The borrower can have more than one case. The name, phone, email and address go with the last case."""
    borrower_id = conn.execute("SELECT borrower_id FROM collection_case WHERE id = %s", (case_id,)).fetchone()["borrower_id"]
    # The borrower first and then the case, as the import and the messages do.
    conn.execute("SELECT 1 FROM borrower WHERE id = %s FOR UPDATE", (borrower_id,))
    case = _lock_case(conn, lender_id, case_id)
    now = classification.effective_now(conn, lender_id)
    due = {"lender": lender_id, "now": now, "case": case_id}
    if conn.execute(f"SELECT 1 {_CASE_DUE} AND c.id = %(case)s", due).fetchone() is None:
        return

    conn.execute(
        """UPDATE loan_account SET loan_account_no_enc = NULL, loan_account_no_key_id = NULL, loan_account_no_bidx = NULL,
               loan_account_last4 = %s, erased_at = %s WHERE id = %s""",
        (ERASED_LAST4, now, case["loan_account_id"]))
    for table, column in _CASE_TEXT:
        conn.execute(f"UPDATE {table} SET {column} = %s WHERE case_id = %s AND {column} IS NOT NULL", (ERASED, case_id))
    conn.execute("UPDATE sentiment_signal SET reason = %s WHERE case_id = %s AND source_kind IN ('NOTE', 'REPLY')",
                 (ERASED, case_id))
    conn.execute(
        "UPDATE receipt SET content = content || %s WHERE payment_id IN (SELECT id FROM payment WHERE case_id = %s)",
        (Jsonb({"borrower_name": ERASED, "loan_last4": ERASED_LAST4}), case_id))
    conn.execute("UPDATE inbound_webhook_event SET payload = %s WHERE case_id = %s", (Jsonb({"erased": True}), case_id))

    last = conn.execute(
        "SELECT 1 FROM loan_account WHERE borrower_id = %s AND erased_at IS NULL LIMIT 1", (borrower_id,)).fetchone() is None
    if last:
        conn.execute(
            """UPDATE borrower SET name = %s, phone_enc = NULL, phone_key_id = NULL, phone_bidx = NULL, email_enc = NULL,
                   email_key_id = NULL, address_enc = NULL, address_key_id = NULL, erased_at = %s WHERE id = %s""",
            (ERASED, now, borrower_id))
        conn.execute("UPDATE inbound_message SET text = %s WHERE borrower_id = %s AND text IS NOT NULL",
                     (ERASED, borrower_id))

    # The hash of each tombstone goes into the chain, so a later edit of a tombstone also breaks the chain.
    erased = conn.execute("SELECT * FROM tombstone_case_audit(%s)", (case_id,)).fetchall()
    _tombstone(conn, case=case, kind="BORROWER_FIELDS", entity="collection_case", entity_id=case_id,
               rule_ids=["R16-BR2", "R15-BR4"],
               facts={"borrower_erased": last,
                      "tombstones": {str(e["seq"]): audit.record_hash(e).hex() for e in erased}})


STEPS = ((RECORDINGS_DUE, purge_recording), (VOICE_NOTES_DUE, purge_voice_note), (CASES_DUE, purge_case))
