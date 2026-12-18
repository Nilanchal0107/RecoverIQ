"""W11 Learning loop: 30-day outcome labels, proposals, L1 approval and expiry (O19, O76, O20, O77; R14-BR1 – BR6).

The job only writes `PROPOSED` rows of E25. Nothing that scores or routes a case changes until an L1 approves
(R14-BR2, BR5): approval activates the version and starts the next scoring run of the portfolio's open cases."""

import json
from datetime import timedelta
from uuid import UUID

from ..core.errors import ApiError
from . import audit, classification, outbox, rules_service, scoring
from .auth import Principal

LABEL_AFTER_DAYS = 30  # R14-BR1
MIN_NEW_CASES = 200  # R14-BR2
VALIDATION_SHARE = 0.2  # R14-BR4: the most recent 20 % of labelled cases
FAIRNESS_POINTS = 10  # R14-BR4
EXPIRES_AFTER = timedelta(days=14)  # R14-BR5
NIGHTLY_HOUR_IST = 3  # after the sentiment batch (02:00)
# shortcut: an input with fewer labelled rows than this on either side keeps its points; tune with real volumes.
MIN_ROWS = 30
OPEN_STATUSES = ("OPEN", "IN_PROGRESS", "PTP", "DISPUTED")

# The five scorecard inputs (R02-BR2): name, "has it" on the stored inputs, the params that hold its points.
INPUTS = (
    ("DPD", "Days overdue beyond 30", lambda i: i["dpd"] > 30),  # every overdue case has the first tier
    ("BOUNCES", "Bounced EMIs", lambda i: i["bounce_count"] > 0),
    ("MISSED", "Missed EMIs", lambda i: i["missed_emis"] > 0),
    ("BROKEN_PTP", "Broken promises", lambda i: i["broken_90d"] > 0),
    ("NO_ANSWER", "No answer for 14 days", lambda i: not i["has_answered_contact_14d"]),
)
_PER_ITEM = {"BOUNCES": ("bounce_per_item", "bounce_max"), "MISSED": ("missed_per_item", "missed_max"),
             "BROKEN_PTP": ("broken_ptp_per_item", "broken_ptp_max")}

# R14-BR1: good if, in the 30 days after the row, confirmed payments add up to one EMI, the case reached PAID, or a promise was KEPT;
# left out if a dispute was open at any time in the window.
_LABEL_SQL = f"""
    INSERT INTO outcome_label (score_id, lender_id, label, labelled_at)
    SELECT s.id, s.lender_id,
           CASE WHEN EXISTS (SELECT 1 FROM dispute d WHERE d.case_id = s.case_id AND d.deleted_at IS NULL
                               AND d.created_at < w.until AND (d.resolved_at IS NULL OR d.resolved_at > s.computed_at))
                  THEN 'EXCLUDED'
                WHEN c.paid_at > s.computed_at AND c.paid_at <= w.until
                  OR (SELECT coalesce(sum(y.amount), 0) FROM payment y WHERE y.case_id = s.case_id
                        AND y.state = 'CONFIRMED' AND y.deleted_at IS NULL
                        AND y.confirmed_at > s.computed_at AND y.confirmed_at <= w.until) >= l.emi_amount
                  OR EXISTS (SELECT 1 FROM promise_to_pay p WHERE p.case_id = s.case_id AND p.state = 'KEPT'
                               AND p.deleted_at IS NULL AND p.judged_at > s.computed_at AND p.judged_at <= w.until)
                  THEN 'GOOD'
                ELSE 'BAD' END,
           %(now)s
    FROM score s
    CROSS JOIN LATERAL (SELECT s.computed_at + interval '{LABEL_AFTER_DAYS} days' AS until) w
    JOIN collection_case c ON c.id = s.case_id AND c.lender_id = s.lender_id
    JOIN loan_account l ON l.id = c.loan_account_id AND l.lender_id = c.lender_id
    WHERE s.lender_id = %(lender)s AND s.deleted_at IS NULL AND w.until <= %(now)s
      AND NOT EXISTS (SELECT 1 FROM outcome_label o WHERE o.score_id = s.id)"""

