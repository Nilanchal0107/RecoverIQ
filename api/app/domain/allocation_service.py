"""Allocation of field cases to agents (O11, O60–O64, O12, O13; W05). Rules: R04-BR1 – BR14, Business Rules
Catalogue §3.2 – §3.4, CR-03, CR-04.

Time-based triggers run when W05 reads its data (Run allocation, O13, O64), on the lender's clock, so simulated
time applies: a certificate or grace period that has ended returns the agent's cases (R04-BR11 b), and an idle
case is suggested (R04-BR11 d). shortcut: no scheduler exists; when one is added, it calls `sweep` daily.
"""

from collections import defaultdict
from datetime import date, datetime, time, timedelta
from uuid import UUID, uuid4

from psycopg.types.json import Jsonb

from ..core.errors import ApiError, field_error
from ..core.masking import mask_name
from . import audit, classification, messages_service, outbox, pii
from .auth import Principal
from .classification import IST, SYSTEM_ACTOR_ID
from .scope import case_in_scope, load_scoped_case, managed_unit_ids

GRACE_ENDS = date(2028, 1, 1)  # one year from the 2027-01-01 effective date (CR-04)
FILTERS = ("BRANCH", "BUCKET_SKILL", "CERTIFICATE", "CAPACITY")  # applied in this order (Catalogue §3.2 step 3)
FILTER_MESSAGES = {  # what the manager reads; a hard block shows its rule ID (R15-AC1)
    "BRANCH": "The agent is not in the branch of the case (R04-BR3).",
    "BUCKET_SKILL": "The agent does not have the skill for the bucket of the case (R04-BR3).",
    "CERTIFICATE": "The agent has no valid certificate (CR-04).",
    "CAPACITY": "The agent is at full capacity (R04-BR3).",
}
OPEN_STATUSES = ["OPEN", "IN_PROGRESS", "PTP", "DISPUTED"]
NOTICE_DELAY = timedelta(hours=24)  # R04-BR9
POST_DELAY = timedelta(days=3)  # R04-BR9, a letter
IDLE_DAYS = 7  # R04-BR11 d
PERFORMANCE_DAYS, PERFORMANCE_MIN_CASES = 60, 10  # R04-BR6


# --- Reads ---------------------------------------------------------------------------------------------


def _branch(conn, p: Principal, branch_id: UUID) -> dict:
    branch = conn.execute(
        "SELECT * FROM org_unit WHERE id = %s AND lender_id = %s AND kind = 'BRANCH'", (branch_id, p.lender_id)
    ).fetchone()
    if branch is None:
        raise ApiError(404, "NOT_FOUND", "No such branch.")
    if branch_id not in managed_unit_ids(conn, p):
        raise ApiError(403, "FORBIDDEN", "You do not have access to this branch.")
    return branch


def _agents(conn, lender_id: UUID, now: datetime, *, branch_id=None, agent_id=None, lock=False) -> list[dict]:
    """ACTIVE agents with their profile, open field cases and allocation performance (R04-BR5, BR6)."""
    rows = conn.execute(
        f"""
        SELECT u.id, u.name, u.org_unit_id, ap.*,
          (SELECT count(*) FROM allocation a WHERE a.agent_id = u.id AND a.state = 'ACTIVE') AS open_cases,
          perf.allocated, perf.paid, perf.kept
        FROM app_user u JOIN agent_profile ap ON ap.user_id = u.id
        LEFT JOIN LATERAL (
          SELECT count(*) AS allocated,
                 count(*) FILTER (WHERE c.status = 'PAID' AND c.paid_at > %(since)s) AS paid,
                 coalesce(sum(k.kept), 0) AS kept
          FROM (SELECT DISTINCT case_id FROM allocation
                WHERE agent_id = u.id AND state IN ('ACTIVE', 'ENDED') AND confirmed_at > %(since)s) x
          JOIN collection_case c ON c.id = x.case_id
          LEFT JOIN LATERAL (
            SELECT count(*) AS kept FROM promise_to_pay t
            WHERE t.case_id = x.case_id AND t.state = 'KEPT' AND t.judged_at > %(since)s
          ) k ON true
        ) perf ON true
        WHERE u.lender_id = %(lender)s AND u.role = 'AGENT' AND u.state = 'ACTIVE'
          AND (%(branch)s::uuid IS NULL OR u.org_unit_id = %(branch)s)
          AND (%(agent)s::uuid IS NULL OR u.id = %(agent)s)
        ORDER BY u.name, u.id
        {"FOR UPDATE OF ap" if lock else ""}
        """,
        {"lender": lender_id, "branch": branch_id, "agent": agent_id, "since": now - timedelta(days=PERFORMANCE_DAYS)},
    ).fetchall()
    for a in rows:
        a["performance"] = (
            0.5 if a["allocated"] < PERFORMANCE_MIN_CASES else min(1.0, float(a["paid"] + a["kept"]) / a["allocated"])
        )
    return rows


