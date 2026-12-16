"""The message channels: SMS Gateway for Android, WhatsApp Cloud API, and email by Brevo or Resend
(Integration Specs §1, §2.2 to §2.4; R08-BR1, BR8).

An adapter only sends. The Compliance Guard decides before it. A real message goes only to the team allow-list:
`is_live` is the first lock, and `send` checks the list again as the second lock. Each message carries our own
attempt ID, so a status that comes after a timeout still finds its attempt. No log line here holds a text, a name,
a phone number, an email address or a key.
"""

import base64
import json
import logging
import time
from dataclasses import dataclass
from http.client import HTTPException
from urllib.error import HTTPError, URLError
from urllib.parse import quote
from urllib.request import Request, urlopen

from ..core import config

logger = logging.getLogger(__name__)
TIMEOUT_SECONDS = 10  # Integration Specs §1
WHATSAPP_URL = "https://graph.facebook.com/v23.0"


class SendFailed(Exception):
    """The provider refused the message or is not reachable. The next channel can take it."""


class SendUnknown(Exception):
    """The call timed out, so the message can be on its way (R08-BR1)."""


@dataclass(frozen=True)
class Message:
    ref: str  # our attempt ID
    to: str
    text: str
    subject: str | None = None  # email
    html: str | None = None  # email
    template: str | None = None  # WhatsApp
    language: str | None = None  # WhatsApp
    values: tuple[str, ...] = ()  # WhatsApp


def on_allow_list(channel: str, address: str) -> bool:
    if channel == "EMAIL":
        return address.strip().lower() in config.DEMO_ALLOW_LIST_EMAILS
    return address in config.DEMO_ALLOW_LIST_PHONES


def is_live(channel: str, address: str | None) -> bool:
    """A real message needs the live mode and an address on the allow-list. All others are SIMULATED (R08-BR8)."""
    mode = {"SMS": config.SMS_MODE, "EMAIL": config.EMAIL_MODE, "WHATSAPP": config.WHATSAPP_MODE}[channel]
    return mode == "live" and address is not None and on_allow_list(channel, address)


def send(channel: str, message: Message) -> str | None:
    """Send one message one time. Return the provider's ID for it, if the answer has one."""
    if not on_allow_list(channel, message.to):
        raise SendFailed("The address is not on the allow-list")
    call = {"SMS": _sms, "WHATSAPP": _whatsapp, "EMAIL": _resend if config.EMAIL_PROVIDER == "resend" else _brevo}[channel]
    return call(message)


def _sms(m: Message) -> str | None:
    key = base64.b64encode(f"{config.SMSGATE_USERNAME}:{config.SMSGATE_PASSWORD}".encode()).decode()
    body = {"id": m.ref, "textMessage": {"text": m.text}, "phoneNumbers": [m.to]}
    return _post("SMS", f"{config.SMSGATE_BASE_URL}/message", body, m.ref, Authorization=f"Basic {key}").get("id")


def _whatsapp(m: Message) -> str | None:
    body = {
        "messaging_product": "whatsapp", "to": m.to.lstrip("+"), "type": "template", "biz_opaque_callback_data": m.ref,
        "template": {
            "name": m.template, "language": {"code": m.language},
            "components": [{"type": "body", "parameters": [{"type": "text", "text": v} for v in m.values]}],
        },
    }
    url = f"{WHATSAPP_URL}/{quote(config.WHATSAPP_PHONE_NUMBER_ID)}/messages"
    answer = _post("WHATSAPP", url, body, m.ref, Authorization=f"Bearer {config.WHATSAPP_ACCESS_TOKEN}")
    sent = answer.get("messages") or [{}]
    return sent[0].get("id")


def _brevo(m: Message) -> str | None:
    body = {"sender": {"email": config.BREVO_SENDER_EMAIL}, "to": [{"email": m.to}], "subject": m.subject,
            "htmlContent": m.html, "textContent": m.text, "tags": [m.ref]}
    url = "https://api.brevo.com/v3/smtp/email"
    return _post("EMAIL", url, body, m.ref, **{"api-key": config.BREVO_API_KEY}).get("messageId")


def _resend(m: Message) -> str | None:
    body = {"from": config.BREVO_SENDER_EMAIL, "to": [m.to], "subject": m.subject, "html": m.html, "text": m.text}
    return _post("EMAIL", "https://api.resend.com/emails", body, m.ref,
                 Authorization=f"Bearer {config.RESEND_API_KEY}").get("id")


def _post(channel: str, url: str, body: dict, ref: str, **headers: str) -> dict:
    """One POST, with no second try: a second call could send the message two times (Integration Specs §1)."""
    request = Request(url, data=json.dumps(body).encode(), method="POST", headers={
        "Content-Type": "application/json", "Accept": "application/json", "User-Agent": "nudge-sender/1.0", **headers})
    started, result = time.monotonic(), "ok"
    try:
        with urlopen(request, timeout=TIMEOUT_SECONDS) as response:
            raw = response.read()
    except HTTPError as e:
        result = str(e.code)
        raise SendFailed(f"The provider answered {e.code}") from None
    except (OSError, HTTPException) as e:
        cause = e.reason if isinstance(e, URLError) else e
        result = type(cause).__name__
        if isinstance(cause, TimeoutError):
            raise SendUnknown from None
        raise SendFailed("The provider is not reachable") from None
    finally:
        logger.info("%s send %s: %s in %d ms", channel, ref, result, (time.monotonic() - started) * 1000)
    try:
        answer = json.loads(raw)
    except ValueError:
        answer = None
    return answer if isinstance(answer, dict) else {}  # the provider took it, but we cannot read its ID


def settings_problem() -> str | None:
    """A message if the channel settings are wrong, else None. The API checks it at start (Integration Specs §3)."""
    email = ("RESEND_API_KEY", "BREVO_SENDER_EMAIL") if config.EMAIL_PROVIDER == "resend" else (
        "BREVO_API_KEY", "BREVO_SENDER_EMAIL", "BREVO_WEBHOOK_TOKEN")
    if config.EMAIL_PROVIDER not in ("brevo", "resend"):
        return "EMAIL_PROVIDER must be `brevo` or `resend`."
    for mode, needs in {
        "SMS_MODE": ("SMSGATE_USERNAME", "SMSGATE_PASSWORD", "SMSGATE_WEBHOOK_SECRET"),
        "WHATSAPP_MODE": ("WHATSAPP_PHONE_NUMBER_ID", "WHATSAPP_ACCESS_TOKEN", "WHATSAPP_APP_SECRET",
                          "WHATSAPP_VERIFY_TOKEN"),
        "EMAIL_MODE": email,
    }.items():
        value = getattr(config, mode)
        if value not in ("live", "mock"):
            return f"{mode} must be `live` or `mock`."
        missing = [name for name in needs if not getattr(config, name)]
        if value == "live" and missing:
            return f"{mode}=live needs {', '.join(missing)}."
    return None
