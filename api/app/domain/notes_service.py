"""Borrower notes: audio upload (O31), playback (O57), transcript versions (O58, O59), the AI worker's job
queue (O95–O98, AD-13), and the NOTE items of the case timeline (R20-BR1 to R20-BR8, R07-BR8).

Audio is a file on the VM's data disk, named by its SHA-256 (AD-14). It never goes to an outside service:
only the team's own AI worker fetches it, with the worker token (R20-BR5, CR-09).
"""

import hashlib
import hmac
import os
from datetime import timedelta
from pathlib import Path
from uuid import UUID

from psycopg.types.json import Jsonb

from ..core import config
from ..core.errors import ApiError
from . import audit, classification, outbox
from .auth import Principal
from .scope import case_in_scope

MAX_AUDIO_BYTES = 2 * 1024 * 1024  # R20-BR3: under 2 MB
MAX_DURATION_S = 120  # R20-BR3: 2 minutes
STT_LOCK = 2000025  # R19-BR6: the sentiment batch holds it; no TRANSCRIBE job is claimed meanwhile
TRANSCRIBE_ATTEMPTS = 3  # R20-BR6, R20-AC4: "transcript failed" after 3 failed attempts
CORRECTION_WINDOW = timedelta(days=7)  # R20-BR7
LEASE = timedelta(minutes=5)  # a worker that dies mid-job loses the job to the next claim
WORKER_ACTOR_ID = classification.SYSTEM_ACTOR_ID
PREMADE_MODEL = "stub-premade"  # the stub worker's model name: W04 labels its transcripts as pre-made


def _path(ref: str) -> Path:
    return Path(config.FILE_STORE_DIR) / ref


def delete_audio(ref: str | None) -> None:
    """Delete the file of a purged voice note (R16-BR2). A file that is not there is not an error."""
    if ref:
        _path(ref).unlink(missing_ok=True)


def _load_note(conn, note_id: UUID) -> dict:
    note = conn.execute(
        """SELECT n.*, c.branch_id FROM note n JOIN collection_case c ON c.id = n.case_id AND c.lender_id = n.lender_id
           WHERE n.id = %s AND n.deleted_at IS NULL""",
        (note_id,),
    ).fetchone()
    if note is None:
        raise ApiError(404, "NOT_FOUND", "No such note.")
    return note


def _own_note(conn, p: Principal, note_id: UUID) -> dict:
    """An agent reaches only their own notes; anyone else's is answered as missing (NOT_FOUND)."""
    note = _load_note(conn, note_id)
    if note["lender_id"] != p.lender_id or note["agent_id"] != p.user_id:
        raise ApiError(404, "NOT_FOUND", "No such note.")
    return note


def _scoped_note(conn, p: Principal, note_id: UUID) -> dict:
    note = _load_note(conn, note_id)
    if note["lender_id"] != p.lender_id or not case_in_scope(conn, p, note["branch_id"]):
        raise ApiError(403, "FORBIDDEN", "You do not have access to this note.")
    return note


# O31 -------------------------------------------------------------------------------------------------------


def upload_audio(conn, p: Principal, *, note_id: UUID, claimed_sha256: str | None, body: bytes) -> dict:
    """O31: store the audio of an applied NOTE_VOICE row and queue its transcription (R07-BR8, R20-BR5).

    The phone deletes its copy only when the returned hash matches its own. A second upload of the same
    audio stores nothing and answers the same.
    """
    if len(body) > MAX_AUDIO_BYTES:
        raise ApiError(413, "TOO_LARGE", "Audio must be under 2 MB.", rule_ids=["R20-BR3"])
    note = _own_note(conn, p, note_id)  # 404 until its JSON row is applied: the phone retries (R07-BR8)
    if note["kind"] != "VOICE":
        raise ApiError(404, "NOT_FOUND", "This note has no audio.")
    digest = hashlib.sha256(body).hexdigest()
    if digest != (claimed_sha256 or "").lower() or digest != note["audio_sha256"]:
        raise ApiError(400, "VALIDATION_FAILED", "The audio does not match its SHA-256.", rule_ids=["R20-BR5"])
    # Two uploads at once: the second waits here, then answers as a resend.
    done = conn.execute("SELECT audio_ref, uploaded_at, purged_at FROM note WHERE id = %s FOR UPDATE", (note_id,)).fetchone()
    if done["audio_ref"] is not None or done["purged_at"] is not None:
        # A purged note stores nothing. The phone gets the same answer, so it deletes its own copy (R16-BR2).
        return {"audio_sha256": digest, "uploaded_at": done["uploaded_at"] or done["purged_at"]}

    ref = f"notes/{digest}.aac"
    path = _path(ref)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".part")
    tmp.write_bytes(body)
    os.replace(tmp, path)  # whole file or none
    uploaded_at = conn.execute(
        "UPDATE note SET audio_ref = %s, uploaded_at = now(), state = 'UPLOADED' WHERE id = %s RETURNING uploaded_at",
        (ref, note_id),
    ).fetchone()["uploaded_at"]
    conn.execute(
        """INSERT INTO worker_job (lender_id, kind, entity_id, input, state, max_attempts)
           VALUES (%s, 'TRANSCRIBE', %s, %s, 'QUEUED', %s) ON CONFLICT (kind, entity_id) DO NOTHING""",
        (p.lender_id, note_id, Jsonb({"note_id": str(note_id), "language": note["language"]}),
         TRANSCRIBE_ATTEMPTS),
    )
    event = {"audio_sha256": digest}
    seq = audit.record(
        conn, lender_id=p.lender_id, actor_id=p.user_id, actor_role=p.role, action="NOTE_AUDIO_UPLOADED",
        entity="note", entity_id=note_id, rule_ids=["R07-BR8"], org_unit_id=note["branch_id"],
        payload={"case_id": note["case_id"], **event}, device_id=p.device_id,
    )
    outbox.emit(
        conn, lender_id=p.lender_id, event_type="note.audio_uploaded", entity="note", entity_id=note_id,
        case_id=note["case_id"], actor_id=p.user_id, actor_role=p.role, audit_seq=seq, payload=event,
    )
    return {"audio_sha256": digest, "uploaded_at": uploaded_at}


