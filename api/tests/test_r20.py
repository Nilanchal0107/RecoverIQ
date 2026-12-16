"""R20 Borrower Note Capture, server side (Test Plan §2; Offline Sync Spec §6 T10).

R20-AC3 (2-minute stop) and the phone half of R20-AC6 (file deleted after the hash) are Phone checks.
"""
import hashlib
import socket
import uuid
from datetime import UTC, datetime

import psycopg
import pytest

from app import stub_worker
from app.core import config
from tests.conftest import sign_in, token_for
from tests.test_r04 import add_agent
from tests.test_r07 import pull, push, row, setup


def timeline_notes(client, headers, case_id):
    r = client.get(f"/api/cases/{case_id}", headers=headers)
    assert r.status_code == 200, r.text
    return [i for i in r.json()["timeline"] if i["kind"] == "NOTE"]


def text_note(case_id, text="Borrower says salary comes on the 5th", language="hi"):
    return row(case_id, "NOTE_TEXT", {"language": language, "text": text, "captured_at": "2026-12-14T06:00:00Z"})


def test_r20_typed_note_syncs_to_the_timeline_with_language_and_time(conn, client, admin, monkeypatch):
    a, _agent, (case_id,), headers = setup(conn, client, admin, monkeypatch)
    note = text_note(case_id, "वेतन 5 तारीख को आता है")  # Devanagari stays intact (R20-BR1)
    assert push(client, headers, [note]) == [("APPLIED", None)]
    (item,) = timeline_notes(client, sign_in(client, a["users"]["l2.alpha"][1]), case_id)
    assert (item["id"], item["note_kind"], item["language"], item["text"]) == (
        note["client_uuid"], "TEXT", "hi", "वेतन 5 तारीख को आता है")
    assert item["captured_at"].startswith("2026-12-14T06:00")
    # Transcripts and typed notes are hidden from the Executive (R16-BR1).
    (hidden,) = timeline_notes(client, sign_in(client, a["users"]["exec"][1]), case_id)
    assert hidden["text"] is None and "वेतन" not in hidden["summary"]


AUDIO = b"\x00\x00\x00\x1cftypM4A synthetic voice note audio" * 100  # synthetic bytes, not a real recording


def voice_note(case_id, audio=AUDIO, consent=True, language="hi", **over):
    return row(case_id, "NOTE_VOICE", {
        "language": language, "consent_given": consent, "audio_sha256": hashlib.sha256(audio).hexdigest(),
        "audio_bytes": len(audio), "duration_s": 42, "captured_at": "2026-12-14T06:00:00Z", **over,
    })


def test_r20_ac2_no_consent_no_voice_note_and_the_consent_flag_is_stored(conn, client, admin, monkeypatch):
    a, _agent, (case_id,), headers = setup(conn, client, admin, monkeypatch)
    refused, typed, agreed = voice_note(case_id, consent=False), text_note(case_id), voice_note(case_id)
    results = push(client, headers, [refused, typed, agreed])
    assert results[0][0] == "REJECTED_INVALID" and "R20-BR4" in results[0][1]
    assert results[1:] == [("APPLIED", None), ("APPLIED", None)]  # typing is always allowed
    flags = {r["id"]: r["consent_given"] for r in conn.execute("SELECT id, consent_given FROM note").fetchall()}
    assert flags == {uuid.UUID(typed["client_uuid"]): None, uuid.UUID(agreed["client_uuid"]): True}
    # The rule is also a database constraint, whatever path writes the row (R20-BR4).
    with pytest.raises(psycopg.errors.CheckViolation):
        admin.execute("UPDATE note SET consent_given = false WHERE id = %s", (agreed["client_uuid"],))
    admin.rollback()


