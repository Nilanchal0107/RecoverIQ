"""The payment gateway adapters: Razorpay test mode and the mock (R09-BR2, R10-BR4; Integration Specs §1, §2.1).

Both adapters have the same four calls: `create`, `cancel`, `fetch` and `name`. The rest of the code does not
know which one runs. `RAZORPAY_MODE` selects it. No log line here holds a key, a name or a phone number.
"""

import base64
import json
import logging
import secrets
from dataclasses import dataclass, replace
from datetime import UTC, datetime
from http.client import HTTPException
from urllib.error import HTTPError
from urllib.parse import quote, urlencode
from urllib.request import Request, urlopen

from ..core import config

logger = logging.getLogger(__name__)
TIMEOUT_SECONDS = 10  # Integration Specs §1


class GatewayDown(Exception):
    """The gateway failed, timed out or refused the call. The caller answers 503."""


class CannotCancel(Exception):
    """The gateway cancels a link only while its status is `created`."""


class _Refused(Exception):
    """A 4xx answer of Razorpay, with its description."""


@dataclass(frozen=True)
class GatewayPayment:
    id: str
    amount: int  # paise
    method: str | None


@dataclass(frozen=True)
class GatewayLink:
    id: str
    short_url: str
    status: str  # created, partially_paid, paid, cancelled, expired
    amount: int
    reference_id: str
    expire_by: datetime
    payments: tuple[GatewayPayment, ...] = ()


class RazorpayGateway:
    name = "razorpay"
    base_url = "https://api.razorpay.com"

    def create(self, *, reference_id: str, amount: int, expire_by: datetime, case_id) -> GatewayLink:
        body = {
            "amount": amount,
            "currency": "INR",
            "accept_partial": False,
            "reference_id": reference_id,
            "description": "Loan repayment",
            "notify": {"sms": False, "email": False},  # we send the link ourselves
            "expire_by": int(expire_by.timestamp()),
            "notes": {"case_id": str(case_id)},
        }
        for last_try in (False, True):
            try:
                return _razorpay_link(self._call("POST", "/v1/payment_links/", body))
            except GatewayDown:
                if last_try:
                    raise
            except _Refused as e:
                # A duplicate reference means that an earlier call worked, so use the link that it made.
                if "reference" in str(e).lower():
                    return self._find(reference_id)
                raise GatewayDown("Razorpay refused the link") from e
        raise AssertionError("unreachable")

    def _find(self, reference_id: str) -> GatewayLink:
        try:
            found = self._call("GET", "/v1/payment_links/?" + urlencode({"reference_id": reference_id}))
        except _Refused as e:
            raise GatewayDown("Razorpay refused the search") from e
        for link in found.get("payment_links") or []:
            if link.get("reference_id") == reference_id:
                return _razorpay_link(link)
        raise GatewayDown("Razorpay has no link for this reference")

    def cancel(self, link: dict) -> None:
        try:
            self._call("POST", f"/v1/payment_links/{quote(link['gateway_link_id'])}/cancel")
        except _Refused as e:
            raise CannotCancel from e

    def fetch(self, link: dict) -> GatewayLink:
        try:
            return _razorpay_link(self._call("GET", f"/v1/payment_links/{quote(link['gateway_link_id'])}"))
        except _Refused as e:
            raise GatewayDown("Razorpay refused the fetch") from e

    def _call(self, method: str, path: str, body: dict | None = None) -> dict:
        key = f"{config.RAZORPAY_KEY_ID}:{config.RAZORPAY_KEY_SECRET}".encode()
        request = Request(
            self.base_url + path,
            data=json.dumps(body).encode() if body is not None else None,
            headers={"Authorization": "Basic " + base64.b64encode(key).decode(), "Content-Type": "application/json"},
            method=method,
        )
        try:
            with urlopen(request, timeout=TIMEOUT_SECONDS) as response:
                return json.load(response)
        except HTTPError as e:
            logger.warning("Razorpay answered %s to %s", e.code, method)
            if e.code in (400, 409):
                raise _Refused(_description(e)) from e
            raise GatewayDown(f"Razorpay answered {e.code}") from e
        except (OSError, HTTPException, ValueError) as e:  # network error, timeout, or an answer that is not JSON
            logger.warning("Razorpay call failed: %s", type(e).__name__)
            raise GatewayDown("Razorpay is not reachable") from e


def _description(error: HTTPError) -> str:
    try:
        return str(json.load(error)["error"]["description"])
    except (OSError, ValueError, KeyError, TypeError):
        return ""


def _razorpay_link(raw: dict) -> GatewayLink:
    try:
        return GatewayLink(
            id=raw["id"],
            short_url=raw["short_url"],
            status=raw["status"],
            amount=int(raw["amount"]),
            reference_id=raw["reference_id"],
            expire_by=datetime.fromtimestamp(raw["expire_by"], UTC),
            payments=tuple(
                GatewayPayment(p["payment_id"], int(p["amount"]), p.get("method"))
                for p in raw.get("payments") or []
                if p.get("status", "captured") == "captured"
            ),
        )
    except (KeyError, TypeError, ValueError) as e:
        raise GatewayDown("Razorpay sent a link that we cannot read") from e


class MockGateway:
    """A stand-in for Razorpay, labelled "Simulated payment". No money moves.

    It keeps its links in memory. After a restart it makes a link again from our own row."""

    name = "mock"

    def __init__(self):
        self._links: dict[str, GatewayLink] = {}

    def create(self, *, reference_id: str, amount: int, expire_by: datetime, case_id) -> GatewayLink:
        link_id = f"plink_mock{secrets.token_hex(12)}"
        url = f"{config.PUBLIC_BASE_URL}/api/mock-pay/{link_id}"
        link = GatewayLink(link_id, url, "created", amount, reference_id, expire_by)
        self._links[link_id] = link
        return link

    def cancel(self, link: dict) -> None:
        current = self.fetch(link)
        if current.status != "created":
            raise CannotCancel
        self._links[current.id] = replace(current, status="cancelled")

    def fetch(self, link: dict) -> GatewayLink:
        current = self._links.setdefault(
            link["gateway_link_id"],
            GatewayLink(
                link["gateway_link_id"], link["short_url"], "created", link["amount"], link["reference_id"],
                link["expire_by"],
            ),
        )
        if current.status == "created" and current.expire_by <= datetime.now(UTC):
            current = self._links[current.id] = replace(current, status="expired")
        return current

    def pay(self, link: dict) -> GatewayLink:
        """The borrower presses Pay on the simulated page."""
        current = self.fetch(link)
        if current.status != "created":
            raise CannotCancel
        payment = GatewayPayment(f"pay_mock{secrets.token_hex(12)}", current.amount, "upi")
        self._links[current.id] = paid = replace(current, status="paid", payments=(payment,))
        return paid


_mock = MockGateway()


def current() -> RazorpayGateway | MockGateway:
    return RazorpayGateway() if config.RAZORPAY_MODE == "live" else _mock


def settings_problem() -> str | None:
    """A message if the gateway settings are wrong, else None. The API checks it at start (Integration Specs §3)."""
    if config.RAZORPAY_MODE not in ("live", "mock"):
        return "RAZORPAY_MODE must be `live` or `mock`."
    if config.RAZORPAY_MODE == "live" and not (
        config.RAZORPAY_KEY_ID and config.RAZORPAY_KEY_SECRET and config.RAZORPAY_WEBHOOK_SECRET
    ):
        return "RAZORPAY_MODE=live needs RAZORPAY_KEY_ID, RAZORPAY_KEY_SECRET and RAZORPAY_WEBHOOK_SECRET."
    return None