NIGHTLY_DUE = f"""
    SELECT id FROM lender l WHERE l.id = %(lender)s
      AND %(now)s >= (date_trunc('day', %(now)s AT TIME ZONE 'Asia/Kolkata') + interval '{NIGHTLY_HOUR_IST} hours')
                     AT TIME ZONE 'Asia/Kolkata'
      AND NOT EXISTS (SELECT 1 FROM event_outbox e WHERE e.lender_id = l.id AND e.type = 'learning.labels_written'
        AND coalesce(e.simulated_time, e.real_time) >= (date_trunc('day', %(now)s AT TIME ZONE 'Asia/Kolkata')
                     + interval '{NIGHTLY_HOUR_IST} hours') AT TIME ZONE 'Asia/Kolkata')"""

EXPIRY_DUE = """SELECT id FROM model_version WHERE lender_id = %(lender)s AND state = 'PROPOSED'
                AND expires_at <= %(now)s ORDER BY expires_at, id"""


# Labels -------------------------------------------------------------------------------------------------------


def write_labels(conn, lender_id: UUID, *, actor_id=classification.SYSTEM_ACTOR_ID, actor_role="SYSTEM",
                 weekly: bool = False) -> int:
    """R14-BR1: label every score row that turned 30 days old. The event marks tonight's run (and, with `weekly`,
    this week's proposal run) as done."""
    now = classification.effective_now(conn, lender_id)
    count = conn.execute(_LABEL_SQL, {"lender": lender_id, "now": now}).rowcount
    outbox.emit(conn, lender_id=lender_id, event_type="learning.labels_written", entity="lender", entity_id=lender_id,
                actor_id=actor_id, actor_role=actor_role, payload={"count": count, "weekly": weekly})
    return count


def nightly(conn, lender_id: UUID, _row_id) -> None:
    """O36: the labels every night; the proposals once a week, in the first run from Monday 03:00 India time, which
    closes Sunday night. A week whose Monday run was missed gets its proposals in the next nightly run (R14-BR2)."""
    now = classification.effective_now(conn, lender_id)
    local = now.astimezone(classification.IST)
    monday = (local - timedelta(days=local.weekday())).replace(hour=NIGHTLY_HOUR_IST, minute=0, second=0, microsecond=0)
    week_start = monday if local >= monday else monday - timedelta(days=7)
    weekly = conn.execute(
        """SELECT 1 FROM event_outbox WHERE lender_id = %s AND type = 'learning.labels_written'
             AND (payload ->> 'weekly')::boolean AND coalesce(simulated_time, real_time) >= %s""",
        (lender_id, week_start),
    ).fetchone() is None
    write_labels(conn, lender_id, weekly=weekly)
    if weekly:
        make_proposals(conn, lender_id)


# Fitting ------------------------------------------------------------------------------------------------------


def _score(params: dict, inputs: dict) -> int:
    return scoring.compute_v1_score(
        params, **{k: inputs[k] for k in ("dpd", "bounce_count", "missed_emis", "broken_90d", "kept_90d",
                                          "has_answered_contact_14d")},
        latest_broken_amount=None, latest_broken_due_date=None)[0]


def _max_points(params: dict, code: str) -> int:
    if code == "DPD":
        return max(int(t["points"]) for t in params["dpd_tiers"])
    if code == "NO_ANSWER":
        return int(params["no_answer_14d_points"])
    return int(params[_PER_ITEM[code][1]])


def _with_max(params: dict, code: str, new_max: int) -> dict:
    """Scale one input's points so its most is `new_max` (integers ≥ 0, Business Rules Catalogue §6)."""
    out = json.loads(json.dumps(params))
    old = _max_points(params, code)
    shape = params if old > 0 else scoring.DEFAULT_SCORECARD_PARAMS  # an input set to 0 regrows the default shape
    ratio = new_max / (old if old > 0 else _max_points(shape, code))
    if code == "DPD":
        out["dpd_tiers"] = [{**t, "points": round(t["points"] * ratio)} for t in shape["dpd_tiers"]]
    elif code == "NO_ANSWER":
        out["no_answer_14d_points"] = new_max
    else:
        per, most = _PER_ITEM[code]
        out[per] = max(1, round(shape[per] * ratio)) if new_max else 0
        out[most] = new_max
    return out


def _rate(rows: list[dict], label: str) -> float:
    return sum(r["label"] == label for r in rows) / len(rows)


def _pct(x: float) -> str:
    return f"{round(100 * x)} %"