def cert_ok(agent: dict, today: date) -> bool:
    """CR-04 as written in E5 (Catalogue §3.2 F3)."""
    valid = agent["iibf_valid_until"] is not None and agent["iibf_valid_until"] >= today
    return valid or (agent["engaged_before_effective_date"] and today < GRACE_ENDS)


def _checks(case: dict, agent: dict, today: date, load: int) -> dict:
    """Each hard filter → pass or fail, for one agent (R04-BR3). `load` counts this run's proposals too."""
    return {
        "BRANCH": agent["org_unit_id"] == case["branch_id"],
        "BUCKET_SKILL": case["asset_tag"] in agent["skills"],
        "CERTIFICATE": cert_ok(agent, today),
        "CAPACITY": load < agent["capacity"],
    }


def _pool(case: dict, agents: list[dict], today: date, proposed: dict) -> tuple[list[dict], str | None]:
    """The agents who pass every filter, or the first filter that emptied the pool (R04-BR10)."""
    checks = {a["id"]: _checks(case, a, today, a["open_cases"] + proposed[a["id"]]) for a in agents}
    pool = agents
    for f in FILTERS:
        pool = [a for a in pool if checks[a["id"]][f]]
        if not pool:
            return [], f
    return pool, None


def _distances(conn, agent_pins, case_pins) -> dict:
    """Straight-line km between pin-code centroids (R04-BR4). A pair with no centroid is missing."""
    rows = conn.execute(
        """
        SELECT a.pincode AS a, c.pincode AS c, ST_Distance(a.centroid, c.centroid) / 1000 AS km
        FROM pincode a, pincode c
        WHERE a.pincode = ANY(%s) AND c.pincode = ANY(%s) AND a.centroid IS NOT NULL AND c.centroid IS NOT NULL
        """,
        (list(agent_pins), list(case_pins)),
    ).fetchall()
    return {(r["a"], r["c"]): float(r["km"]) for r in rows}


def _rank(agent: dict, case: dict, km: dict) -> float:
    """R04-BR4. `open_field_cases` is the agent's ACTIVE load; this run's proposals count only toward F4."""
    d = km.get((agent["home_pincode"], case["pincode"]))
    proximity = 0.0 if d is None else 1 - min(d, 20) / 20  # 0 with no centroid (Catalogue §3.2 step 4)
    spare = 1 - agent["open_cases"] / agent["capacity"]
    return round(0.5 * proximity + 0.3 * agent["performance"] + 0.2 * spare, 6)


def _display_name(p: Principal, name: str | None) -> str | None:
    rule = pii.how("name", p.rank)
    return name if rule == pii.FULL else mask_name(name) if rule == pii.INITIALS and name else None


_CASE_SELECT = """c.id, c.version, c.branch_id, c.asset_tag, c.status, c.track, b.pincode, b.name AS borrower_name,
    l.loan_account_last4"""
_CASE_FROM = """FROM collection_case c
    JOIN borrower b ON b.id = c.borrower_id AND b.lender_id = c.lender_id
    JOIN loan_account l ON l.id = c.loan_account_id AND l.lender_id = c.lender_id"""


def _unassigned_cases(conn, lender_id: UUID, branch_id: UUID) -> list[dict]:
    """Open FIELD cases of the branch with no ACTIVE allocation, in queue order (R04-BR1, R02-BR7)."""
    return conn.execute(
        f"""
        SELECT {_CASE_SELECT} {_CASE_FROM}
        WHERE c.lender_id = %s AND c.branch_id = %s AND c.track = 'FIELD' AND c.status = ANY(%s)
          AND NOT EXISTS (SELECT 1 FROM allocation a WHERE a.case_id = c.id AND a.state = 'ACTIVE')
        ORDER BY c.latest_score_value DESC NULLS LAST, c.dpd DESC, c.overdue_amount DESC, c.id DESC
        """,
        (lender_id, branch_id, OPEN_STATUSES),
    ).fetchall()


def _case_item(p: Principal, case: dict) -> dict:
    return {
        "case_id": case["id"],
        "case_version": case["version"],
        "borrower_name": _display_name(p, case["borrower_name"]),
        "loan_account_last4": case["loan_account_last4"],
        "asset_tag": case["asset_tag"],
    }


# --- Ending an allocation ----------------------------------------------------------------------------


def _bump_case(conn, case_id: UUID, version: int | None = None) -> dict | None:
    """Every allocation change bumps the case version; with `version`, a stale write returns None (R04-BR14)."""
    return conn.execute(
        "UPDATE collection_case SET version = version + 1 WHERE id = %s AND (%s::int IS NULL OR version = %s)"
        " RETURNING id, version, branch_id",
        (case_id, version, version),
    ).fetchone()


