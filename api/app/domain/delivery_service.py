"""Send the SCHEDULED messages, follow their status, and take the replies of borrowers
(O99 to O102; R08-BR1, BR6, BR8; State Machines, Nudge).

One message goes out at most one time on each channel, and on the next channel only after a failure. For that,
`deliver` commits UNKNOWN before it calls the provider. After a crash or a timeout the message is thus never sent
again on the same channel. It gets one minute for a status to arrive, and then the next channel takes it.

Lock order: borrower, then case, then message.
"""

import hashlib
import hmac
import html
import json
import logging
import re
from datetime import timedelta
from uuid import UUID

from psycopg.types.json import Jsonb

from ..core import config
from ..core.errors import ApiError
from . import (
    allocation_service,
    audit,
    case_state,
    channels,
    classification,
    messages_service,
    outbox,
    pii,
    receipts_service,
    routing,
)

logger = logging.getLogger(__name__)
STATUS_WAIT = timedelta(minutes=1)  # R08-BR1: an UNKNOWN message waits for a status until the next run of the loop
_FORWARD = ("SCHEDULED", "UNKNOWN", "SENT", "DELIVERED", "READ")  # a status never moves back


# Send ---------------------------------------------------------------------------------------------------------


def deliver(conn, attempt_id: UUID) -> dict:
    """Send one waiting message, and the next channel if it fails. It commits. Return the last attempt."""
    while True:
        attempt, message = _claim(conn, attempt_id)
        if message is None:
            return attempt
        try:
            provider_id = channels.send(attempt["channel"], message)
        except channels.SendUnknown:
            _emit(conn, _row(conn, attempt_id), "unknown")
            conn.commit()
            return _row(conn, attempt_id)
        except channels.SendFailed as e:
            following = set_status(conn, attempt_id, "FAILED", error=str(e))
        else:
            logger.info("%s accepted %s as %s", attempt["channel"], attempt_id, provider_id)
            following = set_status(conn, attempt_id, "SENT", provider_id=provider_id)
        conn.commit()
        if following is None or following["status"] != "SCHEDULED":
            return following or _row(conn, attempt_id)
        attempt_id = following["id"]


def _claim(conn, attempt_id: UUID) -> tuple[dict, channels.Message | None]:
    """Check the rules again, then mark the message as UNKNOWN and commit. No message: there is nothing to send."""
    waiting = _row(conn, attempt_id)
    if waiting["status"] in ("SCHEDULED", "DEFERRED"):
        messages_service.record_message(
            conn, messages_service.system(waiting["lender_id"]), case_id=waiting["case_id"],
            template_key=waiting["template_key"], channel=None, waiting=waiting)
        attempt = _row(conn, attempt_id)
        if attempt["status"] == "SIMULATED":
            _went_out(conn, attempt)
    if waiting["status"] not in ("SCHEDULED", "DEFERRED") or attempt["status"] != "SCHEDULED":
        conn.commit()
        return _row(conn, attempt_id), None
    message = _message(conn, attempt)
    attempt = conn.execute(
        "UPDATE contact_attempt SET status = 'UNKNOWN', send_after = %s WHERE id = %s RETURNING *",
        (classification.effective_now(conn, attempt["lender_id"]) + STATUS_WAIT, attempt_id),
    ).fetchone()
    conn.commit()
    return attempt, message


def _row(conn, attempt_id: UUID) -> dict:
    return conn.execute("SELECT * FROM contact_attempt WHERE id = %s", (attempt_id,)).fetchone()


def _message(conn, attempt: dict) -> channels.Message:
    borrower = conn.execute("SELECT * FROM borrower WHERE id = %s", (attempt["borrower_id"],)).fetchone()
    facts = conn.execute(
        """SELECT l.loan_account_last4 AS last4, n.name AS lender, t.body
           FROM collection_case c JOIN loan_account l ON l.id = c.loan_account_id JOIN lender n ON n.id = c.lender_id
           LEFT JOIN message_template t ON t.id = %s WHERE c.id = %s""",
        (attempt["template_id"], attempt["case_id"]),
    ).fetchone()
    channel, text = attempt["channel"], attempt["rendered_text"]
    message = {"ref": str(attempt["id"]), "text": text,
               "to": pii.plain(borrower, "email" if channel == "EMAIL" else "phone", attempt["lender_id"])}
    if channel == "EMAIL":  # the words of the subject and of the last line: Decision Log 2026-12-16
        message |= {"subject": f"About your loan ending {facts['last4']} — {facts['lender']}", "html": _email(text)}
    if channel == "WHATSAPP":
        message |= {"template": attempt["template_key"].lower(), "language": attempt["language"],
                    "values": messages_service.values_of(facts["body"], text) or ()}
    return channels.Message(**message)