def _fit_scorecard(current: dict, train: list[dict]) -> tuple[dict, list[str], list[dict]]:
    """R14-BR2: each input's bad rate with and without it, and new points that follow it. Points move halfway
    from the current value toward a share of the same total that matches each input's observed effect."""
    stats = []
    for code, name, has in INPUTS:
        yes = [r for r in train if has(r["inputs"])]
        no = [r for r in train if not has(r["inputs"])]
        enough = len(yes) >= MIN_ROWS and len(no) >= MIN_ROWS
        stats.append({"code": code, "name": name, "with": len(yes), "without": len(no), "enough": enough,
                      "bad_with": _rate(yes, "BAD") if yes else None, "bad_without": _rate(no, "BAD") if no else None})
    fitted = [s for s in stats if s["enough"]]
    effects = {s["code"]: max(s["bad_with"] - s["bad_without"], 0.0) for s in fitted}
    budget = sum(_max_points(current, s["code"]) for s in fitted)
    proposed, sentences = current, []
    if sum(effects.values()) > 0:
        for s in fitted:
            old = _max_points(current, s["code"])
            new = round((old + budget * effects[s["code"]] / sum(effects.values())) / 2)
            if new == old:
                continue
            proposed = _with_max(proposed, s["code"], new)
            sentences.append(
                f"{s['name']} predicted non-payment {'more' if new > old else 'less'} than expected: "
                f"{_pct(s['bad_with'])} bad vs {_pct(s['bad_without'])} without; most points {old} → {new}")
    return proposed, sentences, stats


def _good_split(rows: list[dict], threshold: int) -> tuple[float, float] | None:
    above = [r for r in rows if r["value"] >= threshold]
    below = [r for r in rows if r["value"] < threshold]
    if len(above) < MIN_ROWS or len(below) < MIN_ROWS:
        return None
    return _rate(above, "GOOD"), _rate(below, "GOOD")


def _fit_threshold(current: int, train: list[dict]) -> tuple[int, list[str], list[dict]]:
    """R14-BR2: the good rate per band and track, and the threshold that splits good from bad cases the most."""
    table = []
    for band in ("HIGH", "MEDIUM", "LOW"):
        for track in ("DIGITAL", "FIELD"):
            rows = [r for r in train if scoring.band_for_score(r["value"]) == band and r["inputs"].get("track") == track]
            table.append({"band": band, "track": track, "n": len(rows), "good_rate": _rate(rows, "GOOD") if rows else None})
    splits = {t: s for t in range(40, 95, 5) if (s := _good_split(train, t))}
    if not splits:
        return current, [], table
    best = max(splits, key=lambda t: (splits[t][1] - splits[t][0], -abs(t - current)))
    if best == current:
        return current, [], table
    above, below = splits[best]
    return best, [f"Cases scoring {best} or more paid {_pct(above)} of the time vs {_pct(below)} below it; "
                  f"field threshold {current} → {best}"], table


def _hand_sentences(kind: str, current: dict, proposed: dict) -> list[str]:
    if kind == "TRACK_THRESHOLD":
        return [f"Field threshold {current['threshold']} → {proposed['threshold']} (hand draft)"]
    return [f"{name}: most points {_max_points(current, code)} → {_max_points(proposed, code)} (hand draft)"
            for code, name, _ in INPUTS if _max_points(current, code) != _max_points(proposed, code)
            or (code in _PER_ITEM and current[_PER_ITEM[code][0]] != proposed[_PER_ITEM[code][0]])
            or (code == "DPD" and current["dpd_tiers"] != proposed["dpd_tiers"])] or ["No change (hand draft)"]


# Evidence -----------------------------------------------------------------------------------------------------


def _auc(pairs: list[tuple[int, bool]]) -> float | None:
    """Probability that a bad row scores above a good one; ties count half (Mann–Whitney)."""
    bad = sum(b for _, b in pairs)
    if bad in (0, len(pairs)):
        return None
    ranked = sorted(pairs, key=lambda p: p[0])
    rank_sum, i = 0.0, 0
    while i < len(ranked):
        j = i
        while j < len(ranked) and ranked[j][0] == ranked[i][0]:
            j += 1
        rank_sum += sum(b for _, b in ranked[i:j]) * (i + j + 1) / 2
        i = j
    return round((rank_sum - bad * (bad + 1) / 2) / (bad * (len(pairs) - bad)), 3)


