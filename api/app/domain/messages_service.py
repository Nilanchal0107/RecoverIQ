"""The message templates, the decision for each message, the manual nudge (O6) and the demo inbox (O91).

Every borrower message goes through `record_message`, so the Guard checks each one and the audit chain holds each
decision (R15-BR1, BR5). It only decides and stores: a message to the team allow-list becomes SCHEDULED, and
`delivery_service` sends it. All other messages become SIMULATED and show in W18 (R08-BR8).
"""

import hashlib
import hmac
import re
from datetime import datetime, time, timedelta
from uuid import UUID

from ..core import config
from ..core.errors import ApiError
from . import audit, channels, classification, guard, outbox, pii, rules_service, scoring, settings_service
from .auth import Principal
from .classification import IST
from .scope import case_scope_sql, load_scoped_case

CHANNELS = ("WHATSAPP", "SMS", "EMAIL")  # R08-BR1: WhatsApp first when allowed, then SMS, then email

# The approved English texts (R08-BR5, Decision Log). Hindi and Marathi wait for OQ-12, so those borrowers get English.
# The `_part` fields are empty when their amount is 0, so the amounts in a message always add up (CR-16).
_FOOTER = "Questions or a complaint? Grievance Officer, {gro_name}, {gro_phone}. — {lender}"
_OVERDUE_NOTICE_EN = (  # decided 2026-12-16
    "Dear {first_name}, ₹{overdue} is overdue on your loan ending {last4}: principal ₹{principal}, "
    "interest ₹{interest}{penal_reason_part}{paid_part}. Pay securely here: {link}. " + _FOOTER
)
_PTP_DUE_EN = (  # decided 2026-12-16
    "Dear {first_name}, you agreed to pay ₹{promised} by {due_date} for your loan ending {last4}. "
    "Pay securely here: {link}. " + _FOOTER
)
_REMINDER_EN = (
    "Dear {first_name}, ₹{overdue} is overdue on your loan ending {last4} "
    "(principal ₹{principal}, interest ₹{interest}{penal_part}). Pay securely here: {link}. "
    "Questions or a complaint? Grievance Officer, {gro_name}, {gro_phone}. — {lender}"
)


# The pre-visit agent notice, SMS and email only (R04-BR9, CR-03, CR-20; wording decided 2026-12-14).
_AGENT_ASSIGNED_EN = (
    "Dear {first_name}, about your loan ending {last4}: our recovery agent {agent_name} of {agency_name}, "
    "{agency_address}, may contact or visit you from {visitable_from}. Agent ID {agent_id_card}. "
    "Questions or a complaint? Grievance Officer, {gro_name}, {gro_phone}. — {lender}"
)

# The payment receipt message, SMS and email only (R09-BR5, CR-05; wording decided 2026-12-16).
_PAYMENT_RECEIVED_EN = (
    "Dear {first_name}, we received ₹{amount} for your loan ending {last4} on {date}. "
    "Your receipt: {receipt_link}. "
    "Questions or a complaint? Grievance Officer, {gro_name}, {gro_phone}. — {lender}"
)
# The message for a PROVISIONAL cash receipt, SMS and email only (R09-BR5, CR-05; wording decided 2026-12-16).
_CASH_RECEIVED_EN = (
    "Dear {first_name}, our agent collected ₹{amount} in cash for your loan ending {last4} on {date}. "
    "Provisional receipt: {receipt_link}. Final receipt follows when the lender confirms the deposit. "
    "Questions or a complaint? Grievance Officer, {gro_name}, {gro_phone}. — {lender}"
)
_TEMPLATES = [
    (key, c, body)
    for key, body in (("OVERDUE_NOTICE", _OVERDUE_NOTICE_EN), ("REMINDER", _REMINDER_EN), ("PTP_DUE", _PTP_DUE_EN))
    for c in CHANNELS
] + [
    (key, c, body)
    for key, body in (("AGENT_ASSIGNED", _AGENT_ASSIGNED_EN), ("PAYMENT_RECEIVED", _PAYMENT_RECEIVED_EN),
                      ("CASH_RECEIVED", _CASH_RECEIVED_EN))
    for c in ("SMS", "EMAIL")
]
# These messages need facts that only their own service has, so a manager cannot send them by hand.
_SENT_BY = {
    "AGENT_ASSIGNED": ("R04-BR9", "The agent notice is sent by confirming an allocation."),
    "PAYMENT_RECEIVED": ("R09-BR5", "The receipt is sent when the payment is confirmed."),
}


