"""W02 Executive, Regional, and Branch Dashboard queries and live SSE stream (O2, O49; R12-BR1 to R12-BR4)."""

import json
from collections.abc import AsyncIterator
from dataclasses import dataclass
from datetime import UTC, date, datetime, time, timedelta
from urllib.parse import urlencode
from uuid import UUID

import psycopg
from psycopg.rows import dict_row

from ..core.errors import ApiError, field_error
from . import classification, leaderboard_service, pii, settings_service
from .auth import Principal
from .classification import IST
from .scope import managed_unit_ids

AGEING_BUCKETS = ("SMA_0", "SMA_1", "SMA_2", "NPA")
AGEING_LABELS = {"SMA_0": "SMA-0", "SMA_1": "SMA-1", "SMA_2": "SMA-2", "NPA": "NPA"}
NUDGE_BILLABLE_STATUSES = ("SENT", "DELIVERED", "READ", "SIMULATED", "UNKNOWN")
LIVE_EVENT_TYPES = ("visit.recorded", "payment.confirmed", "call.completed")
VERIFIED_PIN_SQL = "v.deleted_at IS NULL AND v.sync_result = 'APPLIED' AND v.review_state IN ('NOT_FLAGGED', 'ACCEPTED')"

_BUCKET_RANK_SQL = (
    "CASE {expr}"
    " WHEN 'STANDARD' THEN 0"
    " WHEN 'SMA_0' THEN 1"
    " WHEN 'SMA_1' THEN 2"
    " WHEN 'SMA_2' THEN 3"
    " WHEN 'NPA' THEN 4"
    " ELSE NULL END"
)


@dataclass(frozen=True)
class DashboardWindow:
    now: datetime
    today: date
    start_date: date
    end_date: date
    period_start: datetime
    period_end: datetime
    today_start: datetime
    today_end: datetime
    offset: timedelta
    is_synthetic: bool
    demo_mode: bool


@dataclass(frozen=True)
class ScopeFilter:
    where_sql: str
    params: dict
    unit_row: dict | None
    pf_row: dict | None
    drill_base: dict[str, str]
    allowed_branch_ids: set[UUID] | None


@dataclass(frozen=True)
class LiveStreamContext:
    lender_id: UUID
    role: str
    allowed_branch_ids: set[UUID] | None
    resume_seq: int | None
    dsn: str


def _drilldown(operation: str, path: str, web_base: str, params: dict[str, object]) -> dict:
    clean = {k: str(v) for k, v in params.items() if v is not None}
    qs = f"?{urlencode(clean)}" if clean else ""
    return {"operation": operation, "path": f"{path}{qs}", "web_route": f"{web_base}{qs}", "params": clean}


def _resolve_period(conn, lender_id: UUID, from_date: date | None, to_date: date | None) -> DashboardWindow:
    lender = conn.execute(
        "SELECT demo_mode, simulated_offset, is_synthetic FROM lender WHERE id = %s",
        (lender_id,),
    ).fetchone()
    now = classification.effective_now(conn, lender_id)
    today = now.astimezone(IST).date()
    start_date = from_date or today.replace(day=1)
    end_date = to_date or today
    if start_date > end_date:
        raise field_error("from", "INVALID", "Start date must be on or before end date.")
    offset = lender["simulated_offset"] if lender and lender["demo_mode"] and lender["simulated_offset"] else timedelta(0)
    today_start = datetime.combine(today, time.min, IST)
    return DashboardWindow(
        now=now,
        today=today,
        start_date=start_date,
        end_date=end_date,
        period_start=datetime.combine(start_date, time.min, IST),
        period_end=datetime.combine(end_date + timedelta(days=1), time.min, IST),
        today_start=today_start,
        today_end=today_start + timedelta(days=1),
        offset=offset,
        is_synthetic=bool(lender and lender["is_synthetic"]),
        demo_mode=bool(lender and lender["demo_mode"]),
    )