def _bands(rows: list[dict], values: list[int]) -> dict:
    out = {}
    for band in ("HIGH", "MEDIUM", "LOW"):
        picked = [r for r, v in zip(rows, values) if scoring.band_for_score(v) == band]
        out[band] = {"n": len(picked), "bad_rate": round(_rate(picked, "BAD"), 3) if picked else None}
    return out


def _validation(kind: str, current: dict, proposed: dict, test: list[dict]) -> dict:
    """R14-BR4: AUC and the bad rate per band on the most recent 20 % of labelled cases, current vs proposed."""
    out = {"n": len(test)}
    for side, params in (("current", current), ("proposed", proposed)):
        if kind == "SCORECARD":
            values = [_score(params, r["inputs"]) for r in test]
            out[side] = {"auc": _auc([(v, r["label"] == "BAD") for r, v in zip(test, values)]),
                         "bands": _bands(test, values)}
        else:
            split = [r for r in test if r["value"] >= params["threshold"]]
            out[side] = {"field_share": round(len(split) / len(test), 3) if test else None,
                         "good_above": round(_rate(split, "GOOD"), 3) if split else None,
                         "auc": _auc([(r["value"], r["label"] == "BAD") for r in test])}
    return out


def _impact_and_fairness(conn, lender_id: UUID, portfolio_id: UUID, kind: str, current: dict, proposed: dict,
                         threshold: int) -> tuple[dict, dict]:
    """R14-BR4: open cases that would change band or move to FIELD, and the share of High cases per state."""
    now = classification.effective_now(conn, lender_id)
    rows = conn.execute(
        """SELECT c.track, c.status, c.default_flag, c.track_pinned_until, b.state, s.value, s.inputs
           FROM collection_case c
           JOIN score s ON s.id = c.latest_score_id AND s.lender_id = c.lender_id
           JOIN borrower b ON b.id = c.borrower_id AND b.lender_id = c.lender_id
           WHERE c.lender_id = %s AND c.portfolio_id = %s AND c.status = ANY(%s) AND c.deleted_at IS NULL""",
        (lender_id, portfolio_id, list(OPEN_STATUSES)),
    ).fetchall()
    new_threshold = proposed["threshold"] if kind == "TRACK_THRESHOLD" else threshold
    band_changes = track_changes = 0
    states: dict[str, list[int]] = {}
    for r in rows:
        if kind == "SCORECARD" and r["inputs"]:
            before, after = _score(current, r["inputs"]), _score(proposed, r["inputs"])
        else:
            before = after = r["value"]
        band_changes += scoring.band_for_score(before) != scoring.band_for_score(after)
        # routing.evaluate_track moves a case to FIELD on the threshold only when nothing else decides it
        routable = (r["track"] in ("DIGITAL", "UNROUTED") and r["status"] != "DISPUTED" and not r["default_flag"]
                    and (r["track_pinned_until"] is None or r["track_pinned_until"] <= now))
        track_changes += routable and before < threshold and after >= new_threshold
        s = states.setdefault(r["state"], [0, 0, 0])
        s[0] += 1
        s[1] += scoring.band_for_score(before) == "HIGH"
        s[2] += scoring.band_for_score(after) == "HIGH"
    by_state = [{"state": k, "n": n, "high_share_current": round(a / n, 3), "high_share_proposed": round(b / n, 3),
                 "moved_points": round(100 * (b - a) / n, 1), "flagged": abs(100 * (b - a) / n) > FAIRNESS_POINTS}
                for k, (n, a, b) in sorted(states.items())]
    return ({"open_cases": len(rows), "band_changes": band_changes, "track_changes": track_changes},
            {"limit_points": FAIRNESS_POINTS, "flagged": any(s["flagged"] for s in by_state), "states": by_state})


def _labelled_rows(conn, lender_id: UUID, portfolio_id: UUID) -> list[dict]:
    return conn.execute(
        """SELECT s.case_id, s.value, s.inputs, s.computed_at, o.label, o.labelled_at
           FROM outcome_label o
           JOIN score s ON s.id = o.score_id AND s.lender_id = o.lender_id
           JOIN collection_case c ON c.id = s.case_id AND c.lender_id = s.lender_id
           WHERE o.lender_id = %s AND c.portfolio_id = %s AND o.label <> 'EXCLUDED' AND s.inputs IS NOT NULL
           ORDER BY s.computed_at, s.id""",
        (lender_id, portfolio_id),
    ).fetchall()