def ensure_templates(conn, *, lender_id: UUID) -> None:
    """Insert the lender's v1 templates if they are missing (E28)."""
    for key, channel, body in _TEMPLATES:
        sms = channel == "SMS"
        conn.execute(
            """
            INSERT INTO message_template
                (lender_id, key, channel, language, body, version, wa_category,
                 dlt_template_id, dlt_header, dlt_category)
            VALUES (%s, %s, %s, 'en', %s, 1, %s, %s, %s, %s)
            ON CONFLICT (lender_id, key, channel, language, version) DO NOTHING
            """,
            (
                lender_id,
                key,
                channel,
                body,
                "UTILITY" if channel == "WHATSAPP" else None,
                # The demo route is not DLT-registered, and the values say so (CR-11).
                "DEMO-NOT-REGISTERED" if sms else None,
                "DEMOIQ" if sms else None,
                "-S" if sms else None,
            ),
        )


def _template(conn, *, lender_id: UUID, key: str, channel: str, languages: list[str]) -> dict | None:
    """The active template in the borrower's language, else the lender's default, else English (CR-15)."""
    rows = {
        r["language"]: r
        for r in conn.execute(
            "SELECT * FROM message_template WHERE lender_id = %s AND key = %s AND channel = %s AND active",
            (lender_id, key, channel),
        )
    }
    return next((rows[lang] for lang in languages if lang in rows), None)


def system(lender_id: UUID) -> Principal:
    """The sender of the automatic messages."""
    return Principal(user_id=outbox.SYSTEM_ACTOR_ID, lender_id=lender_id, role="SYSTEM", org_unit_id=None, rank=None)


def values_of(body: str, text: str) -> tuple[str, ...] | None:
    """The values that a text has in the gaps of its template, in their sequence. WhatsApp wants the values, not the
    text. Gaps with nothing between them are one value. None: the text is not from this template."""
    parts = [re.escape(part) for part in re.split(r"(?:\{\w+\})+", body)]
    found = re.fullmatch("(.+?)".join(parts), text, re.DOTALL)
    return found and found.groups()


def _render(*, body: str, lender: dict, borrower: dict, loan: dict, case: dict, extra: dict) -> str:
    inr = scoring.format_inr
    penal = loan["penal_charges"]
    paid = loan["overdue_principal"] + loan["overdue_interest"] + penal - case["overdue_amount"]
    return body.format(
        **extra,
        first_name=borrower["name"].split()[0],
        overdue=inr(case["overdue_amount"]),
        last4=loan["loan_account_last4"],
        principal=inr(loan["overdue_principal"]),
        interest=inr(loan["overdue_interest"]),
        penal_part=f", penal charges ₹{inr(penal)}" if penal else "",
        penal_reason_part=f", penal charges ₹{inr(penal)} ({loan['penal_reason']})" if penal else "",
        paid_part=f", less ₹{inr(paid)} already paid" if paid > 0 else "",
        gro_name=lender["gro_name"],
        gro_phone=lender["gro_phone"],
        lender=lender["name"],
    )


def unsubscribe_token(borrower_id: UUID) -> str:
    """The signed token of the link in every email (O102, R08-BR6). It names one borrower, and it works only for email."""
    signature = hmac.new(config.JWT_SECRET.encode(), f"unsubscribe:EMAIL:{borrower_id}".encode(), hashlib.sha256)
    return f"{borrower_id.hex}.{signature.hexdigest()}"


def borrower_of_token(conn, token: str) -> dict | None:
    """The borrower of an unsubscribe link. None: the token is bad or forged."""
    try:
        borrower_id = UUID(hex=token.partition(".")[0])
    except ValueError:
        return None
    if not hmac.compare_digest(unsubscribe_token(borrower_id).encode(), token.encode()):
        return None
    return conn.execute("SELECT * FROM borrower WHERE id = %s", (borrower_id,)).fetchone()


