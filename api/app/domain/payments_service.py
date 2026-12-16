"""Online payments: links (O7), the Razorpay webhook (O33), the poller and the pending list (O66).

A payment becomes CONFIRMED here only through the webhook or the poller (R10-BR1). Both use `_confirm`, so the
payment, the case, the promise, the stopped nudges, the receipt and the audit event are one transaction.

Lock order: borrower, then case, then link. The import and the nudges use the same order, so they cannot deadlock.
"""

import hashlib
import hmac
import json
import logging
import re
from datetime import UTC, datetime, timedelta
from uuid import UUID

from psycopg.types.json import Jsonb

from ..core import config
from ..core.db import connect
from ..core.errors import ApiError, field_error
from . import audit, case_state, classification, outbox, payment_gateway, receipts_service
from .auth import Principal
from .payment_gateway import CannotCancel, GatewayDown, GatewayLink
from .permissions import DEFAULT_RANKS
from .scope import case_scope_sql, load_scoped_case, managed_unit_ids

logger = logging.getLogger(__name__)
SYSTEM_ACTOR_ID = case_state.SYSTEM_ACTOR_ID
MIN_AMOUNT = 100  # ₹1 in paise (R09-BR2)
VALID_FOR = {"QR": timedelta(hours=24), "NUDGE": timedelta(days=7), "MANAGER": timedelta(days=7)}  # R09-BR2
POLL_EXTRA = timedelta(days=1)  # R10-BR4
REUSE_MARGIN = timedelta(hours=24)  # a reminder uses a link again only if it stays valid this long
MAX_TRIES = 4
POLLER_LOCK = 1800018  # the advisory lock: only one API process polls at a time
_REFERENCE = re.compile(r"([0-9a-f]{32})-\d+")


# --- Links (O7, R09-BR2) ----------------------------------------------------------------------------


def create_link(conn, p: Principal, *, case_id: UUID, amount: int | None, purpose: str) -> dict:
    """O7. An agent makes QR links for their own cases. A manager makes links for the cases in their scope."""
    if p.role == "AGENT":
        check_own_case(conn, p, case_id)
        if purpose != "QR":
            raise field_error("purpose", "INVALID", "An agent can make only a QR link.")
    else:
        load_scoped_case(conn, p, case_id)
    link = make_link(
        conn, lender_id=p.lender_id, case_id=case_id, amount=amount, purpose=purpose, actor_id=p.user_id,
        actor_role=p.role,
    )
    return {**{k: link[k] for k in ("id", "short_url", "amount", "expire_by", "status")}, "label": label()}


def label() -> str:
    """The honest label of every link and receipt: no real money moves in the prototype (Integration Specs §1)."""
    if config.RAZORPAY_MODE == "mock":
        return "Simulated payment"
    return "Test mode" if config.RAZORPAY_KEY_ID.startswith("rzp_test_") else ""


def check_own_case(conn, p: Principal, case_id: UUID) -> None:
    case = conn.execute(
        """SELECT c.lender_id, EXISTS (SELECT 1 FROM allocation a WHERE a.case_id = c.id AND a.agent_id = %s
                                         AND a.state = 'ACTIVE') AS own
           FROM collection_case c WHERE c.id = %s""",
        (p.user_id, case_id),
    ).fetchone()
    if case is None:
        raise ApiError(404, "NOT_FOUND", "No such case.")
    if case["lender_id"] != p.lender_id or not case["own"]:
        raise ApiError(403, "FORBIDDEN", "You do not have access to this case.")


def lock_case(conn, lender_id: UUID, case_id: UUID) -> dict:
    """Lock the borrower, then the case."""
    conn.execute(
        """SELECT 1 FROM borrower WHERE lender_id = %s
             AND id = (SELECT borrower_id FROM collection_case WHERE id = %s) FOR NO KEY UPDATE""",
        (lender_id, case_id),
    )
    return conn.execute(
        "SELECT * FROM collection_case WHERE id = %s AND lender_id = %s FOR UPDATE", (case_id, lender_id)
    ).fetchone()


def _active_link(conn, case_id: UUID) -> dict | None:
    return conn.execute(
        "SELECT * FROM payment_link WHERE case_id = %s AND status = 'CREATED' FOR UPDATE", (case_id,)
    ).fetchone()