# O57 -------------------------------------------------------------------------------------------------------


def play_audio(conn, p: Principal, *, note_id: UUID) -> bytes:
    """O57: the agent plays their own voice notes; L2 and L1 any in scope, each playback audited (R16-BR1)."""
    note = _own_note(conn, p, note_id) if p.role == "AGENT" else _scoped_note(conn, p, note_id)
    if note["audio_ref"] is None or note["purged_at"] is not None:
        raise ApiError(404, "NOT_FOUND", "This note has no audio on the server.")
    audit.record(
        conn, lender_id=p.lender_id, actor_id=p.user_id, actor_role=p.role, action="NOTE_AUDIO_PLAYED",
        entity="note", entity_id=note_id, rule_ids=["R16-BR1"], org_unit_id=note["branch_id"],
        payload={"case_id": note["case_id"]},
    )
    conn.commit()
    return _path(note["audio_ref"]).read_bytes()


# O58, O59 --------------------------------------------------------------------------------------------------


def list_versions(conn, p: Principal, *, note_id: UUID) -> list[dict]:
    """O58: the history, L2 and above (R20-BR7). Transcripts are hidden from the Executive (R16-BR1)."""
    _scoped_note(conn, p, note_id)
    rows = conn.execute(
        """SELECT v.version, v.text, v.source, v.model_name, v.model_version, u.name AS edited_by, v.created_at
           FROM transcript_version v LEFT JOIN app_user u ON u.id = v.edited_by
           WHERE v.note_id = %s ORDER BY v.version""",
        (note_id,),
    ).fetchall()
    if p.role == "EXEC":
        for r in rows:
            r["text"] = None
    return rows


def correct_transcript(conn, p: Principal, *, note_id: UUID, text: str) -> dict:
    """O59: the capturing agent adds a version within 7 days; version 1 stays the machine's (R20-BR7)."""
    text = text.strip()
    if not text:
        raise ApiError(400, "VALIDATION_FAILED", "Type the corrected transcript.")
    note = _load_note(conn, note_id)
    if note["lender_id"] != p.lender_id:
        raise ApiError(404, "NOT_FOUND", "No such note.")
    now = classification.effective_now(conn, p.lender_id)
    # From the phone's capture time, but never later than the server's receipt: a phone clock set ahead
    # cannot stretch the window.
    if note["agent_id"] != p.user_id or now > min(note["captured_at"], note["created_at"]) + CORRECTION_WINDOW:
        raise ApiError(403, "CORRECTION_WINDOW_CLOSED",
                       "Only the agent who captured the note can correct it, within 7 days.", rule_ids=["R20-BR7"])
    if note["kind"] != "VOICE" or note["state"] != "TRANSCRIBED":
        # A typed note is never edited: a correction is a new note (R20-BR7).
        raise ApiError(403, "CORRECTION_WINDOW_CLOSED", "Only a transcribed voice note can be corrected; add a new"
                       " note instead.", rule_ids=["R20-BR7"])
    conn.execute("SELECT 1 FROM note WHERE id = %s FOR UPDATE", (note_id,))  # one version number at a time
    version = conn.execute(
        """INSERT INTO transcript_version (lender_id, note_id, version, text, source, edited_by)
           SELECT %s, %s, max(version) + 1, %s, 'AGENT', %s FROM transcript_version WHERE note_id = %s
           RETURNING version, text, source, model_name, model_version, created_at""",
        (p.lender_id, note_id, text, p.user_id, note_id),
    ).fetchone()
    event = {"version": version["version"]}
    seq = audit.record(
        conn, lender_id=p.lender_id, actor_id=p.user_id, actor_role=p.role, action="NOTE_CORRECTED",
        entity="note", entity_id=note_id, rule_ids=["R20-BR7"], org_unit_id=note["branch_id"],
        payload={"case_id": note["case_id"], **event}, device_id=p.device_id,
    )
    outbox.emit(
        conn, lender_id=p.lender_id, event_type="note.corrected", entity="note", entity_id=note_id,
        case_id=note["case_id"], actor_id=p.user_id, actor_role=p.role, audit_seq=seq, payload=event,
    )
    return version


