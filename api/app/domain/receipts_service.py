"""Receipts: issue a PROVISIONAL or FINAL receipt and show it as a public page (O68, B03; R09-BR4, BR5, CR-05)."""

import html
import secrets
from datetime import datetime
from uuid import UUID

from psycopg.types.json import Jsonb

from ..core import config
from ..core.errors import ApiError
from . import audit, messages_service, outbox
from .classification import IST
from .scoring import format_inr

# The words of the page in each approved language. Hindi and Marathi wait for the native-speaker check (OQ-12).
_WORDS = {
    "en": {
        "title": "Payment receipt",
        "number": "Receipt no.",
        "FINAL": "FINAL ✓",
        "PROVISIONAL": "PROVISIONAL ⌛",
        "online": "Online",
        "loan": "Loan account",
        "borrower": "Borrower",
        "paid_at": "Paid on",
        "mode": "Mode",
        "gateway": "Gateway payment ID",
        "agent": "Collecting agent",
        "agent_id": "ID card no.",
        "no_agent": "None. Paid online",
        "dues": "Dues before this payment",
        "principal": "Principal",
        "interest": "Interest",
        "penal": "Penal charges",
        "paid_since": "Paid since the lender's last statement",
        "total": "Total overdue",
        "follows": "Final receipt follows when the lender confirms the deposit.",  # R09-BR5
        "owed_to": "This money is owed to {lender}.",
        "help": "Questions or a complaint? Grievance Officer",
        "synthetic": "SYNTHETIC DEMO DATA",
    }
}


def provisional_number(payment_id: UUID) -> str:
    """The phone makes the same number offline (R09-BR4; `provisionalNumber` in mobile/src/cash.ts)."""
    return f"PROV-{payment_id.hex[:12].upper()}"


def issue(conn, *, payment: dict, case_before: dict, kind: str, method: str | None, label: str) -> dict:
    """Issue a receipt and send its message, in the caller's transaction (R09-BR5).

    Cash gets a PROVISIONAL receipt at once and a FINAL one after the deposit. An online payment gets only the FINAL one.
    `case_before` is the case as it was before the payment: the receipt shows those dues (R09-BR4)."""
    lender_id = payment["lender_id"]
    facts = conn.execute(
        """
        SELECT b.name AS borrower_name, b.preferred_language, a.loan_account_last4, a.overdue_principal,
               a.overdue_interest, a.penal_charges, f.code AS portfolio_code, r.name AS lender_name,
               r.gro_name, r.gro_phone, r.gro_email, r.gro_address,
               u.name AS agent_name, ap.id_card_no
        FROM collection_case c
        JOIN borrower b ON b.id = c.borrower_id
        JOIN loan_account a ON a.id = c.loan_account_id
        JOIN portfolio f ON f.id = c.portfolio_id
        JOIN lender r ON r.id = c.lender_id
        LEFT JOIN app_user u ON u.id = %s
        LEFT JOIN agent_profile ap ON ap.user_id = u.id
        WHERE c.id = %s AND c.lender_id = %s
        """,
        (payment["credited_agent_id"], payment["case_id"], lender_id),
    ).fetchone()
    # For cash, the borrower paid when the agent took the money, not when the bank got it.
    paid_at = (payment["collected_at"] or payment["confirmed_at"]).astimezone(IST)
    if kind == "FINAL":
        issued = payment["confirmed_at"].astimezone(IST)
        number = f"{facts['portfolio_code']}-{issued:%Y%m}-{_next_number(conn, lender_id):06d}"
    else:
        number = provisional_number(payment["id"])
    split = facts["overdue_principal"] + facts["overdue_interest"] + facts["penal_charges"]
    content = {
        "number": number,
        "kind": kind,
        "lender_name": facts["lender_name"],
        "borrower_name": facts["borrower_name"],
        "loan_last4": facts["loan_account_last4"],
        "amount": payment["amount"],
        "mode": "CASH" if payment["source"] == "CASH" else "ONLINE",
        "method": method,
        "paid_at": paid_at.isoformat(),
        "agent_name": facts["agent_name"],
        "agent_id_card": facts["id_card_no"],
        "gateway_payment_id": payment["gateway_payment_id"],
        "dues_before": {
            "principal": facts["overdue_principal"],
            "interest": facts["overdue_interest"],
            "penal": facts["penal_charges"],
            # The split is from the lender's last file. This line holds what RecoverIQ confirmed after that file.
            "paid_since": max(0, split - case_before["overdue_amount"]),
            "total": case_before["overdue_amount"],
        },
        "grievance": {k: facts[f"gro_{k}"] for k in ("name", "phone", "email", "address")},
        "synthetic": case_before["is_synthetic"],
        "label": label,
    }
    language = facts["preferred_language"] if facts["preferred_language"] in _WORDS else "en"
    receipt = conn.execute(
        """INSERT INTO receipt (lender_id, payment_id, number, kind, language, content, public_token)
           VALUES (%s, %s, %s, %s, %s, %s, %s) RETURNING *""",
        (lender_id, payment["id"], number, kind, language, Jsonb(content), secrets.token_urlsafe(32)),
    ).fetchone()
    audit.record(
        conn, lender_id=lender_id, actor_id=outbox.SYSTEM_ACTOR_ID, actor_role="SYSTEM", action="RECEIPT_ISSUED",
        entity="receipt", entity_id=receipt["id"], org_unit_id=case_before["branch_id"],
        payload={"case_id": payment["case_id"], "payment_id": payment["id"], "number": number, "kind": kind},
    )
    return _send(conn, receipt, payment, paid_at)


