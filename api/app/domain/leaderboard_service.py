"""Read-only Fair Score and Agent Leaderboard queries (O23, O79; R13-BR1 to R13-BR6, Business Rules §5.6)."""

from collections import defaultdict
from dataclasses import dataclass
from datetime import date, datetime, time, timedelta
from typing import Literal
from uuid import UUID

from ..core.errors import ApiError, field_error
from . import classification, settings_service
from .auth import Principal
from .classification import IST
from .scope import case_in_scope, managed_unit_ids

MIN_CASES_FOR_RANK = 5  # R13-BR3, R13-AC6
SEVEN_DAYS_S = 7 * 86400.0  # R13-BR1


@dataclass(frozen=True)
class PeriodWindow:
    period_start: datetime
    elapsed_end: datetime
    event_end: datetime
    today: date
    start_date: date
    end_date: date


def _period_window(
    conn,
    lender_id: UUID,
    period: Literal["CURRENT", "LAST_MONTH"],
) -> PeriodWindow:
    """Resolve IST period bounds on the lender's clock (R13-BR3)."""
    now = classification.effective_now(conn, lender_id)
    today = now.astimezone(IST).date()
    curr_month_start = today.replace(day=1)
    if period == "LAST_MONTH":
        end_date = curr_month_start - timedelta(days=1)
        start_date = end_date.replace(day=1)
        period_start = datetime.combine(start_date, time.min, IST)
        period_end = datetime.combine(curr_month_start, time.min, IST)
        return PeriodWindow(period_start, period_end, period_end, today, start_date, end_date)

    period_start = datetime.combine(curr_month_start, time.min, IST)
    day_end = datetime.combine(today + timedelta(days=1), time.min, IST)
    return PeriodWindow(period_start, now, max(now, day_end), today, curr_month_start, today)


def _validate_scope_unit(
    conn,
    p: Principal,
    unit_id: UUID | None,
    *,
    kind: Literal["BRANCH", "REGION"],
    param_name: str,
) -> dict | None:
    if unit_id is None:
        return None
    unit = conn.execute(
        "SELECT id, lender_id, kind, parent_id, name FROM org_unit WHERE id = %s",
        (unit_id,),
    ).fetchone()
    if p.role in ("AGENT", "L2"):
        if kind == "REGION" or unit_id != p.org_unit_id:
            raise ApiError(403, "FORBIDDEN", "You do not have access to this scope.")
        return unit
    if p.role == "L1":
        if kind == "REGION":
            if unit_id != p.org_unit_id:
                raise ApiError(403, "FORBIDDEN", "You do not have access to this region.")
            return unit
        if unit_id not in managed_unit_ids(conn, p):
            raise ApiError(403, "FORBIDDEN", "You do not have access to this branch.")
        return unit
    if unit is None:
        raise ApiError(404, "NOT_FOUND", f"No such {kind.lower()}.")
    if unit["lender_id"] != p.lender_id:
        raise ApiError(403, "FORBIDDEN", f"You do not have access to this {kind.lower()}.")
    if unit["kind"] != kind:
        raise field_error(param_name, "INVALID", f"{param_name} must refer to a {kind.lower()}.")
    return unit


def _scope_agents(
    conn,
    p: Principal,
    *,
    branch_id: UUID | None,
    region_id: UUID | None,
) -> list[dict]:
    _validate_scope_unit(conn, p, branch_id, kind="BRANCH", param_name="branch_id")
    _validate_scope_unit(conn, p, region_id, kind="REGION", param_name="region_id")

    where_parts = ["u.lender_id = %(lender)s", "u.role = 'AGENT'", "u.state = 'ACTIVE'"]
    params: dict = {"lender": p.lender_id, "branch_id": branch_id, "region_id": region_id}

    if p.role in ("AGENT", "L2"):
        where_parts.append("u.org_unit_id = %(self_unit)s")
        params["self_unit"] = p.org_unit_id
    elif p.role == "L1":
        where_parts.append("ou.parent_id = %(self_unit)s")
        params["self_unit"] = p.org_unit_id

    if branch_id is not None:
        where_parts.append("u.org_unit_id = %(branch_id)s")
    if region_id is not None:
        where_parts.append("ou.parent_id = %(region_id)s")

    return conn.execute(
        f"""
        SELECT u.id, u.name, u.org_unit_id AS branch_id,
               ou.name AS branch_name, ou.parent_id AS region_id, rg.name AS region_name
        FROM app_user u
        JOIN org_unit ou ON ou.id = u.org_unit_id AND ou.lender_id = u.lender_id
        LEFT JOIN org_unit rg ON rg.id = ou.parent_id AND rg.lender_id = u.lender_id
        WHERE {' AND '.join(where_parts)}
        ORDER BY ou.name, u.name, u.id
        """,
        params,
    ).fetchall()


