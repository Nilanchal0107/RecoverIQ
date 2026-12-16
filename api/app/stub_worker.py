"""Stub AI worker: answers TRANSCRIBE jobs with a pre-made transcript (Build Plan §2; R20-AC1, R20-AC4).

Run on the worker laptop (or next to the API) with:
    WORKER_TOKEN=... API_URL=http://localhost:8000 python -m app.stub_worker
Set STUB_WORKER_FAIL=1 to make every job fail, to show "transcript failed" after 3 attempts (R20-BR6).
The real speech-to-text worker replaces this in TK-28. It only reads the audio's size: nothing is sent on.
"""

import json
import os
import time
import urllib.error
import urllib.request

from .domain.notes_service import PREMADE_MODEL

# The labelled demo transcripts, one per voice language (R20-BR1). Synthetic text, not a real borrower.
PREMADE = {
    "hi": "मेरी तनख्वाह 5 तारीख को आती है। उसके बाद मैं पूरी किस्त भर दूंगा। (पहले से तैयार डेमो ट्रांसक्रिप्ट)",
    "mr": "माझा पगार 5 तारखेला येतो. त्यानंतर मी पूर्ण हप्ता भरेन. (आधीच तयार केलेली डेमो प्रतिलिपी)",
    "en": "My salary comes on the 5th. I will pay the full instalment after that. (pre-made demo transcript)",
}
MODEL_NAME = PREMADE_MODEL  # W04 labels a transcript from this model as pre-made
MODEL_VERSION = "1"


def _call(method: str, path: str, body: dict | None = None) -> tuple[int, bytes]:
    req = urllib.request.Request(
        os.environ.get("API_URL", "http://localhost:8000").rstrip("/") + "/api" + path,
        method=method,
        data=json.dumps(body).encode() if body is not None else None,
        headers={"Authorization": "Bearer " + os.environ["WORKER_TOKEN"], "Content-Type": "application/json"},
    )
    try:
        with urllib.request.urlopen(req, timeout=30) as res:
            return res.status, res.read()
    except urllib.error.HTTPError as err:
        return err.code, err.read()


def run_once(fail: bool) -> bool:
    """Handle one job. False when the queue is empty."""
    status, raw = _call("POST", "/worker/jobs/claim", {"kinds": ["TRANSCRIBE"]})
    if status == 204:
        return False
    if status != 200:
        raise RuntimeError(f"claim failed: {status} {raw[:200]!r}")
    job = json.loads(raw)
    jid = job["job_id"]
    status, audio = _call("GET", f"/worker/jobs/{jid}/audio")
    if fail or status != 200 or not audio:
        _call("POST", f"/worker/jobs/{jid}/failure", {"error": "stub worker made to fail" if fail else f"audio {status}"})
        print(f"job {jid}: failed")
        return True
    text = PREMADE.get(job["input"].get("language"), PREMADE["en"])
    _call("POST", f"/worker/jobs/{jid}/result",
          {"output": {"text": text}, "model_name": MODEL_NAME, "model_version": MODEL_VERSION})
    print(f"job {jid}: transcribed ({job['input'].get('language')}, {len(audio)} bytes)")
    return True


def main() -> None:
    fail = os.environ.get("STUB_WORKER_FAIL") == "1"
    while True:
        try:
            busy = run_once(fail)
        except (OSError, RuntimeError) as exc:  # API down or restarting: try again shortly
            print(f"worker: {exc}")
            busy = False
        if not busy:
            time.sleep(5)


if __name__ == "__main__":
    main()