def test_r20_ac3_server_refuses_a_voice_note_over_2_minutes_or_2_mb(conn, client, admin, monkeypatch):
    a, _agent, (case_id,), headers = setup(conn, client, admin, monkeypatch)
    too_long = voice_note(case_id, duration_s=121)
    too_big = voice_note(case_id, audio_bytes=2 * 1024 * 1024 + 1)
    assert [r[0] for r in push(client, headers, [too_long, too_big])] == ["REJECTED_INVALID"] * 2


@pytest.fixture(autouse=True)
def file_store(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "FILE_STORE_DIR", str(tmp_path))
    monkeypatch.setattr(config, "WORKER_TOKEN", WORKER_TOKEN)
    return tmp_path


WORKER_TOKEN = "test-only-worker-token"  # synthetic
WORKER = {"Authorization": "Bearer " + WORKER_TOKEN}


def upload(client, headers, note, audio=AUDIO, sha=None):
    return client.put(f"/api/notes/{note['client_uuid']}/audio", headers={
        **headers, "Content-Type": "audio/aac", "X-Content-SHA256": sha or hashlib.sha256(audio).hexdigest(),
    }, content=audio)


def test_r07_ac6_r20_ac6_sync_t10_json_first_then_audio_confirmed_by_its_sha256(
        conn, client, admin, monkeypatch, file_store):
    a, _agent, (case_id,), headers = setup(conn, client, admin, monkeypatch)
    note = voice_note(case_id)
    assert upload(client, headers, note).status_code == 404  # before its JSON: the phone retries (R07-BR8)
    assert push(client, headers, [note]) == [("APPLIED", None)]
    assert upload(client, headers, note, sha="0" * 64).status_code == 400  # a hash that does not match
    r = upload(client, headers, note)
    assert r.status_code == 200, r.text
    # The phone deletes its file only on this hash (R20-BR5).
    assert r.json()["audio_sha256"] == hashlib.sha256(AUDIO).hexdigest()
    assert upload(client, headers, note).json() == r.json()  # resent: same answer, nothing new stored
    assert [p.read_bytes() for p in file_store.rglob("*") if p.is_file()] == [AUDIO]
    (item,) = timeline_notes(client, sign_in(client, a["users"]["l2.alpha"][1]), case_id)
    assert (item["note_kind"], item["transcript_status"], item["has_audio"]) == ("VOICE", "Transcript pending", True)
    assert item["uploaded_at"] is not None and item["gps_time"] is not None  # R20-BR8


def test_r20_ac6_audio_over_2_mb_is_refused_and_only_the_owner_uploads(conn, client, admin, monkeypatch):
    a, _agent, (case_id,), headers = setup(conn, client, admin, monkeypatch)
    note = voice_note(case_id)
    push(client, headers, [note])
    assert upload(client, headers, note, audio=b"x" * (2 * 1024 * 1024 + 1)).status_code == 413
    l2 = sign_in(client, a["users"]["l2.alpha"][1])
    assert upload(client, l2, note).status_code == 403  # O31 is the agent's own


def test_r20_ac6_no_outbound_call_carries_audio(conn, client, admin, monkeypatch):
    """Audio leaves the server only to the team's own worker, with its token (R20-BR5, CR-09)."""
    a, _agent, (case_id,), headers = setup(conn, client, admin, monkeypatch)
    note = voice_note(case_id)
    push(client, headers, [note])
    calls = []
    with monkeypatch.context() as m:
        m.setattr(socket.socket, "connect", lambda _s, addr: calls.append(addr) or pytest.fail("outbound"))
        assert upload(client, headers, note).status_code == 200
    assert calls == []
    job = client.post("/api/worker/jobs/claim", headers=WORKER, json={"kinds": ["TRANSCRIBE"]}).json()
    assert client.get(f"/api/worker/jobs/{job['job_id']}/audio").status_code == 401  # no token, no audio
    assert client.get(f"/api/worker/jobs/{job['job_id']}/audio", headers=WORKER).content == AUDIO
    assert job["input"] == {"note_id": note["client_uuid"], "language": "hi"}  # IDs only (R16-BR1)