def _check_request(case: dict, amount: int) -> None:
    if case["status"] in case_state.TERMINAL_STATUSES:
        raise ApiError(422, "STATUS_LOCKED", f"The case is {case['status']}.", rule_ids=["R21-BR5"])
    if not MIN_AMOUNT <= amount <= case["overdue_amount"]:
        raise ApiError(
            422, "OUT_OF_RANGE", "The amount must be at least ₹1 and not more than the overdue amount.",
            rule_ids=["R09-BR2"],
        )


def reusable_link(conn, case: dict) -> dict | None:
    """The active link of the case, if a reminder can send it: for the full amount, and valid for long enough."""
    return conn.execute(
        """SELECT * FROM payment_link WHERE case_id = %s AND status = 'CREATED' AND amount = %s AND expire_by > %s""",
        (case["id"], case["overdue_amount"], datetime.now(UTC) + REUSE_MARGIN),
    ).fetchone()


def make_link(
    conn, *, lender_id: UUID, case_id: UUID, amount: int | None, purpose: str, actor_id: UUID, actor_role: str
) -> dict:
    """Cancel the active link of the case, then make a new one. It commits, so call it before other writes.

    # shortcut: the case stays locked while the gateway answers (at most 10 s for each call). A webhook for the
    # same case can wait longer than 5 s; then Razorpay sends it again. Move the calls out of the lock if it bites.
    """
    gateway = payment_gateway.current()
    if gateway.name == "mock":
        demo = conn.execute("SELECT demo_mode FROM lender WHERE id = %s", (lender_id,)).fetchone()["demo_mode"]
        if not demo:  # a simulated payment must never settle a real loan
            raise _unavailable()
    for _ in range(MAX_TRIES):
        case = lock_case(conn, lender_id, case_id)
        wanted = case["overdue_amount"] if amount is None else amount
        _check_request(case, wanted)
        old = _active_link(conn, case_id)
        if old is not None:
            _retire(conn, gateway, old, actor_id=actor_id, actor_role=actor_role)
            conn.commit()  # the gateway has cancelled it, or its payment is posted: keep that, then check again
            continue
        link = _create_at_gateway(
            conn, gateway, case=case, amount=wanted, purpose=purpose, actor_id=actor_id, actor_role=actor_role
        )
        conn.commit()
        if link is not None:
            return link
    raise _unavailable()


def _unavailable() -> ApiError:
    return ApiError(503, "PROVIDER_UNAVAILABLE", "The payment service is not available. Try again.")


def _create_at_gateway(conn, gateway, *, case: dict, amount: int, purpose: str, actor_id, actor_role) -> dict | None:
    """Make one link and store it. None: the gateway had an older link for this reference, so try again."""
    attempt = conn.execute(
        "SELECT coalesce(max(attempt_no), 0) + 1 AS n FROM payment_link WHERE case_id = %s", (case["id"],)
    ).fetchone()["n"]
    reference = f"{case['id'].hex}-{attempt}"
    try:
        remote = gateway.create(
            reference_id=reference, amount=amount, expire_by=datetime.now(UTC) + VALID_FOR[purpose],
            case_id=case["id"],
        )
    except GatewayDown:
        raise _unavailable() from None
    agent = conn.execute(
        "SELECT agent_id FROM allocation WHERE case_id = %s AND state = 'ACTIVE'", (case["id"],)
    ).fetchone()
    link = conn.execute(
        """
        INSERT INTO payment_link (lender_id, case_id, reference_id, attempt_no, gateway_link_id, amount, short_url,
                                  purpose, expire_by, poll_until, created_by, credited_agent_id)
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s) RETURNING *
        """,
        (
            case["lender_id"], case["id"], reference, attempt, remote.id, remote.amount, remote.short_url, purpose,
            remote.expire_by, remote.expire_by + POLL_EXTRA, None if purpose == "NUDGE" else actor_id,
            agent and agent["agent_id"],
        ),
    ).fetchone()
    _record_link(conn, link, "created", actor_id=actor_id, actor_role=actor_role)
    # After a crash, the gateway can return the link of the earlier call. Use it only if it is what we asked for.
    return link if (remote.status, remote.amount) == ("created", amount) else None