def _resolve_filters(
    conn,
    p: Principal,
    *,
    org_unit_id: UUID | None,
    portfolio_id: UUID | None,
) -> ScopeFilter:
    unit_row = None
    if org_unit_id is not None:
        unit_row = conn.execute(
            "SELECT id, lender_id, kind, parent_id, name FROM org_unit WHERE id = %s",
            (org_unit_id,),
        ).fetchone()
        if p.org_unit_id is not None:
            if org_unit_id not in managed_unit_ids(conn, p):
                raise ApiError(403, "FORBIDDEN", "You do not have access to this org unit.")
        elif unit_row is None:
            raise ApiError(404, "NOT_FOUND", "No such org unit.")
        elif unit_row["lender_id"] != p.lender_id:
            raise ApiError(403, "FORBIDDEN", "You do not have access to this org unit.")

    pf_row = None
    if portfolio_id is not None:
        pf_row = conn.execute(
            "SELECT id, lender_id, code, name, product FROM portfolio WHERE id = %s",
            (portfolio_id,),
        ).fetchone()
        if pf_row is None:
            raise ApiError(404, "NOT_FOUND", "No such portfolio.")
        if pf_row["lender_id"] != p.lender_id:
            raise ApiError(403, "FORBIDDEN", "You do not have access to this portfolio.")

    # R12-BR2: L2 sees own branch only; L1 sees branches in their region strictly (excluding unmapped cases); EXEC whole lender.
    parts = ["c.lender_id = %(lender)s", "c.deleted_at IS NULL"]
    params: dict = {"lender": p.lender_id}
    drill_base: dict[str, str] = {}
    allowed_branch_ids: set[UUID] | None = None

    if p.role == "L2":
        parts.append("c.branch_id = %(scope_branch)s")
        params["scope_branch"] = p.org_unit_id
        allowed_branch_ids = {p.org_unit_id} if p.org_unit_id else set()
    elif p.role == "L1":
        branch_ids = [uid for uid in managed_unit_ids(conn, p) if uid != p.org_unit_id]
        parts.append("c.branch_id = ANY(%(scope_branches)s)")
        params["scope_branches"] = branch_ids
        allowed_branch_ids = set(branch_ids)

    if unit_row is not None:
        params["filter_unit_id"] = unit_row["id"]
        if unit_row["kind"] == "BRANCH":
            parts.append("c.branch_id = %(filter_unit_id)s")
            drill_base["branch_id"] = str(unit_row["id"])
            allowed_branch_ids = {unit_row["id"]}
        else:
            branch_rows = conn.execute(
                "SELECT id FROM org_unit WHERE lender_id = %s AND kind = 'BRANCH' AND parent_id = %s",
                (p.lender_id, unit_row["id"]),
            ).fetchall()
            region_branches = [r["id"] for r in branch_rows]
            parts.append("c.branch_id = ANY(%(filter_region_branches)s)")
            params["filter_region_branches"] = region_branches
            drill_base["region_id"] = str(unit_row["id"])
            allowed_branch_ids = set(region_branches)
    elif p.role == "L2" and p.org_unit_id is not None:
        drill_base["branch_id"] = str(p.org_unit_id)

    if pf_row is not None:
        parts.append("c.portfolio_id = %(filter_portfolio_id)s")
        params["filter_portfolio_id"] = pf_row["id"]
        drill_base["portfolio_id"] = str(pf_row["id"])

    return ScopeFilter(
        where_sql=" AND ".join(parts),
        params=params,
        unit_row=unit_row,
        pf_row=pf_row,
        drill_base=drill_base,
        allowed_branch_ids=allowed_branch_ids,
    )


def _rate_metrics_sql(where_sql: str, group_select: str | None, group_by: str | None) -> str:
    to_rank = _BUCKET_RANK_SQL.format(expr="e.payload->>'to_asset_tag'")
    from_rank = _BUCKET_RANK_SQL.format(expr="e.payload->>'from_asset_tag'")
    sel = f"{group_select}," if group_select else ""
    grp = f"GROUP BY {group_by}" if group_by else ""
    return f"""
    WITH base_cases AS (
      SELECT c.id, c.lender_id, c.branch_id, c.portfolio_id,
             c.status, c.close_reason, c.asset_tag, c.overdue_amount,
             c.opened_at, c.paid_at, c.closed_at, c.reopened_at,
             ou.parent_id AS region_id
      FROM collection_case c
      LEFT JOIN org_unit ou ON ou.id = c.branch_id AND ou.lender_id = c.lender_id
      WHERE {where_sql}
    ),
    case_payments AS (
      SELECT p.case_id,
             COALESCE(SUM(GREATEST(0, p.amount - p.excess_amount))
               FILTER (WHERE p.confirmed_at >= %(period_start)s AND p.confirmed_at < %(period_end)s), 0)::bigint AS paid_in_period,
             COALESCE(SUM(GREATEST(0, p.amount - p.excess_amount))
               FILTER (WHERE p.confirmed_at >= %(period_start)s), 0)::bigint AS paid_since_start
      FROM payment p
      JOIN base_cases bc ON bc.id = p.case_id
      WHERE p.lender_id = %(lender)s
        AND p.state = 'CONFIRMED'
        AND p.deleted_at IS NULL
        AND p.confirmed_at >= %(period_start)s
      GROUP BY p.case_id
    ),
    improved_cases AS (
      SELECT DISTINCT e.entity_id AS case_id
      FROM audit_event e
      JOIN base_cases bc ON bc.id = e.entity_id
      WHERE e.lender_id = %(lender)s
        AND e.entity = 'collection_case'
        AND e.action = 'CASE_AGED'
        AND COALESCE(e.simulated_time, e.real_time) >= %(period_start)s
        AND COALESCE(e.simulated_time, e.real_time) < %(period_end)s
        AND ({to_rank}) < ({from_rank})
    ),
    case_flags AS (
      SELECT bc.*,
             COALESCE(cp.paid_in_period, 0)::bigint AS paid_in_period,
             COALESCE(cp.paid_since_start, 0)::bigint AS paid_since_start,
             (
               COALESCE(bc.opened_at, %(period_start)s) < %(period_end)s
               AND (bc.paid_at IS NULL OR bc.paid_at >= %(period_start)s)
               AND (bc.closed_at IS NULL OR bc.closed_at >= %(period_start)s OR bc.reopened_at >= %(period_start)s)
             ) AS open_in_period,
             (
               (bc.paid_at >= %(period_start)s AND bc.paid_at < %(period_end)s)
               OR (bc.close_reason = 'SETTLED' AND bc.closed_at >= %(period_start)s AND bc.closed_at < %(period_end)s)
               OR ic.case_id IS NOT NULL
             ) AS resolved_in_period
      FROM base_cases bc
      LEFT JOIN case_payments cp ON cp.case_id = bc.id
      LEFT JOIN improved_cases ic ON ic.case_id = bc.id
    )
    SELECT {sel}
           COALESCE(SUM(paid_in_period), 0)::bigint AS collected_paise,
           COALESCE(SUM(overdue_amount + paid_since_start)
             FILTER (WHERE open_in_period OR paid_in_period > 0), 0)::bigint AS due_paise,
           COUNT(*) FILTER (WHERE open_in_period)::int AS open_in_period_count,
           COUNT(*) FILTER (WHERE open_in_period AND resolved_in_period)::int AS resolved_count,
           COUNT(*) FILTER (WHERE status IN ('OPEN', 'IN_PROGRESS', 'PTP', 'DISPUTED'))::int AS open_now_count,
           COALESCE(SUM(overdue_amount)
             FILTER (WHERE status IN ('OPEN', 'IN_PROGRESS', 'PTP', 'DISPUTED')), 0)::bigint AS open_now_overdue_paise
    FROM case_flags
    {grp}
    """


