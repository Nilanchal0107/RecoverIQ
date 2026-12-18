"""v1 Scorecard risk scoring, reason templates (en/hi/mr), and trigger hooks (R02-BR1 to R02-BR8)."""

from copy import deepcopy
from datetime import date, timedelta
import json
from uuid import UUID

from ..core.errors import ApiError
from . import classification, outbox, routing

SUPPORTED_LANGUAGES = ("en", "hi", "mr")

# Weights are stored as data in E25 ModelVersion (R02-BR2, Business Rules Catalogue §2.2).
DEFAULT_SCORECARD_PARAMS = {
    "dpd_tiers": [
        {"min": 1, "max": 30, "points": 10},
        {"min": 31, "max": 60, "points": 20},
        {"min": 61, "max": 90, "points": 30},
        {"min": 91, "max": None, "points": 40},
    ],
    "bounce_per_item": 5,
    "bounce_max": 15,
    "missed_per_item": 5,
    "missed_max": 15,
    "broken_ptp_per_item": 10,
    "broken_ptp_max": 20,
    "kept_ptp_deduction": 10,
    "no_answer_14d_points": 10,
}

# Fixed reason templates per language (R02-BR5, R02-AC6). Never mention any place.
REASON_TEMPLATES: dict[str, dict[str, str]] = {
    "en": {
        "DPD": "{dpd} days overdue",
        "BOUNCES": "{n} EMIs bounced in the last 6 months",
        "MISSED": "{n} EMIs missed",
        "BROKEN_PTP": "Promise of ₹{amount} due {due_date} was broken",
        "NO_ANSWER": "No answer for {days} days",
    },
    "hi": {
        "DPD": "{dpd} दिन से बकाया",
        "BOUNCES": "पिछले 6 महीनों में {n} ईएमआई बाउंस हुईं",
        "MISSED": "{n} ईएमआई छूटी हैं",
        "BROKEN_PTP": "{due_date} को देय ₹{amount} का वादा टूटा",
        "NO_ANSWER": "{days} दिनों से कोई जवाब नहीं",
    },
    "mr": {
        "DPD": "{dpd} दिवस थकीत",
        "BOUNCES": "मागील 6 महिन्यांत {n} ईएमआय बाउन्स झाल्या",
        "MISSED": "{n} ईएमआय चुकल्या आहेत",
        "BROKEN_PTP": "{due_date} रोजी देय ₹{amount} चे आश्वासन मोडले",
        "NO_ANSWER": "{days} दिवसांपासून कोणताही प्रतिसाद नाही",
    },
}

_MONTHS: dict[str, tuple[str, ...]] = {
    "en": ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"),
    "hi": ("जन", "फ़र", "मार्च", "अप्रै", "मई", "जून", "जुल", "अग", "सितं", "अक्टू", "नवं", "दिसं"),
    "mr": ("जाने", "फेब्रु", "मार्च", "एप्रि", "मे", "जून", "जुलै", "ऑग", "सप्टें", "ऑक्टो", "नोव्हें", "डिसें"),
}


def parse_language(accept_language: str | None) -> str:
    """Resolve `Accept-Language` to `en`, `hi`, or `mr`, defaulting to `en` (API Contracts §1)."""
    if not accept_language:
        return "en"
    candidates: list[tuple[float, int, str]] = []
    for idx, part in enumerate(accept_language.split(",")):
        token = part.strip()
        if not token:
            continue
        pieces = [p.strip() for p in token.split(";")]
        tag = pieces[0].lower().split("-")[0]
        if tag not in SUPPORTED_LANGUAGES:
            continue
        q = 1.0
        for param in pieces[1:]:
            if param.startswith("q="):
                try:
                    q = float(param[2:])
                except ValueError:
                    q = 0.0
        if q > 0:
            candidates.append((-q, idx, tag))
    if not candidates:
        return "en"
    candidates.sort()
    return candidates[0][2]


def format_inr(paise: int) -> str:
    """Format integer paise using Indian digit grouping (e.g. 500000 -> '5,000', 500050 -> '5,000.50')."""
    rupees, rem = divmod(abs(paise), 100)
    s = str(rupees)
    if len(s) > 3:
        last3 = s[-3:]
        rest = s[:-3]
        groups = []
        while len(rest) > 2:
            groups.append(rest[-2:])
            rest = rest[:-2]
        if rest:
            groups.append(rest)
        grouped = ",".join(reversed(groups)) + "," + last3
    else:
        grouped = s
    prefix = "-" if paise < 0 else ""
    return f"{prefix}{grouped}" if rem == 0 else f"{prefix}{grouped}.{rem:02d}"


def _format_due_date(iso_date: str | None, language: str) -> str:
    if not iso_date:
        return ""
    d = date.fromisoformat(iso_date)
    month = _MONTHS[language][d.month - 1]
    return f"{d.day} {month} {d.year}"