def _end(conn, *, lender_id, allocation_id, reason: str, now, actor_id, actor_role, bump=True) -> None:
    """ACTIVE → ENDED (State Machines, Allocation; R04-BR11). `bump=False` when the caller bumped the case."""
    row = conn.execute(
        "UPDATE allocation SET state = 'ENDED', ended_at = %s, end_reason = %s WHERE id = %s AND state = 'ACTIVE'"
        " RETURNING id, case_id, agent_id",
        (now, reason, allocation_id),
    ).fetchone()
    if row is None:
        return
    case = _bump_case(conn, row["case_id"]) if bump else conn.execute(
        "SELECT id, version, branch_id FROM collection_case WHERE id = %s", (row["case_id"],)
    ).fetchone()
    seq = audit.record(
        conn, lender_id=lender_id, actor_id=actor_id, actor_role=actor_role, action="ALLOCATION_ENDED",
        entity="allocation", entity_id=row["id"], org_unit_id=case["branch_id"], rule_ids=["R04-BR11"],
        payload={"case_id": row["case_id"], "agent_id": row["agent_id"], "end_reason": reason},
    )
    outbox.emit(
        conn, lender_id=lender_id, event_type="allocation.ended", entity="allocation", entity_id=row["id"],
        case_id=row["case_id"], case_version=case["version"], actor_id=actor_id, actor_role=actor_role,
        audit_seq=seq, payload={"reason": reason},
    )


def end_for_case(conn, *, lender_id, case_id, reason: str, now, actor_id, actor_role) -> None:
    """A paid or closed case leaves its agent; the case transition has bumped the version (State Machines E10)."""
    conn.execute("UPDATE allocation SET state = 'DISCARDED' WHERE case_id = %s AND state = 'PROPOSED'", (case_id,))
    for a in conn.execute("SELECT id FROM allocation WHERE case_id = %s AND state = 'ACTIVE'", (case_id,)).fetchall():
        _end(conn, lender_id=lender_id, allocation_id=a["id"], reason=reason, now=now,
             actor_id=actor_id, actor_role=actor_role, bump=False)


def end_for_agent(conn, p: Principal, agent_id: UUID, reason: str) -> None:
    """A deactivated agent's cases return to unassigned (R04-BR11 b); their proposals are dropped."""
    now = classification.effective_now(conn, p.lender_id)
    conn.execute("UPDATE allocation SET state = 'DISCARDED' WHERE agent_id = %s AND state = 'PROPOSED'", (agent_id,))
    for a in conn.execute(
        "SELECT id FROM allocation WHERE agent_id = %s AND state = 'ACTIVE' ORDER BY id FOR UPDATE", (agent_id,)
    ).fetchall():
        _end(conn, lender_id=p.lender_id, allocation_id=a["id"], reason=reason, now=now,
             actor_id=p.user_id, actor_role=p.role)


def sweep(conn, lender_id: UUID, now: datetime) -> None:
    """End the allocations of agents whose certificate and grace period have ended (R04-BR11 b, CR-04)."""
    today = now.astimezone(IST).date()
    rows = conn.execute(
        """
        SELECT a.id FROM allocation a JOIN agent_profile ap ON ap.user_id = a.agent_id
        WHERE a.lender_id = %(lender)s AND a.state = 'ACTIVE'
          AND NOT (coalesce(ap.iibf_valid_until >= %(today)s, false)
                   OR (ap.engaged_before_effective_date AND %(today)s < %(grace)s))
        ORDER BY a.id FOR UPDATE OF a
        """,
        {"lender": lender_id, "today": today, "grace": GRACE_ENDS},
    ).fetchall()
    for r in rows:
        _end(conn, lender_id=lender_id, allocation_id=r["id"], reason="CERT_ENDED", now=now,
             actor_id=SYSTEM_ACTOR_ID, actor_role="SYSTEM")


# --- O11 Run allocation -----------------------------------------------------------------------------