def unsubscribe_line(borrower_id: UUID) -> str:
    return f"\nTo stop these emails, open this link: {config.PUBLIC_BASE_URL}/api/unsubscribe/{unsubscribe_token(borrower_id)}"


def send_nudge(conn, p: Principal, *, case_id: UUID, template_key: str, channel: str | None) -> dict:
    """Check, record and send one manual nudge (O6).

    A blocked attempt is committed before the 422, so it stays on record (API Contracts O6)."""
    attempt, blocks = record_message(conn, p, case_id=case_id, template_key=template_key, channel=channel)
    if blocks:
        conn.commit()
        raise ApiError(
            422, "RULE_BLOCKED", " ".join(message for _, message in blocks), rule_ids=attempt["rule_ids"],
            errors=[{"field": "contact_attempt_id", "code": "BLOCKED", "message": str(attempt["id"])}],
        )
    if attempt["status"] != "SCHEDULED":
        return attempt
    from . import delivery_service  # local: delivery_service records its fallbacks through this module

    last = delivery_service.deliver(conn, attempt["id"])
    if last["status"] not in ("SENT", "DELIVERED", "READ", "UNKNOWN", "SIMULATED"):
        raise ApiError(503, "PROVIDER_UNAVAILABLE", "The message did not go out: every allowed channel failed.")
    return {**{k: last[k] for k in _VIEW}, "warnings": attempt["warnings"]}


_VIEW = ("id", "case_id", "channel", "template_key", "language", "status", "guard_result", "rule_ids", "sent_at")


def _next_opening(now: datetime, start: str) -> datetime:
    """The next time when the contact window opens (R08-BR3)."""
    local = now.astimezone(IST)
    opening = datetime.combine(local.date(), time.fromisoformat(start), IST)
    return opening if local < opening else opening + timedelta(days=1)


def _step_blocks(case: dict, row: dict, promise: dict | None, now: datetime) -> list[tuple[str, str]]:
    """The stops that only an automatic step has (R08-BR6)."""
    if row["cadence_since"] and (case["track"], case["track_since"]) != ("DIGITAL", row["cadence_since"]):
        return [("R08-BR6", "The case left the DIGITAL track: the reminders stop.")]
    if row["promise_id"]:
        if promise is None or promise["id"] != row["promise_id"]:
            return [("R08-BR6", "The promise is not open now.")]
        if now.astimezone(IST).date() > promise["due_date"]:
            return [("R08-BR6", "The due date of the promise has passed.")]
        if case["pending_amount"] > 0:
            return [("R08-BR6", "Cash is waiting for its deposit: the promise message stops.")]
    return []


def _status(blocks: list, *, automatic: bool, live: bool) -> str:
    """The state of the attempt after the decision (State Machines, Nudge)."""
    rules = {rule for rule, _ in blocks}
    if not blocks:
        return "SCHEDULED" if live else "SIMULATED"
    if not automatic:
        return "BLOCKED"
    if rules & {"R08-BR6", "CR-07"}:
        return "CANCELLED"
    return "DEFERRED" if "CR-01" in rules else "BLOCKED"


def _tried(conn, attempt_id: UUID) -> list[str]:
    """The channels that this message already used."""
    return [r["channel"] for r in conn.execute(
        """WITH RECURSIVE chain AS (
               SELECT channel, fallback_of_id FROM contact_attempt WHERE id = %s
               UNION ALL SELECT a.channel, a.fallback_of_id FROM contact_attempt a JOIN chain c ON a.id = c.fallback_of_id)
           SELECT channel FROM chain""", (attempt_id,))]


