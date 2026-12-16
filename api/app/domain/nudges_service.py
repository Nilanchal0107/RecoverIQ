"""The nudge send loop: one time each minute, for each lender, on the lender's clock (R08-BR3, BR4; Event Catalogue §5).

Each run does four jobs in this sequence: make the cadence step that is due, make the PTP_DUE messages, work on the
messages that wait, then move the cases with no result after day 14 to FIELD."""

import logging
from uuid import UUID

from ..core.db import connect
from ..core.errors import ApiError
from . import classification, delivery_service, messages_service, routing
from .classification import IST
from .guard import RECEIPT_KEYS

logger = logging.getLogger(__name__)
NUDGE_LOCK = 2000022  # one API process runs the loop at a time
BATCH = 200  # the most rows of one job in one run, so a large import cannot hold the loop

# R08-BR4: the newest step that is due for each case on the DIGITAL track, if the case does not have it yet. The steps
# that a jump of the clock passed over are skipped (Decision Log 2026-12-16). The hold-out gets only day 0 (R14-BR3).
_CADENCE_DUE = """
    SELECT * FROM (
        SELECT c.id, c.track_since,
               CASE WHEN c.holdout THEN 'DAY_0'
                    WHEN c.track_since <= %(now)s - interval '14 days' THEN 'DAY_14'
                    WHEN c.track_since <= %(now)s - interval '7 days' THEN 'DAY_7'
                    WHEN c.track_since <= %(now)s - interval '3 days' THEN 'DAY_3'
                    ELSE 'DAY_0' END AS step
        FROM collection_case c
        WHERE c.lender_id = %(lender)s AND c.track = 'DIGITAL' AND c.status NOT IN ('PAID', 'CLOSED')
          AND c.track_since <= %(now)s AND c.overdue_amount >= 100
    ) d
    WHERE NOT EXISTS (SELECT 1 FROM contact_attempt a WHERE a.case_id = d.id AND a.cadence_since = d.track_since
                      AND a.cadence_step = d.step)
    ORDER BY d.track_since, d.id LIMIT %(batch)s"""

# The promises that are due tomorrow. If the loop did not run on that day, the message goes on the due date.
_PROMISES_DUE = """
    SELECT p.id, p.case_id FROM promise_to_pay p JOIN collection_case c ON c.id = p.case_id
    WHERE p.lender_id = %(lender)s AND p.state = 'CREATED' AND p.deleted_at IS NULL AND c.overdue_amount >= 100
      AND %(today)s BETWEEN p.due_date - 1 AND p.due_date
      AND NOT EXISTS (SELECT 1 FROM contact_attempt a WHERE a.promise_id = p.id)
    ORDER BY p.due_date, p.id LIMIT %(batch)s"""

# The receipts and the notices come first.
_WAITING = """
    SELECT id, status FROM contact_attempt
    WHERE lender_id = %(lender)s AND status IN ('SCHEDULED', 'DEFERRED', 'UNKNOWN') AND send_after <= %(now)s
    ORDER BY (template_key = ANY(%(first)s)) DESC, send_after, id LIMIT %(batch)s"""

# Day 14 with no result. The last reminder goes first, but it can hold the move for one day only.
_HAND_OVER = """
    SELECT c.id FROM collection_case c
    WHERE c.lender_id = %(lender)s AND c.track = 'DIGITAL' AND c.status IN ('OPEN', 'IN_PROGRESS')
      AND c.track_since <= %(now)s - interval '14 days'
      AND (c.track_pinned_until IS NULL OR c.track_pinned_until <= %(now)s)
      AND NOT EXISTS (SELECT 1 FROM payment y WHERE y.case_id = c.id AND y.state = 'CONFIRMED'
                      AND y.confirmed_at >= c.track_since)
      AND NOT EXISTS (SELECT 1 FROM promise_to_pay p WHERE p.case_id = c.id AND p.state = 'CREATED' AND p.deleted_at IS NULL)
      AND (c.holdout OR c.track_since <= %(now)s - interval '15 days' OR (
          EXISTS (SELECT 1 FROM contact_attempt a WHERE a.case_id = c.id AND a.cadence_since = c.track_since
                  AND a.cadence_step = 'DAY_14')
          AND NOT EXISTS (SELECT 1 FROM contact_attempt a WHERE a.case_id = c.id AND a.cadence_since = c.track_since
                          AND a.cadence_step = 'DAY_14' AND a.status IN ('SCHEDULED', 'DEFERRED', 'UNKNOWN')
                          AND a.send_after IS NOT NULL)))
    ORDER BY c.track_since, c.id LIMIT %(batch)s"""


