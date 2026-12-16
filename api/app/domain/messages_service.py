"""The one message outbox: templates, the manual nudge (O6) and the demo inbox (O91).

Every borrower message goes through `record_message`, so every one passes the Guard and is audited
(R15-BR1, BR5). No live adapter exists yet, so an allowed message is recorded SIMULATED and shown in W18
(R08-BR8; Integration Specs §1 "Who is live"). TK-22 adds the SMS, email and WhatsApp adapters.
"""

from uuid import UUID

from ..core.errors import ApiError
from . import audit, classification, guard, outbox, pii, rules_service, scoring, settings_service
from .auth import Principal
from .scope import case_scope_sql, load_scoped_case

CHANNELS = ("WHATSAPP", "SMS", "EMAIL")  # R08-BR1: WhatsApp first when allowed, then SMS, then email

# The only approved wording (R08-BR5, decided 2026-12-07). The other keys, and Hindi and Marathi (OQ-12),
# have none, so a send with those keys is blocked. `{penal_part}` adds CR-16's third amount when above 0.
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
_TEMPLATES = [("REMINDER", c, _REMINDER_EN) for c in CHANNELS] + [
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


def _render(conn, *, body: str, lender: dict, borrower: dict, loan: dict, case: dict, extra: dict) -> str:
    penal = loan["penal_charges"]
    return body.format(
        **extra,
        first_name=borrower["name"].split()[0],
        overdue=scoring.format_inr(case["overdue_amount"]),
        last4=loan["loan_account_last4"],
        principal=scoring.format_inr(loan["overdue_principal"]),
        interest=scoring.format_inr(loan["overdue_interest"]),
        penal_part=f", penal charges ₹{scoring.format_inr(penal)}" if penal else "",
        gro_name=lender["gro_name"],
        gro_phone=lender["gro_phone"],
        lender=lender["name"],
    )


def send_nudge(conn, p: Principal, *, case_id: UUID, template_key: str, channel: str | None) -> dict:
    """Check, record and (for now) simulate one manual nudge (O6).

    A blocked attempt is committed before the 422, so it stays on record (API Contracts O6)."""
    attempt, blocks = record_message(conn, p, case_id=case_id, template_key=template_key, channel=channel)
    if blocks:
        conn.commit()
        raise ApiError(
            422, "RULE_BLOCKED", " ".join(message for _, message in blocks), rule_ids=attempt["rule_ids"],
            errors=[{"field": "contact_attempt_id", "code": "BLOCKED", "message": str(attempt["id"])}],
        )
    return attempt


def record_message(
    conn, p: Principal, *, case_id: UUID, template_key: str, channel: str | None, extra: dict | None = None
) -> tuple[dict, list]:
    """Run the Guard, then record the attempt (BLOCKED or SIMULATED) and audit it. Return it and its blocks.

    `extra` fills the template's own placeholders, such as the agent of AGENT_ASSIGNED (R04-BR9).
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
    loan = conn.execute(
        "SELECT * FROM loan_account WHERE id = %s AND lender_id = %s", (case["loan_account_id"], p.lender_id)
    ).fetchone()
    lender = conn.execute("SELECT * FROM lender WHERE id = %s", (p.lender_id,)).fetchone()
    rules = rules_service.ensure_portfolio_rules(conn, lender_id=p.lender_id, portfolio_id=case["portfolio_id"])
    ensure_templates(conn, lender_id=p.lender_id)
    switches = settings_service.channel_switches(conn, p.lender_id)
    now = classification.effective_now(conn, p.lender_id)

    def blocks_of(name: str) -> list:
        return guard.channel_blocks(
            channel=name, switches=switches, borrower=borrower,
            has_address=borrower["email_enc" if name == "EMAIL" else "phone_enc"] is not None,
        )

    languages = [borrower["preferred_language"], lender["default_language"], "en"]

    def template_for(name: str) -> dict | None:
        return _template(conn, lender_id=p.lender_id, key=template_key, channel=name, languages=languages)

    if channel is None:
        open_channels = [c for c in CHANNELS if not blocks_of(c)]
        # Prefer a channel that has approved wording: a receipt has none on WhatsApp (R08-BR5).
        channel = next((c for c in open_channels if template_for(c)), open_channels[0] if open_channels else None)
        if channel is None:
            channel, blocks = "SMS", blocks_of("SMS") + blocks_of("EMAIL")
        else:
            blocks = []
    else:
        blocks = blocks_of(channel)
    blocks += guard.case_blocks(
        conn, case=case, template_key=template_key, now=now,
        window=rules["CONTACT_WINDOW"]["params"], caps=rules["CONTACT_CAPS"]["params"],
    )
    template = template_for(channel)
    if template is None:
        blocks.append(("CR-06", f"No approved {template_key} template for {channel}."))
    elif template_key in _SENT_BY and extra is None:
        blocks.append(_SENT_BY[template_key])

    if not blocks and "{link}" in template["body"]:
        from . import payments_service  # local: payments_service sends its receipts through this module

        link = payments_service.reusable_link(conn, case)
        if link is None:
            payments_service.make_link(
                conn, lender_id=p.lender_id, case_id=case_id, amount=None, purpose="NUDGE", actor_id=p.user_id,
                actor_role=p.role,
            )
            # The new link is committed, so the locks are gone. Do every check again.
            return record_message(conn, p, case_id=case_id, template_key=template_key, channel=asked, extra=extra)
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
    status = "BLOCKED" if blocks else "SIMULATED"
    attempt = conn.execute(
        """
        INSERT INTO contact_attempt
            (lender_id, case_id, borrower_id, kind, channel, template_id, template_key, language,
             requested_by, status, guard_result, rule_ids, rendered_text, sent_at, created_at)
        VALUES (%s, %s, %s, 'NUDGE', %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
        RETURNING id, case_id, channel, template_key, language, status, guard_result, rule_ids, sent_at
        """,
        (
            p.lender_id, case_id, borrower["id"], channel, template and template["id"], template_key,
            template and template["language"], None if p.role == "SYSTEM" else p.user_id, status,
            "BLOCK" if blocks else "ALLOW", rule_ids,
            None if blocks else _render(
                conn, body=template["body"], lender=lender, borrower=borrower, loan=loan, case=case, extra=extra or {}
            ),
            None if blocks else now, now,
        ),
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
            **({"warnings": warnings} if warnings else {}),
        },
    )
    if blocks:
        return attempt, blocks
    attempt["warnings"] = warnings
    outbox.emit(
        conn, lender_id=p.lender_id, event_type="contact.simulated", entity="contact_attempt",
        entity_id=attempt["id"], case_id=case_id, case_version=case["version"], actor_id=p.user_id,
        actor_role=p.role, audit_seq=seq, payload={"channel": channel, "template_key": template_key},
    )
    return attempt, []


def list_demo_inbox(
    conn, p: Principal, *, channel: str | None, case_id: UUID | None, limit: int, cursor: UUID | None
) -> dict:
    """The SIMULATED messages of the cases in the reader's scope, newest first (O91, W18, R08-BR8)."""
    lender = conn.execute("SELECT demo_mode FROM lender WHERE id = %s", (p.lender_id,)).fetchone()
    if not lender["demo_mode"]:
        raise ApiError(403, "DEMO_MODE_ONLY", "This action is available only in demo mode.")
    scope_sql, scope_params = case_scope_sql(conn, p)
    rows = conn.execute(
        f"""
        SELECT a.id, a.case_id, a.borrower_id, a.channel, a.template_key, a.language, a.created_at,
               a.rendered_text AS text
        FROM contact_attempt a
        JOIN collection_case c ON c.id = a.case_id AND c.lender_id = a.lender_id
        WHERE a.lender_id = %(lender)s AND a.status = 'SIMULATED'
          AND {scope_sql}
          AND (%(channel)s::text IS NULL OR a.channel = %(channel)s)
          AND (%(case)s::uuid IS NULL OR a.case_id = %(case)s)
          AND (%(cursor)s::uuid IS NULL OR (a.created_at, a.id) <
               (SELECT created_at, id FROM contact_attempt WHERE id = %(cursor)s AND lender_id = %(lender)s))
        ORDER BY a.created_at DESC, a.id DESC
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
    return {"items": page, "next_cursor": page[-1]["id"] if len(rows) > limit else None}