def _record_link(conn, link: dict, what: str, *, actor_id=SYSTEM_ACTOR_ID, actor_role="SYSTEM") -> None:
    """The audit event and the outbox event of a link: created, cancelled or expired."""
    case = conn.execute("SELECT version, branch_id FROM collection_case WHERE id = %s", (link["case_id"],)).fetchone()
    facts = {"reference_id": link["reference_id"], "amount": link["amount"], "purpose": link["purpose"]}
    seq = audit.record(
        conn, lender_id=link["lender_id"], actor_id=actor_id, actor_role=actor_role,
        action=f"PAYMENT_LINK_{what.upper()}", entity="payment_link", entity_id=link["id"],
        org_unit_id=case["branch_id"], payload={"case_id": link["case_id"], **facts},
    )
    outbox.emit(
        conn, lender_id=link["lender_id"], event_type=f"payment_link.{what}", entity="payment_link",
        entity_id=link["id"], case_id=link["case_id"], case_version=case["version"], actor_id=actor_id,
        actor_role=actor_role, audit_seq=seq, payload=facts,
    )


def _close_link(conn, link: dict, status: str, **actor) -> None:
    """CREATED → CANCELLED or EXPIRED. Every other status stays as it is: PAID is final (R10-BR3)."""
    closed = conn.execute(
        "UPDATE payment_link SET status = %s WHERE id = %s AND status = 'CREATED' RETURNING *", (status, link["id"])
    ).fetchone()
    if closed is not None:
        _record_link(conn, closed, status.lower(), **actor)


def _retire(conn, gateway, link: dict, **actor) -> None:
    """Cancel the active link. If the borrower paid it in the meantime, post that payment (R09-BR2)."""
    try:
        gateway.cancel(link)
    except GatewayDown:
        raise _unavailable() from None
    except CannotCancel:
        try:
            remote = gateway.fetch(link)
        except GatewayDown:
            raise _unavailable() from None
        _apply_remote(conn, link, remote)
        still = conn.execute("SELECT status FROM payment_link WHERE id = %s", (link["id"],)).fetchone()
        if still["status"] == "CREATED":
            raise _unavailable() from None
    else:
        _close_link(conn, link, "CANCELLED", **actor)


# --- Confirmation (R10-BR1) -------------------------------------------------------------------------


def _confirm(
    conn, link: dict, *, gateway_payment_id: str, amount: int, method: str | None, source: str
) -> dict | None:
    """Post one gateway payment and everything that follows from it. None: it was posted before (R10-BR3)."""
    case = lock_case(conn, link["lender_id"], link["case_id"])
    if conn.execute("SELECT 1 FROM payment WHERE gateway_payment_id = %s", (gateway_payment_id,)).fetchone():
        return None
    # The gateway took the money, so a cancelled or expired link also becomes PAID (State Machines §2).
    conn.execute("UPDATE payment_link SET status = 'PAID' WHERE id = %s", (link["id"],))
    payment = case_state.apply_confirmed_payment(
        conn, lender_id=link["lender_id"], case_id=link["case_id"], amount=amount, source=source,
        gateway_payment_id=gateway_payment_id, credited_agent_id=link["credited_agent_id"],
        payment_link_id=link["id"],
    )["payment"]
    receipts_service.issue(conn, payment=payment, case_before=case, kind="FINAL", method=method, label=label())
    return payment


def _apply_remote(conn, link: dict, remote: GatewayLink) -> None:
    """Bring our link to the state of the gateway (the poller, R10-BR4)."""
    if remote.payments:
        for pay in remote.payments:
            _confirm(
                conn, link, gateway_payment_id=pay.id, amount=pay.amount, method=pay.method, source="POLL"
            )
    elif remote.status == "cancelled":
        _close_link(conn, link, "CANCELLED")
    elif remote.status == "expired" or (remote.status == "created" and link["expire_by"] <= datetime.now(UTC)):
        _close_link(conn, link, "EXPIRED")


# --- Webhook (O33, R10-BR2, BR3) --------------------------------------------------------------------


def sign(raw: bytes, secret: str) -> str:
    return hmac.new(secret.encode(), raw, hashlib.sha256).hexdigest()