def run_allocation(conn, p: Principal, *, branch_id: UUID) -> dict:
    """Propose an agent for each unassigned field case of the branch; nothing is active yet (R04-BR3 – BR8)."""
    _branch(conn, p, branch_id)
    conn.execute("SELECT 1 FROM org_unit WHERE id = %s FOR UPDATE", (branch_id,))  # one run per branch at a time
    now = classification.effective_now(conn, p.lender_id)
    today = now.astimezone(IST).date()
    sweep(conn, p.lender_id, now)
    conn.execute(
        """UPDATE allocation a SET state = 'DISCARDED' FROM collection_case c
           WHERE c.id = a.case_id AND c.branch_id = %s AND a.state = 'PROPOSED'""",
        (branch_id,),
    )
    cases = _unassigned_cases(conn, p.lender_id, branch_id)
    agents = _agents(conn, p.lender_id, now, branch_id=branch_id)
    km = _distances(conn, {a["home_pincode"] for a in agents}, {c["pincode"] for c in cases})
    run_id, proposed_count = uuid4(), defaultdict(int)
    proposed, needs = [], []
    for case in cases:  # queue order: the riskiest case is placed first (R04-BR4)
        pool, failed = _pool(case, agents, today, proposed_count)
        if failed:
            needs.append({**_case_item(p, case), "reason": "NO_ELIGIBLE_AGENT", "failed_filter": failed})
            continue
        # Highest rank; then fewer open field cases; then the lower user ID (Catalogue §3.2 step 5).
        best = min(pool, key=lambda a: (-_rank(a, case, km), a["open_cases"], str(a["id"])))
        score = _rank(best, case, km)
        eligibility = _checks(case, best, today, best["open_cases"] + proposed_count[best["id"]])
        row = conn.execute(
            """INSERT INTO allocation (lender_id, case_id, agent_id, run_id, method, state, rank_score, eligibility,
                                       created_at, created_by)
               VALUES (%s, %s, %s, %s, 'GREEDY', 'PROPOSED', %s, %s, %s, %s) RETURNING id""",
            (p.lender_id, case["id"], best["id"], run_id, score, Jsonb(eligibility), now, p.user_id),
        ).fetchone()
        proposed_count[best["id"]] += 1
        proposed.append({
            "allocation_id": row["id"], **_case_item(p, case), "agent_id": best["id"],
            "agent_name": best["name"], "rank_score": score, "eligibility": eligibility,
        })
    seq = audit.record(
        conn, lender_id=p.lender_id, actor_id=p.user_id, actor_role=p.role, action="ALLOCATION_RUN",
        entity="org_unit", entity_id=branch_id, org_unit_id=branch_id, rule_ids=["R04-BR8"],
        payload={"run_id": run_id, "proposed": len(proposed), "needs_attention": len(needs)},
    )
    outbox.emit(
        conn, lender_id=p.lender_id, event_type="allocation.proposed", entity="org_unit", entity_id=branch_id,
        actor_id=p.user_id, actor_role=p.role, audit_seq=seq,
        payload={"run_id": run_id, "count": len(proposed), "needs_attention": len(needs)},
    )
    return {"run_id": run_id, "proposed": proposed, "needs_attention": needs}


# --- Making an allocation ACTIVE (O60, O12) ------------------------------------------------------------


class _ItemFailed(Exception):
    def __init__(self, code: str, message: str = "", failed_filter: str | None = None):
        super().__init__(message)
        self.code, self.message, self.failed_filter = code, message, failed_filter


def _lock_case(conn, case: dict, version: int) -> dict:
    """Borrower first, then case: the import's order, so the two cannot deadlock. Stale → STALE_VERSION."""
    conn.execute("SELECT 1 FROM borrower WHERE id = %s FOR NO KEY UPDATE", (case["borrower_id"],))
    bumped = _bump_case(conn, case["id"], version)
    if bumped is None:
        raise _ItemFailed("STALE_VERSION", "This case changed before your edit. Reload and try again.")
    return bumped


def _notice(conn, p: Principal, *, case_id: UUID, agent: dict, channel: str, now: datetime) -> dict:
    """Send AGENT_ASSIGNED through the Guard, or wait for the letter (R04-BR9, CR-03, CR-20).
    Return the allocation's notice fields; a blocked notice raises RULE_BLOCKED and stays on record."""
    if channel == "POST":
        borrower = conn.execute(
            "SELECT b.phone_enc, b.email_enc FROM borrower b JOIN collection_case c ON c.borrower_id = b.id"
            " WHERE c.id = %s", (case_id,),
        ).fetchone()
        if borrower["phone_enc"] is not None or borrower["email_enc"] is not None:
            raise _ItemFailed("RULE_BLOCKED", "A letter is only for a borrower with no phone or email (R04-BR9).")
        return {"notice_attempt_id": None, "notice_sent_at": None, "visitable_from": None}
    lender = conn.execute("SELECT name, gro_address FROM lender WHERE id = %s", (p.lender_id,)).fetchone()
    agency = agent["agency_id"] and conn.execute(
        "SELECT name, correspondence_address FROM agency WHERE id = %s", (agent["agency_id"],)
    ).fetchone()
    visitable = now + NOTICE_DELAY
    attempt, blocks = messages_service.record_message(
        conn, p, case_id=case_id, template_key="AGENT_ASSIGNED", channel=channel,
        extra={
            "agent_name": agent["name"],
            # An agent with no agency works for the lender itself.
            "agency_name": agency["name"] if agency else lender["name"],
            "agency_address": agency["correspondence_address"] if agency else lender["gro_address"],
            "agent_id_card": agent["id_card_no"],
            "visitable_from": f"{visitable.astimezone(IST):%d %b %Y, %I:%M %p}",
        },
    )
    if blocks:
        raise _ItemFailed("RULE_BLOCKED", " ".join(m for _, m in blocks))
    # A live notice goes a moment later. `notice_sent` fills the two times then, so no visit can start before it.
    sent_at = attempt["sent_at"]
    return {"notice_attempt_id": attempt["id"], "notice_sent_at": sent_at,
            "visitable_from": sent_at and sent_at + NOTICE_DELAY}