# O95–O98: the AI worker ------------------------------------------------------------------------------------


def check_worker_token(authorization: str | None) -> None:
    """The worker's own service token (Architecture §5). No token configured: the worker is switched off."""
    given = (authorization or "").removeprefix("Bearer ")
    if not config.WORKER_TOKEN or not hmac.compare_digest(given.encode(), config.WORKER_TOKEN.encode()):
        raise ApiError(401, "UNAUTHENTICATED", "Worker token required.")


def claim(conn, kinds: list[str]) -> dict | None:
    """O95: the oldest queued job, or one whose lease ran out; None when there is nothing to do.

    Each claim is an attempt, so a worker that dies mid-job also uses one up (R20-BR6).
    """
    if "TRANSCRIBE" in kinds and not conn.execute(
            "SELECT pg_try_advisory_xact_lock_shared(%s) AS ok", (STT_LOCK,)).fetchone()["ok"]:
        kinds = [k for k in kinds if k != "TRANSCRIBE"]  # the sentiment batch runs: no speech-to-text now (R19-BR6)
    for lost in conn.execute(
        """SELECT * FROM worker_job WHERE kind = ANY(%s) AND state = 'RUNNING' AND lease_until < now()
               AND attempts >= max_attempts FOR UPDATE SKIP LOCKED""",
        (kinds,),
    ).fetchall():
        _fail(conn, lost, "lease ended without a result")
    job = conn.execute(
        """UPDATE worker_job SET state = 'RUNNING', lease_until = now() + %s, attempts = attempts + 1
           WHERE id = (SELECT id FROM worker_job
                       WHERE kind = ANY(%s) AND (state = 'QUEUED' OR (state = 'RUNNING' AND lease_until < now()))
                         AND attempts < max_attempts
                       ORDER BY created_at LIMIT 1 FOR UPDATE SKIP LOCKED)
           RETURNING id, kind, entity_id, input, lease_until""",
        (LEASE, kinds),
    ).fetchone()
    if job is None:
        return None
    if job["kind"] == "TRANSCRIBE":
        conn.execute("UPDATE note SET state = 'TRANSCRIBING' WHERE id = %s", (job["entity_id"],))
    return {"job_id": job["id"], "kind": job["kind"], "input": job["input"], "lease_until": job["lease_until"]}


def _running_job(conn, job_id: UUID, kind: str | None = None) -> dict:
    job = conn.execute("SELECT * FROM worker_job WHERE id = %s FOR UPDATE", (job_id,)).fetchone()
    if job is None or (kind is not None and job["kind"] != kind):
        raise ApiError(404, "NOT_FOUND", "No such job.")
    if job["state"] != "RUNNING" or job["lease_until"] < conn.execute("SELECT now() AS t").fetchone()["t"]:
        raise ApiError(409, "LEASE_LOST", "This job's lease has ended; claim again.")
    return job


def job_audio(conn, job_id: UUID) -> bytes:
    """O98: the audio of a running TRANSCRIBE job, for the team's own worker only (R20-BR5, CR-09)."""
    job = _running_job(conn, job_id, "TRANSCRIBE")
    note = conn.execute("SELECT audio_ref FROM note WHERE id = %s", (job["entity_id"],)).fetchone()
    if note is None or note["audio_ref"] is None:
        raise ApiError(404, "NOT_FOUND", "No audio for this job.")
    return _path(note["audio_ref"]).read_bytes()


def _worker_event(conn, job: dict, note: dict, action: str, event_type: str, payload: dict, result: str = "OK"):
    seq = audit.record(
        conn, lender_id=job["lender_id"], actor_id=WORKER_ACTOR_ID, actor_role="AI_WORKER", action=action,
        entity="note", entity_id=note["id"], result=result, rule_ids=["R20-BR6"],
        payload={"case_id": note["case_id"], **payload},
    )
    outbox.emit(
        conn, lender_id=job["lender_id"], event_type=event_type, entity="note", entity_id=note["id"],
        case_id=note["case_id"], actor_id=WORKER_ACTOR_ID, actor_role="AI_WORKER", audit_seq=seq, payload=payload,
    )