def _signature_ok(raw: bytes, signature: str | None) -> bool:
    """Also accept the previous secret: Razorpay sends old events again with the old secret."""
    given = (signature or "").encode()
    secrets_ = [s for s in (config.RAZORPAY_WEBHOOK_SECRET, config.RAZORPAY_WEBHOOK_SECRET_PREVIOUS) if s]
    return any([hmac.compare_digest(sign(raw, s).encode(), given) for s in secrets_])


def receive_webhook(conn, *, raw: bytes, signature: str | None, event_id: str | None) -> dict:
    """O33: check the signature on the raw bytes, store the event once, and apply it in the same transaction."""
    if not _signature_ok(raw, signature):
        logger.warning("Razorpay webhook refused: bad signature")
        raise ApiError(400, "BAD_SIGNATURE", "The signature is not valid.")
    try:
        body = json.loads(raw)
        event_type = body["event"]
        link, payment = (_entity(body, name) for name in ("payment_link", "payment"))
        if event_type.startswith("payment_link.") and not link["id"]:
            raise ValueError
    except (ValueError, KeyError, TypeError, AttributeError):
        raise ApiError(400, "VALIDATION_FAILED", "The event is not valid.") from None
    # Keep only the fields that we use. The event of Razorpay also holds the phone and email of the payer.
    kept = {
        "link": {k: link.get(k) for k in ("id", "reference_id", "status", "amount", "amount_paid")},
        "payment": {k: payment.get(k) for k in ("id", "amount", "status", "method")},
    }
    case = _case_of_reference(conn, link.get("reference_id"))
    if case is not None:
        # Lock first: the insert below takes a lock on the case, and the borrower must come before the case.
        lock_case(conn, case["lender_id"], case["id"])
    event = conn.execute(
        """
        INSERT INTO inbound_webhook_event
            (provider, dedupe_key, event_type, state, lender_id, case_id, gateway_link_id, gateway_payment_id, payload)
        VALUES ('RAZORPAY', %s, %s, 'RECEIVED', %s, %s, %s, %s, %s)
        ON CONFLICT (provider, dedupe_key) DO NOTHING RETURNING *
        """,
        (
            event_id or "sha256:" + hashlib.sha256(raw).hexdigest(), event_type, case and case["lender_id"],
            case and case["id"], link.get("id"), payment.get("id"), Jsonb(kept),
        ),
    ).fetchone()
    if event is None:
        return {"result": "DUPLICATE"}
    return {"result": _apply_event(conn, event)}


def _entity(body: dict, name: str) -> dict:
    return ((body.get("payload") or {}).get(name) or {}).get("entity") or {}


def _case_of_reference(conn, reference: str | None) -> dict | None:
    """The `reference_id` starts with the case ID, so it gives the case also when the link row is missing."""
    match = _REFERENCE.fullmatch(reference or "")
    if match is None:
        return None
    return conn.execute(
        "SELECT id, lender_id FROM collection_case WHERE id = %s", (UUID(match.group(1)),)
    ).fetchone()


def _apply_event(conn, event: dict) -> str:
    """Apply one stored event. Return its new state: PROCESSED, or UNMATCHED if we do not have its link yet."""
    state, link, kind = "PROCESSED", None, event["event_type"]
    if kind.startswith("payment_link."):
        link = conn.execute(
            "SELECT * FROM payment_link WHERE gateway_link_id = %s", (event["gateway_link_id"],)
        ).fetchone()
        if link is None:
            state = "UNMATCHED"
        elif kind in ("payment_link.paid", "payment_link.partially_paid"):
            pay = event["payload"]["payment"]
            if pay["id"] and pay["amount"]:  # without them, the link stays CREATED and the poller posts the payment
                _confirm(
                    conn, link, gateway_payment_id=pay["id"], amount=pay["amount"], method=pay["method"],
                    source="WEBHOOK",
                )
        elif kind in ("payment_link.expired", "payment_link.cancelled"):
            lock_case(conn, link["lender_id"], link["case_id"])
            _close_link(conn, link, kind.removeprefix("payment_link.").upper())
    conn.execute(
        """UPDATE inbound_webhook_event
           SET state = %s, lender_id = coalesce(%s, lender_id), case_id = coalesce(%s, case_id) WHERE id = %s""",
        (state, link and link["lender_id"], link and link["case_id"], event["id"]),
    )
    if state == "UNMATCHED" and event["state"] == "RECEIVED" and event["lender_id"]:
        outbox.emit(
            conn, lender_id=event["lender_id"], event_type="webhook.unmatched", entity="inbound_webhook_event",
            entity_id=event["id"],
            payload={"gateway_link_id": event["gateway_link_id"], "gateway_payment_id": event["gateway_payment_id"]},
        )
    return state


