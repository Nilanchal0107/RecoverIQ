"""The Compliance Guard for outbound messages, calls and visits (R15-BR5, Business Rules Catalogue §4).

Every rule that fails is returned, so a block names all of them. `outbound_warnings` evaluates
non-blocking R15-BR7 / CR-18 / CR-04 / CR-06 warnings so both phone and web show and log them.

CR-11's team allow-list is not a check here: `channels.is_live` and `channels.send` hold it. A message to an
address that is not on the list is SIMULATED, so it never leaves the server (R08-BR8).
"""

import calendar
from datetime import date, datetime, timedelta

from .classification import IST, end_of_ist_day

# Required notices and receipts count toward the caps but are never blocked by one (Catalogue §4.3).
RECEIPT_KEYS = ("PAYMENT_RECEIVED", "CASH_RECEIVED")
UNCAPPED_KEYS = ("AGENT_ASSIGNED", *RECEIPT_KEYS)
# The cadence messages, which an open promise or pending cash pauses (R08-BR6).
CADENCE_KEYS = ("OVERDUE_NOTICE", "REMINDER")
# Catalogue §4.3: the contacts that count toward per-borrower caps across channels and loans.
COUNTED_STATUSES = ["SENT", "DELIVERED", "READ", "SIMULATED", "STARTED", "COMPLETED"]

# CR-04: pre-2027 agents have until 2028-01-01 to hold an active IIBF certificate.
GRACE_ENDS = date(2028, 1, 1)
RECORDING_NOTICE_TEXT = "This call is recorded and kept for 6 months."
STATE_WARNINGS = {
    "tamil nadu": (
        "CR-18",
        "Tamil Nadu coercive-recovery overlay applies. Keep all contact respectful and within permitted hours.",
    ),
}


def add_months(dt: datetime, months: int) -> datetime:
    """Add whole calendar months while clamping month-end dates (CR-02, R16-BR2)."""
    month_idx = (dt.year * 12 + (dt.month - 1)) + months
    year, month = month_idx // 12, (month_idx % 12) + 1
    day = min(dt.day, calendar.monthrange(year, month)[1])
    return dt.replace(year=year, month=month, day=day)


def borrower_contact_counts(conn, *, lender_id, borrower_id, now) -> tuple[int, int]:
    """Return (daily, weekly) outbound contacts for one borrower across all loans and channels (CR-06).

    A message that waits for the answer of its provider counts too, because it can be on its way. Two loans of one
    borrower can then not take the last place together."""
    today = now.astimezone(IST).date()
    row = conn.execute(
        """
        SELECT count(*) FILTER (WHERE coalesce(sent_at, send_after) >= %(day)s) AS daily,
               count(*) FILTER (WHERE coalesce(sent_at, send_after) > %(week)s) AS weekly
        FROM contact_attempt
        WHERE lender_id = %(lender)s AND borrower_id = %(borrower)s
          AND (status = ANY(%(counted)s) OR (status = 'UNKNOWN' AND send_after IS NOT NULL))
        """,
        {
            "day": end_of_ist_day(today - timedelta(days=1)),  # 00:00 India time today
            "week": now - timedelta(days=7),
            "lender": lender_id,
            "borrower": borrower_id,
            "counted": COUNTED_STATUSES,
        },
    ).fetchone()
    return row["daily"], row["weekly"]


def mfi_missed_streak(conn, *, lender_id, borrower_id) -> int:
    """Count consecutive recent missed meetings among the borrower's last 2 recorded MFI meetings (R15-BR6)."""
    rows = conn.execute(
        """
        SELECT attended FROM mfi_meeting
        WHERE lender_id = %s AND borrower_id = %s AND deleted_at IS NULL
        ORDER BY meeting_date DESC, created_at DESC
        LIMIT 2
        """,
        (lender_id, borrower_id),
    ).fetchall()
    streak = 0
    for r in rows:
        if r["attended"]:
            break
        streak += 1
    return streak


def mfi_visit_blocked(conn, *, rules: dict, lender_id, borrower_id) -> bool:
    """True when MFI_MEETING_GATE is active on the portfolio and < 2 successive recent meetings were missed (CR-14)."""
    gate = rules.get("MFI_MEETING_GATE", {}).get("params", {})
    if not gate.get("enabled"):
        return False
    return mfi_missed_streak(conn, lender_id=lender_id, borrower_id=borrower_id) < 2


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
    if template_key in RECEIPT_KEYS:
        # The receipt goes at once: at any hour, over a cap, in a dispute and on a paid case (R08-BR3, BR6, CR-05).
        return blocks
    if not window["start"] <= now.astimezone(IST).strftime("%H:%M") < window["end"]:
        blocks.append(("CR-01", f"Outside the contact window ({window['start']}–{window['end']} India time)."))
    if template_key not in UNCAPPED_KEYS:
        daily, weekly = borrower_contact_counts(
            conn, lender_id=case["lender_id"], borrower_id=case["borrower_id"], now=now
        )
        if daily >= caps["daily"] or weekly >= caps["weekly"]:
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