def _format_breakdown_metrics(metric_row: dict | None) -> dict:
    c_paise = int(metric_row["collected_paise"]) if metric_row else 0
    d_paise = int(metric_row["due_paise"]) if metric_row else 0
    op_p = int(metric_row["open_in_period_count"]) if metric_row else 0
    res_p = int(metric_row["resolved_count"]) if metric_row else 0
    return {
        "open_cases": int(metric_row["open_now_count"]) if metric_row else 0,
        "open_overdue_paise": int(metric_row["open_now_overdue_paise"]) if metric_row else 0,
        "confirmed_collected_paise": c_paise,
        "collection_rate": round(c_paise / d_paise, 4) if d_paise > 0 else 0.0,
        "resolution_rate": round(res_p / op_p, 4) if op_p > 0 else 0.0,
    }


def _audit_real_bound(ts: datetime, offset: timedelta) -> str:
    return (ts - offset).astimezone(UTC).isoformat()


def get_summary(
    conn,
    p: Principal,
    *,
    from_date: date | None = None,
    to_date: date | None = None,
    org_unit_id: UUID | None = None,
    portfolio_id: UUID | None = None,
) -> dict:
    """Return W02 metrics, ageing, roll rate, unit-cost recovery, R13 summary, and today's pins (O2)."""
    win = _resolve_period(conn, p.lender_id, from_date, to_date)
    flt = _resolve_filters(conn, p, org_unit_id=org_unit_id, portfolio_id=portfolio_id)
    roll_cutoff = win.now - timedelta(days=30)

    q_params = {
        **flt.params,
        "period_start": win.period_start,
        "period_end": win.period_end,
        "today_start": win.today_start,
        "today_end": win.today_end,
        "roll_cutoff": roll_cutoff,
        "now": win.now,
        "nudge_statuses": list(NUDGE_BILLABLE_STATUSES),
    }

    overall = conn.execute(_rate_metrics_sql(flt.where_sql, None, None), q_params).fetchone()
    collected_paise = int(overall["collected_paise"])
    due_paise = int(overall["due_paise"])
    open_period_count = int(overall["open_in_period_count"])
    resolved_count = int(overall["resolved_count"])

    collection_rate = {
        "rate": round(collected_paise / due_paise, 4) if due_paise > 0 else 0.0,
        "collected_paise": collected_paise,
        "due_paise": due_paise,
        "drilldown": _drilldown(
            "O24",
            "/audit-events",
            "/audit",
            {
                "action": "PAYMENT_CONFIRMED",
                "from": _audit_real_bound(win.period_start, win.offset),
                "to": _audit_real_bound(win.period_end, win.offset),
            },
        ),
    }

    resolution_rate = {
        "rate": round(resolved_count / open_period_count, 4) if open_period_count > 0 else 0.0,
        "resolved_count": resolved_count,
        "open_count": open_period_count,
        "drilldown": _drilldown(
            "O24",
            "/audit-events",
            "/audit",
            {
                "action": "CASE_STATUS_CHANGED",
                "from": _audit_real_bound(win.period_start, win.offset),
                "to": _audit_real_bound(win.period_end, win.offset),
            },
        ),
    }

    ageing_rows = {
        r["asset_tag"]: r
        for r in conn.execute(
            f"""
            SELECT c.asset_tag, COUNT(*)::int AS count,
                   COALESCE(SUM(c.overdue_amount), 0)::bigint AS overdue_amount
            FROM collection_case c
            WHERE {flt.where_sql}
              AND c.status IN ('OPEN', 'IN_PROGRESS', 'PTP', 'DISPUTED')
            GROUP BY c.asset_tag
            """,
            q_params,
        ).fetchall()
    }
    ageing = [
        {
            "bucket": bucket,
            "label": AGEING_LABELS[bucket],
            "count": int(ageing_rows[bucket]["count"]) if bucket in ageing_rows else 0,
            "overdue_amount": int(ageing_rows[bucket]["overdue_amount"]) if bucket in ageing_rows else 0,
            "drilldown": _drilldown("O3", "/cases", "/queue", {**flt.drill_base, "asset_tag": bucket}),
        }
        for bucket in AGEING_BUCKETS
    ]

    curr_rank = _BUCKET_RANK_SQL.format(expr="c.asset_tag")
    prev_rank = _BUCKET_RANK_SQL.format(expr="ag.from_asset_tag")
    roll_row = conn.execute(
        f"""
        SELECT COUNT(*)::int AS total_count,
               COUNT(*) FILTER (
                 WHERE ag.from_asset_tag IS NOT NULL AND ({curr_rank}) > ({prev_rank})
               )::int AS rolled_count
        FROM collection_case c
        LEFT JOIN LATERAL (
          SELECT e.payload->>'from_asset_tag' AS from_asset_tag
          FROM audit_event e
          WHERE e.lender_id = c.lender_id
            AND e.entity = 'collection_case'
            AND e.entity_id = c.id
            AND e.action = 'CASE_AGED'
            AND COALESCE(e.simulated_time, e.real_time) > %(roll_cutoff)s
            AND COALESCE(e.simulated_time, e.real_time) <= %(now)s
          ORDER BY COALESCE(e.simulated_time, e.real_time) ASC, e.seq ASC
          LIMIT 1
        ) ag ON true
        WHERE {flt.where_sql}
          AND c.status IN ('OPEN', 'IN_PROGRESS', 'PTP', 'DISPUTED')
        """,
        q_params,
    ).fetchone()
    roll_total = int(roll_row["total_count"])
    roll_count = int(roll_row["rolled_count"])
    roll_rate = {
        "rate": round(roll_count / roll_total, 4) if roll_total > 0 else 0.0,
        "rolled_count": roll_count,
        "total_count": roll_total,
        "drilldown": _drilldown(
            "O24",
            "/audit-events",
            "/audit",
            {
                "action": "CASE_AGED",
                "from": _audit_real_bound(roll_cutoff, win.offset),
                "to": _audit_real_bound(win.now, win.offset),
            },
        ),
    }

    costs_cfg = settings_service.unit_costs(conn, p.lender_id)
    if costs_cfg is None:
        cost_per_recovery = None
        missing = "UNIT_COSTS"
    else:
        nudge_counts = {
            r["channel"]: int(r["n"])
            for r in conn.execute(
                f"""
                SELECT ca.channel, COUNT(*)::int AS n
                FROM contact_attempt ca
                JOIN collection_case c ON c.id = ca.case_id AND c.lender_id = ca.lender_id
                WHERE {flt.where_sql}
                  AND ca.kind = 'NUDGE'
                  AND ca.status = ANY(%(nudge_statuses)s)
                  AND COALESCE(ca.sent_at, ca.created_at) >= %(period_start)s
                  AND COALESCE(ca.sent_at, ca.created_at) < %(period_end)s
                GROUP BY ca.channel
                """,
                q_params,
            ).fetchall()
        }
        call_row = conn.execute(
            f"""
            SELECT COUNT(*)::int AS n, COALESCE(SUM(ca.call_duration_s), 0)::bigint AS total_s
            FROM contact_attempt ca
            JOIN collection_case c ON c.id = ca.case_id AND c.lender_id = ca.lender_id
            WHERE {flt.where_sql}
              AND ca.kind = 'CALL'
              AND ca.status = 'COMPLETED'
              AND ca.call_duration_s IS NOT NULL
              AND ca.created_at >= %(period_start)s
              AND ca.created_at < %(period_end)s
            """,
            q_params,
        ).fetchone()
        visit_count = int(
            conn.execute(
                f"""
                SELECT COUNT(*)::int AS n
                FROM visit v
                JOIN collection_case c ON c.id = v.case_id AND c.lender_id = v.lender_id
                WHERE {flt.where_sql}
                  AND v.deleted_at IS NULL
                  AND COALESCE(v.gps_time, v.device_time, v.received_at) >= %(period_start)s
                  AND COALESCE(v.gps_time, v.device_time, v.received_at) < %(period_end)s
                """,
                q_params,
            ).fetchone()["n"]
        )
        sms_n = nudge_counts.get("SMS", 0)
        email_n = nudge_counts.get("EMAIL", 0)
        wa_n = nudge_counts.get("WHATSAPP", 0)
        call_minutes = int(call_row["total_s"]) / 60.0
        total_cost_inr = (
            sms_n * float(costs_cfg["sms"])
            + email_n * float(costs_cfg["email"])
            + wa_n * float(costs_cfg["whatsapp"])
            + call_minutes * float(costs_cfg["call_per_minute"])
            + visit_count * float(costs_cfg["visit"])
        )
        per_100 = round(total_cost_inr * 10000.0 / collected_paise, 2) if collected_paise > 0 else None
        cost_per_recovery = {
            "per_100_recovered_inr": per_100,
            "total_cost_inr": round(total_cost_inr, 2),
            "recovered_paise": collected_paise,
            "unit_costs_label": "demo value",
            "breakdown": {
                "sms_count": sms_n,
                "email_count": email_n,
                "whatsapp_count": wa_n,
                "call_count": int(call_row["n"]),
                "call_minutes": round(call_minutes, 2),
                "visit_count": visit_count,
            },
            "drilldown": _drilldown(
                "O24",
                "/audit-events",
                "/audit",
                {
                    "from": _audit_real_bound(win.period_start, win.offset),
                    "to": _audit_real_bound(win.period_end, win.offset),
                },
            ),
        }
        missing = None

    # R12-BR2 role-specific breakdowns: L1 -> by_branch; EXEC -> by_region + by_portfolio.
    by_branch: list[dict] = []
    by_region: list[dict] = []
    by_portfolio: list[dict] = []

    if p.role == "L1":
        branch_metrics = {
            r["branch_id"]: r
            for r in conn.execute(_rate_metrics_sql(flt.where_sql, "branch_id", "branch_id"), q_params).fetchall()
            if r["branch_id"] is not None
        }
        branch_where = ["ou.lender_id = %(lender)s", "ou.kind = 'BRANCH'", "ou.parent_id = %(self_region)s"]
        q_params["self_region"] = p.org_unit_id
        if flt.unit_row is not None and flt.unit_row["kind"] == "BRANCH":
            branch_where.append("ou.id = %(filter_unit_id)s")
        for b in conn.execute(
            f"""
            SELECT ou.id, ou.name, ou.parent_id AS region_id, rg.name AS region_name
            FROM org_unit ou
            LEFT JOIN org_unit rg ON rg.id = ou.parent_id
            WHERE {' AND '.join(branch_where)}
            ORDER BY ou.name
            """,
            q_params,
        ).fetchall():
            by_branch.append(
                {
                    "branch_id": b["id"],
                    "branch_name": b["name"],
                    "region_id": b["region_id"],
                    "region_name": b["region_name"],
                    **_format_breakdown_metrics(branch_metrics.get(b["id"])),
                    "drilldown": _drilldown(
                        "O3",
                        "/cases",
                        "/queue",
                        {"branch_id": str(b["id"]), **({"portfolio_id": str(flt.pf_row["id"])} if flt.pf_row else {})},
                    ),
                }
            )

    if p.role == "EXEC":
        region_metrics = {
            r["region_id"]: r
            for r in conn.execute(_rate_metrics_sql(flt.where_sql, "region_id", "region_id"), q_params).fetchall()
            if r["region_id"] is not None
        }
        for reg in conn.execute(
            "SELECT id, name FROM org_unit WHERE lender_id = %s AND kind = 'REGION' ORDER BY name",
            (p.lender_id,),
        ).fetchall():
            if flt.unit_row is not None:
                target_region = flt.unit_row["id"] if flt.unit_row["kind"] == "REGION" else flt.unit_row["parent_id"]
                if reg["id"] != target_region:
                    continue
            by_region.append(
                {
                    "region_id": reg["id"],
                    "region_name": reg["name"],
                    **_format_breakdown_metrics(region_metrics.get(reg["id"])),
                    "drilldown": _drilldown(
                        "O3",
                        "/cases",
                        "/queue",
                        {"region_id": str(reg["id"]), **({"portfolio_id": str(flt.pf_row["id"])} if flt.pf_row else {})},
                    ),
                }
            )

        pf_metrics = {
            r["portfolio_id"]: r
            for r in conn.execute(_rate_metrics_sql(flt.where_sql, "portfolio_id", "portfolio_id"), q_params).fetchall()
        }
        for pf in conn.execute(
            "SELECT id, code, name, product FROM portfolio WHERE lender_id = %s ORDER BY code",
            (p.lender_id,),
        ).fetchall():
            if flt.pf_row is not None and pf["id"] != flt.pf_row["id"]:
                continue
            by_portfolio.append(
                {
                    "portfolio_id": pf["id"],
                    "portfolio_code": pf["code"],
                    "portfolio_name": pf["name"],
                    "product": pf["product"],
                    **_format_breakdown_metrics(pf_metrics.get(pf["id"])),
                    "drilldown": _drilldown(
                        "O3",
                        "/cases",
                        "/queue",
                        {**{k: v for k, v in flt.drill_base.items() if k != "portfolio_id"}, "portfolio_id": str(pf["id"])},
                    ),
                }
            )

    portfolios = [
        {"id": pf["id"], "code": pf["code"], "name": pf["name"]}
        for pf in conn.execute(
            "SELECT id, code, name FROM portfolio WHERE lender_id = %s ORDER BY code",
            (p.lender_id,),
        ).fetchall()
    ]

    # Today's live field activity (since midnight IST on lender clock, R12-BR1 / BR2 / BR3).
    visits_today = int(
        conn.execute(
            f"""
            SELECT COUNT(*)::int AS n
            FROM visit v
            JOIN collection_case c ON c.id = v.case_id AND c.lender_id = v.lender_id
            WHERE {flt.where_sql}
              AND {VERIFIED_PIN_SQL}
              AND COALESCE(v.gps_time, v.device_time, v.received_at) >= %(today_start)s
              AND COALESCE(v.gps_time, v.device_time, v.received_at) < %(today_end)s
            """,
            q_params,
        ).fetchone()["n"]
    )
    calls_today = int(
        conn.execute(
            f"""
            SELECT COUNT(*)::int AS n
            FROM contact_attempt ca
            JOIN collection_case c ON c.id = ca.case_id AND c.lender_id = ca.lender_id
            WHERE {flt.where_sql}
              AND ca.kind = 'CALL'
              AND ca.status = 'COMPLETED'
              AND ca.created_at >= %(today_start)s
              AND ca.created_at < %(today_end)s
            """,
            q_params,
        ).fetchone()["n"]
    )
    pay_today_row = conn.execute(
        f"""
        SELECT COUNT(*)::int AS n, COALESCE(SUM(GREATEST(0, pay.amount - pay.excess_amount)), 0)::bigint AS total
        FROM payment pay
        JOIN collection_case c ON c.id = pay.case_id AND c.lender_id = pay.lender_id
        WHERE {flt.where_sql}
          AND pay.state = 'CONFIRMED'
          AND pay.deleted_at IS NULL
          AND pay.confirmed_at >= %(today_start)s
          AND pay.confirmed_at < %(today_end)s
        """,
        q_params,
    ).fetchone()

    last_checkins = [
        {
            "agent_id": r["agent_id"],
            "agent_name": r["agent_name"],
            "branch_id": r["branch_id"],
            "branch_name": r["branch_name"],
            "last_checkin_at": r["last_checkin_at"],
            "visits_today": int(r["visits_today"]),
        }
        for r in conn.execute(
            f"""
            SELECT v.agent_id, au.name AS agent_name, ou.id AS branch_id, ou.name AS branch_name,
                   MAX(COALESCE(v.gps_time, v.device_time, v.received_at)) AS last_checkin_at,
                   COUNT(*)::int AS visits_today
            FROM visit v
            JOIN collection_case c ON c.id = v.case_id AND c.lender_id = v.lender_id
            JOIN app_user au ON au.id = v.agent_id
            LEFT JOIN org_unit ou ON ou.id = au.org_unit_id
            WHERE {flt.where_sql}
              AND {VERIFIED_PIN_SQL}
              AND COALESCE(v.gps_time, v.device_time, v.received_at) >= %(today_start)s
              AND COALESCE(v.gps_time, v.device_time, v.received_at) < %(today_end)s
            GROUP BY v.agent_id, au.name, ou.id, ou.name
            ORDER BY last_checkin_at DESC
            """,
            q_params,
        ).fetchall()
    ]

    pins: list[dict] = []
    branch_counts: list[dict] = []
    if p.role == "EXEC":
        branch_visit_filter = ""
        if flt.unit_row is not None:
            branch_visit_filter = (
                " AND ou.id = %(filter_unit_id)s"
                if flt.unit_row["kind"] == "BRANCH"
                else " AND ou.parent_id = %(filter_unit_id)s"
            )
        pf_join_filter = " AND c.portfolio_id = %(filter_portfolio_id)s" if flt.pf_row is not None else ""
        branch_counts = [
            {
                "branch_id": r["branch_id"],
                "branch_name": r["branch_name"],
                "region_id": r["region_id"],
                "region_name": r["region_name"],
                "visits_today": int(r["visits_today"]),
                "agents_active_today": int(r["agents_active_today"]),
                "lat": float(r["lat"]) if r["lat"] is not None else None,
                "lng": float(r["lng"]) if r["lng"] is not None else None,
            }
            for r in conn.execute(
                f"""
                WITH branch_centroids AS (
                  SELECT bp.branch_id,
                         AVG(ST_Y(pc.centroid::geometry)) AS lat,
                         AVG(ST_X(pc.centroid::geometry)) AS lng
                  FROM branch_pincode bp
                  JOIN pincode pc ON pc.pincode = bp.pincode AND pc.centroid IS NOT NULL
                  WHERE bp.lender_id = %(lender)s
                  GROUP BY bp.branch_id
                ),
                visit_counts AS (
                  SELECT c.branch_id,
                         COUNT(*)::int AS visits_today,
                         COUNT(DISTINCT v.agent_id)::int AS agents_active_today
                  FROM visit v
                  JOIN collection_case c ON c.id = v.case_id AND c.lender_id = v.lender_id
                  WHERE c.lender_id = %(lender)s
                    AND c.deleted_at IS NULL
                    AND c.branch_id IS NOT NULL
                    {pf_join_filter}
                    AND {VERIFIED_PIN_SQL}
                    AND COALESCE(v.gps_time, v.device_time, v.received_at) >= %(today_start)s
                    AND COALESCE(v.gps_time, v.device_time, v.received_at) < %(today_end)s
                  GROUP BY c.branch_id
                )
                SELECT ou.id AS branch_id, ou.name AS branch_name, rg.id AS region_id, rg.name AS region_name,
                       COALESCE(vc.visits_today, 0)::int AS visits_today,
                       COALESCE(vc.agents_active_today, 0)::int AS agents_active_today,
                       bc.lat, bc.lng
                FROM org_unit ou
                LEFT JOIN org_unit rg ON rg.id = ou.parent_id
                LEFT JOIN branch_centroids bc ON bc.branch_id = ou.id
                LEFT JOIN visit_counts vc ON vc.branch_id = ou.id
                WHERE ou.lender_id = %(lender)s AND ou.kind = 'BRANCH' {branch_visit_filter}
                ORDER BY ou.name
                """,
                q_params,
            ).fetchall()
        ]
    else:
        for r in conn.execute(
            f"""
            SELECT v.id AS visit_id, v.case_id, c.branch_id, ou.name AS branch_name,
                   v.agent_id, au.name AS agent_name,
                   v.lat, v.lng, v.flags, v.review_state,
                   COALESCE(v.gps_time, v.device_time, v.received_at) AS at,
                   l.loan_account_last4, b.name AS borrower_name, b.pincode
            FROM visit v
            JOIN collection_case c ON c.id = v.case_id AND c.lender_id = v.lender_id
            JOIN loan_account l ON l.id = c.loan_account_id AND l.lender_id = v.lender_id
            JOIN borrower b ON b.id = c.borrower_id AND b.lender_id = v.lender_id
            JOIN app_user au ON au.id = v.agent_id
            LEFT JOIN org_unit ou ON ou.id = c.branch_id
            WHERE {flt.where_sql}
              AND {VERIFIED_PIN_SQL}
              AND v.lat IS NOT NULL
              AND v.lng IS NOT NULL
              AND COALESCE(v.gps_time, v.device_time, v.received_at) >= %(today_start)s
              AND COALESCE(v.gps_time, v.device_time, v.received_at) < %(today_end)s
            ORDER BY at DESC, v.id DESC
            LIMIT 500
            """,
            q_params,
        ).fetchall():
            pins.append(
                {
                    "visit_id": r["visit_id"],
                    "case_id": r["case_id"],
                    "branch_id": r["branch_id"],
                    "branch_name": r["branch_name"],
                    "agent_id": r["agent_id"],
                    "agent_name": r["agent_name"],
                    "lat": float(r["lat"]),
                    "lng": float(r["lng"]),
                    "at": r["at"],
                    "loan_account_last4": r["loan_account_last4"],
                    "borrower_masked": pii.mask_name(r["borrower_name"]),
                    "pincode": r["pincode"],
                    "flags": r["flags"] or [],
                    "review_state": r["review_state"],
                    "verified": True,
                }
            )

    today_block = {
        "date": win.today.isoformat(),
        "mode": "BRANCH_COUNTS" if p.role == "EXEC" else "PINS",
        "visits_count": visits_today,
        "calls_count": calls_today,
        "payments_count": int(pay_today_row["n"]),
        "payments_amount_paise": int(pay_today_row["total"]),
        "last_checkins": last_checkins,
        "pins": pins,
        "branch_counts": branch_counts,
        "drilldown": {
            "visits": _drilldown(
                "O24",
                "/audit-events",
                "/audit",
                {
                    "action": "VISIT_RECORDED",
                    "from": _audit_real_bound(win.today_start, win.offset),
                    "to": _audit_real_bound(win.today_end, win.offset),
                },
            ),
            "calls": _drilldown(
                "O24",
                "/audit-events",
                "/audit",
                {
                    "action": "CALL_COMPLETED",
                    "from": _audit_real_bound(win.today_start, win.offset),
                    "to": _audit_real_bound(win.today_end, win.offset),
                },
            ),
            "payments": _drilldown(
                "O24",
                "/audit-events",
                "/audit",
                {
                    "action": "PAYMENT_CONFIRMED",
                    "from": _audit_real_bound(win.today_start, win.offset),
                    "to": _audit_real_bound(win.today_end, win.offset),
                },
            ),
        },
    }

    board_branch = flt.unit_row["id"] if flt.unit_row and flt.unit_row["kind"] == "BRANCH" else None
    board_region = flt.unit_row["id"] if flt.unit_row and flt.unit_row["kind"] == "REGION" else None
    agent_perf = leaderboard_service.summarize_for_dashboard(
        conn, p, branch_id=board_branch, region_id=board_region,
    )

    return {
        "as_of": win.now,
        "period": {"from": win.start_date.isoformat(), "to": win.end_date.isoformat()},
        "role": p.role,
        "is_synthetic": win.is_synthetic,
        "demo_mode": win.demo_mode,
        "collection_rate": collection_rate,
        "resolution_rate": resolution_rate,
        "ageing": ageing,
        "roll_rate": roll_rate,
        "cost_per_recovery": cost_per_recovery,
        "missing": missing,
        "portfolios": portfolios,
        "by_branch": by_branch,
        "by_region": by_region,
        "by_portfolio": by_portfolio,
        "agent_performance": agent_perf,
        "today": today_block,
    }