def record_message(
    conn, p: Principal, *, case_id: UUID, template_key: str, channel: str | None, extra: dict | None = None,
    step: dict | None = None, waiting: dict | None = None, failed: dict | None = None,
) -> tuple[dict | None, list]:
    """Run the Guard, then store and audit the decision. Return the attempt and its blocks.

    `extra` fills the template's own placeholders, such as the agent of AGENT_ASSIGNED (R04-BR9).
    `step` is a new cadence step: `cadence_step`, and `cadence_since` or `promise_id`.
    `waiting` is a SCHEDULED or DEFERRED attempt: decide it again, because the stops count at send time (R08-BR6).
    `failed` is an attempt that failed: record the same message for the next channel. The result is None if no
    channel is left (R08-BR1).
    A message with a payment link makes the link if the case has none that fits, and commits it."""
    asked = channel
    case = load_scoped_case(conn, p, case_id)
    # One borrower at a time, so two loans cannot both take the last place under the cap.
    # Borrower first, then case: the order of the import, so the two cannot deadlock.
    borrower = conn.execute(
        "SELECT * FROM borrower WHERE id = %s AND lender_id = %s FOR NO KEY UPDATE",
        (case["borrower_id"], p.lender_id),
    ).fetchone()
    case = load_scoped_case(conn, p, case_id, for_update=True)
    if waiting:
        waiting = conn.execute("SELECT * FROM contact_attempt WHERE id = %s FOR UPDATE", (waiting["id"],)).fetchone()
        if waiting["status"] not in ("SCHEDULED", "DEFERRED"):
            return waiting, []
    source = waiting or failed or {}
    row = {k: (step or source).get(k) for k in ("cadence_step", "cadence_since", "promise_id")}
    automatic = row["cadence_step"] is not None
    if template_key in guard.UNCAPPED_KEYS:
        row["cadence_step"] = "EVENT"
    loan = conn.execute(
        "SELECT * FROM loan_account WHERE id = %s AND lender_id = %s", (case["loan_account_id"], p.lender_id)
    ).fetchone()
    lender = conn.execute("SELECT * FROM lender WHERE id = %s", (p.lender_id,)).fetchone()
    rules = rules_service.ensure_portfolio_rules(conn, lender_id=p.lender_id, portfolio_id=case["portfolio_id"])
    ensure_templates(conn, lender_id=p.lender_id)
    switches = settings_service.channel_switches(conn, p.lender_id)
    now = classification.effective_now(conn, p.lender_id)
    # The text stays the same on the next channel. Only an email has the unsubscribe line.
    text = source.get("rendered_text")
    text = text and text.removesuffix(unsubscribe_line(borrower["id"]))

    def blocks_of(name: str) -> list:
        return guard.channel_blocks(
            channel=name, switches=switches, borrower=borrower,
            has_address=borrower["phone_enc"] is not None if name != "EMAIL"
            else borrower["email_enc"] is not None and borrower["email_bounced_at"] is None,
        )

    languages = [borrower["preferred_language"], lender["default_language"], "en"]

    def template_for(name: str) -> dict | None:
        return _template(conn, lender_id=p.lender_id, key=template_key, channel=name, languages=languages)

    if channel is None:
        first = [waiting["channel"]] if waiting else []
        used = [c for c in _tried(conn, source["id"]) if c not in first] if source else []
        order = [c for c in dict.fromkeys([*first, *CHANNELS]) if c not in used]
        open_channels = [c for c in order if not blocks_of(c)]
        # Prefer a channel that has approved wording: a receipt has none on WhatsApp (R08-BR5).
        with_text = [c for c in open_channels if template_for(c)]
        if failed and not with_text:
            return None, []
        channel = (with_text or open_channels or [None])[0]
        if channel is None:
            channel = "SMS"
            blocks = blocks_of("SMS") + blocks_of("EMAIL") or [("R08-BR1", "No other channel is left.")]
        else:
            blocks = []
    else:
        blocks = blocks_of(channel)
    blocks += guard.case_blocks(
        conn, case=case, template_key=template_key, now=now,
        window=rules["CONTACT_WINDOW"]["params"], caps=rules["CONTACT_CAPS"]["params"],
    )
    promise = None
    link_amount = case["overdue_amount"]
    if template_key == "PTP_DUE":
        from . import (
            promises_service,  # local: promises_service imports the case modules, which import this one
        )

        promise = promises_service.open_promise(conn, case)
        if promise is None and not row["promise_id"]:
            blocks.append(("R08-BR6", "The case has no open promise."))
        elif promise is not None:
            # The link asks for the part of the promise that is not paid (Decision Log 2026-12-16).
            link_amount = min(promise["amount"] - promises_service.counted(conn, promise), link_amount)
            extra = {"promised": scoring.format_inr(promise["amount"]), "due_date": f"{promise['due_date']:%d %b %Y}"}
    blocks += _step_blocks(case, row, promise, now)
    template = template_for(channel)
    if template is None:
        blocks.append(("CR-06", f"No approved {template_key} template for {channel}."))
    elif template_key in _SENT_BY and extra is None and text is None:
        blocks.append(_SENT_BY[template_key])
    live = not blocks and channels.is_live(
        channel, pii.plain(borrower, "email" if channel == "EMAIL" else "phone", p.lender_id))

    if not blocks and text is None and "{link}" in template["body"]:
        from . import (  # local: payments_service sends its receipts through this module
            payment_gateway,
            payments_service,
        )

        link = payments_service.reusable_link(conn, case, link_amount)
        if link is None and not live and payment_gateway.current().name != "mock":
            # Nobody gets this message, and the test account of Razorpay allows only 30 links (Integration Specs §2.1).
            link = {"short_url": "[payment link]"}
        if link is None:
            payments_service.make_link(
                conn, lender_id=p.lender_id, case_id=case_id, amount=link_amount, purpose="NUDGE", actor_id=p.user_id,
                actor_role=p.role,
            )
            # The new link is committed, so the locks are gone. Do every check again.
            return record_message(conn, p, case_id=case_id, template_key=template_key, channel=asked, extra=extra,
                                  step=step, waiting=waiting, failed=failed)
        extra = {**(extra or {}), "link": link["short_url"]}

    rule_ids = list(dict.fromkeys([rule for rule, _ in blocks] + ["R15-BR5"])) if blocks else None
    warnings = (
        []
        if blocks
        else guard.outbound_warnings(
            conn,
            lender_id=p.lender_id,
            borrower=borrower,
            caps=None if template_key in guard.UNCAPPED_KEYS else rules["CONTACT_CAPS"]["params"],
            now=now,
            actor_id=p.user_id,
            actor_role=p.role,
            will_add_contact=template_key not in guard.UNCAPPED_KEYS,
        )
    )
    warn_rules = list(dict.fromkeys([w["rule_id"] for w in warnings])) or None
    status = _status(blocks, automatic=automatic, live=live)
    if blocks and status != "DEFERRED":
        text = None
    elif not blocks:
        text = text or _render(
            body=template["body"], lender=lender, borrower=borrower, loan=loan, case=case, extra=extra or {})
        text += unsubscribe_line(borrower["id"]) if channel == "EMAIL" else ""
    values = {
        "channel": channel,
        "template_id": template and template["id"],
        "language": template and template["language"],
        "status": status,
        "guard_result": "BLOCK" if blocks else "ALLOW",
        "rule_ids": rule_ids,
        "rendered_text": text,
        "sent_at": now if status == "SIMULATED" else None,
        "send_after": {"SCHEDULED": now, "DEFERRED": _next_opening(now, rules["CONTACT_WINDOW"]["params"]["start"])}
        .get(status),
    }
    if waiting:
        if status == waiting["status"] == "SCHEDULED" and channel == waiting["channel"]:
            return waiting, []  # the same decision as before, so there is nothing new to store
        attempt = conn.execute(
            f"UPDATE contact_attempt SET {', '.join(f'{k} = %s' for k in values)} WHERE id = %s"
            f" RETURNING {', '.join(_VIEW)}", (*values.values(), waiting["id"]),
        ).fetchone()
    else:
        values |= {
            "lender_id": p.lender_id, "case_id": case_id, "borrower_id": borrower["id"], "kind": "NUDGE",
            "template_key": template_key, "requested_by": None if p.role == "SYSTEM" else p.user_id,
            "created_at": now, "fallback_of_id": failed and failed["id"], **row,
        }
        attempt = conn.execute(
            f"INSERT INTO contact_attempt ({', '.join(values)}) VALUES ({', '.join(['%s'] * len(values))})"
            f" RETURNING {', '.join(_VIEW)}", tuple(values.values()),
        ).fetchone()
    seq = audit.record(
        conn, lender_id=p.lender_id, actor_id=p.user_id, actor_role=p.role, action="GUARD_DECISION",
        entity="collection_case", entity_id=case_id, result="BLOCKED" if blocks else "OK",
        rule_ids=rule_ids if blocks else warn_rules,
        org_unit_id=case["branch_id"],
        payload={
            "contact_attempt_id": attempt["id"],
            "channel": channel,
            "template_key": template_key,
            "status": status,
            **({"warnings": warnings} if warnings else {}),
        },
    )
    if status != "BLOCKED":
        outbox.emit(
            conn, lender_id=p.lender_id, event_type=f"contact.{status.lower()}", entity="contact_attempt",
            entity_id=attempt["id"], case_id=case_id, case_version=case["version"], actor_id=p.user_id,
            actor_role=p.role, audit_seq=seq, payload={
                "channel": channel, "template_key": template_key,
                **({"send_after": values["send_after"]} if values["send_after"] else {}),
                **({"rule_ids": rule_ids} if rule_ids else {}),
            },
        )
    if blocks:
        return attempt, blocks
    attempt["warnings"] = warnings
    return attempt, []