def _attributed_conduct_disputes(
    conn,
    *,
    lender_id: UUID,
    agent_ids: list[UUID],
    period_start: datetime,
    event_end: datetime,
) -> dict[UUID, list[dict]]:
    """Attribute borrower-resolved AGENT_CONDUCT disputes to the agent holding the allocation (R13-BR1)."""
    if not agent_ids:
        return {}
    rows = conn.execute(
        """
        SELECT d.id, d.case_id, d.created_at, d.resolved_at,
               l.loan_account_last4,
               al_picked.agent_id,
               ae.seq AS audit_seq,
               ae.hash AS audit_hash
        FROM dispute d
        JOIN collection_case c ON c.id = d.case_id AND c.lender_id = d.lender_id
        JOIN loan_account l ON l.id = c.loan_account_id AND l.lender_id = d.lender_id
        JOIN LATERAL (
          SELECT al.agent_id
          FROM allocation al
          WHERE al.case_id = d.case_id
            AND al.lender_id = d.lender_id
            AND al.state IN ('ACTIVE', 'ENDED')
            AND al.confirmed_at <= COALESCE(d.resolved_at, d.created_at)
          ORDER BY
            (al.confirmed_at <= d.created_at AND (al.ended_at IS NULL OR al.ended_at >= d.created_at)) DESC,
            al.confirmed_at DESC
          LIMIT 1
        ) al_picked ON true
        LEFT JOIN LATERAL (
          SELECT e.seq, e.hash
          FROM audit_event e
          WHERE e.lender_id = d.lender_id
            AND e.entity = 'dispute'
            AND e.entity_id = d.id
            AND e.action = 'DISPUTE_RESOLVED'
          ORDER BY e.seq DESC
          LIMIT 1
        ) ae ON true
        WHERE d.lender_id = %s
          AND d.type = 'AGENT_CONDUCT'
          AND d.state = 'RESOLVED_FOR_BORROWER'
          AND d.deleted_at IS NULL
          AND d.resolved_at >= %s
          AND d.resolved_at < %s
          AND al_picked.agent_id = ANY(%s)
        ORDER BY d.resolved_at DESC, d.id DESC
        """,
        (lender_id, period_start, event_end, agent_ids),
    ).fetchall()
    out: dict[UUID, list[dict]] = defaultdict(list)
    for row in rows:
        out[row["agent_id"]].append(row)
    return out