def uploaded_voice_note(conn, client, admin, monkeypatch, **kw):
    a, agent, (case_id,), headers = setup(conn, client, admin, monkeypatch)
    note = voice_note(case_id, **kw)
    assert push(client, headers, [note]) == [("APPLIED", None)]
    assert upload(client, headers, note).status_code == 200
    return a, case_id, headers, note


def claim(client):
    r = client.post("/api/worker/jobs/claim", headers=WORKER, json={"kinds": ["TRANSCRIBE"]})
    return r.json() if r.status_code == 200 else r.status_code


def finish(client, job_id, text="वेतन 5 तारीख को आएगा, तब भुगतान करूंगा"):
    return client.post(f"/api/worker/jobs/{job_id}/result", headers=WORKER, json={
        "output": {"text": text}, "model_name": "stub-premade", "model_version": "1"})


def test_r20_ac1_the_worker_transcript_shows_on_the_case_with_language_and_times(conn, client, admin, monkeypatch):
    a, case_id, _headers, _note = uploaded_voice_note(conn, client, admin, monkeypatch)
    job = claim(client)
    assert claim(client) == 204  # leased to the first worker
    assert finish(client, job["job_id"]).status_code == 204
    (item,) = timeline_notes(client, sign_in(client, a["users"]["l2.alpha"][1]), case_id)
    assert (item["language"], item["transcript_status"], item["text"], item["premade"]) == (
        "hi", "Transcribed", "वेतन 5 तारीख को आएगा, तब भुगतान करूंगा", True)
    assert all(item[k] for k in ("captured_at", "gps_time", "uploaded_at"))  # R20-BR8
    assert finish(client, job["job_id"]).status_code == 409  # done once


def test_r20_ac4_after_3_failed_attempts_the_note_keeps_its_audio_and_shows_transcript_failed(
        conn, client, admin, monkeypatch):
    a, case_id, _headers, note = uploaded_voice_note(conn, client, admin, monkeypatch)
    l2 = sign_in(client, a["users"]["l2.alpha"][1])
    for attempt in (1, 2, 3):
        job = claim(client)
        assert job != 204, f"attempt {attempt} was not retried"
        r = client.post(f"/api/worker/jobs/{job['job_id']}/failure", headers=WORKER, json={"error": "stub failure"})
        assert r.status_code == 204
        (item,) = timeline_notes(client, l2, case_id)
        assert (item["transcript_status"] == "Transcript failed") == (attempt == 3)
    assert claim(client) == 204  # no fourth attempt
    assert item["has_audio"]
    assert client.get(f"/api/notes/{note['client_uuid']}/audio", headers=l2).content == AUDIO  # kept, playable


def test_r20_ac5_the_capturing_agent_corrects_for_7_days_and_l2_sees_every_version(conn, client, admin, monkeypatch):
    a, case_id, headers, note = uploaded_voice_note(conn, client, admin, monkeypatch)
    nid = note["client_uuid"]
    correct = lambda h, text: client.post(f"/api/notes/{nid}/transcript-versions", headers=h, json={"text": text})  # noqa: E731
    assert correct(headers, "too early").json()["code"] == "CORRECTION_WINDOW_CLOSED"  # nothing to correct yet
    finish(client, claim(client)["job_id"], "machine words")
    assert correct(headers, "agent words").status_code == 201
    assert correct(headers, "agent words, again").json()["version"] == 3

    l2 = sign_in(client, a["users"]["l2.alpha"][1])
    (item,) = timeline_notes(client, l2, case_id)
    assert (item["text"], item["transcript_edited"]) == ("agent words, again", True)
    versions = client.get(f"/api/notes/{nid}/transcript-versions", headers=l2).json()
    assert [(v["version"], v["source"], v["text"]) for v in versions] == [
        (1, "AI", "machine words"), (2, "AGENT", "agent words"), (3, "AGENT", "agent words, again")]
    assert client.get(f"/api/notes/{nid}/transcript-versions", headers=headers).status_code == 403  # L2 and above

    other = add_agent(conn, a, "Other Agent")
    assert correct(token_for(conn, other), "not mine").json()["code"] == "CORRECTION_WINDOW_CLOSED"
    # Day 8 after capture, by simulated time (Test Plan §1).
    conn.execute("UPDATE lender SET demo_mode = true, simulated_offset = %s - now() WHERE id = %s",
                 (datetime(2026, 12, 21, 6, 1, tzinfo=UTC), a["lender"]))
    conn.commit()
    assert correct(headers, "too late").json()["code"] == "CORRECTION_WINDOW_CLOSED"


