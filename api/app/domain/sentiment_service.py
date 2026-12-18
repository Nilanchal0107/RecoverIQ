"""W12 Sentiment: score the signals, the person score and the city/state roll-up (O22, O78; R19-BR1 – BR6).

Until the AI worker's model arrives (TK-29, R24-BR1), keyword rules score the text and the label says "rules".
Sentiment is never a score input and never changes the contact cadence (R19-BR4, R02-BR3, CR-06): nothing in
`scoring` or `nudges_service` reads it.
"""

import re
from datetime import datetime, timedelta
from uuid import UUID

from ..core.errors import ApiError
from ..core.masking import ERASED, mask_email, mask_name
from . import audit, classification, notes_service, outbox
from .auth import Principal
from .dashboards_service import resolve_filters

RULES_VERSION = "rules-v1"
WINDOW_DAYS = 90  # R19-BR2
HALF_LIFE_DAYS = 30  # R19-BR2
MIN_CONFIDENCE = 0.6  # R19-BR1
TOO_FEW = 10  # R19-BR3
WATCH_RISE = 0.10  # R19-BR4: 10 points against the previous 30 days
NIGHTLY_HOUR_IST = 2  # R19-BR6: the nightly batch

OUTCOME_VALUES = {"PROMISED": 1, "PAID_NOW": 1, "CALLBACK": 0, "REFUSED": -1, "HARDSHIP": -1}  # R19-BR1 (R05-BR7)
PROMISE_VALUES = {"KEPT": 1, "PARTIALLY_KEPT": 0, "BROKEN": -1}  # R19-BR1 (R11-BR3)

# shortcut: a starter list (en, hi, mr, Hinglish), proposed and not yet checked against a labelled set;
# revise it with the T-05 test set (R19 §11). Negative phrases are matched first, so "nahi dunga" is not "dunga".
NEGATIVE_WORDS = (
    "can't pay", "cannot pay", "won't pay", "will not pay", "no money", "lost job", "lost my job", "lost his job", "lost her job", "job loss",
    "no job", "hospital", "sick", "illness", "crop", "flood", "harass", "complaint", "refuse", "not paying",
    "paisa nahi", "paise nahi", "nahi dunga", "nahi de", "naukri chali", "naukri nahi", "bimar", "pareshan",
    "पैसे नहीं", "पैसा नहीं", "नहीं दूंगा", "नहीं दे", "नौकरी चली", "बीमार", "अस्पताल", "परेशान", "फसल",
    "paise nahit", "denar nahi", "पैसे नाहीत", "देणार नाही", "आजारी", "दवाखान", "पीक",
)
POSITIVE_WORDS = (
    "will pay", "i'll pay", "pay tomorrow", "pay next week", "paid", "salary", "thank", "sure", "okay", "arrange",
    "de dunga", "kar dunga", "bhar dunga", "dunga", "shukriya", "dhanyavad", "theek hai",
    "दे दूंगा", "कर दूंगा", "भर दूंगा", "दूंगा", "धन्यवाद", "ठीक है", "वेतन",
    "deto", "bharto", "देतो", "भरतो", "भरेन", "देईन", "पगार",
)

_SCORE_SQL = f"""
    SELECT s.borrower_id,
           sum(s.w * s.v) / sum(s.w) AS score
    FROM (
      SELECT borrower_id,
             CASE WHEN confidence < {MIN_CONFIDENCE} THEN 0 ELSE value END AS v,
             power(0.5, extract(epoch FROM (%(at)s - occurred_at)) / 86400.0 / {HALF_LIFE_DAYS}) AS w
      FROM sentiment_signal
      WHERE lender_id = %(lender)s AND occurred_at > %(at)s - interval '{WINDOW_DAYS} days' AND occurred_at <= %(at)s
    ) s
    GROUP BY s.borrower_id"""