def _compute_agent_rows(
    conn,
    *,
    lender_id: UUID,
    agents: list[dict],
    period_start: datetime,
    elapsed_end: datetime,
    event_end: datetime,
    cfg: dict,
) -> list[dict]:
    """Pure read-only calculation of R13-BR1..BR6 scores and supporting metrics (R13-BR5)."""
    if not agents:
        return []

    agent_ids = [a["id"] for a in agents]
    bucket_weights = cfg["weights"]
    violation_penalty = float(cfg["penalties"]["flagged_violation"])
    dispute_penalty = float(cfg["penalties"]["agent_conduct_dispute"])

    alloc_rows = conn.execute(
        """
        SELECT al.id, al.agent_id, al.case_id, al.confirmed_at, al.ended_at,
               al.overdue_at_allocation, al.asset_tag_at_allocation,
               c.overdue_amount AS case_overdue, c.asset_tag AS case_asset_tag
        FROM allocation al
        JOIN collection_case c ON c.id = al.case_id AND c.lender_id = al.lender_id
        WHERE al.lender_id = %(lender)s
          AND al.agent_id = ANY(%(agents)s)
          AND al.state IN ('ACTIVE', 'ENDED')
          AND c.deleted_at IS NULL
          AND (
            (al.confirmed_at < %(elapsed_end)s AND (al.ended_at IS NULL OR al.ended_at >= %(period_start)s))
            OR EXISTS (
              SELECT 1 FROM payment p
              WHERE p.lender_id = al.lender_id
                AND p.case_id = al.case_id
                AND p.credited_agent_id = al.agent_id
                AND p.state = 'CONFIRMED'
                AND p.deleted_at IS NULL
                AND p.confirmed_at >= %(period_start)s
                AND p.confirmed_at < %(event_end)s
            )
          )
        ORDER BY al.agent_id, al.case_id, al.confirmed_at ASC
        """,
        {
            "lender": lender_id,
            "agents": agent_ids,
            "period_start": period_start,
            "elapsed_end": elapsed_end,
            "event_end": event_end,
        },
    ).fetchall()

    credited_rows = conn.execute(
        """
        SELECT p.credited_agent_id AS agent_id, p.case_id,
               COALESCE(SUM(GREATEST(0, p.amount - p.excess_amount)), 0)::bigint AS applied_paise
        FROM payment p
        WHERE p.lender_id = %s
          AND p.credited_agent_id = ANY(%s)
          AND p.state = 'CONFIRMED'
          AND p.deleted_at IS NULL
          AND p.confirmed_at >= %s
          AND p.confirmed_at < %s
        GROUP BY p.credited_agent_id, p.case_id
        """,
        (lender_id, agent_ids, period_start, event_end),
    ).fetchall()
    credited_by_pair = {(r["agent_id"], r["case_id"]): int(r["applied_paise"]) for r in credited_rows}

    missing_snap_case_ids = list({r["case_id"] for r in alloc_rows if r["overdue_at_allocation"] is None})
    post_payments_by_case: dict[UUID, list[tuple[datetime, int]]] = defaultdict(list)
    if missing_snap_case_ids:
        for pr in conn.execute(
            """
            SELECT case_id, confirmed_at, GREATEST(0, amount - excess_amount)::bigint AS applied_paise
            FROM payment
            WHERE lender_id = %s AND case_id = ANY(%s) AND state = 'CONFIRMED' AND deleted_at IS NULL
            """,
            (lender_id, missing_snap_case_ids),
        ).fetchall():
            post_payments_by_case[pr["case_id"]].append((pr["confirmed_at"], int(pr["applied_paise"])))

    violation_counts = {
        r["agent_id"]: int(r["n"])
        for r in conn.execute(
            """
            SELECT agent_id, COUNT(*)::int AS n FROM (
              SELECT v.agent_id
              FROM visit v
              WHERE v.lender_id = %(lender)s
                AND v.agent_id = ANY(%(agents)s)
                AND v.sync_result = 'FLAGGED_VIOLATION'
                AND v.deleted_at IS NULL
                AND COALESCE(v.gps_time, v.device_time, v.received_at) >= %(start)s
                AND COALESCE(v.gps_time, v.device_time, v.received_at) < %(end)s
              UNION ALL
              SELECT p.credited_agent_id AS agent_id
              FROM payment p
              WHERE p.lender_id = %(lender)s
                AND p.source = 'CASH'
                AND p.credited_agent_id = ANY(%(agents)s)
                AND p.sync_result = 'FLAGGED_VIOLATION'
                AND p.deleted_at IS NULL
                AND COALESCE(p.collected_at, p.created_at) >= %(start)s
                AND COALESCE(p.collected_at, p.created_at) < %(end)s
            ) t
            GROUP BY agent_id
            """,
            {"lender": lender_id, "agents": agent_ids, "start": period_start, "end": event_end},
        ).fetchall()
    }

    disputes_by_agent = _attributed_conduct_disputes(
        conn, lender_id=lender_id, agent_ids=agent_ids, period_start=period_start, event_end=event_end,
    )

    visit_stats = {
        r["agent_id"]: (int(r["total_v"]), int(r["verified_v"]))
        for r in conn.execute(
            """
            SELECT agent_id,
                   COUNT(*)::int AS total_v,
                   COUNT(*) FILTER (
                     WHERE sync_result = 'APPLIED' AND review_state IN ('NOT_FLAGGED', 'ACCEPTED')
                   )::int AS verified_v
            FROM visit
            WHERE lender_id = %s
              AND agent_id = ANY(%s)
              AND deleted_at IS NULL
              AND COALESCE(gps_time, device_time, received_at) >= %s
              AND COALESCE(gps_time, device_time, received_at) < %s
            GROUP BY agent_id
            """,
            (lender_id, agent_ids, period_start, event_end),
        ).fetchall()
    }
    call_stats = {
        r["agent_id"]: int(r["n"])
        for r in conn.execute(
            """
            SELECT requested_by AS agent_id, COUNT(*)::int AS n
            FROM contact_attempt
            WHERE lender_id = %s
              AND kind = 'CALL'
              AND requested_by = ANY(%s)
              AND status IN ('STARTED', 'COMPLETED')
              AND created_at >= %s
              AND created_at < %s
            GROUP BY requested_by
            """,
            (lender_id, agent_ids, period_start, event_end),
        ).fetchall()
    }
    promise_stats = {
        r["agent_id"]: (int(r["kept_n"]), int(r["total_n"]))
        for r in conn.execute(
            """
            SELECT created_by AS agent_id,
                   COUNT(*) FILTER (WHERE state = 'KEPT')::int AS kept_n,
                   COUNT(*)::int AS total_n
            FROM promise_to_pay
            WHERE lender_id = %s
              AND created_by = ANY(%s)
              AND deleted_at IS NULL
              AND state IN ('KEPT', 'PARTIALLY_KEPT', 'BROKEN')
              AND COALESCE(judged_at, deadline_at) >= %s
              AND COALESCE(judged_at, deadline_at) < %s
            GROUP BY created_by
            """,
            (lender_id, agent_ids, period_start, event_end),
        ).fetchall()
    }

    by_agent_case: dict[tuple[UUID, UUID], list[dict]] = defaultdict(list)
    for row in alloc_rows:
        by_agent_case[(row["agent_id"], row["case_id"])].append(row)

    distinct_cases_by_agent: dict[UUID, set[UUID]] = defaultdict(set)
    for agent_id, case_id in by_agent_case:
        distinct_cases_by_agent[agent_id].add(case_id)

    total_credited_by_agent: dict[UUID, int] = defaultdict(int)
    for (agent_id, _case_id), amt in credited_by_pair.items():
        total_credited_by_agent[agent_id] += amt

    results = []
    for agent in agents:
        aid = agent["id"]
        weighted_sum = 0.0
        counted_cases = 0

        for case_id in distinct_cases_by_agent[aid]:
            allocs = by_agent_case[(aid, case_id)]
            first_al = allocs[0]
            overlap_s = 0.0
            for al in allocs:
                start_t = max(al["confirmed_at"], period_start)
                end_t = min(al["ended_at"] or elapsed_end, elapsed_end)
                if end_t > start_t:
                    overlap_s += (end_t - start_t).total_seconds()

            paid_paise = credited_by_pair.get((aid, case_id), 0)
            if overlap_s < SEVEN_DAYS_S and paid_paise <= 0:
                continue

            counted_cases += 1
            overdue_when_allocated = first_al["overdue_at_allocation"]
            if overdue_when_allocated is None:
                added_back = sum(
                    amt for paid_at_ts, amt in post_payments_by_case.get(case_id, ()) if paid_at_ts >= first_al["confirmed_at"]
                )
                overdue_when_allocated = int(first_al["case_overdue"]) + added_back

            tag = first_al["asset_tag_at_allocation"] or first_al["case_asset_tag"]
            w = float(bucket_weights.get(tag, 1.0))
            r = min(1.0, paid_paise / float(overdue_when_allocated)) if overdue_when_allocated > 0 else 0.0
            weighted_sum += w * r

        # R13-BR1, Business Rules §5.6: fair_score = max(0, 100 * SUM(r * w) / |counted cases| - penalties).
        base_score = (weighted_sum / counted_cases) * 100.0 if counted_cases > 0 else 0.0
        v_count = violation_counts.get(aid, 0)
        d_count = len(disputes_by_agent.get(aid, ()))
        fair_score = max(0.0, round(base_score - violation_penalty * v_count - dispute_penalty * d_count, 2))

        total_v, verified_v = visit_stats.get(aid, (0, 0))
        total_calls = call_stats.get(aid, 0)
        total_alloc_cases = len(distinct_cases_by_agent[aid])
        contacts_per_case = round((total_v + total_calls) / total_alloc_cases, 2) if total_alloc_cases > 0 else 0.0
        kept_n, ptp_total = promise_stats.get(aid, (0, 0))
        promise_kept_rate = round(kept_n / ptp_total, 4) if ptp_total > 0 else None

        results.append(
            {
                "agent_id": aid,
                "agent_name": agent["name"],
                "branch_id": agent["branch_id"],
                "branch_name": agent["branch_name"],
                "region_id": agent["region_id"],
                "region_name": agent["region_name"],
                "fair_score": fair_score,
                "counted_cases": counted_cases,
                "total_allocated_cases": total_alloc_cases,
                "ranked": counted_cases >= MIN_CASES_FOR_RANK,
                "rank": None,
                "rank_label": "",
                "violation_count": v_count,
                "dispute_count": d_count,
                "confirmed_amount_paise": total_credited_by_agent[aid],
                "promise_kept_rate": promise_kept_rate,
                "promise_kept": kept_n,
                "promise_total": ptp_total,
                "verified_visits": verified_v,
                "contacts_per_case": contacts_per_case,
            }
        )

    ranked_rows = [r for r in results if r["ranked"]]
    unranked_rows = [r for r in results if not r["ranked"]]

    ranked_rows.sort(
        key=lambda r: (-r["fair_score"], -r["confirmed_amount_paise"], -r["counted_cases"], r["agent_name"], str(r["agent_id"]))
    )
    unranked_rows.sort(
        key=lambda r: (-r["confirmed_amount_paise"], -r["counted_cases"], r["agent_name"], str(r["agent_id"]))
    )

    total_ranked = len(ranked_rows)
    prev_score: float | None = None
    prev_rank = 0
    for idx, row in enumerate(ranked_rows):
        if prev_score is not None and row["fair_score"] == prev_score:
            rank = prev_rank
        else:
            rank = idx + 1
            prev_score = row["fair_score"]
            prev_rank = rank
        row["rank"] = rank
        row["rank_label"] = f"{rank} of {total_ranked}"

    for row in unranked_rows:
        row["rank"] = None
        row["rank_label"] = "not ranked (fewer than 5 cases)"

    return ranked_rows + unranked_rows