_SPLIT = re.compile(
    r"principal ₹(?P<Principal>[\d,.]+), interest ₹(?P<Interest>[\d,.]+?)(?:, penal charges ₹(?P<Penal>[\d,.]+?)"
    r"(?: \((?P<reason>.*)\))?)?(?:, less ₹(?P<Paid>[\d,.]+) already paid)?\)?\. Pay ")


def _email(text: str) -> str:
    """The same text as HTML, with the split of the amount as a table and a button for the link (Wireframes B01)."""
    body, _, unsubscribe = text.partition("\n")
    table = ""
    if split := _SPLIT.search(body):
        penal = "Penal charges" + (f" ({split['reason']})" if split["reason"] else "")
        table = receipts_service.table([
            (label, value and f"₹{value}") for label, value in (
                ("Principal", split["Principal"]), ("Interest", split["Interest"]), (penal, split["Penal"]),
                ("Already paid", split["Paid"]))])
    button = ""
    if link := re.search(r"(Pay|receipt)[^:]*: (https?://\S+?)\.(?: |$)", body):
        word = "Pay now" if link[1] == "Pay" else "Open the receipt"
        button = f'<p><a href="{html.escape(link[2])}">{word}</a></p>'
    words, _, stop = unsubscribe.partition(": ")
    foot = f'<p>{html.escape(words)}: <a href="{html.escape(stop)}">{html.escape(stop)}</a></p>' if stop else ""
    return receipts_service.document("About your loan", "en", f"<p>{html.escape(body)}</p>{table}{button}{foot}")


# Status -------------------------------------------------------------------------------------------------------


def set_status(
    conn, attempt_id: UUID, status: str, *, provider_id: str | None = None, error: str | None = None
) -> dict | None:
    """Move a message forward. Return the new message on the next channel if this one failed."""
    attempt = _lock(conn, attempt_id)
    now = classification.effective_now(conn, attempt["lender_id"])
    if provider_id and attempt["provider_message_id"] is None:
        attempt = conn.execute("UPDATE contact_attempt SET provider_message_id = %s WHERE id = %s RETURNING *",
                               (provider_id, attempt_id)).fetchone()
    old = attempt["status"]
    if status == "FAILED":
        if old not in ("UNKNOWN", "SENT"):
            return None
        conn.execute("UPDATE contact_attempt SET status = 'FAILED', send_after = NULL WHERE id = %s", (attempt_id,))
        _emit(conn, attempt, "failed", error=error)
        return fall_back(conn, attempt_id)
    if old not in _FORWARD or _FORWARD.index(status) <= _FORWARD.index(old):
        return None
    attempt = conn.execute(
        """UPDATE contact_attempt SET status = %(status)s, send_after = NULL, sent_at = coalesce(sent_at, %(now)s),
                  delivered_at = CASE WHEN %(status)s IN ('DELIVERED', 'READ') THEN coalesce(delivered_at, %(now)s) END,
                  read_at = CASE WHEN %(status)s = 'READ' THEN %(now)s END
           WHERE id = %(id)s RETURNING *""",
        {"status": status, "now": now, "id": attempt_id},
    ).fetchone()
    if old in ("SCHEDULED", "UNKNOWN"):
        _went_out(conn, attempt)
    _emit(conn, attempt, status.lower())
    if status in ("DELIVERED", "READ"):
        case = conn.execute("SELECT status FROM collection_case WHERE id = %s", (attempt["case_id"],)).fetchone()
        if case["status"] == "OPEN":  # State Machines C2
            case_state.transition_case(
                conn, lender_id=attempt["lender_id"], case_id=attempt["case_id"], to_status="IN_PROGRESS",
                cause="FIRST_CONTACT", actor_id=outbox.SYSTEM_ACTOR_ID, actor_role="SYSTEM")
    return None