def _next_number(conn, lender_id: UUID) -> int:
    return conn.execute(
        """INSERT INTO receipt_counter (lender_id, last_number) VALUES (%s, 1)
           ON CONFLICT (lender_id) DO UPDATE SET last_number = receipt_counter.last_number + 1
           RETURNING last_number""",
        (lender_id,),
    ).fetchone()["last_number"]


def url(public_token: str) -> str:
    return f"{config.PUBLIC_BASE_URL}/api/receipts/{public_token}"


def _send(conn, receipt: dict, payment: dict, paid_at: datetime) -> dict:
    """Send the receipt message on the first channel that the borrower accepts (R08-BR5, BR6)."""
    attempt, blocks = messages_service.record_message(
        conn, messages_service.system(receipt["lender_id"]), case_id=payment["case_id"], channel=None,
        template_key="PAYMENT_RECEIVED" if receipt["kind"] == "FINAL" else "CASH_RECEIVED",
        extra={
            "amount": format_inr(payment["amount"]),
            "date": f"{paid_at:%d %b %Y}",
            "receipt_link": url(receipt["public_token"]),
        },
    )
    if blocks:  # for example, the borrower opted out of every channel: the receipt stays open at its link
        return receipt
    conn.execute("UPDATE receipt SET message_attempt_id = %s WHERE id = %s", (attempt["id"], receipt["id"]))
    if attempt["sent_at"] is not None:  # a live message goes a moment later, and then it calls `message_sent`
        message_sent(conn, attempt)
    return conn.execute("SELECT * FROM receipt WHERE id = %s", (receipt["id"],)).fetchone()


def message_sent(conn, attempt: dict) -> None:
    conn.execute(
        "UPDATE receipt SET sent_via = %s, sent_at = %s WHERE message_attempt_id = %s AND sent_at IS NULL",
        ([attempt["channel"]], attempt["sent_at"], attempt["id"]),
    )


def message_moved(conn, old_id: UUID, new_id: UUID) -> None:
    """The message failed and goes again on the next channel."""
    conn.execute("UPDATE receipt SET message_attempt_id = %s, sent_via = NULL, sent_at = NULL"
                 " WHERE message_attempt_id = %s", (new_id, old_id))