def _split(rows: list[dict]) -> tuple[list[dict], list[dict]]:
    """Train on the older 80 %, validate on the cases of the most recent 20 % (R14-BR4)."""
    cases = list(dict.fromkeys(r["case_id"] for r in reversed(rows)))  # newest first
    recent = set(cases[: max(1, round(len(cases) * VALIDATION_SHARE))]) if cases else set()
    return [r for r in rows if r["case_id"] not in recent], [r for r in rows if r["case_id"] in recent]


def _current(conn, lender_id: UUID, portfolio_id: UUID, kind: str) -> tuple[dict, dict | None]:
    """The live values a proposal of `kind` would replace, and their E25 row (none for a threshold never approved)."""
    if kind == "SCORECARD":
        model = scoring.ensure_scorecard_model(conn, lender_id=lender_id, portfolio_id=portfolio_id)
        return model["params"], model
    threshold = rules_service.ensure_portfolio_rules(conn, lender_id=lender_id, portfolio_id=portfolio_id)
    model = conn.execute("SELECT * FROM model_version WHERE portfolio_id = %s AND kind = 'TRACK_THRESHOLD'"
                         " AND state = 'ACTIVE'", (portfolio_id,)).fetchone()
    return {"threshold": int(threshold["TRACK_THRESHOLD"]["params"]["threshold"])}, model


def _insert(conn, *, lender_id: UUID, portfolio_id: UUID, kind: str, origin: str, current: dict, base: dict | None,
            proposed: dict, sentences: list[str], fit: list[dict], rows: list[dict], drafted_by: UUID | None,
            actor_id: UUID, actor_role: str) -> dict:
    now = classification.effective_now(conn, lender_id)
    train, test = _split(rows)
    threshold = _current(conn, lender_id, portfolio_id, "TRACK_THRESHOLD")[0]["threshold"]
    impact, fairness = _impact_and_fairness(conn, lender_id, portfolio_id, kind, current, proposed, threshold)
    metrics = {"current_params": current, "base_version": base["version"] if base else None,
               "labelled_rows": len(rows), "labelled_cases": len({r["case_id"] for r in rows}),
               "train_rows": len(train), "fit": fit, "validation": _validation(kind, current, proposed, test)}
    version = conn.execute("SELECT coalesce(max(version), 0) + 1 AS v FROM model_version WHERE portfolio_id = %s"
                           " AND kind = %s", (portfolio_id, kind)).fetchone()["v"]
    row = conn.execute(
        """INSERT INTO model_version (lender_id, portfolio_id, kind, version, params, origin, state, metrics,
                                      change_sentences, impact, fairness, drafted_by, expires_at, created_at)
           VALUES (%s, %s, %s, %s, %s::jsonb, %s, 'PROPOSED', %s::jsonb, %s::jsonb, %s::jsonb, %s::jsonb, %s, %s, %s)
           RETURNING *""",
        (lender_id, portfolio_id, kind, version, json.dumps(proposed, sort_keys=True), origin,
         json.dumps(metrics, default=str), json.dumps(sentences), json.dumps(impact), json.dumps(fairness),
         drafted_by, now + EXPIRES_AFTER, now),
    ).fetchone()
    seq = audit.record(conn, lender_id=lender_id, actor_id=actor_id, actor_role=actor_role,
                       action="LEARNING_PROPOSAL_CREATED", entity="model_version", entity_id=row["id"],
                       rule_ids=["R14-BR2", "R14-BR5"],
                       payload={"portfolio_id": portfolio_id, "kind": kind, "version": version, "origin": origin,
                                "from": current, "to": proposed})
    outbox.emit(conn, lender_id=lender_id, event_type="learning.proposal_created", entity="model_version",
                entity_id=row["id"], actor_id=actor_id, actor_role=actor_role, audit_seq=seq,
                payload={"kind": kind, "summary": sentences})
    return row