BAND_LIMIT = 0.33  # R19-BR2: Negative below −0.33, Positive above +0.33
_BAND_SQL = f"CASE WHEN {{s}} < -{BAND_LIMIT} THEN 'NEGATIVE' WHEN {{s}} > {BAND_LIMIT} THEN 'POSITIVE' ELSE 'NEUTRAL' END"


def band(score: float) -> str:
    """R19-BR2: Negative below −0.33, Positive above +0.33."""
    return "NEGATIVE" if score < -BAND_LIMIT else "POSITIVE" if score > BAND_LIMIT else "NEUTRAL"


def rules_value(text: str) -> int:
    """Keyword rules: −1, 0 or +1 for a note, a transcript or a reply (R19-BR6)."""
    t = text.lower()
    neg = 0
    for w in NEGATIVE_WORDS:
        neg += t.count(w)
        t = t.replace(w, " ")
    pos = sum(t.count(w) for w in POSITIVE_WORDS)
    return (pos > neg) - (neg > pos)


def excerpt(text: str, borrower_name: str | None) -> str:
    """The first 80 characters with personal data masked: names, e-mail addresses and numbers (R19-BR1)."""
    t = re.sub(r"\S+@\S+", lambda m: mask_email(m.group()) or "***", text)
    t = re.sub(r"\d[\d\s-]{3,}\d", lambda m: "X" * len(m.group()), t)
    for word in (borrower_name or "").split():
        if len(word) > 1:
            t = re.sub(rf"\b{re.escape(word)}\b", mask_name(word), t, flags=re.IGNORECASE)
    return " ".join(t.split())[:80]


def person_signals(conn, lender_id: UUID, borrower_id: UUID) -> list[dict]:
    """The person's signals of the last 90 days, newest first: the reasons behind the band on the case (R19-BR4).

    `reason` was masked when the signal was stored (R19-BR1); callers keep it from the Executive (R19-BR5).
    """
    return conn.execute(
        f"""SELECT reason, value, label_by, occurred_at FROM sentiment_signal
            WHERE lender_id = %(lender)s AND borrower_id = %(b)s
              AND occurred_at > %(at)s - interval '{WINDOW_DAYS} days' AND occurred_at <= %(at)s
            ORDER BY occurred_at DESC""",
        {"lender": lender_id, "b": borrower_id, "at": classification.effective_now(conn, lender_id)},
    ).fetchall()


def _stt_running(conn) -> bool:
    # The lock stops a TRANSCRIBE claim until this transaction ends (notes_service.claim); then look for a running one.
    conn.execute("SELECT pg_advisory_xact_lock(%s)", (notes_service.STT_LOCK,))
    # R19-BR6: one CPU for all lenders, so any running transcription blocks the batch.
    return conn.execute(
        "SELECT 1 FROM worker_job WHERE kind = 'TRANSCRIBE' AND state = 'RUNNING' AND lease_until > now() LIMIT 1"
    ).fetchone() is not None