def job_result(conn, job_id: UUID, *, output: dict, model_name: str, model_version: str) -> None:
    """O96: version 1 of the transcript, `source = AI` (R20-BR7, R24-BR2)."""
    job = _running_job(conn, job_id)
    if job["kind"] != "TRANSCRIBE":
        raise ApiError(409, "NOT_BUILT", f"{job['kind']} results are not accepted yet.")
    text = output.get("text")
    if not isinstance(text, str) or not text.strip():
        raise ApiError(400, "VALIDATION_FAILED", "output.text is required.")
    note = conn.execute(
        "UPDATE note SET state = 'TRANSCRIBED' WHERE id = %s RETURNING id, case_id, language", (job["entity_id"],)
    ).fetchone()
    conn.execute(
        """INSERT INTO transcript_version (lender_id, note_id, version, text, source, model_name, model_version)
           VALUES (%s, %s, 1, %s, 'AI', %s, %s)""",
        (job["lender_id"], note["id"], text.strip(), model_name, model_version),
    )
    conn.execute("UPDATE worker_job SET state = 'DONE', lease_until = NULL WHERE id = %s", (job_id,))
    _worker_event(conn, job, note, "NOTE_TRANSCRIBED", "note.transcribed",
                  {"language": note["language"], "model_version": f"{model_name} {model_version}"})


def job_failure(conn, job_id: UUID, *, error: str) -> None:
    """O97: retried until the job's limit, then the note keeps its audio with "transcript failed" (R20-BR6)."""
    _fail(conn, _running_job(conn, job_id), error)


def _fail(conn, job: dict, error: str) -> None:
    final = job["attempts"] >= job["max_attempts"]
    conn.execute(
        "UPDATE worker_job SET last_error = %s, state = %s, lease_until = NULL WHERE id = %s",
        (error[:500], "FAILED" if final else "QUEUED", job["id"]),
    )
    if job["kind"] != "TRANSCRIBE":
        return
    # FAILED -> TRANSCRIBING on the next claim (State Machines, E13).
    note = conn.execute(
        "UPDATE note SET state = 'FAILED', transcribe_attempts = %s WHERE id = %s RETURNING id, case_id",
        (job["attempts"], job["entity_id"]),
    ).fetchone()
    if final:
        _worker_event(conn, job, note, "NOTE_TRANSCRIPTION_FAILED", "note.transcription_failed",
                      {"attempts": job["attempts"]}, result="FLAGGED")


# Timeline (O4) ---------------------------------------------------------------------------------------------


def timeline_items(conn, *, lender_id: UUID, case_id: UUID, show_text: bool) -> list[dict]:
    """NOTE items for W04: language and the three times (R20-BR8); the latest transcript, marked when edited."""
    items = []
    for n in conn.execute(
        """SELECT n.*, u.name AS agent_name, v.text AS transcript, v.version AS transcript_version,
                  first.model_name
           FROM note n
           LEFT JOIN app_user u ON u.id = n.agent_id
           LEFT JOIN LATERAL (SELECT text, version FROM transcript_version
                              WHERE note_id = n.id ORDER BY version DESC LIMIT 1) v ON true
           LEFT JOIN transcript_version first ON first.note_id = n.id AND first.version = 1
           WHERE n.case_id = %s AND n.lender_id = %s AND n.deleted_at IS NULL""",
        (case_id, lender_id),
    ).fetchall():
        voice = n["kind"] == "VOICE"
        if not voice:
            status = None
        elif n["state"] == "TRANSCRIBED":
            status = "Transcribed"
        elif n["state"] == "FAILED" and n["transcribe_attempts"] >= TRANSCRIBE_ATTEMPTS:
            status = "Transcript failed"
        else:
            status = "Transcript pending"
        summary = f"{'Voice' if voice else 'Typed'} note ({n['language']})"
        if voice:
            summary += f" · {n['duration_s']} s · {status}"
        items.append({
            "kind": "NOTE",
            "id": str(n["id"]),
            "at": n["gps_time"] or n["captured_at"],
            "actor": n["agent_name"] or "Agent",
            "summary": summary,
            "rule_ids": None,
            "flags": None,
            "note_kind": n["kind"],
            "language": n["language"],
            "captured_at": n["captured_at"],
            "gps_time": n["gps_time"],
            "uploaded_at": n["uploaded_at"] or (n["created_at"] if not voice else None),
            "note_state": n["state"],
            "transcript_status": status,
            "text": (n["text"] if not voice else n["transcript"]) if show_text else None,
            "transcript_version": n["transcript_version"],
            "transcript_edited": (n["transcript_version"] or 0) > 1,
            "premade": n["model_name"] == PREMADE_MODEL,
            "has_audio": n["audio_ref"] is not None and n["purged_at"] is None,
        })
    return items