def notice_sent(conn, attempt: dict) -> None:
    """The notice went out: the 24 hours start now (R04-BR9, CR-03)."""
    conn.execute(
        "UPDATE allocation SET notice_channel = %s, notice_sent_at = %s, visitable_from = %s"
        " WHERE notice_attempt_id = %s AND state = 'ACTIVE' AND notice_sent_at IS NULL",
        (attempt["channel"], attempt["sent_at"], attempt["sent_at"] + NOTICE_DELAY, attempt["id"]),
    )


def notice_moved(conn, old_id: UUID, new_id: UUID) -> None:
    """The notice failed and goes again on the next channel, so the 24 hours wait for the new message."""
    conn.execute(
        "UPDATE allocation SET notice_attempt_id = %s, notice_sent_at = NULL, visitable_from = NULL"
        " WHERE notice_attempt_id = %s AND state = 'ACTIVE'", (new_id, old_id),
    )


def _activated(conn, p: Principal, *, allocation_id: UUID, case_id: UUID, agent_id: UUID, notice: dict,
               channel: str, now: datetime, action: str, rule_ids: list[str]) -> dict:
    # R13-BR1: snapshot initial exposure and bucket at confirmation so Fair Score uses allocation-time values.
    row = conn.execute(
        """UPDATE allocation SET state = 'ACTIVE', confirmed_by = %s, confirmed_at = %s, notice_channel = %s,
                  notice_attempt_id = %s, notice_sent_at = %s, visitable_from = %s,
                  overdue_at_allocation = c.overdue_amount, asset_tag_at_allocation = c.asset_tag
           FROM collection_case c
           WHERE allocation.id = %s AND c.id = allocation.case_id AND c.lender_id = allocation.lender_id
           RETURNING allocation.*""",
        (p.user_id, now, channel, notice["notice_attempt_id"], notice["notice_sent_at"],
         notice["visitable_from"], allocation_id),
    ).fetchone()
    # An open follow-up task goes to the new agent with the case (R11-BR5, R04-BR13).
    conn.execute("UPDATE agent_task SET agent_id = %s WHERE case_id = %s AND state = 'OPEN' AND kind <> 'CALL_REMINDER'",
                 (agent_id, case_id))
    version = conn.execute("SELECT version, branch_id FROM collection_case WHERE id = %s", (case_id,)).fetchone()
    seq = audit.record(
        conn, lender_id=p.lender_id, actor_id=p.user_id, actor_role=p.role, action=action, entity="allocation",
        entity_id=allocation_id, org_unit_id=version["branch_id"], rule_ids=rule_ids,
        reason=row["reason"],
        payload={"case_id": case_id, "agent_id": agent_id, "notice_channel": channel,
                 "visitable_from": notice["visitable_from"]},
    )
    outbox.emit(
        conn, lender_id=p.lender_id, event_type="allocation.confirmed", entity="allocation", entity_id=allocation_id,
        case_id=case_id, case_version=version["version"], actor_id=p.user_id, actor_role=p.role, audit_seq=seq,
        payload={"agent_id": agent_id, "visitable_from": notice["visitable_from"]},
    )
    return row


def _active_agent(conn, p: Principal, agent_id: UUID, now: datetime) -> dict | None:
    rows = _agents(conn, p.lender_id, now, agent_id=agent_id, lock=True)
    return rows[0] if rows else None


def confirm(conn, p: Principal, *, items: list[dict]) -> dict:
    """PROPOSED → ACTIVE with the notice; each item on its own, so one stale case keeps the rest (O60, R04-BR8)."""
    now = classification.effective_now(conn, p.lender_id)
    today = now.astimezone(IST).date()
    confirmed, failed = [], []
    for item in items:
        try:
            with conn.transaction():  # a savepoint: a failed item undoes only itself
                result = _confirm_one(conn, p, item, now, today)
        except _ItemFailed as e:
            result = e
        if isinstance(result, _ItemFailed):
            failed.append({"allocation_id": item["allocation_id"], "code": result.code, "message": result.message})
        else:
            confirmed.append(result)
    return {"confirmed": confirmed, "failed": failed}