def run_batch(conn, lender_id: UUID, *, actor_id: UUID = outbox.SYSTEM_ACTOR_ID, actor_role: str = "SYSTEM") -> dict:
    """Label the new signals, then refresh every person score of the lender (R19-BR1, BR2, BR6)."""
    if _stt_running(conn):
        return {"ran": False, "reason": "STT_RUNNING"}
    p = {"lender": lender_id, "ver": RULES_VERSION}
    count = conn.execute(
        f"""INSERT INTO sentiment_signal (lender_id, borrower_id, case_id, source_kind, source_id, value, label_by,
                                          model_version, reason, occurred_at)
            SELECT o.lender_id, c.borrower_id, o.case_id, 'OUTCOME', o.id,
                   CASE o.result {" ".join(f"WHEN '{k}' THEN {v}" for k, v in OUTCOME_VALUES.items())} END,
                   'RULES', %(ver)s, o.result, o.received_at
            FROM contact_outcome o JOIN collection_case c ON c.id = o.case_id
            WHERE o.lender_id = %(lender)s AND o.deleted_at IS NULL AND o.result = ANY(%(codes)s)
            ON CONFLICT (source_kind, source_id) DO NOTHING""",
        {**p, "codes": list(OUTCOME_VALUES)},
    ).rowcount
    count += conn.execute(
        f"""INSERT INTO sentiment_signal (lender_id, borrower_id, case_id, source_kind, source_id, value, label_by,
                                          model_version, reason, occurred_at)
            SELECT t.lender_id, c.borrower_id, t.case_id, 'PROMISE', t.id,
                   CASE t.state {" ".join(f"WHEN '{k}' THEN {v}" for k, v in PROMISE_VALUES.items())} END,
                   'RULES', %(ver)s, 'PROMISE_' || t.state, t.judged_at
            FROM promise_to_pay t JOIN collection_case c ON c.id = t.case_id
            WHERE t.lender_id = %(lender)s AND t.deleted_at IS NULL AND t.state = ANY(%(states)s)
              AND t.judged_at IS NOT NULL
            ON CONFLICT (source_kind, source_id) DO NOTHING""",
        {**p, "states": list(PROMISE_VALUES)},
    ).rowcount

    texts = conn.execute(
        """SELECT 'NOTE' AS kind, n.id, n.case_id, c.borrower_id, b.name, coalesce(tv.text, n.text) AS text,
                  n.captured_at AS at
           FROM note n
           JOIN collection_case c ON c.id = n.case_id
           JOIN borrower b ON b.id = c.borrower_id
           LEFT JOIN LATERAL (SELECT text FROM transcript_version WHERE note_id = n.id
                              ORDER BY version DESC LIMIT 1) tv ON true
           WHERE n.lender_id = %(lender)s AND n.deleted_at IS NULL AND (n.kind = 'TEXT' OR n.state = 'TRANSCRIBED')
             AND NOT EXISTS (SELECT 1 FROM sentiment_signal s WHERE s.source_kind = 'NOTE' AND s.source_id = n.id)
           UNION ALL
           -- A reply has no case: it goes to the borrower's latest open case, else the latest case (R19 §11).
           SELECT 'REPLY', m.id, lc.id, m.borrower_id, b.name, m.text, m.received_at
           FROM inbound_message m
           JOIN borrower b ON b.id = m.borrower_id
           JOIN LATERAL (SELECT id FROM collection_case WHERE borrower_id = m.borrower_id AND deleted_at IS NULL
                         ORDER BY status IN ('PAID', 'CLOSED'), opened_at DESC NULLS LAST, id LIMIT 1) lc ON true
           WHERE m.lender_id = %(lender)s AND NOT m.is_opt_out AND m.text IS NOT NULL
             AND NOT EXISTS (SELECT 1 FROM sentiment_signal s WHERE s.source_kind = 'REPLY' AND s.source_id = m.id)""",
        p,
    ).fetchall()
    for r in texts:
        if not r["text"] or r["text"] == ERASED:
            continue
        conn.execute(
            """INSERT INTO sentiment_signal (lender_id, borrower_id, case_id, source_kind, source_id, value, label_by,
                                             model_version, reason, occurred_at)
               VALUES (%s, %s, %s, %s, %s, %s, 'RULES', %s, %s, %s) ON CONFLICT (source_kind, source_id) DO NOTHING""",
            (lender_id, r["borrower_id"], r["case_id"], r["kind"], r["id"], rules_value(r["text"]), RULES_VERSION,
             excerpt(r["text"], r["name"]) or "-", r["at"]),
        )
        count += 1

    now = classification.effective_now(conn, lender_id)
    sp = {"lender": lender_id, "at": now}
    conn.execute(
        f"""UPDATE borrower b SET sentiment_score = round(p.score, 3), sentiment_band = {_BAND_SQL.format(s="p.score")},
                                  sentiment_at = %(at)s
            FROM ({_SCORE_SQL}) p WHERE b.id = p.borrower_id""",
        sp,
    )
    conn.execute(
        f"""UPDATE borrower SET sentiment_score = NULL, sentiment_band = NULL, sentiment_at = %(at)s
            WHERE lender_id = %(lender)s AND sentiment_band IS NOT NULL
              AND id NOT IN (SELECT borrower_id FROM ({_SCORE_SQL}) p)""",
        sp,
    )
    outbox.emit(conn, lender_id=lender_id, event_type="sentiment.batch_completed", entity="lender", entity_id=lender_id,
                actor_id=actor_id, actor_role=actor_role, payload={"count": count, "label_by": "RULES"})
    return {"ran": True, "new_signals": count, "label_by": "RULES"}


