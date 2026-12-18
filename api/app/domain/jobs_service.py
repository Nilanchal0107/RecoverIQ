"""The hourly jobs of the API process (AD-13): judge the promises, then move late work up (R11-BR4 to R11-BR6, BR8; R10-BR5).
The retention purge runs next (R16-BR2), then the nightly sentiment batch (R19-BR6), the expiry of
undecided learning proposals and the nightly learning labels (R14-BR1, BR2, BR5)."""

import logging
from uuid import UUID

from ..core.db import connect
from . import (
    cash_service,
    classification,
    disputes_service,
    escalations_service,
    learning_service,
    promises_service,
    retention_service,
    sentiment_service,
)

logger = logging.getLogger(__name__)
JOBS_LOCK = 2000020  # one API process runs the jobs at a time

# Each step: the rows that are due for a lender, and the work for one row. The work checks the row again with a lock.
# The steps run in this sequence, so a task is made before the next steps look at the late tasks.
_STEPS = (
    ("SELECT id FROM promise_to_pay WHERE lender_id = %(lender)s AND state = 'CREATED' AND deadline_at < %(now)s"
     " ORDER BY deadline_at, id", promises_service.judge),
    ("SELECT id FROM agent_task WHERE lender_id = %(lender)s AND state = 'OPEN' AND kind <> 'CALL_REMINDER'"
     " AND deleted_at IS NULL AND due_at < %(now)s ORDER BY due_at, id", promises_service.escalate_task),
    ("SELECT id FROM payment y WHERE lender_id = %(lender)s AND source = 'CASH' AND state = 'PROVISIONAL'"
     " AND deleted_at IS NULL AND deposit_due_at < %(now)s AND NOT EXISTS (SELECT 1 FROM escalation e"
     " WHERE e.source_id = y.id AND e.cause = 'DEPOSIT_OVERDUE') ORDER BY deposit_due_at, id", cash_service.escalate_deposit),
    ("SELECT id FROM escalation WHERE lender_id = %(lender)s AND state = 'OPEN' AND level = 'L2' AND due_at < %(now)s"
     " ORDER BY due_at, id", escalations_service.move_up),
    ("SELECT id FROM dispute WHERE lender_id = %(lender)s AND state = 'OPEN' AND level = 'L2' AND due_at < %(now)s"
     " AND deleted_at IS NULL ORDER BY due_at, id", disputes_service.move_up),
    *retention_service.STEPS,
    (sentiment_service.NIGHTLY_DUE, sentiment_service.nightly),  # R19-BR6
    (learning_service.EXPIRY_DUE, learning_service.expire),  # R14-BR5
    (learning_service.NIGHTLY_DUE, learning_service.nightly),  # R14-BR1, BR2
)


def run() -> None:
    """One cycle for all the lenders, on its own connection."""
    with connect() as conn:
        run_once(conn)


def run_once(conn) -> None:
    if not conn.execute("SELECT pg_try_advisory_lock(%s) AS ok", (JOBS_LOCK,)).fetchone()["ok"]:
        return
    try:
        lenders = conn.execute("SELECT id FROM lender ORDER BY id").fetchall()
        conn.commit()
        for lender in lenders:
            run_for_lender(conn, lender["id"])
    finally:
        conn.execute("SELECT pg_advisory_unlock(%s)", (JOBS_LOCK,))
        conn.commit()


def run_for_lender(conn, lender_id: UUID) -> None:
    """The jobs of one lender. Each row is one transaction, so one failure does not stop the others."""
    for due_sql, work in _STEPS:
        now = classification.effective_now(conn, lender_id)
        due = conn.execute(due_sql, {"lender": lender_id, "now": now}).fetchall()
        conn.commit()
        for row in due:
            try:
                work(conn, lender_id, row["id"])
                conn.commit()
            except Exception as e:  # the log gets the type only: the text of a database error can hold personal data
                conn.rollback()
                logger.error("Hourly job: %s failed with %s", work.__name__, type(e).__name__)
