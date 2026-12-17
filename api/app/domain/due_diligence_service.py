"""The due-diligence pack of the lender, as a PDF (O92, W19; R16-BR6, CR-24).

It is a draft, because OQ-10 (what the RBI outsourcing rules require) is open. The tables of roles, masking and
retention come from the running code and settings, so they cannot disagree with the product. A fact that nobody has
confirmed is written as "Pending", with its task. The pack holds no borrower data.

The exit export (`kind` = `exit`) is not built: its contents are OQ-30.
"""

from datetime import datetime
from uuid import UUID

from ..core import config
from ..core.pdf import Pdf
from . import audit, classification, pii, settings_service
from .auth import Principal
from .evidence_service import when
from .permissions import BUSINESS_ROLES, RANK_PERMISSIONS, permissions_of, role_ranks

_HOW = {
    pii.FULL: "full", pii.HIDDEN: "not shown", pii.INITIALS: "initials", pii.PINCODE: "pin code only",
}
_MASKS = {"phone": "98XXXXXX21", "email": "a***@g***.com", "loan_account_no": "last 4"}
_FIELDS = (("phone", "Phone"), ("email", "Email"), ("name", "Name"), ("address", "Address"),
           ("loan_account_no", "Loan account number"))
PENDING_REGION = "Pending: the region is not confirmed"


def operations_of(openapi: dict) -> list[tuple[str, str, str]]:
    """The (ID, method, path) of each built operation that a user role can hold, in the sequence of the IDs."""
    found = [(op["operationId"], method.upper(), path) for path, methods in openapi["paths"].items()
             for method, op in methods.items() if op["operationId"] in RANK_PERMISSIONS]
    return sorted(found, key=lambda o: int(o[0][1:]))


def _subprocessors() -> list[tuple[str, str, str, str, str]]:
    """Each outside service, the data that it gets, its region, and its mode on this server."""
    live = lambda mode: "Simulated: no data goes out" if mode == "mock" else "On"  # noqa: E731
    return [
        ("Microsoft Azure (virtual machine)", "API, database, backups, audio files", "All data",
         "Planned: Central India. Pending: proof of the region (T-01)", "Host"),
        ("Vercel", "Files of the web app", "No borrower data", "Not applicable: static files only", "On"),
        ("Razorpay", "Payment links and their status", "Amount, reference", PENDING_REGION, live(config.RAZORPAY_MODE)),
        ("SMS Gateway for Android (cloud relay)", "SMS", "Phone, message text", PENDING_REGION, live(config.SMS_MODE)),
        ("Meta (WhatsApp Cloud API)", "WhatsApp messages", "Phone, template values", PENDING_REGION,
         live(config.WHATSAPP_MODE)),
        ("Brevo", "Email", "Email address, message text", PENDING_REGION, live(config.EMAIL_MODE)),
        ("OpenStreetMap", "Map pictures for the review of a visit (W09)", "The map area near a visit. No name or phone",
         PENDING_REGION, "On"),
        ("Speech to text", "Transcripts of voice notes", "Audio", "The worker of the team. No outside service gets audio",
         "In-house"),
    ]