def _confirm_one(conn, p: Principal, item: dict, now: datetime, today: date) -> dict | _ItemFailed:
    """Raise to undo the item; return a blocked notice instead, so its attempt stays on record (as for O6)."""
    a = conn.execute(
        "SELECT * FROM allocation WHERE id = %s AND lender_id = %s FOR UPDATE", (item["allocation_id"], p.lender_id)
    ).fetchone()
    case = a and conn.execute("SELECT * FROM collection_case WHERE id = %s", (a["case_id"],)).fetchone()
    if a is None or not case_in_scope(conn, p, case["branch_id"]):
        raise _ItemFailed("NOT_FOUND", "No such proposal.")
    if a["state"] != "PROPOSED":
        raise _ItemFailed("ALREADY_DONE", f"This proposal is {a['state']}.")
    agent = _active_agent(conn, p, a["agent_id"], now)
    if case["version"] != item["case_version"]:
        raise _ItemFailed("STALE_VERSION", "This case changed before your edit. Reload and try again.")
    _check_agent(case, agent, today)
    if case["status"] not in OPEN_STATUSES or case["track"] != "FIELD" or conn.execute(
        "SELECT 1 FROM allocation WHERE case_id = %s AND state = 'ACTIVE'", (case["id"],)
    ).fetchone():
        raise _ItemFailed("ALREADY_DONE", "The case is no longer waiting for an agent.")
    try:
        notice = _notice(conn, p, case_id=case["id"], agent=agent, channel=item["notice_channel"], now=now)
    except _ItemFailed as e:
        return e
    _lock_case(conn, case, item["case_version"])
    return _activated(conn, p, allocation_id=a["id"], case_id=case["id"], agent_id=agent["id"], notice=notice,
                      channel=item["notice_channel"], now=now, action="ALLOCATION_CONFIRMED",
                      rule_ids=["R04-BR8", "R04-BR9", "CR-03"])


def _check_agent(case: dict, agent: dict | None, today: date) -> None:
    """INELIGIBLE_AGENT names the first failed filter (R04-BR10)."""
    if agent is None:
        raise _ItemFailed("INELIGIBLE_AGENT", "The agent is not an active agent with a profile.")
    checks = _checks(case, agent, today, agent["open_cases"])
    failed = next((f for f in FILTERS if not checks[f]), None)
    if failed:
        raise _ItemFailed("INELIGIBLE_AGENT", FILTER_MESSAGES[failed], failed)


# --- O61 discard, O12 reassign, O62 posted-on ---------------------------------------------------------------


def discard(conn, p: Principal, *, allocation_ids: list[UUID]) -> dict:
    rows = conn.execute(
        """SELECT a.id, c.branch_id FROM allocation a JOIN collection_case c ON c.id = a.case_id
           WHERE a.id = ANY(%s) AND a.lender_id = %s AND a.state = 'PROPOSED' FOR UPDATE OF a""",
        (allocation_ids, p.lender_id),
    ).fetchall()
    ids = [r["id"] for r in rows if case_in_scope(conn, p, r["branch_id"])]
    conn.execute("UPDATE allocation SET state = 'DISCARDED' WHERE id = ANY(%s)", (ids,))
    return {"discarded": ids}