# --- Poller (R10-BR4) -------------------------------------------------------------------------------


def poll() -> None:
    """One cycle of the 5-minute job, on its own connection."""
    with connect() as conn:
        poll_once(conn)


def poll_once(conn) -> None:
    """Match the UNMATCHED events that have a link now, then ask the gateway about each active link.

    Each event and each link is one transaction, so one failure does not stop the others."""
    if not conn.execute("SELECT pg_try_advisory_lock(%s) AS ok", (POLLER_LOCK,)).fetchone()["ok"]:
        return
    try:
        events = conn.execute(
            """SELECT e.id FROM inbound_webhook_event e JOIN payment_link l ON l.gateway_link_id = e.gateway_link_id
               WHERE e.provider = 'RAZORPAY' AND e.state = 'UNMATCHED' ORDER BY e.created_at"""
        ).fetchall()
        links = conn.execute(
            "SELECT * FROM payment_link WHERE status = 'CREATED' AND poll_until > now() ORDER BY lender_id, created_at"
        ).fetchall()
        conn.commit()
        for event in events:
            _one(conn, _match_event, event["id"])
        for link in links:
            _one(conn, _poll_link, link)
    finally:
        conn.execute("SELECT pg_advisory_unlock(%s)", (POLLER_LOCK,))
        conn.commit()


def _one(conn, work, item) -> None:
    try:
        work(conn, item)
        conn.commit()
    except Exception as e:  # the log gets the type only: the text of a database error can hold personal data
        conn.rollback()
        logger.error("Payment poller: %s failed with %s", work.__name__, type(e).__name__)


def _match_event(conn, event_id: UUID) -> None:
    event = conn.execute(
        "SELECT * FROM inbound_webhook_event WHERE id = %s AND state = 'UNMATCHED' FOR UPDATE", (event_id,)
    ).fetchone()
    if event is not None:
        _apply_event(conn, event)


def _poll_link(conn, link: dict) -> None:
    remote = payment_gateway.current().fetch(link)  # no lock is held during this call
    lock_case(conn, link["lender_id"], link["case_id"])
    _apply_remote(conn, link, remote)


# --- Simulated payment page (O105, O106) --------------------------------------------------------------


def mock_link(conn, gateway_link_id: str) -> tuple[dict, str]:
    """The link and the lender name for the simulated page. 404 if the mock is not in use."""
    row = None
    if config.RAZORPAY_MODE == "mock":
        row = conn.execute(
            """SELECT l.*, r.name AS lender_name FROM payment_link l JOIN lender r ON r.id = l.lender_id
               WHERE l.gateway_link_id = %s AND r.demo_mode""",
            (gateway_link_id,),
        ).fetchone()
    if row is None:
        raise ApiError(404, "NOT_FOUND", "No such payment link.")
    if row["status"] == "CREATED" and row["expire_by"] <= datetime.now(UTC):
        row["status"] = "EXPIRED"
    return row, row["lender_name"]


def mock_pay(conn, gateway_link_id: str) -> dict:
    """The Pay button: make the event that Razorpay sends, sign it, and send it through the webhook code (O33)."""
    link, _ = mock_link(conn, gateway_link_id)
    try:
        paid = payment_gateway.current().pay(link) if link["status"] == "CREATED" else None
    except CannotCancel:
        paid = None
    if paid is None:
        raise ApiError(409, "ALREADY_DONE", "This payment link is not active.")
    (payment,) = paid.payments
    raw = json.dumps(
        {
            "event": "payment_link.paid",
            "payload": {
                "payment_link": {"entity": {
                    "id": paid.id, "reference_id": paid.reference_id, "status": "paid", "amount": paid.amount,
                    "amount_paid": payment.amount,
                }},
                "payment": {"entity": {
                    "id": payment.id, "amount": payment.amount, "status": "captured", "method": payment.method,
                }},
            },
        }
    ).encode()
    receive_webhook(
        conn, raw=raw, signature=sign(raw, config.RAZORPAY_WEBHOOK_SECRET), event_id=f"evt_{payment.id}"
    )
    return conn.execute(
        """SELECT r.public_token FROM receipt r JOIN payment p ON p.id = r.payment_id
           WHERE p.gateway_payment_id = %s""",
        (payment.id,),
    ).fetchone()