def test_r20_the_phone_pulls_its_note_with_the_latest_transcript_but_never_the_audio(conn, client, admin, monkeypatch):
    _a, case_id, headers, note = uploaded_voice_note(conn, client, admin, monkeypatch)
    finish(client, claim(client)["job_id"], "machine words")
    r = pull(client, headers)
    assert r.status_code == 200, r.text
    (pulled,) = r.json()["changes"]["notes"]["updated"]
    assert (pulled["id"], pulled["transcript"], pulled["state"], pulled["audio_uploaded"]) == (
        note["client_uuid"], "machine words", "TRANSCRIBED", True)
    assert not {"audio_ref", "audio_sha256"} & set(pulled)


def test_r20_a_note_captured_before_a_reassignment_stays_for_the_new_owner(conn, client, admin, monkeypatch):
    a, _agent, (case_id,), headers = setup(conn, client, admin, monkeypatch)
    conn.execute("UPDATE allocation SET state = 'ENDED', end_reason = 'REASSIGNED', ended_at = now() WHERE case_id = %s",
                 (case_id,))
    conn.commit()
    note = text_note(case_id)  # captured 2026-12-14, before the reassignment (R04-BR13)
    assert push(client, headers, [note])[0][0] == "REJECTED_REASSIGNED"
    assert timeline_notes(client, sign_in(client, a["users"]["l2.alpha"][1]), case_id)[0]["id"] == note["client_uuid"]


def test_r20_ac1_ac4_the_stub_worker_answers_with_the_premade_transcript_or_fails_on_demand(
        conn, client, admin, monkeypatch):
    a, case_id, _headers, _note = uploaded_voice_note(conn, client, admin, monkeypatch)

    def via_client(method, path, body=None):
        r = client.request(method, "/api" + path, headers=WORKER, json=body)
        return r.status_code, r.content

    monkeypatch.setattr(stub_worker, "_call", via_client)
    l2 = sign_in(client, a["users"]["l2.alpha"][1])
    assert stub_worker.run_once(fail=True)
    assert timeline_notes(client, l2, case_id)[0]["transcript_status"] == "Transcript pending"  # 1 of 3
    assert stub_worker.run_once(fail=False)
    assert not stub_worker.run_once(fail=False)  # queue empty
    (item,) = timeline_notes(client, l2, case_id)
    assert (item["text"], item["premade"]) == (stub_worker.PREMADE["hi"], True)


def test_r20_ac4_a_worker_that_dies_mid_job_uses_up_its_attempts_too(conn, client, admin, monkeypatch):
    a, case_id, _headers, _note = uploaded_voice_note(conn, client, admin, monkeypatch)
    for _ in range(3):
        assert claim(client) != 204
        # The worker never answers; its 5-minute lease runs out.
        admin.execute("UPDATE worker_job SET lease_until = now() - interval '1 second'")
        admin.commit()
    assert claim(client) == 204
    (item,) = timeline_notes(client, sign_in(client, a["users"]["l2.alpha"][1]), case_id)
    assert (item["transcript_status"], item["has_audio"]) == ("Transcript failed", True)