# The hourly jobs run the batch once a night, after 02:00 IST (R19-BR6). A skipped batch (STT running) tries again.
NIGHTLY_DUE = f"""
    SELECT id FROM lender l WHERE l.id = %(lender)s
      AND %(now)s >= (date_trunc('day', %(now)s AT TIME ZONE 'Asia/Kolkata') + interval '{NIGHTLY_HOUR_IST} hours')
                     AT TIME ZONE 'Asia/Kolkata'
      AND NOT EXISTS (SELECT 1 FROM event_outbox e WHERE e.lender_id = l.id AND e.type = 'sentiment.batch_completed'
        AND coalesce(e.simulated_time, e.real_time) >= (date_trunc('day', %(now)s AT TIME ZONE 'Asia/Kolkata')
                     + interval '{NIGHTLY_HOUR_IST} hours') AT TIME ZONE 'Asia/Kolkata')"""


def nightly(conn, lender_id: UUID, _row_id) -> None:
    run_batch(conn, lender_id)


def run_now(conn, p: Principal) -> dict:
    """O78: "Run now" in demo mode (R19-BR6)."""
    lender = conn.execute("SELECT demo_mode FROM lender WHERE id = %s", (p.lender_id,)).fetchone()
    if not lender or not lender["demo_mode"]:
        raise ApiError(403, "DEMO_MODE_ONLY", "This action is available only in demo mode.")
    result = run_batch(conn, p.lender_id, actor_id=p.user_id, actor_role=p.role)
    audit.record(conn, lender_id=p.lender_id, actor_id=p.user_id, actor_role=p.role, action="SENTIMENT_RUN",
                 entity="lender", entity_id=p.lender_id, org_unit_id=p.org_unit_id, rule_ids=["R19-BR6"],
                 payload=result)
    return result


def _areas(conn, where_sql: str, params: dict, level: str, at: datetime) -> dict[str, dict]:
    key = "coalesce(pc.state, b.state)" if level == "STATE" else "coalesce(b.city, pc.district)"
    rows = conn.execute(
        f"""WITH person AS ({_SCORE_SQL}),
            scoped AS (
              SELECT DISTINCT b.id, {key} AS key, ST_Y(pc.centroid::geometry) AS lat, ST_X(pc.centroid::geometry) AS lng
              FROM collection_case c JOIN borrower b ON b.id = c.borrower_id
              LEFT JOIN pincode pc ON pc.pincode = b.pincode
              WHERE {where_sql}
            )
            SELECT s.key, count(*)::int AS n, avg(p.score) AS mean, avg(s.lat) AS lat, avg(s.lng) AS lng,
                   avg(({_BAND_SQL.format(s="p.score")} = 'NEGATIVE')::int) AS share_negative,
                   avg(({_BAND_SQL.format(s="p.score")} = 'NEUTRAL')::int) AS share_neutral,
                   avg(({_BAND_SQL.format(s="p.score")} = 'POSITIVE')::int) AS share_positive,
                   array_agg(p.borrower_id) FILTER (WHERE {_BAND_SQL.format(s="p.score")} = 'NEGATIVE') AS negative_ids
            FROM person p JOIN scoped s ON s.id = p.borrower_id
            WHERE s.key IS NOT NULL
            GROUP BY s.key""",
        {**params, "at": at},
    ).fetchall()
    return {r["key"]: r for r in rows}