def run() -> None:
    """One run for all the lenders, on its own connection."""
    with connect() as conn:
        run_once(conn)


def run_once(conn) -> None:
    if not conn.execute("SELECT pg_try_advisory_lock(%s) AS ok", (NUDGE_LOCK,)).fetchone()["ok"]:
        return
    try:
        lenders = conn.execute("SELECT id FROM lender ORDER BY id").fetchall()
        conn.commit()
        for lender in lenders:
            for sql, work in ((_CADENCE_DUE, _cadence), (_PROMISES_DUE, _promise), (_WAITING, _waiting),
                              (_HAND_OVER, _hand_over)):
                _job(conn, lender["id"], sql, work)
    finally:
        conn.rollback()
        conn.execute("SELECT pg_advisory_unlock(%s)", (NUDGE_LOCK,))
        conn.commit()


def _job(conn, lender_id: UUID, sql: str, work) -> None:
    """Each row is its own transaction, so one failure does not stop the others."""
    now = classification.effective_now(conn, lender_id)
    due = conn.execute(sql, {"lender": lender_id, "now": now, "today": now.astimezone(IST).date(), "batch": BATCH,
                             "first": [*RECEIPT_KEYS, "AGENT_ASSIGNED"]}).fetchall()
    conn.commit()
    for row in due:
        try:
            work(conn, lender_id, row)
            conn.commit()
        except Exception as e:  # the log gets the type only: the text of an error can hold personal data
            conn.rollback()
            logger.error("Nudge loop: %s failed with %s", work.__name__, type(e).__name__)
            if isinstance(e, ApiError) and e.code == "PROVIDER_UNAVAILABLE":
                return  # no payment link can be made now: try again in the next run


def record_step(conn, lender_id: UUID, case_id: UUID, *, template_key: str, **step) -> None:
    """Decide one new step. A message that can go now goes at once."""
    attempt, _ = messages_service.record_message(
        conn, messages_service.system(lender_id), case_id=case_id, template_key=template_key, channel=None, step=step)
    conn.commit()
    if attempt["status"] == "SCHEDULED":
        delivery_service.deliver(conn, attempt["id"])


def _cadence(conn, lender_id: UUID, case: dict) -> None:
    # An older step that still waits is now out of date.
    conn.execute(
        "UPDATE contact_attempt SET status = 'CANCELLED', send_after = NULL, rule_ids = ARRAY['R08-BR4']"
        " WHERE case_id = %s AND cadence_since = %s AND cadence_step <> %s AND status IN ('SCHEDULED', 'DEFERRED')",
        (case["id"], case["track_since"], case["step"]))
    record_step(conn, lender_id, case["id"], template_key="OVERDUE_NOTICE" if case["step"] == "DAY_0" else "REMINDER",
                cadence_step=case["step"], cadence_since=case["track_since"])


def _promise(conn, lender_id: UUID, promise: dict) -> None:
    record_step(conn, lender_id, promise["case_id"], template_key="PTP_DUE", cadence_step="PTP_DUE",
                promise_id=promise["id"])


def _waiting(conn, lender_id: UUID, attempt: dict) -> None:
    if attempt["status"] != "UNKNOWN":
        delivery_service.deliver(conn, attempt["id"])
        return
    following = delivery_service.fall_back(conn, attempt["id"])
    conn.commit()
    if following is not None and following["status"] == "SCHEDULED":
        delivery_service.deliver(conn, following["id"])


def _hand_over(conn, lender_id: UUID, case: dict) -> None:
    routing.evaluate_track(conn, lender_id=lender_id, case_id=case["id"], bump_version=True)
