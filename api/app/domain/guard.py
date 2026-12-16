"""The Compliance Guard for outbound messages (R15-BR5, Business Rules Catalogue §4).

Every rule that fails is returned, so a block names all of them. Calls, visits and allocation get their
checks with the tickets that build them (TK-11, TK-17).

CR-11's team allow-list is not a check here: there is no live adapter yet, so every message is SIMULATED
and nothing can reach a number off the list (Integration Specs §1; TK-22 adds the live adapters).
"""

from datetime import timedelta

from .classification import IST, end_of_ist_day

# Required notices and receipts count toward the caps but are never blocked by one (Catalogue §4.3).
UNCAPPED_KEYS = ("AGENT_ASSIGNED", "PAYMENT_RECEIVED")
# The cadence messages, which an open promise or pending cash pauses (R08-BR6).
CADENCE_KEYS = ("OVERDUE_NOTICE", "REMINDER")
# Catalogue §4.3: the contacts that count.
COUNTED_STATUSES = ["SENT", "DELIVERED", "READ", "SIMULATED", "STARTED"]


def channel_blocks(*, channel: str, switches: dict, borrower: dict, has_address: bool) -> list[tuple[str, str]]:
    """Why this channel cannot reach this borrower (R08-BR1, BR6, CR-12). Empty: the channel is allowed."""
    blocks = []
    on = switches[channel.lower()]
    if channel == "WHATSAPP" and (not on or borrower["whatsapp_opt_in_at"] is None):
        blocks.append(("CR-12", "WhatsApp needs the lender switch on and the borrower's opt-in."))
    elif not on:
        blocks.append(("R08-BR1", f"The {channel} channel is switched off."))
    if borrower[f"{channel.lower()}_opt_out_at"] is not None:
        blocks.append(("R08-BR6", f"The borrower opted out of {channel}."))
    if not has_address:
        blocks.append(("R08-BR1", f"The borrower has no {channel} address."))
    return blocks


def case_blocks(conn, *, case: dict, template_key: str, window: dict, caps: dict, now) -> list[tuple[str, str]]:
    """The blocks that hold on every channel. `window` and `caps` are the case's portfolio rules (E21)."""
    blocks: list[tuple[str, str]] = []
    if template_key == "PAYMENT_RECEIVED":
        # The receipt goes at once: at any hour, over a cap, in a dispute and on a paid case (R08-BR3, BR6, CR-05).
        return blocks
    if not window["start"] <= now.astimezone(IST).strftime("%H:%M") < window["end"]:
        blocks.append(("CR-01", f"Outside the contact window ({window['start']}–{window['end']} India time)."))
    if template_key not in UNCAPPED_KEYS:
        today = now.astimezone(IST).date()
        count = conn.execute(
            """
            SELECT count(*) FILTER (WHERE sent_at >= %(day)s) AS daily,
                   count(*) FILTER (WHERE sent_at > %(week)s) AS weekly
            FROM contact_attempt
            WHERE lender_id = %(lender)s AND borrower_id = %(borrower)s AND status = ANY(%(counted)s)
            """,
            {
                "day": end_of_ist_day(today - timedelta(days=1)),  # 00:00 India time today
                "week": now - timedelta(days=7),
                "lender": case["lender_id"],
                "borrower": case["borrower_id"],
                "counted": COUNTED_STATUSES,
            },
        ).fetchone()
        if count["daily"] >= caps["daily"] or count["weekly"] >= caps["weekly"]:
            blocks.append(("CR-06", f"Contact cap reached ({caps['daily']} a day, {caps['weekly']} a week)."))
    disputed = conn.execute(
        "SELECT 1 FROM dispute WHERE lender_id = %s AND case_id = %s AND state = 'OPEN' LIMIT 1",
        (case["lender_id"], case["id"]),
    ).fetchone()
    if disputed:
        blocks.append(("CR-07", "A dispute is open: nudges are stopped."))
    if case["status"] in ("PAID", "CLOSED"):
        blocks.append(("R08-BR6", f"The case is {case['status']}: nudges are stopped."))
    if template_key in CADENCE_KEYS:
        if case["status"] == "PTP":
            blocks.append(("R08-BR6", "A promise is open: reminders pause until it is judged."))
        if case["pending_amount"] > 0:
            blocks.append(("R08-BR6", "Cash is waiting for its deposit: reminders pause."))
    return blocks