def _weekly_trend(
    conn,
    *,
    lender_id: UUID,
    agent_row: dict,
    win: PeriodWindow,
    cfg: dict,
) -> list[dict]:
    """Compute up to 4 weekly MTD checkpoints for M13 trend chart without storing scores (R13-BR5)."""
    checkpoints: list[date] = []
    d = min(win.end_date, win.start_date + timedelta(days=6))
    while d < win.end_date and len(checkpoints) < 3:
        checkpoints.append(d)
        d = d + timedelta(days=7)
    checkpoints.append(win.end_date)

    trend = []
    for idx, ckpt_date in enumerate(checkpoints, start=1):
        ckpt_day_end = datetime.combine(ckpt_date + timedelta(days=1), time.min, IST)
        ckpt_elapsed = min(win.elapsed_end, ckpt_day_end)
        row = _compute_agent_rows(
            conn,
            lender_id=lender_id,
            agents=[agent_row],
            period_start=win.period_start,
            elapsed_end=ckpt_elapsed,
            event_end=ckpt_day_end if ckpt_date < win.end_date else max(win.elapsed_end, ckpt_day_end),
            cfg=cfg,
        )[0]
        trend.append(
            {
                "label": f"W{idx}",
                "as_of_date": ckpt_date.isoformat(),
                "fair_score": row["fair_score"],
                "confirmed_amount_paise": row["confirmed_amount_paise"],
                "counted_cases": row["counted_cases"],
            }
        )
    return trend