def prepare_live_stream(
    conn,
    p: Principal,
    *,
    org_unit_id: UUID | None,
    last_event_id: str | None,
) -> LiveStreamContext:
    """Validate O49 scope before streaming starts and resolve resume offset (R12-BR2, R12-BR3)."""
    from ..core import db

    flt = _resolve_filters(conn, p, org_unit_id=org_unit_id, portfolio_id=None)
    resume_seq = None
    if last_event_id:
        try:
            event_uuid = UUID(last_event_id.strip())
        except ValueError:
            event_uuid = None
        if event_uuid is not None:
            row = conn.execute(
                "SELECT seq FROM event_outbox WHERE event_id = %s AND lender_id = %s AND type = ANY(%s)",
                (event_uuid, p.lender_id, list(LIVE_EVENT_TYPES)),
            ).fetchone()
            if row is not None:
                resume_seq = int(row["seq"])
    return LiveStreamContext(
        lender_id=p.lender_id,
        role=p.role,
        allowed_branch_ids=flt.allowed_branch_ids,
        resume_seq=resume_seq,
        dsn=db.listener_dsn(conn),
    )


async def _serialize_live_event(aconn, ctx: LiveStreamContext, row: dict) -> dict | None:
    if row["case_id"] is None:
        return None
    case = await (
        await aconn.execute(
            """
            SELECT c.id, c.branch_id, ou.name AS branch_name,
                   l.loan_account_last4, b.name AS borrower_name, b.pincode
            FROM collection_case c
            JOIN loan_account l ON l.id = c.loan_account_id AND l.lender_id = c.lender_id
            JOIN borrower b ON b.id = c.borrower_id AND b.lender_id = c.lender_id
            LEFT JOIN org_unit ou ON ou.id = c.branch_id
            WHERE c.id = %s AND c.lender_id = %s AND c.deleted_at IS NULL
            """,
            (row["case_id"], ctx.lender_id),
        )
    ).fetchone()
    if case is None:
        return None
    if ctx.allowed_branch_ids is not None and case["branch_id"] not in ctx.allowed_branch_ids:
        return None

    at = row["simulated_time"] or row["real_time"]
    ev_type = row["type"]
    payload: dict = {
        "event_id": str(row["event_id"]),
        "type": ev_type,
        "at": at.isoformat(),
        "branch_id": str(case["branch_id"]) if case["branch_id"] else None,
        "branch_name": case["branch_name"],
    }

    if ev_type == "visit.recorded":
        v = await (
            await aconn.execute(
                """
                SELECT v.id, v.agent_id, au.name AS agent_name, v.lat, v.lng, v.flags,
                       v.review_state, v.sync_result, COALESCE(v.gps_time, v.device_time, v.received_at) AS visited_at
                FROM visit v
                JOIN app_user au ON au.id = v.agent_id
                WHERE v.id = %s AND v.lender_id = %s AND v.deleted_at IS NULL
                """,
                (row["entity_id"], ctx.lender_id),
            )
        ).fetchone()
        # R12-BR1: Today's live map displays verified check-ins only.
        if v is None or v["sync_result"] != "APPLIED" or v["review_state"] not in ("NOT_FLAGGED", "ACCEPTED"):
            return None
        if ctx.role == "EXEC":
            payload["pin"] = None
            payload["count_delta"] = 1
        else:
            payload["pin"] = (
                {
                    "visit_id": str(v["id"]),
                    "case_id": str(case["id"]),
                    "branch_id": str(case["branch_id"]) if case["branch_id"] else None,
                    "branch_name": case["branch_name"],
                    "agent_id": str(v["agent_id"]),
                    "agent_name": v["agent_name"],
                    "lat": float(v["lat"]),
                    "lng": float(v["lng"]),
                    "at": v["visited_at"].isoformat(),
                    "loan_account_last4": case["loan_account_last4"],
                    "borrower_masked": pii.mask_name(case["borrower_name"]),
                    "pincode": case["pincode"],
                    "flags": v["flags"] or [],
                    "review_state": v["review_state"],
                    "verified": True,
                }
                if v["lat"] is not None and v["lng"] is not None
                else None
            )
            payload["count_delta"] = 1
            payload["agent_id"] = str(v["agent_id"])
            payload["agent_name"] = v["agent_name"]
    elif ev_type == "payment.confirmed":
        raw_p = row["payload"] or {}
        payload["payment_id"] = str(row["entity_id"])
        payload["amount_paise"] = int(raw_p.get("amount", 0))
        if ctx.role != "EXEC":
            payload["case_id"] = str(case["id"])
    elif ev_type == "call.completed":
        raw_p = row["payload"] or {}
        payload["contact_attempt_id"] = str(row["entity_id"])
        payload["call_duration_s"] = raw_p.get("call_duration_s")
        if ctx.role != "EXEC":
            payload["case_id"] = str(case["id"])

    return {"id": str(row["event_id"]), "event": ev_type, "data": json.dumps(payload, separators=(",", ":"))}