def make_proposals(conn, lender_id: UUID, *, actor_id=classification.SYSTEM_ACTOR_ID,
                   actor_role="SYSTEM") -> dict:
    """R14-BR2: per portfolio with ≥ 200 new labelled cases since its last job proposal, propose new scorecard
    points and a new field threshold where the labels support a change. Never changes anything live."""
    made, skipped = [], []
    for pf in conn.execute("SELECT id, code FROM portfolio WHERE lender_id = %s ORDER BY code", (lender_id,)):
        rows = _labelled_rows(conn, lender_id, pf["id"])
        last = conn.execute("SELECT max(created_at) AS at FROM model_version WHERE portfolio_id = %s"
                            " AND origin = 'LEARNING_JOB'", (pf["id"],)).fetchone()["at"]
        new = len({r["case_id"] for r in rows if last is None or r["labelled_at"] > last})
        if new < MIN_NEW_CASES:
            skipped.append({"portfolio": pf["code"], "new_labelled_cases": new,
                            "reason": f"fewer than {MIN_NEW_CASES} new labelled cases"})
            continue
        train, _ = _split(rows)
        before = len(made)
        for kind in ("SCORECARD", "TRACK_THRESHOLD"):
            current, base = _current(conn, lender_id, pf["id"], kind)
            if kind == "SCORECARD":
                proposed, sentences, fit = _fit_scorecard(current, train)
            else:
                t, sentences, fit = _fit_threshold(current["threshold"], train)
                proposed = {"threshold": t}
            if proposed == current:
                continue
            made.append(_insert(conn, lender_id=lender_id, portfolio_id=pf["id"], kind=kind, origin="LEARNING_JOB",
                                current=current, base=base, proposed=proposed, sentences=sentences, fit=fit,
                                rows=rows, drafted_by=None, actor_id=actor_id, actor_role=actor_role)["id"])
        if len(made) == before:
            skipped.append({"portfolio": pf["code"], "new_labelled_cases": new, "reason": "the labels support no change"})
    return {"proposals": made, "skipped": skipped}


# Endpoints ----------------------------------------------------------------------------------------------------


def run_now(conn, p: Principal) -> dict:
    """O77: "Run learning job now", demo mode only (R14-BR6)."""
    lender = conn.execute("SELECT demo_mode FROM lender WHERE id = %s", (p.lender_id,)).fetchone()
    if not lender or not lender["demo_mode"]:
        raise ApiError(403, "DEMO_MODE_ONLY", "This action is available only in demo mode.")
    labels = write_labels(conn, p.lender_id, actor_id=p.user_id, actor_role=p.role)
    out = {"labels_written": labels, **make_proposals(conn, p.lender_id, actor_id=p.user_id, actor_role=p.role)}
    audit.record(conn, lender_id=p.lender_id, actor_id=p.user_id, actor_role=p.role, action="LEARNING_RUN",
                 entity="lender", entity_id=p.lender_id, org_unit_id=p.org_unit_id, rule_ids=["R14-BR6"], payload=out)
    return out


def _validate_scorecard(params: object, current: dict) -> dict:
    err = ApiError(422, "OUT_OF_RANGE", "Scorecard points must be integers ≥ 0 with the current keys and DPD tiers.",
                   rule_ids=["R02-BR2", "R14-BR5"])
    if not isinstance(params, dict) or set(params) != set(current):
        raise err
    for k, v in params.items():
        if k == "dpd_tiers":
            if (not isinstance(v, list) or len(v) != len(current[k])
                    or any(not isinstance(t, dict) or set(t) != {"min", "max", "points"}
                           or (t["min"], t["max"]) != (c["min"], c["max"])
                           or isinstance(t["points"], bool) or not isinstance(t["points"], int) or t["points"] < 0
                           for t, c in zip(v, current[k]))):
                raise err
        elif isinstance(v, bool) or not isinstance(v, int) or v < 0:
            raise err
    return params


def hand_draft(conn, p: Principal, *, portfolio_id: UUID, kind: str, params: object) -> dict:
    """O76: an L1 drafts points or a threshold by hand; a different L1 or the Executive approves (R14-BR5)."""
    rules_service.load_portfolio(conn, lender_id=p.lender_id, portfolio_id=portfolio_id)
    current, base = _current(conn, p.lender_id, portfolio_id, kind)
    proposed = (_validate_scorecard(params, current) if kind == "SCORECARD"
                else rules_service.validate_portfolio_rule_params(kind, params))
    row = _insert(conn, lender_id=p.lender_id, portfolio_id=portfolio_id, kind=kind, origin="HAND_DRAFT",
                  current=current, base=base, proposed=proposed, sentences=_hand_sentences(kind, current, proposed),
                  fit=[], rows=_labelled_rows(conn, p.lender_id, portfolio_id), drafted_by=p.user_id,
                  actor_id=p.user_id, actor_role=p.role)
    return serialize(conn, row)