def page(conn, public_token: str) -> str:
    """O68: the receipt as a page that any phone can show without a sign-in."""
    receipt = conn.execute("SELECT * FROM receipt WHERE public_token = %s", (public_token,)).fetchone()
    if receipt is None:
        raise ApiError(404, "NOT_FOUND", "No such receipt.")
    c, w = receipt["content"], _WORDS[receipt["language"]]
    dues = c["dues_before"]
    method = f" ({c['method']})" if c["method"] else ""
    rows = [
        (w["number"], c["number"]),
        (w["paid_at"], f"{datetime.fromisoformat(c['paid_at']).astimezone(IST):%d %b %Y, %H:%M} IST"),
        (w["mode"], (w["online"] if c["mode"] == "ONLINE" else c["mode"].title()) + method.upper()),
        (w["borrower"], c["borrower_name"]),
        (w["loan"], "•••• " + c["loan_last4"]),
        (w["gateway"], c["gateway_payment_id"]),
        (w["agent"], c["agent_name"] or w["no_agent"]),
        (w["agent_id"], c["agent_id_card"]),
    ]
    due_rows = [(w[k], "₹" + format_inr(dues[k])) for k in ("principal", "interest", "penal")]
    if dues["paid_since"]:
        due_rows.append((w["paid_since"], "− ₹" + format_inr(dues["paid_since"])))
    due_rows.append((w["total"], "₹" + format_inr(dues["total"])))
    g = c["grievance"]
    contact = " · ".join(x for x in (g["name"], g["phone"], g["email"], g["address"]) if x)
    e = html.escape
    return document(
        w["title"], receipt["language"],
        f"""<p class="lender">{e(c['lender_name'])}</p>
<h1>{e(w['title'])}</h1>
<p class="badge{'' if c['kind'] == 'FINAL' else ' wait'}">{e(w[c['kind']])}</p>
<p class="amount">₹{format_inr(c['amount'])}</p>
{table(rows)}
{'' if c['kind'] == 'FINAL' else f"<p>{e(w['follows'])}</p>"}
<h2>{e(w['dues'])}</h2>
{table(due_rows)}
<p>{e(w['owed_to'].format(lender=c['lender_name']))}</p>
<p>{e(w['help'])}: {e(contact)}</p>
<p class="label">{e(' · '.join(x for x in (w['synthetic'] if c['synthetic'] else '', c['label']) if x))}</p>""",
    )


def table(rows: list[tuple[str, str | None]]) -> str:
    cells = (f"<div><dt>{html.escape(k)}</dt><dd>{html.escape(v)}</dd></div>" for k, v in rows if v)
    return f"<dl>{''.join(cells)}</dl>"


def document(title: str, language: str, body: str) -> str:
    """A small page with no script and no outside file. The caller escapes the values in `body`."""
    return f"""<!DOCTYPE html>
<html lang="{language}"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1"><meta name="robots" content="noindex">
<title>{html.escape(title)}</title><style>
body{{font:16px/1.5 system-ui,sans-serif;color:#16202b;background:#f3f5f7;margin:0;padding:16px}}
main{{max-width:440px;margin:0 auto;background:#fff;border:1px solid #d5dbe1;border-radius:12px;padding:20px}}
h1{{font-size:20px;margin:0}} h2{{font-size:16px;margin:20px 0 4px}} .lender{{margin:0;color:#4a5866}}
.amount{{font-size:32px;font-weight:700;margin:8px 0}}
.badge{{display:inline-block;margin:8px 0 0;padding:2px 10px;border-radius:999px;background:#e3f4e8;color:#14532d;font-weight:600}}
.badge.wait{{background:#fff4d6;color:#5c4300}}
dl{{margin:0}} dl div{{display:flex;justify-content:space-between;gap:16px;padding:6px 0;border-bottom:1px solid #e6eaee}}
dt{{color:#4a5866}} dd{{margin:0;text-align:right;overflow-wrap:anywhere}}
.label{{margin:20px 0 0;padding:8px;background:#fff4d6;color:#5c4300;font-weight:600;text-align:center;border-radius:8px}}
button{{width:100%;min-height:48px;margin-top:16px;border:0;border-radius:8px;background:#0b5cad;color:#fff;font:inherit;font-weight:600}}
</style></head><body><main>
{body}
</main></body></html>"""