def render_reason(reason: dict, language: str = "en") -> str:
    """Render one `{code, params}` reason item in `en`, `hi`, or `mr` (R02-BR5, R02-AC6)."""
    lang = language if language in SUPPORTED_LANGUAGES else "en"
    code = reason["code"]
    params = reason.get("params") or {}
    template = REASON_TEMPLATES[lang][code]
    if code == "BROKEN_PTP":
        return template.format(
            amount=format_inr(int(params["amount"])),
            due_date=_format_due_date(params.get("due_date"), lang),
        )
    return template.format(**params)


def render_reasons(reasons: list[dict] | None, language: str = "en") -> list[dict]:
    """Render stored `{code, params}` reasons with localized `text`."""
    if not reasons:
        return []
    return [
        {
            "code": item["code"],
            "params": item.get("params") or {},
            "text": render_reason(item, language),
        }
        for item in reasons
    ]


def ensure_scorecard_model(conn, *, lender_id: UUID, portfolio_id: UUID) -> dict:
    """Return the portfolio's active SCORECARD ModelVersion, inserting v1 defaults if missing (R02-BR2)."""
    model = conn.execute(
        "SELECT * FROM model_version WHERE lender_id = %s AND portfolio_id = %s AND kind = 'SCORECARD' AND state = 'ACTIVE'",
        (lender_id, portfolio_id),
    ).fetchone()
    if model is not None:
        return model
    inserted = conn.execute(
        """
        INSERT INTO model_version (lender_id, portfolio_id, kind, version, params, origin, state)
        VALUES (%s, %s, 'SCORECARD', 1, %s::jsonb, 'SEED', 'ACTIVE')
        ON CONFLICT (portfolio_id, kind, version) DO NOTHING
        RETURNING *
        """,
        (lender_id, portfolio_id, json.dumps(deepcopy(DEFAULT_SCORECARD_PARAMS), sort_keys=True)),
    ).fetchone()
    if inserted is not None:
        return inserted
    return conn.execute(
        "SELECT * FROM model_version WHERE lender_id = %s AND portfolio_id = %s AND kind = 'SCORECARD' AND state = 'ACTIVE'",
        (lender_id, portfolio_id),
    ).fetchone()


def select_scoring_model(
    conn,
    *,
    lender_id: UUID,
    portfolio_id: UUID,
    ai_worker_available: bool = False,
) -> tuple[dict, str]:
    """Select active model for scoring. Never uses unapproved V2_MODEL; falls back to v1 rules (R02-BR8)."""
    if ai_worker_available:
        v2 = conn.execute(
            """
            SELECT * FROM model_version
            WHERE lender_id = %s AND portfolio_id = %s AND kind = 'V2_MODEL' AND state = 'ACTIVE'
            """,
            (lender_id, portfolio_id),
        ).fetchone()
        if v2 is not None:
            return v2, "AI"
    return ensure_scorecard_model(conn, lender_id=lender_id, portfolio_id=portfolio_id), "RULES"


def band_for_score(value: int) -> str:
    """Map 0-100 score to HIGH / MEDIUM / LOW (R02-BR4)."""
    if value >= 70:
        return "HIGH"
    if value >= 40:
        return "MEDIUM"
    return "LOW"


def compute_v1_score(
    params: dict,
    *,
    dpd: int,
    bounce_count: int,
    missed_emis: int,
    broken_90d: int,
    kept_90d: int,
    latest_broken_amount: int | None,
    latest_broken_due_date: date | None,
    has_answered_contact_14d: bool,
) -> tuple[int, str, list[dict]]:
    """Pure v1 scorecard calculation using behavioral inputs only (R02-BR2, R02-BR3)."""
    dpd_points = 0
    if dpd > 0:
        for tier in params["dpd_tiers"]:
            min_v = tier.get("min")
            max_v = tier.get("max")
            if (min_v is None or dpd >= min_v) and (max_v is None or dpd <= max_v):
                dpd_points = int(tier["points"])
                break

    bounces = max(0, bounce_count)
    missed = max(0, missed_emis)
    bounce_points = min(int(params["bounce_per_item"]) * bounces, int(params["bounce_max"]))
    missed_points = min(int(params["missed_per_item"]) * missed, int(params["missed_max"]))

    broken = max(0, broken_90d)
    kept = max(0, kept_90d)
    ptp_raw = min(int(params["broken_ptp_per_item"]) * broken, int(params["broken_ptp_max"]))
    ptp_points = max(ptp_raw - int(params["kept_ptp_deduction"]) * kept, 0)

    silence_points = 0 if has_answered_contact_14d else int(params["no_answer_14d_points"])

    total = min(100, max(0, dpd_points + bounce_points + missed_points + ptp_points + silence_points))
    band = band_for_score(total)

    candidates = [
        (dpd_points, 0, {"code": "DPD", "params": {"dpd": dpd}}),
        (bounce_points, 1, {"code": "BOUNCES", "params": {"n": bounces}}),
        (missed_points, 2, {"code": "MISSED", "params": {"n": missed}}),
        (
            ptp_points,
            3,
            {
                "code": "BROKEN_PTP",
                "params": {
                    "amount": latest_broken_amount,
                    "due_date": latest_broken_due_date.isoformat() if latest_broken_due_date else None,
                },
            },
        ),
        (silence_points, 4, {"code": "NO_ANSWER", "params": {"days": 14}}),
    ]
    positive = [c for c in candidates if c[0] > 0]
    positive.sort(key=lambda item: (-item[0], item[1]))
    reasons = [item[2] for item in positive[:3]]
    return total, band, reasons