def _retire_and_activate(conn, row: dict) -> None:
    conn.execute("UPDATE model_version SET state = 'RETIRED' WHERE portfolio_id = %s AND kind = %s AND state = 'ACTIVE'",
                 (row["portfolio_id"], row["kind"]))
    conn.execute("UPDATE model_version SET state = 'ACTIVE' WHERE id = %s AND state = 'APPROVED'", (row["id"],))


def decide(conn, p: Principal, *, proposal_id: UUID, decision: str, reason: str) -> dict:
    """O20: an L1 approves or rejects with a reason. Approval activates the version, keeps the old one as RETIRED,
    and rescores the open cases (the next scoring run). Each step is an audit event (R14-BR5, R15-BR1)."""
    row = conn.execute("SELECT * FROM model_version WHERE id = %s AND lender_id = %s FOR UPDATE",
                       (proposal_id, p.lender_id)).fetchone()
    if row is None:
        raise ApiError(404, "NOT_FOUND", "No such proposal.")
    if p.role != "L1" and row["origin"] != "HAND_DRAFT":
        raise ApiError(403, "FORBIDDEN", "Only an L1 manager decides a learning proposal.", rule_ids=["R14-BR5"])
    if decision == "APPROVE" and row["origin"] == "HAND_DRAFT" and row["drafted_by"] == p.user_id:
        raise ApiError(403, "MAKER_CHECKER", "A different L1 manager or the Executive approves a hand draft.",
                       rule_ids=["R14-BR5"])
    now = classification.effective_now(conn, p.lender_id)
    if row["state"] == "EXPIRED" or (row["state"] == "PROPOSED" and row["expires_at"] <= now):
        raise ApiError(409, "PROPOSAL_EXPIRED", "This proposal expired 14 days after it was made.", rule_ids=["R14-BR5"])
    if row["state"] != "PROPOSED":
        raise ApiError(409, "ALREADY_DONE", f"This proposal is already {row['state']}.", rule_ids=["R14-BR5"])

    state = "APPROVED" if decision == "APPROVE" else "REJECTED"
    row = conn.execute("UPDATE model_version SET state = %s, decided_by = %s, decision_reason = %s WHERE id = %s"
                       " RETURNING *", (state, p.user_id, reason, row["id"])).fetchone()
    seq = audit.record(conn, lender_id=p.lender_id, actor_id=p.user_id, actor_role=p.role,
                       action=f"LEARNING_PROPOSAL_{state}", entity="model_version", entity_id=row["id"],
                       org_unit_id=p.org_unit_id, rule_ids=["R14-BR5"], reason=reason,
                       payload={"kind": row["kind"], "version": row["version"], "origin": row["origin"]})
    outbox.emit(conn, lender_id=p.lender_id, event_type="learning.proposal_decided", entity="model_version",
                entity_id=row["id"], actor_id=p.user_id, actor_role=p.role, audit_seq=seq,
                payload={"decision": state, "approver": str(p.user_id)})
    if state == "APPROVED":
        _retire_and_activate(conn, row)
        rescored = 0
        if row["kind"] == "SCORECARD":
            for c in conn.execute("SELECT id FROM collection_case WHERE lender_id = %s AND portfolio_id = %s"
                                  " AND status = ANY(%s) AND deleted_at IS NULL ORDER BY id",
                                  (p.lender_id, row["portfolio_id"], list(OPEN_STATUSES))).fetchall():
                scoring.score_case(conn, lender_id=p.lender_id, case_id=c["id"], trigger="MODEL_ACTIVATED",
                                   actor_id=p.user_id, actor_role=p.role)
                rescored += 1
        else:  # an approved threshold writes the next E21 version, which the track decision reads (R03-BR2)
            rules_service.update_portfolio_rule(conn, p, portfolio_id=row["portfolio_id"], kind="TRACK_THRESHOLD",
                                                params=row["params"])
        audit.record(conn, lender_id=p.lender_id, actor_id=p.user_id, actor_role=p.role, action="MODEL_ACTIVATED",
                     entity="model_version", entity_id=row["id"], org_unit_id=p.org_unit_id, rule_ids=["R14-BR5"],
                     payload={"kind": row["kind"], "version": row["version"], "rescored": rescored})
        row = conn.execute("SELECT * FROM model_version WHERE id = %s", (row["id"],)).fetchone()
    return serialize(conn, row)