def fall_back(conn, attempt_id: UUID) -> dict | None:
    """Give the message to the next allowed channel, one time (R08-BR1). None: no channel is left."""
    attempt = _lock(conn, attempt_id)
    conn.execute("UPDATE contact_attempt SET send_after = NULL WHERE id = %s", (attempt_id,))
    if attempt["status"] not in ("FAILED", "UNKNOWN") or conn.execute(
            "SELECT 1 FROM contact_attempt WHERE fallback_of_id = %s", (attempt_id,)).fetchone():
        return None
    following, _ = messages_service.record_message(
        conn, messages_service.system(attempt["lender_id"]), case_id=attempt["case_id"],
        template_key=attempt["template_key"], channel=None, failed=attempt)
    if following is None:
        return None
    following = _row(conn, following["id"])
    if following["status"] in ("SCHEDULED", "DEFERRED", "SIMULATED"):
        allocation_service.notice_moved(conn, attempt_id, following["id"])
        receipts_service.message_moved(conn, attempt_id, following["id"])
    if following["status"] == "SIMULATED":
        _went_out(conn, following)
    return following


def _lock(conn, attempt_id: UUID) -> dict:
    attempt = _row(conn, attempt_id)
    conn.execute("SELECT 1 FROM borrower WHERE id = %s FOR NO KEY UPDATE", (attempt["borrower_id"],))
    conn.execute("SELECT 1 FROM collection_case WHERE id = %s FOR UPDATE", (attempt["case_id"],))
    return conn.execute("SELECT * FROM contact_attempt WHERE id = %s FOR UPDATE", (attempt_id,)).fetchone()


def _went_out(conn, attempt: dict) -> None:
    allocation_service.notice_sent(conn, attempt)
    receipts_service.message_sent(conn, attempt)


def _emit(conn, attempt: dict, what: str, **facts) -> None:
    case = conn.execute("SELECT version FROM collection_case WHERE id = %s", (attempt["case_id"],)).fetchone()
    outbox.emit(
        conn, lender_id=attempt["lender_id"], event_type=f"contact.{what}", entity="contact_attempt",
        entity_id=attempt["id"], case_id=attempt["case_id"], case_version=case["version"],
        payload={"channel": attempt["channel"], "template_key": attempt["template_key"],
                 **({"message_id": attempt["provider_message_id"]} if attempt["provider_message_id"] else {}), **facts})


# Webhooks -----------------------------------------------------------------------------------------------------


def _check(given: str | None, secret: str, expected: str) -> None:
    """A webhook with no secret in the settings is refused too."""
    if not secret or not hmac.compare_digest(expected.encode(), (given or "").encode()):
        logger.warning("Message webhook refused: bad signature")
        raise ApiError(400, "BAD_SIGNATURE", "The signature is not valid.")


def _parse(raw: bytes) -> dict:
    try:
        body = json.loads(raw)
    except ValueError:
        body = None
    if not isinstance(body, dict):
        raise ApiError(400, "VALIDATION_FAILED", "The event is not valid.")
    return body


def _text(value) -> str:
    return value if isinstance(value, str) else ""


_SMS = {"sms:sent": "SENT", "sms:delivered": "DELIVERED", "sms:failed": "FAILED"}
_BREVO = {"request": "SENT", "delivered": "DELIVERED",
          **dict.fromkeys(("hard_bounce", "invalid_email", "blocked", "error"), "FAILED")}
_WHATSAPP = {"sent": "SENT", "delivered": "DELIVERED", "read": "READ", "failed": "FAILED"}


def sms_webhook(conn, *, raw: bytes, signature: str | None, timestamp: str | None) -> dict:
    """O99. The signature covers the raw body and then the timestamp."""
    secret = config.SMSGATE_WEBHOOK_SECRET
    _check(signature, secret, hmac.new(secret.encode(), raw + (timestamp or "").encode(), hashlib.sha256).hexdigest())
    body = _parse(raw)
    kind, payload = _text(body.get("event")), body.get("payload")
    payload = payload if isinstance(payload, dict) else {}
    message_id = _text(payload.get("messageId"))
    if kind == "sms:received":
        return _reply(conn, "SMS_GATEWAY", "SMS", message_id, _text(payload.get("sender") or payload.get("phoneNumber")),
                      _text(payload.get("message")))
    return _report(conn, "SMS_GATEWAY", "SMS", kind, _SMS.get(kind), message_id, ref=message_id)