def get_view(conn, p: Principal, *, level: str, org_unit_id: UUID | None) -> dict:
    """O22: shares, mean and `n` per area at the caller's level, the top 3 reasons and the watch-list (R19-BR3 – BR5)."""
    scope = resolve_filters(conn, p, org_unit_id=org_unit_id, portfolio_id=None)
    now = classification.effective_now(conn, p.lender_id)
    params = {**scope.params, "lender": p.lender_id}
    current = _areas(conn, scope.where_sql, params, level, now)

    negative_ids = [i for a in current.values() if a["n"] >= TOO_FEW for i in (a["negative_ids"] or [])]
    reasons: dict[UUID, list[str]] = {}
    for r in conn.execute(
        f"""SELECT borrower_id, reason, count(*) AS k FROM sentiment_signal
            WHERE borrower_id = ANY(%(ids)s) AND source_kind IN ('OUTCOME', 'PROMISE') AND value = -1
              AND occurred_at > %(at)s - interval '{WINDOW_DAYS} days' AND occurred_at <= %(at)s
            GROUP BY borrower_id, reason""",
        {"ids": negative_ids, "at": now},
    ):
        reasons.setdefault(r["borrower_id"], []).extend([r["reason"]] * r["k"])

    def top3(area: dict) -> list[str]:
        counts: dict[str, int] = {}
        for bid in area["negative_ids"] or []:
            for code in reasons.get(bid, []):
                counts[code] = counts.get(code, 0) + 1
        return [c for c, _ in sorted(counts.items(), key=lambda kv: (-kv[1], kv[0]))[:3]]

    def num(x) -> float:
        return round(float(x), 3)

    areas = []
    for key, a in sorted(current.items()):
        too_few = a["n"] < TOO_FEW  # R19-BR3: grey, and no figure that could point at one person
        areas.append({
            "key": key, "n": a["n"], "too_few": too_few, "band": None if too_few else band(float(a["mean"])),
            "share_negative": None if too_few else num(a["share_negative"]),
            "share_neutral": None if too_few else num(a["share_neutral"]),
            "share_positive": None if too_few else num(a["share_positive"]),
            "mean": None if too_few else num(a["mean"]),
            "top_reasons": [] if too_few else top3(a),
            "lat": float(a["lat"]) if a["lat"] is not None else None,
            "lng": float(a["lng"]) if a["lng"] is not None else None,
        })

    watch_list = []
    if p.role in ("L1", "EXEC"):  # R19-BR4
        before = _areas(conn, scope.where_sql, params, level, now - timedelta(days=30))
        for key, a in sorted(current.items()):
            b = before.get(key)
            if a["n"] < TOO_FEW or b is None or b["n"] < TOO_FEW:
                continue
            rise = float(a["share_negative"]) - float(b["share_negative"])
            if rise >= WATCH_RISE - 1e-9:
                watch_list.append({"key": key, "level": level, "share_negative": num(a["share_negative"]),
                                   "previous_share_negative": num(b["share_negative"]), "rise": num(rise)})

    scored_by_rules = conn.execute(
        f"""SELECT 1 FROM sentiment_signal WHERE lender_id = %(lender)s AND label_by = 'RULES'
              AND source_kind IN ('NOTE', 'REPLY') AND occurred_at > %(at)s - interval '{WINDOW_DAYS} days' LIMIT 1""",
        {"lender": p.lender_id, "at": now},
    ).fetchone() is not None
    lender = conn.execute("SELECT is_synthetic FROM lender WHERE id = %s", (p.lender_id,)).fetchone()
    return {"as_of": now.isoformat(), "level": level, "scored_by_rules": scored_by_rules,
            "is_synthetic": bool(lender["is_synthetic"]), "areas": areas, "watch_list": watch_list}