def reassign(conn, p: Principal, *, case_id: UUID, version: int, agent_id: UUID, reason: str,
             notice_channel: str) -> dict:
    """A manager moves a case; ACTIVE at once, with a fresh notice (O12, R04-BR8, BR11 a, BR12, BR14)."""
    if not reason.strip():
        raise field_error("reason", "REQUIRED", "Give a reason for the reassignment.")
    case = load_scoped_case(conn, p, case_id)
    if case["track"] != "FIELD" or case["status"] not in OPEN_STATUSES:
        raise ApiError(422, "RULE_BLOCKED", "Only open field cases are allocated.", rule_ids=["R04-BR1"])
    if case["version"] != version:
        raise ApiError(409, "STALE_VERSION", "This case changed before your edit. Reload and try again.")
    now = classification.effective_now(conn, p.lender_id)
    agent = _active_agent(conn, p, agent_id, now)
    current = conn.execute("SELECT * FROM allocation WHERE case_id = %s AND state = 'ACTIVE'", (case_id,)).fetchone()
    if current and current["agent_id"] == agent_id:
        raise ApiError(409, "ALREADY_DONE", "The case is already with this agent.")
    try:
        _check_agent(case, agent, now.astimezone(IST).date())
        notice = _notice(conn, p, case_id=case_id, agent=agent, channel=notice_channel, now=now)
        # After the notice, so a blocked notice leaves the version alone; the guarded bump still lets only
        # one of two concurrent reassigns through (R04-BR14).
        _lock_case(conn, case, version)
    except _ItemFailed as e:
        if e.code == "STALE_VERSION":
            raise ApiError(409, "STALE_VERSION", e.message) from None
        if e.code == "RULE_BLOCKED":
            conn.commit()  # the blocked notice stays on record, as for O6
            raise ApiError(422, "RULE_BLOCKED", e.message, rule_ids=["R04-BR9", "R15-BR5"]) from None
        raise ApiError(
            422, "INELIGIBLE_AGENT", "The agent fails a hard filter.",
            rule_ids=[*(["CR-04", "R15-BR5"] if e.failed_filter == "CERTIFICATE" else []), "R04-BR3", "R04-BR10"],
            errors=[{"field": "agent_id", "code": e.failed_filter or e.message, "message": e.message}],
        ) from None
    if current:
        _end(conn, lender_id=p.lender_id, allocation_id=current["id"], reason="REASSIGNED", now=now,
             actor_id=p.user_id, actor_role=p.role)
    conn.execute("UPDATE allocation SET state = 'DISCARDED' WHERE case_id = %s AND state = 'PROPOSED'", (case_id,))
    eligibility = _checks(case, agent, now.astimezone(IST).date(), agent["open_cases"])
    new = conn.execute(
        """INSERT INTO allocation (lender_id, case_id, agent_id, method, state, eligibility, reason, created_at,
                                   created_by)
           VALUES (%s, %s, %s, 'MANUAL', 'PROPOSED', %s, %s, %s, %s) RETURNING id""",
        (p.lender_id, case_id, agent_id, Jsonb(eligibility), reason.strip(), now, p.user_id),
    ).fetchone()
    return _activated(conn, p, allocation_id=new["id"], case_id=case_id, agent_id=agent_id, notice=notice,
                      channel=notice_channel, now=now, action="ALLOCATION_REASSIGNED",
                      rule_ids=["R04-BR11", "R04-BR12", "CR-03"])


def set_posted_on(conn, p: Principal, *, allocation_id: UUID, posted_on: date) -> dict:
    """A letter instead of SMS or email: visitable from 3 days after posting (O62, R04-BR9)."""
    a = conn.execute(
        "SELECT * FROM allocation WHERE id = %s AND lender_id = %s FOR UPDATE", (allocation_id, p.lender_id)
    ).fetchone()
    if a is None or a["state"] != "ACTIVE":
        raise ApiError(404, "NOT_FOUND", "No such active allocation.")
    case = load_scoped_case(conn, p, a["case_id"])
    if a["notice_channel"] != "POST" or a["notice_sent_at"] or a["posted_on"]:
        raise ApiError(409, "ALREADY_DONE", "A notice was already sent for this allocation.")
    if posted_on > classification.effective_today(conn, p.lender_id):
        raise field_error("posted_on", "IN_FUTURE", "The posting date cannot be in the future.")
    visitable = datetime.combine(posted_on, time(), IST) + POST_DELAY
    row = conn.execute(
        "UPDATE allocation SET posted_on = %s, visitable_from = %s WHERE id = %s RETURNING *",
        (posted_on, visitable, allocation_id),
    ).fetchone()
    audit.record(
        conn, lender_id=p.lender_id, actor_id=p.user_id, actor_role=p.role, action="ALLOCATION_LETTER_POSTED",
        entity="allocation", entity_id=allocation_id, org_unit_id=case["branch_id"], rule_ids=["R04-BR9", "CR-03"],
        payload={"case_id": a["case_id"], "posted_on": posted_on.isoformat(), "visitable_from": visitable},
    )
    return row


# --- O13 agents, O63 capacity, O64 needs attention ---------------------------------------------------------


def _agent_out(a: dict, today: date) -> dict:
    return {
        "id": a["id"], "name": a["name"], "branch_id": a["org_unit_id"], "open_cases": a["open_cases"],
        "capacity": a["capacity"], "skills": a["skills"], "cert_valid_until": a["iibf_valid_until"],
        "grace_ends": GRACE_ENDS if a["engaged_before_effective_date"] else None,
        "eligible": cert_ok(a, today), "performance": round(a["performance"], 3),
    }


def list_agents(conn, p: Principal, *, branch_id: UUID) -> list[dict]:
    _branch(conn, p, branch_id)
    now = classification.effective_now(conn, p.lender_id)
    sweep(conn, p.lender_id, now)
    today = now.astimezone(IST).date()
    return [_agent_out(a, today) for a in _agents(conn, p.lender_id, now, branch_id=branch_id)]