def brevo_webhook(conn, *, raw: bytes, authorization: str | None) -> dict:
    """O100. Brevo signs nothing: it sends our own token."""
    token = config.BREVO_WEBHOOK_TOKEN
    _check(authorization, token, f"Bearer {token}")
    body = _parse(raw)
    kind, tags = _text(body.get("event")), body.get("tags")
    ref = _text(tags[0]) if isinstance(tags, list) and tags else ""
    return _report(conn, "BREVO", "EMAIL", kind, _BREVO.get(kind), _text(body.get("message-id")), ref=ref)


def whatsapp_webhook(conn, *, raw: bytes, signature: str | None) -> dict:
    """O101. One call can hold many statuses and replies."""
    secret = config.WHATSAPP_APP_SECRET
    _check(signature, secret, "sha256=" + hmac.new(secret.encode(), raw, hashlib.sha256).hexdigest())
    body = _parse(raw)
    try:
        values = [change["value"] for entry in body.get("entry", []) for change in entry["changes"]]
        for value in values:
            for s in value.get("statuses", []):
                _report(conn, "WHATSAPP", "WHATSAPP", s["status"], _WHATSAPP.get(s["status"]), s["id"],
                        ref=_text(s.get("biz_opaque_callback_data")))
            for m in value.get("messages", []):
                _reply(conn, "WHATSAPP", "WHATSAPP", m["id"], "+" + m["from"], _text((m.get("text") or {}).get("body")))
    except (KeyError, TypeError, AttributeError):
        raise ApiError(400, "VALIDATION_FAILED", "The event is not valid.") from None
    return {"result": "PROCESSED"}


def whatsapp_challenge(mode: str | None, token: str | None, challenge: str | None) -> str:
    """O103: Meta checks one time that the address is ours."""
    ours = config.WHATSAPP_VERIFY_TOKEN
    if mode != "subscribe" or not ours or not hmac.compare_digest((token or "").encode(), ours.encode()):
        raise ApiError(403, "FORBIDDEN", "The verify token is not valid.")
    return challenge or ""


def _store(conn, provider: str, kind: str, message_id: str) -> UUID | None:
    """Store the event one time, with no personal data. None: we already have it."""
    row = conn.execute(
        """INSERT INTO inbound_webhook_event (provider, dedupe_key, event_type, state, payload)
           VALUES (%s, %s, %s, 'RECEIVED', %s) ON CONFLICT (provider, dedupe_key) DO NOTHING RETURNING id""",
        (provider, f"{kind}:{message_id}", kind, Jsonb({"message_id": message_id})),
    ).fetchone()
    return row and row["id"]


def _close(conn, event_id: UUID, state: str, *, lender_id: UUID | None = None, case_id: UUID | None = None) -> dict:
    conn.execute("UPDATE inbound_webhook_event SET state = %s, lender_id = %s, case_id = %s WHERE id = %s",
                 (state, lender_id, case_id, event_id))
    return {"result": state}


def _report(conn, provider: str, channel: str, kind: str, status: str | None, message_id: str, *, ref: str) -> dict:
    """A status of one of our messages. `ref` is our own attempt ID: it finds a message that has no provider ID yet."""
    if status is None and (channel, kind) != ("EMAIL", "unsubscribed"):
        return {"result": "IGNORED"}
    if not message_id:
        raise ApiError(400, "VALIDATION_FAILED", "The event is not valid.")
    event_id = _store(conn, provider, kind, message_id)
    if event_id is None:
        return {"result": "DUPLICATE"}
    attempt = conn.execute(
        "SELECT * FROM contact_attempt WHERE channel = %s AND (provider_message_id = %s OR id::text = %s)"
        " ORDER BY provider_message_id IS NULL LIMIT 1", (channel, message_id, ref),
    ).fetchone()
    if attempt is None:
        return _close(conn, event_id, "UNMATCHED")
    if kind == "unsubscribed":
        opt_out(conn, attempt["borrower_id"], channel)
    else:
        if kind == "hard_bounce":  # first, so that nothing goes to this address again
            conn.execute("UPDATE borrower SET email_bounced_at = %s WHERE id = %s",
                         (classification.effective_now(conn, attempt["lender_id"]), attempt["borrower_id"]))
        set_status(conn, attempt["id"], status, provider_id=message_id, error=kind)
    return _close(conn, event_id, "PROCESSED", lender_id=attempt["lender_id"], case_id=attempt["case_id"])


# Replies and opt-outs -----------------------------------------------------------------------------------------