def score_case(
    conn,
    *,
    lender_id: UUID,
    case_id: UUID,
    trigger: str,
    actor_id: UUID = classification.SYSTEM_ACTOR_ID,
    actor_role: str = "SYSTEM",
    ai_worker_available: bool = False,
) -> dict:
    """Compute and append an E9 Score row, update collection_case pointer, and emit score.calculated (R02-BR6)."""
    case = conn.execute(
        """
        SELECT c.id, c.lender_id, c.portfolio_id, c.dpd, c.version, c.track,
               l.bounce_count, l.missed_emis
        FROM collection_case c
        JOIN loan_account l ON l.id = c.loan_account_id AND l.lender_id = c.lender_id
        WHERE c.id = %s AND c.lender_id = %s
        FOR UPDATE OF c
        """,
        (case_id, lender_id),
    ).fetchone()
    if case is None:
        raise ApiError(404, "NOT_FOUND", "No such case.")

    now = classification.effective_now(conn, lender_id)
    window_90d = now - timedelta(days=90)
    window_14d = now - timedelta(days=14)

    promise_stats = conn.execute(
        """
        SELECT
          count(*) FILTER (WHERE state = 'BROKEN' AND judged_at >= %s AND judged_at <= %s) AS broken_90d,
          count(*) FILTER (WHERE state = 'KEPT' AND judged_at >= %s AND judged_at <= %s) AS kept_90d
        FROM promise_to_pay
        WHERE case_id = %s AND lender_id = %s AND deleted_at IS NULL
        """,
        (window_90d, now, window_90d, now, case_id, lender_id),
    ).fetchone()

    latest_broken = conn.execute(
        """
        SELECT amount, due_date
        FROM promise_to_pay
        WHERE case_id = %s AND lender_id = %s AND state = 'BROKEN'
          AND judged_at >= %s AND judged_at <= %s AND deleted_at IS NULL
        ORDER BY judged_at DESC NULLS LAST, created_at DESC
        LIMIT 1
        """,
        (case_id, lender_id, window_90d, now),
    ).fetchone()

    answered = conn.execute(
        """
        SELECT 1 FROM contact_outcome
        WHERE case_id = %s AND lender_id = %s
          AND who_reached IN ('BORROWER', 'GUARANTOR')
          AND coalesce(gps_time, device_time, received_at) >= %s
          AND coalesce(gps_time, device_time, received_at) <= %s
          AND deleted_at IS NULL
        LIMIT 1
        """,
        (case_id, lender_id, window_14d, now),
    ).fetchone() is not None

    model, source = select_scoring_model(
        conn,
        lender_id=lender_id,
        portfolio_id=case["portfolio_id"],
        ai_worker_available=ai_worker_available,
    )
    inputs = {
        "dpd": case["dpd"],
        "bounce_count": case["bounce_count"] or 0,
        "missed_emis": case["missed_emis"] or 0,
        "broken_90d": int(promise_stats["broken_90d"] or 0),
        "kept_90d": int(promise_stats["kept_90d"] or 0),
        "has_answered_contact_14d": answered,
    }
    value, band, reasons = compute_v1_score(
        model["params"],
        **inputs,
        latest_broken_amount=latest_broken["amount"] if latest_broken else None,
        latest_broken_due_date=latest_broken["due_date"] if latest_broken else None,
    )

    score_row = conn.execute(
        """
        INSERT INTO score (
            lender_id, case_id, value, band, reasons, model_version_id, source, trigger, computed_at, inputs
        )
        VALUES (%s, %s, %s, %s, %s::jsonb, %s, %s, %s, %s, %s::jsonb)
        RETURNING *
        """,
        (
            lender_id,
            case_id,
            value,
            band,
            json.dumps(reasons, sort_keys=True),
            model["id"],
            source,
            trigger,
            now,
            json.dumps({**inputs, "track": case["track"]}),  # the learning job refits points from these (R14-BR2)
        ),
    ).fetchone()

    updated = conn.execute(
        """
        UPDATE collection_case
        SET latest_score_id = %s, latest_score_value = %s
        WHERE id = %s AND lender_id = %s
        RETURNING version
        """,
        (score_row["id"], value, case_id, lender_id),
    ).fetchone()

    outbox.emit(
        conn,
        lender_id=lender_id,
        event_type="score.calculated",
        entity="score",
        entity_id=score_row["id"],
        case_id=case_id,
        case_version=updated["version"],
        actor_id=actor_id,
        actor_role=actor_role,
        payload={
            "score": value,
            "band": band,
            "reasons": reasons,
            "model_version_id": str(model["id"]),
            "source": source,
            "trigger": trigger,
        },
    )
    routing.evaluate_track(
        conn,
        lender_id=lender_id,
        case_id=case_id,
        actor_id=actor_id,
        actor_role=actor_role,
        bump_version=False,
    )
    return score_row