def set_capacity(conn, p: Principal, *, agent_id: UUID, capacity: int) -> dict:
    """The L2 edits an agent's capacity (O63, R04-BR5). Lowering it below the load suggests the newest
    cases for re-allocation in O64 (R04-BR11 c); nothing moves by itself."""
    if capacity < 0:
        raise ApiError(422, "OUT_OF_RANGE", "Capacity cannot be below 0.")
    now = classification.effective_now(conn, p.lender_id)
    agent = _active_agent(conn, p, agent_id, now)
    if agent is None:
        raise ApiError(404, "NOT_FOUND", "No such agent.")
    if agent["org_unit_id"] not in managed_unit_ids(conn, p):
        raise ApiError(403, "FORBIDDEN", "You do not have access to this agent.")
    conn.execute("UPDATE agent_profile SET capacity = %s WHERE user_id = %s", (capacity, agent_id))
    audit.record(
        conn, lender_id=p.lender_id, actor_id=p.user_id, actor_role=p.role, action="AGENT_CAPACITY_CHANGED",
        entity="agent_profile", entity_id=agent_id, org_unit_id=agent["org_unit_id"], rule_ids=["R04-BR5"],
        payload={"from": agent["capacity"], "to": capacity},
    )
    return _agent_out({**agent, "capacity": capacity}, now.astimezone(IST).date())


def needs_attention(conn, p: Principal, *, branch_id: UUID) -> list[dict]:
    """W05 "Needs attention" (O64, R04-BR10, BR11): suggestions only; nothing is moved here."""
    _branch(conn, p, branch_id)
    now = classification.effective_now(conn, p.lender_id)
    sweep(conn, p.lender_id, now)
    today = now.astimezone(IST).date()
    agents = _agents(conn, p.lender_id, now, branch_id=branch_id)
    out = []
    # Unassigned cases that no agent can take, or whose agent left (R04-BR10, BR11 b).
    no_proposals = defaultdict(int)
    for case in _unassigned_cases(conn, p.lender_id, branch_id):
        _, failed = _pool(case, agents, today, no_proposals)
        ended = conn.execute(
            "SELECT end_reason FROM allocation WHERE case_id = %s AND state = 'ENDED' ORDER BY ended_at DESC LIMIT 1",
            (case["id"],),
        ).fetchone()
        if failed:
            out.append({**_case_item(p, case), "reason": "NO_ELIGIBLE_AGENT", "failed_filter": failed})
        elif ended and ended["end_reason"] in ("AGENT_DEACTIVATED", "CERT_ENDED"):
            out.append({**_case_item(p, case), "reason": "AGENT_ENDED", "end_reason": ended["end_reason"]})
    # Allocated cases: idle for 7 days, or above a lowered capacity (newest first) (R04-BR11 c, d).
    active = conn.execute(
        f"""
        SELECT {_CASE_SELECT}, a.agent_id, a.confirmed_at, u.name AS agent_name, ap.capacity,
          GREATEST(
            (SELECT max(o.received_at) + %(shift)s FROM contact_outcome o
             WHERE o.case_id = c.id AND o.received_at + %(shift)s >= a.confirmed_at),
            (SELECT max(v.received_at) + %(shift)s FROM visit v
             WHERE v.case_id = c.id AND v.received_at + %(shift)s >= a.confirmed_at AND v.deleted_at IS NULL)
          ) AS last_activity
        {_CASE_FROM}
        JOIN allocation a ON a.case_id = c.id AND a.state = 'ACTIVE'
        JOIN app_user u ON u.id = a.agent_id JOIN agent_profile ap ON ap.user_id = a.agent_id
        WHERE c.lender_id = %(lender)s AND c.branch_id = %(branch)s
        ORDER BY a.agent_id, a.confirmed_at DESC, c.id
        """,
        # received_at is the real clock; shift it onto the lender's clock, as confirmed_at is.
        # shortcut: uses today's offset for older outcomes; exact once phone rows carry lender time (TK-14).
        {"lender": p.lender_id, "branch": branch_id,
         "shift": now - conn.execute("SELECT now() AS t").fetchone()["t"]},
    ).fetchall()
    held = defaultdict(int)
    for row in active:
        # Field activity includes both check-in visits and logged outcomes (R04-BR11).
        last = row["last_activity"] or row["confirmed_at"]
        item = {**_case_item(p, row), "agent_id": row["agent_id"], "agent_name": row["agent_name"]}
        if last <= now - timedelta(days=IDLE_DAYS):
            out.append({**item, "reason": "NO_ACTIVITY_7_DAYS", "last_activity": last})
        held[row["agent_id"]] += 1
    for agent_id, count in held.items():
        rows = [r for r in active if r["agent_id"] == agent_id]  # newest first
        over = count - rows[0]["capacity"]
        out += [{**_case_item(p, r), "agent_id": agent_id, "agent_name": r["agent_name"],
                 "reason": "CAPACITY_LOWERED"} for r in rows[:max(over, 0)]]
    return out