# --- Pending list (O66, R10-BR6) ----------------------------------------------------------------------


def pending(conn, p: Principal, *, branch_id: UUID | None) -> dict:
    """Unpaid links, cash without a deposit, and unmatched events, oldest first. The Executive sees totals only."""
    scope_sql, params = case_scope_sql(conn, p)
    if branch_id is not None:
        if branch_id not in managed_unit_ids(conn, p):
            raise ApiError(403, "FORBIDDEN", "You do not have access to this branch.")
        scope_sql += " AND c.branch_id = %(branch)s"
    now = classification.effective_now(conn, p.lender_id)
    params = {**params, "lender": p.lender_id, "branch": branch_id, "now": now}
    links = conn.execute(
        f"""
        SELECT l.id, l.case_id, b.name AS borrower_name, l.amount, l.purpose, l.expire_by, l.created_at AS since,
               u.name AS agent_name
        FROM payment_link l
        JOIN collection_case c ON c.id = l.case_id JOIN borrower b ON b.id = c.borrower_id
        LEFT JOIN app_user u ON u.id = l.credited_agent_id
        WHERE l.lender_id = %(lender)s AND l.status = 'CREATED' AND {scope_sql}
        ORDER BY l.created_at, l.id
        """,
        params,
    ).fetchall()
    cash = conn.execute(
        f"""
        SELECT y.id, y.case_id, b.name AS borrower_name, y.amount, y.deposit_due_at,
               coalesce(y.deposit_due_at < %(now)s, false) AS overdue,
               coalesce(y.collected_at, y.created_at) AS since, u.name AS agent_name
        FROM payment y
        JOIN collection_case c ON c.id = y.case_id JOIN borrower b ON b.id = c.borrower_id
        LEFT JOIN app_user u ON u.id = y.credited_agent_id
        WHERE y.lender_id = %(lender)s AND y.source = 'CASH' AND y.state = 'PROVISIONAL'
          AND y.deleted_at IS NULL AND {scope_sql}
        ORDER BY overdue DESC, since, y.id
        """,
        params,
    ).fetchall()
    unmatched = conn.execute(
        f"""
        SELECT e.id, e.case_id, e.event_type, e.gateway_link_id, e.gateway_payment_id, e.created_at AS since
        FROM inbound_webhook_event e JOIN collection_case c ON c.id = e.case_id
        WHERE e.lender_id = %(lender)s AND e.state = 'UNMATCHED' AND {scope_sql}
        ORDER BY e.created_at, e.id
        """,
        params,
    ).fetchall()
    # The L2 manager refunds this money in the lender's books. v1 has no refund status (R21-BR5, R10-BR7).
    too_much = conn.execute(
        f"""
        SELECT y.id, y.case_id, b.name AS borrower_name, y.amount, y.excess_amount, y.source,
               y.confirmed_at AS since, u.name AS agent_name
        FROM payment y
        JOIN collection_case c ON c.id = y.case_id JOIN borrower b ON b.id = c.borrower_id
        LEFT JOIN app_user u ON u.id = y.credited_agent_id
        WHERE y.lender_id = %(lender)s AND y.excess_amount > 0 AND y.deleted_at IS NULL AND {scope_sql}
        ORDER BY y.confirmed_at DESC, y.id
        """,
        params,
    ).fetchall()
    if p.rank == DEFAULT_RANKS["EXEC"]:
        return {
            "totals": {
                "links_unpaid": {"count": len(links), "amount": sum(x["amount"] for x in links)},
                "cash_awaiting_deposit": {"count": len(cash), "amount": sum(x["amount"] for x in cash)},
                "unmatched_webhook_events": {"count": len(unmatched)},
                "paid_too_much": {"count": len(too_much), "amount": sum(x["excess_amount"] for x in too_much)},
            }
        }
    return {"links_unpaid": links, "cash_awaiting_deposit": cash, "unmatched_webhook_events": unmatched,
            "paid_too_much": too_much}