async def _fetch_live_after(aconn, ctx: LiveStreamContext, after_seq: int) -> tuple[int, list[dict]]:
    rows = await (
        await aconn.execute(
            "SELECT * FROM event_outbox WHERE lender_id = %s AND seq > %s AND type = ANY(%s) ORDER BY seq",
            (ctx.lender_id, after_seq, list(LIVE_EVENT_TYPES)),
        )
    ).fetchall()
    out: list[dict] = []
    last_seq = after_seq
    for item in rows:
        last_seq = int(item["seq"])
        formatted = await _serialize_live_event(aconn, ctx, item)
        if formatted is not None:
            out.append(formatted)
    return last_seq, out


async def stream_live_events(ctx: LiveStreamContext, *, is_disconnected) -> AsyncIterator[dict | None]:
    """Stream scoped W02 visit pins/counts, confirmed payments, and completed calls via pg_notify (O49, R12-BR3)."""
    async with await psycopg.AsyncConnection.connect(ctx.dsn, autocommit=True, row_factory=dict_row) as aconn:
        await aconn.execute("LISTEN case_events")
        if ctx.resume_seq is None:
            row = await (
                await aconn.execute(
                    "SELECT COALESCE(MAX(seq), 0) AS max_seq FROM event_outbox WHERE lender_id = %s",
                    (ctx.lender_id,),
                )
            ).fetchone()
            last_seq = int(row["max_seq"])
            yield None
        else:
            last_seq = int(ctx.resume_seq)
            yield None
            last_seq, initial = await _fetch_live_after(aconn, ctx, last_seq)
            for formatted in initial:
                yield formatted

        while not await is_disconnected():
            should_fetch = False
            async for _notify in aconn.notifies(timeout=1.0):
                should_fetch = True
                break
            if await is_disconnected():
                break
            if should_fetch:
                last_seq, batch = await _fetch_live_after(aconn, ctx, last_seq)
                for formatted in batch:
                    yield formatted