def _flow(pdf: Pdf) -> None:
    """The data-flow diagram (Architecture §1): who sends which data to whom."""
    if pdf.get_y() > pdf.h - 105:
        pdf.add_page()
    top, left = pdf.get_y() + 2, pdf.l_margin
    w, h = 62, 14

    def box(x: float, y: float, title: str, sub: str, fill=(239, 246, 255), height: float = h) -> None:
        pdf.set_fill_color(*fill)
        pdf.set_draw_color(100, 116, 139)
        pdf.rect(x, y, w, height, style="DF")
        pdf.set_xy(x, y + height / 2 - 5)
        pdf.set_font("sans", "B", 8)
        pdf.cell(w, 5, title, align="C")
        pdf.set_xy(x, y + height / 2)
        pdf.set_font("sans", "", 7)
        pdf.cell(w, 4, sub, align="C")

    def arrow(x1: float, x2: float, y: float, text: str, *, both: bool = False) -> None:
        pdf.set_draw_color(71, 85, 105)
        pdf.line(x1, y, x2, y)
        for side in (-1.2, 1.2):
            pdf.line(x2, y, x2 - 2, y + side)
            if both:
                pdf.line(x1, y, x1 + 2, y + side)
        pdf.set_xy(x1, y - 4)
        pdf.set_font("sans", "", 6)
        pdf.cell(x2 - x1, 3.5, text, align="C")

    gap, step = (pdf.epw - 3 * w) / 2, 18
    mid, right = left + w + gap, left + 2 * (w + gap)
    people = (("Agent phone", "encrypted local database", "own cases, over HTTPS"),
              ("Managers in a browser", "L2, L1, Executive", "masked data, over HTTPS"),
              ("AI worker", "computer of the team", "gets audio, sends transcripts"),
              ("Borrower", "no login", "opens the receipt link"))
    services = (("Razorpay", "payment links", "amount, reference"),
                ("SMS Gateway relay", "SMS to the borrower", "phone, message text"),
                ("Meta WhatsApp", "messages to the borrower", "phone, template values"),
                ("Brevo", "email to the borrower", "email address, message text"))
    grey = (248, 250, 252)
    box(mid, top, "RecoverIQ API + PostgreSQL", "one virtual machine, planned: Central India", (220, 252, 231),
        3 * step + h)
    for i, (title, sub, text) in enumerate(people):
        box(left, top + i * step, title, sub)
        arrow(left + w, mid, top + i * step + h / 2, text, both=True)
    for i, (title, sub, text) in enumerate(services):
        box(right, top + i * step, title, sub, grey)
        arrow(mid + w, right, top + i * step + h / 2, text)
    pdf.set_xy(left, top + 4 * step + 1)
    pdf.paragraph("Vercel sends the files of the web app to the browser. It stores no borrower data. The payment and"
                  " message services send status reports back, and the API checks the signature or the token of each"
                  " one. The browser gets map pictures from OpenStreetMap for the review of a visit (W09).")