def get_leaderboard(
    conn,
    p: Principal,
    *,
    period: Literal["CURRENT", "LAST_MONTH"] = "CURRENT",
    branch_id: UUID | None = None,
    region_id: UUID | None = None,
) -> dict:
    """Return W13 ranked/unranked rows for managers or anonymised M13 progress for AGENT (O23, R13-BR1..BR6)."""
    version, cfg = settings_service.fair_score_weights(conn, p.lender_id)
    win = _period_window(conn, p.lender_id, period)
    agents = _scope_agents(conn, p, branch_id=branch_id, region_id=region_id)
    computed = _compute_agent_rows(
        conn,
        lender_id=p.lender_id,
        agents=agents,
        period_start=win.period_start,
        elapsed_end=win.elapsed_end,
        event_end=win.event_end,
        cfg=cfg,
    )
    total_ranked = sum(1 for r in computed if r["ranked"])
    lender = conn.execute("SELECT is_synthetic, demo_mode FROM lender WHERE id = %s", (p.lender_id,)).fetchone()
    base = {
        "period": period,
        "from_date": win.start_date.isoformat(),
        "to_date": win.end_date.isoformat(),
        "weights_version": version,
        "weights": cfg,
        "min_cases_for_rank": MIN_CASES_FOR_RANK,
        "total_ranked": total_ranked,
        "is_synthetic": bool(lender and lender["is_synthetic"]),
        "demo_mode": bool(lender and lender["demo_mode"]),
    }

    if p.role == "AGENT":
        me_row = next((r for r in computed if r["agent_id"] == p.user_id), None)
        agent_meta = next((a for a in agents if a["id"] == p.user_id), None)
        if me_row is None or agent_meta is None:
            raise ApiError(403, "FORBIDDEN", "No active agent profile in this branch.")
        me_out = {k: v for k, v in me_row.items() if k != "agent_name"}
        me_out["total_ranked"] = total_ranked
        score_spread = sorted(
            [
                {
                    "score": r["fair_score"],
                    "ranked": r["ranked"],
                    "is_me": r["agent_id"] == p.user_id,
                }
                for r in computed
            ],
            key=lambda item: (-item["score"], not item["is_me"]),
        )
        weekly_trend = _weekly_trend(conn, lender_id=p.lender_id, agent_row=agent_meta, win=win, cfg=cfg)
        return {
            **base,
            "view": "AGENT",
            "me": me_out,
            "score_spread": score_spread,
            "weekly_trend": weekly_trend,
        }

    return {
        **base,
        "view": "MANAGER",
        "rows": computed,
    }