def expire(conn, lender_id: UUID, proposal_id: UUID) -> None:
    """Hourly: a proposal not decided in 14 days expires (R14-BR5)."""
    now = classification.effective_now(conn, lender_id)
    row = conn.execute("UPDATE model_version SET state = 'EXPIRED' WHERE id = %s AND lender_id = %s"
                       " AND state = 'PROPOSED' AND expires_at <= %s RETURNING *",
                       (proposal_id, lender_id, now)).fetchone()
    if row is None:
        return
    actor = classification.SYSTEM_ACTOR_ID
    seq = audit.record(conn, lender_id=lender_id, actor_id=actor, actor_role="SYSTEM",
                       action="LEARNING_PROPOSAL_EXPIRED", entity="model_version", entity_id=row["id"],
                       rule_ids=["R14-BR5"], payload={"kind": row["kind"], "version": row["version"]})
    outbox.emit(conn, lender_id=lender_id, event_type="learning.proposal_decided", entity="model_version",
                entity_id=row["id"], actor_id=actor, actor_role="SYSTEM", audit_seq=seq,
                payload={"decision": "EXPIRED", "approver": None})


def serialize(conn, row: dict) -> dict:
    m = row["metrics"] or {}
    return {
        "id": row["id"], "portfolio_id": row["portfolio_id"], "kind": row["kind"], "version": row["version"],
        "origin": row["origin"], "state": row["state"], "current_params": m.get("current_params"),
        "proposed_params": row["params"], "change_sentences": row["change_sentences"] or [],
        "validation": m.get("validation"), "fit": m.get("fit"), "labelled_cases": m.get("labelled_cases"),
        "impact": row["impact"], "fairness": row["fairness"],
        "needs_second_approver": row["origin"] == "HAND_DRAFT" and row["state"] == "PROPOSED",
        "drafted_by": row["drafted_by"], "drafted_by_name": rules_service.user_name(conn, row["drafted_by"]),
        "decided_by": row["decided_by"], "decided_by_name": rules_service.user_name(conn, row["decided_by"]),
        "decision_reason": row["decision_reason"], "expires_at": row["expires_at"], "created_at": row["created_at"],
        "rule_ids": ["R14-BR4", "R14-BR5"],
    }


def list_proposals(conn, p: Principal, *, state: str | None, portfolio_id: UUID | None) -> list[dict]:
    """O19: proposals with current and proposed values, sentences, validation, impact and fairness (R14-BR4)."""
    rows = conn.execute(
        """SELECT * FROM model_version WHERE lender_id = %s AND origin <> 'SEED'
             AND (%s::text IS NULL OR state = %s) AND (%s::uuid IS NULL OR portfolio_id = %s)
           ORDER BY created_at DESC, version DESC""",
        (p.lender_id, state, state, portfolio_id, portfolio_id),
    ).fetchall()
    return [serialize(conn, r) for r in rows]


def holdout_counts(conn, lender_id: UUID, portfolio_id: UUID) -> dict:
    """R14-BR3, BR6: the hold-out as a mechanism with its counts. No lift figure is computed."""
    r = conn.execute(
        """SELECT count(*) FILTER (WHERE holdout) AS holdout, count(*) AS total,
                  count(*) FILTER (WHERE holdout AND status = ANY(%s)) AS holdout_open
           FROM collection_case WHERE lender_id = %s AND portfolio_id = %s AND deleted_at IS NULL""",
        (list(OPEN_STATUSES), lender_id, portfolio_id),
    ).fetchone()
    synthetic = conn.execute("SELECT is_synthetic FROM lender WHERE id = %s", (lender_id,)).fetchone()["is_synthetic"]
    return {"cases": r["holdout"], "open": r["holdout_open"], "total": r["total"],
            "share": round(r["holdout"] / r["total"], 3) if r["total"] else None,
            "outcomes_simulated": bool(synthetic), "rule_ids": ["R14-BR3", "R14-BR6"]}