def _reply(conn, provider: str, channel: str, message_id: str, sender: str, text: str) -> dict:
    """A message from a borrower: STOP is an opt-out, and any other text is for R19 (R08-BR6, R19-BR1)."""
    if not message_id:
        raise ApiError(400, "VALIDATION_FAILED", "The event is not valid.")
    event_id = _store(conn, provider, "received", message_id)
    if event_id is None:
        return {"result": "DUPLICATE"}
    digits = re.sub(r"\D", "", sender)
    phone = f"+91{digits[-10:]}" if len(digits) in (10, 11) else f"+{digits}"  # a phone can give the local number
    lenders = conn.execute("SELECT id FROM lender ORDER BY id").fetchall()
    try:
        # One number can be a borrower of two lenders. The reply does not say which one, so it counts for both.
        borrowers = [b for b in (pii.find_borrower_by_phone(conn, n["id"], phone) for n in lenders) if b]
    except ValueError:  # a short code or a name is not a phone number
        borrowers = []
    if not borrowers:
        return _close(conn, event_id, "UNMATCHED")
    stop = re.sub(r"\W", "", text).upper() == "STOP"
    for borrower in borrowers:
        if stop:
            opt_out(conn, borrower["id"], channel, text=text, message_id=message_id)
        else:
            _keep(conn, borrower, channel, text, message_id=message_id)
    return _close(conn, event_id, "PROCESSED", lender_id=borrowers[0]["lender_id"])


def _keep(conn, borrower: dict, channel: str, text: str | None, *, message_id: str | None, is_opt_out=False) -> None:
    lender_id = borrower["lender_id"]
    row = conn.execute(
        """INSERT INTO inbound_message (lender_id, borrower_id, channel, text, is_opt_out, received_at)
           VALUES (%s, %s, %s, %s, %s, %s) RETURNING id""",
        (lender_id, borrower["id"], channel, text, is_opt_out, classification.effective_now(conn, lender_id)),
    ).fetchone()
    # The case of the last message to this borrower. The reply most probably answers that one.
    case = conn.execute(
        """SELECT c.id, c.version FROM contact_attempt a JOIN collection_case c ON c.id = a.case_id
           WHERE a.borrower_id = %s AND a.channel = %s ORDER BY a.created_at DESC LIMIT 1""",
        (borrower["id"], channel)).fetchone() or {"id": None, "version": None}
    outbox.emit(
        conn, lender_id=lender_id, event_type="optout.received" if is_opt_out else "message.received",
        entity="inbound_message", entity_id=row["id"], case_id=case["id"], case_version=case["version"],
        payload={"channel": channel, **({"message_id": message_id} if message_id else {})})


def opt_out(conn, borrower_id: UUID, channel: str, *, text: str | None = None, message_id: str | None = None) -> None:
    """Stop this channel at once. With no channel left, the open cases go to FIELD (R08-BR6, R03-BR3)."""
    column = f"{channel.lower()}_opt_out_at"
    borrower = conn.execute("SELECT * FROM borrower WHERE id = %s FOR NO KEY UPDATE", (borrower_id,)).fetchone()
    if borrower[column] is not None:
        return
    lender_id = borrower["lender_id"]
    conn.execute(f"UPDATE borrower SET {column} = %s WHERE id = %s",
                 (classification.effective_now(conn, lender_id), borrower_id))
    _keep(conn, borrower, channel, text, message_id=message_id, is_opt_out=True)
    audit.record(
        conn, lender_id=lender_id, actor_id=outbox.SYSTEM_ACTOR_ID, actor_role="SYSTEM", action="OPT_OUT_RECEIVED",
        entity="borrower", entity_id=borrower_id, rule_ids=["R08-BR6"], payload={"channel": channel})
    for case in conn.execute(
            "SELECT id FROM collection_case WHERE borrower_id = %s AND status NOT IN ('PAID', 'CLOSED') ORDER BY id",
            (borrower_id,)).fetchall():
        routing.evaluate_track(conn, lender_id=lender_id, case_id=case["id"], bump_version=True)


def unsubscribe(conn, token: str) -> str:
    """O102: the link in every email. Return the name of the lender for the page."""
    borrower = messages_service.borrower_of_token(conn, token)
    if borrower is None:
        raise ApiError(404, "NOT_FOUND", "This link is not valid.")
    opt_out(conn, borrower["id"], "EMAIL")
    return conn.execute("SELECT name FROM lender WHERE id = %s", (borrower["lender_id"],)).fetchone()["name"]