def summarize_for_dashboard(
    conn,
    p: Principal,
    *,
    branch_id: UUID | None = None,
    region_id: UUID | None = None,
) -> dict:
    """Compact R13 summary embedded in W02 O2 response."""
    board = get_leaderboard(conn, p, period="CURRENT", branch_id=branch_id, region_id=region_id)
    return {
        "weights_version": board["weights_version"],
        "total_ranked": board["total_ranked"],
        "rows": board.get("rows", []),
    }


def get_agent_events(
    conn,
    p: Principal,
    *,
    agent_id: UUID,
    period: Literal["CURRENT", "LAST_MONTH"] = "CURRENT",
) -> dict:
    """Return confirmed payments and penalty events with audit hashes for one agent (O79, R13-AC3)."""
    target = conn.execute(
        """
        SELECT u.id, u.lender_id, u.role, u.org_unit_id, u.name, ou.name AS branch_name
        FROM app_user u
        LEFT JOIN org_unit ou ON ou.id = u.org_unit_id AND ou.lender_id = u.lender_id
        WHERE u.id = %s
        """,
        (agent_id,),
    ).fetchone()
    if target is None or target["role"] != "AGENT":
        if target is not None and target["lender_id"] != p.lender_id:
            raise ApiError(403, "FORBIDDEN", "You do not have access to this agent.")
        raise ApiError(404, "NOT_FOUND", "No such agent.")
    if target["lender_id"] != p.lender_id:
        raise ApiError(403, "FORBIDDEN", "You do not have access to this agent.")

    if p.role == "AGENT":
        if target["id"] != p.user_id:
            raise ApiError(403, "FORBIDDEN", "You can view only your own progress evidence.")
    elif not case_in_scope(conn, p, target["org_unit_id"]):
        raise ApiError(403, "FORBIDDEN", "You do not have access to this agent.")

    version, cfg = settings_service.fair_score_weights(conn, p.lender_id)
    win = _period_window(conn, p.lender_id, period)

    payment_rows = conn.execute(
        """
        SELECT p.id, p.case_id, p.source, p.amount, p.excess_amount, p.confirmed_at, p.bank_ref,
               p.gateway_payment_id, l.loan_account_last4,
               ae.seq AS audit_seq, ae.hash AS audit_hash
        FROM payment p
        JOIN collection_case c ON c.id = p.case_id AND c.lender_id = p.lender_id
        JOIN loan_account l ON l.id = c.loan_account_id AND l.lender_id = p.lender_id
        LEFT JOIN LATERAL (
          SELECT e.seq, e.hash
          FROM audit_event e
          WHERE e.lender_id = p.lender_id
            AND e.entity = 'payment'
            AND e.entity_id = p.id
            AND e.action = 'PAYMENT_CONFIRMED'
          ORDER BY e.seq DESC
          LIMIT 1
        ) ae ON true
        WHERE p.lender_id = %s
          AND p.credited_agent_id = %s
          AND p.state = 'CONFIRMED'
          AND p.deleted_at IS NULL
          AND p.confirmed_at >= %s
          AND p.confirmed_at < %s
        ORDER BY p.confirmed_at DESC, p.id DESC
        """,
        (p.lender_id, agent_id, win.period_start, win.event_end),
    ).fetchall()

    visit_cash_penalties = conn.execute(
        """
        SELECT 'FLAGGED_VIOLATION'::text AS kind, 'visit'::text AS entity, v.id AS entity_id, v.case_id,
               l.loan_account_last4, v.rule_ids,
               COALESCE(v.gps_time, v.device_time, v.received_at) AS occurred_at,
               ae.seq AS audit_seq, ae.hash AS audit_hash
        FROM visit v
        JOIN collection_case c ON c.id = v.case_id AND c.lender_id = v.lender_id
        JOIN loan_account l ON l.id = c.loan_account_id AND l.lender_id = v.lender_id
        LEFT JOIN LATERAL (
          SELECT e.seq, e.hash
          FROM audit_event e
          WHERE e.lender_id = v.lender_id
            AND e.entity = 'visit'
            AND e.entity_id = v.id
            AND e.action = 'VISIT_RECORDED'
          ORDER BY e.seq DESC
          LIMIT 1
        ) ae ON true
        WHERE v.lender_id = %(lender)s
          AND v.agent_id = %(agent)s
          AND v.sync_result = 'FLAGGED_VIOLATION'
          AND v.deleted_at IS NULL
          AND COALESCE(v.gps_time, v.device_time, v.received_at) >= %(start)s
          AND COALESCE(v.gps_time, v.device_time, v.received_at) < %(end)s

        UNION ALL

        SELECT 'FLAGGED_VIOLATION'::text AS kind, 'payment'::text AS entity, pay.id AS entity_id, pay.case_id,
               l.loan_account_last4, ARRAY['CR-19']::text[] AS rule_ids,
               COALESCE(pay.collected_at, pay.created_at) AS occurred_at,
               ae.seq AS audit_seq, ae.hash AS audit_hash
        FROM payment pay
        JOIN collection_case c ON c.id = pay.case_id AND c.lender_id = pay.lender_id
        JOIN loan_account l ON l.id = c.loan_account_id AND l.lender_id = pay.lender_id
        LEFT JOIN LATERAL (
          SELECT e.seq, e.hash
          FROM audit_event e
          WHERE e.lender_id = pay.lender_id
            AND e.entity = 'payment'
            AND e.entity_id = pay.id
            AND e.action = 'CASH_RECORDED'
          ORDER BY e.seq DESC
          LIMIT 1
        ) ae ON true
        WHERE pay.lender_id = %(lender)s
          AND pay.source = 'CASH'
          AND pay.credited_agent_id = %(agent)s
          AND pay.sync_result = 'FLAGGED_VIOLATION'
          AND pay.deleted_at IS NULL
          AND COALESCE(pay.collected_at, pay.created_at) >= %(start)s
          AND COALESCE(pay.collected_at, pay.created_at) < %(end)s

        ORDER BY occurred_at DESC, entity_id DESC
        """,
        {"lender": p.lender_id, "agent": agent_id, "start": win.period_start, "end": win.event_end},
    ).fetchall()

    dispute_penalties = _attributed_conduct_disputes(
        conn, lender_id=p.lender_id, agent_ids=[agent_id], period_start=win.period_start, event_end=win.event_end,
    ).get(agent_id, [])

    violation_points = float(cfg["penalties"]["flagged_violation"])
    dispute_points = float(cfg["penalties"]["agent_conduct_dispute"])

    penalties = [
        {
            "kind": row["kind"],
            "entity": row["entity"],
            "entity_id": row["entity_id"],
            "case_id": row["case_id"],
            "loan_account_last4": row["loan_account_last4"],
            "rule_ids": row["rule_ids"] or [],
            "points": violation_points,
            "occurred_at": row["occurred_at"],
            "audit_seq": int(row["audit_seq"]) if row["audit_seq"] is not None else None,
            "audit_hash": bytes(row["audit_hash"]).hex() if row["audit_hash"] is not None else None,
        }
        for row in visit_cash_penalties
    ] + [
        {
            "kind": "AGENT_CONDUCT_DISPUTE",
            "entity": "dispute",
            "entity_id": row["id"],
            "case_id": row["case_id"],
            "loan_account_last4": row["loan_account_last4"],
            "rule_ids": ["R13-BR1"],
            "points": dispute_points,
            "occurred_at": row["resolved_at"],
            "audit_seq": int(row["audit_seq"]) if row["audit_seq"] is not None else None,
            "audit_hash": bytes(row["audit_hash"]).hex() if row["audit_hash"] is not None else None,
        }
        for row in dispute_penalties
    ]
    penalties.sort(key=lambda item: item["occurred_at"], reverse=True)

    payments = [
        {
            "id": row["id"],
            "case_id": row["case_id"],
            "loan_account_last4": row["loan_account_last4"],
            "source": row["source"],
            "amount_paise": int(row["amount"]),
            "applied_paise": max(0, int(row["amount"]) - int(row["excess_amount"])),
            "confirmed_at": row["confirmed_at"],
            "bank_ref": row["bank_ref"],
            "gateway_payment_id": row["gateway_payment_id"],
            "audit_seq": int(row["audit_seq"]) if row["audit_seq"] is not None else None,
            "audit_hash": bytes(row["audit_hash"]).hex() if row["audit_hash"] is not None else None,
        }
        for row in payment_rows
    ]

    return {
        "agent": {
            "id": target["id"],
            "branch_id": target["org_unit_id"],
            "branch_name": target["branch_name"],
            **({"name": target["name"]} if p.role != "AGENT" else {}),
        },
        "period": period,
        "from_date": win.start_date.isoformat(),
        "to_date": win.end_date.isoformat(),
        "weights_version": version,
        "payments": payments,
        "penalties": penalties,
    }