def list_demo_inbox(
    conn, p: Principal, *, channel: str | None, case_id: UUID | None, limit: int, cursor: UUID | None
) -> dict:
    """The messages that did not go out, SIMULATED or FAILED, in the reader's scope, newest first (O91, W18, R08-BR8)."""
    lender = conn.execute("SELECT demo_mode FROM lender WHERE id = %s", (p.lender_id,)).fetchone()
    if not lender["demo_mode"]:
        raise ApiError(403, "DEMO_MODE_ONLY", "This action is available only in demo mode.")
    scope_sql, scope_params = case_scope_sql(conn, p)
    rows = conn.execute(
        f"""
        SELECT a.id, a.case_id, a.borrower_id, a.channel, a.template_key, a.language, a.status,
               coalesce(a.sent_at, a.created_at) AS at, a.rendered_text AS text
        FROM contact_attempt a
        JOIN collection_case c ON c.id = a.case_id AND c.lender_id = a.lender_id
        WHERE a.lender_id = %(lender)s AND a.status IN ('SIMULATED', 'FAILED') AND a.kind = 'NUDGE'
          AND {scope_sql}
          AND (%(channel)s::text IS NULL OR a.channel = %(channel)s)
          AND (%(case)s::uuid IS NULL OR a.case_id = %(case)s)
          AND (%(cursor)s::uuid IS NULL OR (coalesce(a.sent_at, a.created_at), a.id) <
               (SELECT coalesce(sent_at, created_at), id FROM contact_attempt WHERE id = %(cursor)s AND lender_id = %(lender)s))
        ORDER BY at DESC, a.id DESC
        LIMIT %(limit)s
        """,
        {
            "lender": p.lender_id, **scope_params,
            "channel": channel, "case": case_id, "cursor": cursor, "limit": limit + 1,
        },
    ).fetchall()
    page = rows[:limit]
    for row in page:
        borrower = conn.execute(
            "SELECT * FROM borrower WHERE id = %s AND lender_id = %s", (row.pop("borrower_id"), p.lender_id)
        ).fetchone()
        view = pii.borrower_view(borrower, None, p.rank)
        row["borrower"] = {key: view[key] for key in ("name", "phone", "email")}
    # R17-BR6: agent OTPs that were not sent, still usable; on the first page only, as they expire in 10 minutes.
    # shortcut: lender-wide, not limited to the reader's branches; demo mode only. Scope it if a real lender uses demo mode.
    otps = [] if cursor else conn.execute(
        """
        SELECT o.id, o.phone, u.name AS agent, o.demo_otp AS otp, o.created_at AS at, o.expires_at
        FROM agent_otp_challenge o JOIN app_user u ON u.id = o.user_id
        WHERE u.lender_id = %s AND o.demo_otp IS NOT NULL AND o.consumed_at IS NULL AND o.expires_at > now()
        ORDER BY o.created_at DESC LIMIT 20
        """,
        (p.lender_id,),
    ).fetchall()
    return {"items": page, "next_cursor": page[-1]["id"] if len(rows) > limit else None, "otps": otps}