def call_blocks(conn, *, case: dict, allocation: dict, window: dict, caps: dict, now) -> list[tuple[str, str]]:
    """Compliance Guard blocks for an outbound bridged call (O29, CR-01/03/06/20, R04-BR9, R11-BR7)."""
    blocks: list[tuple[str, str]] = []
    if not window["start"] <= now.astimezone(IST).strftime("%H:%M") < window["end"]:
        blocks.append(("CR-01", f"Outside the contact window ({window['start']}–{window['end']} India time)."))
    daily, weekly = borrower_contact_counts(
        conn, lender_id=case["lender_id"], borrower_id=case["borrower_id"], now=now
    )
    if daily >= caps["daily"] or weekly >= caps["weekly"]:
        blocks.append(("CR-06", f"Contact cap reached ({caps['daily']} a day, {caps['weekly']} a week)."))
    if allocation["notice_channel"] == "POST" and allocation["posted_on"] is None:
        blocks.append(("CR-03", "Waiting for the postal notice date before contacting the borrower."))
    elif allocation["visitable_from"] is None and allocation["notice_sent_at"] is None:
        blocks.append(("CR-03", "Pre-contact notice (AGENT_ASSIGNED) has not been sent yet (CR-20)."))
    elif allocation["visitable_from"] is not None and now < allocation["visitable_from"]:
        vis = allocation["visitable_from"].astimezone(IST).strftime("%d %b %Y, %H:%M")
        blocks.append(("CR-03", f"Wait until {vis} IST before contacting the borrower (R04-BR9)."))
    conduct_dispute = conn.execute(
        "SELECT 1 FROM dispute WHERE lender_id = %s AND case_id = %s AND state = 'OPEN' AND type = 'AGENT_CONDUCT' LIMIT 1",
        (case["lender_id"], case["id"]),
    ).fetchone()
    if conduct_dispute:
        blocks.append(("R11-BR7", "An agent-conduct dispute is open: calls are stopped."))
    if case["status"] in ("PAID", "CLOSED"):
        blocks.append(("R08-BR6", f"The case is {case['status']}: calls are stopped."))
    return blocks


def outbound_warnings(
    conn,
    *,
    lender_id,
    borrower: dict,
    caps: dict | None,
    now,
    actor_id=None,
    actor_role: str | None = None,
    will_add_contact: bool = False,
) -> list[dict[str, str]]:
    """Non-blocking warnings shown and logged on outbound actions (R15-BR7, CR-18, CR-04, CR-06)."""
    warnings: list[dict[str, str]] = []
    state_key = (borrower.get("state") or "").strip().lower()
    if state_key in STATE_WARNINGS:
        rule_id, message = STATE_WARNINGS[state_key]
        warnings.append({"rule_id": rule_id, "message": message})

    today = now.astimezone(IST).date()
    if actor_role == "AGENT" and actor_id is not None:
        prof = conn.execute(
            """
            SELECT iibf_cert_no, iibf_valid_until, engaged_before_effective_date
            FROM agent_profile WHERE user_id = %s AND lender_id = %s
            """,
            (actor_id, lender_id),
        ).fetchone()
        if prof is not None:
            has_valid_cert = bool(
                prof["iibf_cert_no"] and prof["iibf_valid_until"] and prof["iibf_valid_until"] >= today
            )
            days_left = (GRACE_ENDS - today).days
            if not has_valid_cert and prof["engaged_before_effective_date"] and 0 < days_left <= 30:
                warnings.append(
                    {
                        "rule_id": "CR-04",
                        "message": f"Certificate grace period ends in {days_left} day(s) on {GRACE_ENDS.isoformat()}.",
                    }
                )

    if caps is not None and will_add_contact:
        daily, weekly = borrower_contact_counts(
            conn, lender_id=lender_id, borrower_id=borrower["id"], now=now
        )
        if daily < caps["daily"] and weekly < caps["weekly"]:
            if daily + 1 == caps["daily"] or weekly + 1 == caps["weekly"]:
                warnings.append(
                    {
                        "rule_id": "CR-06",
                        "message": f"This contact reaches the portfolio limit ({caps['daily']}/day, {caps['weekly']}/week).",
                    }
                )
    return warnings