def build(conn, lender_id: UUID, role: str, operations: list[tuple[str, str, str]]) -> bytes:
    lender = conn.execute("SELECT name, type, is_synthetic FROM lender WHERE id = %s", (lender_id,)).fetchone()
    months = settings_service.retention(conn, lender_id)
    ranks = role_ranks(conn, lender_id)
    check = audit.verify(conn, lender_id)

    pdf = Pdf("Due-diligence pack", "DRAFT" + (" · SYNTHETIC DEMO DATA" if lender["is_synthetic"] else ""))
    pdf.paragraph(
        f"Lender: {lender['name']} ({lender['type']}). Made {when(datetime.now(classification.IST))} India time for the"
        f" role {role}.")
    pdf.paragraph("DRAFT. What the RBI outsourcing rules require in this pack is an open question (OQ-10). \"Pending\""
                  " shows a point that is not proved yet. The last part lists each of them.")

    pdf.heading("1. Data flow")
    _flow(pdf)

    pdf.heading("2. Personal fields and masking")
    pdf.paragraph("The server masks each response for the role of the reader (R16-BR1). A manager can see one masked"
                  " field after they give a reason, and the audit log keeps each such event.")
    pdf.rows(("Field", *BUSINESS_ROLES),
             [(label, *(_MASKS[field] if (how := pii.how(field, ranks[r])) == pii.MASKED else _HOW[how]
                        for r in BUSINESS_ROLES)) for field, label in _FIELDS]
             + [("Agent phone", "own only", *(_HOW[pii.how("agent_phone", ranks[r])] for r in BUSINESS_ROLES[1:])),
                ("Recordings and voice notes", "own only", "play, logged", "play, logged", "not shown"),
                ("Typed notes and transcripts", "own cases", "full", "full", "not shown")])
    pdf.paragraph("Phone, email, address and loan account number are encrypted in the database with AES-256-GCM. Each"
                  " value has the ID of its key. The keys are not in the database (R16-BR3, R16-BR5). The rule"
                  " for all traffic is HTTPS (R16-BR4).")

    pdf.heading("3. Retention")
    pdf.paragraph("A job runs each hour and deletes what is past its period. A legal hold stops every deletion of its"
                  " case (R16-BR2). These are the periods of this lender now:")
    pdf.rows(("Data", "Kept", "Then"), [
        ("Call recordings", f"{months['recording_months']} months from the call", "Deleted, with an audit event (CR-02)"),
        ("Voice notes and transcripts", f"{months['voice_note_months']} months from the capture",
         "Deleted, with an audit event"),
        ("Name, phone, email, address, loan number, free text",
         f"{months['borrower_months']} months after the case is paid or closed", "Erased. IDs, amounts and history stay"),
        ("Audit events", "The life of the lender's account",
         "The details are erased with the fields of the borrower. The hashes stay (R15-BR4)"),
    ])

    pdf.heading("4. Sub-processors")
    pdf.rows(("Service", "Purpose", "Data", "Region", "Mode now"), _subprocessors(), widths=(3, 3, 3, 4, 2.5))

    pdf.heading("5. Hosting in India")
    pdf.paragraph("The rule: all data is stored only on servers in India. If data is processed outside India, it must be"
                  " deleted there and brought back within 24 hours (CR-09). The plan is one virtual machine in the Azure"
                  " region Central India, with the API, the database and the backups.")
    pdf.paragraph("Pending: the proof that the subscription uses this region (T-01).", bold=True)

    pdf.heading("6. Roles and permissions")
    pdf.paragraph("Each operation has one permission, and the server checks it for each request (R17). A manager sees only"
                  " the cases of their branch (L2) or region (L1). This table comes from the running server.")
    held = {r: permissions_of(r, ranks[r]) for r in BUSINESS_ROLES}
    pdf.rows(("Operation", "Request", *BUSINESS_ROLES),
             [(op, f"{method} {path}", *("Yes" if op in held[r] else "No" for r in BUSINESS_ROLES))
              for op, method, path in operations], widths=(1.2, 6, 1, 1, 1, 1), size=7)

    pdf.heading("7. Audit chain")
    pdf.paragraph("Each change writes one audit event. Each event holds the SHA-256 hash of the event before it, so a"
                  " changed or lost event breaks the chain (R15-BR3). The database user of the API cannot change or delete"
                  " an event (R15-BR4). One database function can erase the details of old events after the retention"
                  " period, and the check finds any other change. To check the chain, open the audit log (W14) and press \"Verify chain\".")
    pdf.paragraph(f"Check of this lender's chain now: {check['checked']} events, "
                  + ("PASSED" if check["ok"] else f"FAILED at event {check['first_broken_seq']}"), bold=True)

    pdf.heading("8. Breach procedure")
    pdf.paragraph("The rule: tell each affected person without delay, and send a full report to the Data Protection Board"
                  " within 72 hours (CR-10).")
    pdf.paragraph("Pending: the runbook with the steps and the names (T-10).", bold=True)

    pdf.heading("9. Exit export")
    pdf.paragraph("The data of each lender has its own lender ID, so it can be given back separately (CR-24).")
    pdf.paragraph("Pending: the contents of the exit file and its masking are an open question (OQ-30). The export is not"
                  " built.", bold=True)

    pdf.heading("10. Open points")
    pdf.rows(("ID", "What is missing"), [
        ("OQ-10", "What the RBI outsourcing rules require in this pack"),
        ("OQ-30", "The contents and the masking of the exit file"),
        ("T-01", "Proof of the Azure region in India"),
        ("T-10", "The breach runbook"),
        ("CR-09", "The server regions of Razorpay, the SMS relay, Meta, Brevo and OpenStreetMap"),
    ], widths=(1, 8))
    return pdf.to_bytes()


def export(conn, p: Principal, operations: list[tuple[str, str, str]]) -> bytes:
    content = build(conn, p.lender_id, p.role, operations)
    audit.record(
        conn, lender_id=p.lender_id, actor_id=p.user_id, actor_role=p.role, action="DUE_DILIGENCE_EXPORTED",
        entity="lender", entity_id=p.lender_id, org_unit_id=p.org_unit_id, rule_ids=["R16-BR6"],
        payload={"kind": "due-diligence", "format": "pdf"})
    return content
