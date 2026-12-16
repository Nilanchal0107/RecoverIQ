"""Payment routes: links (O7), webhook (O33), pending list (O66), receipt page (O68), simulated page (O105, O106)."""

import html
from typing import Literal
from uuid import UUID

from fastapi import APIRouter, Depends, Header, Request
from fastapi.responses import HTMLResponse
from pydantic import BaseModel, ConfigDict, StrictInt

from ..core.db import get_db
from ..domain import payments_service, receipts_service
from ..domain.auth import Principal, require
from ..domain.scoring import format_inr

router = APIRouter(prefix="/api")

# The public pages hold personal data behind a secret link, so no cache, no referrer and no script.
_PAGE_HEADERS = {
    "Cache-Control": "no-store",
    "Referrer-Policy": "no-referrer",
    "X-Content-Type-Options": "nosniff",
    "Content-Security-Policy": (
        "default-src 'none'; style-src 'unsafe-inline'; form-action 'self'; frame-ancestors 'none'; base-uri 'none'"
    ),
}


def _page(content: str) -> HTMLResponse:
    return HTMLResponse(content, headers=_PAGE_HEADERS)


async def _raw_body(request: Request) -> bytes:
    return await request.body()


class PaymentLinkBody(BaseModel):
    model_config = ConfigDict(extra="forbid")
    amount: StrictInt | None = None  # paise
    purpose: Literal["QR", "MANAGER"]


@router.post("/cases/{case_id}/payment-links", status_code=201, operation_id="O7")  # M08, W04 (R09-BR2)
def create_payment_link(
    case_id: UUID, body: PaymentLinkBody, p: Principal = Depends(require("O7")), conn=Depends(get_db)
):
    return payments_service.create_link(conn, p, case_id=case_id, amount=body.amount, purpose=body.purpose)


@router.post("/webhooks/razorpay", operation_id="O33")  # R10-BR2, BR3
def razorpay_webhook(
    raw: bytes = Depends(_raw_body),
    x_razorpay_signature: str | None = Header(default=None),
    x_razorpay_event_id: str | None = Header(default=None),
    conn=Depends(get_db),
):
    return payments_service.receive_webhook(
        conn, raw=raw, signature=x_razorpay_signature, event_id=x_razorpay_event_id
    )


@router.get("/payments/pending", operation_id="O66")  # W08 (R10-BR6)
def pending_payments(branch_id: UUID | None = None, p: Principal = Depends(require("O66")), conn=Depends(get_db)):
    return payments_service.pending(conn, p, branch_id=branch_id)


@router.get("/receipts/{public_token}", operation_id="O68", response_class=HTMLResponse)  # B03 (R09-BR4)
def receipt_page(public_token: str, conn=Depends(get_db)):
    return _page(receipts_service.page(conn, public_token))


@router.get("/mock-pay/{gateway_link_id}", operation_id="O105", response_class=HTMLResponse)
def mock_pay_page(gateway_link_id: str, conn=Depends(get_db)):
    link, lender = payments_service.mock_link(conn, gateway_link_id)
    action = (
        '<form method="post"><button>Pay (simulated)</button></form>'
        if link["status"] == "CREATED"
        else f"<p>This link is not active: {link['status'].lower()}.</p>"
    )
    return _page(receipts_service.document(
        "Simulated payment", "en",
        f"""<p class="lender">{html.escape(lender)}</p><h1>Loan repayment</h1>
<p class="amount">₹{format_inr(link['amount'])}</p>{action}
<p class="label">Simulated payment · no money moves · SYNTHETIC DEMO DATA</p>""",
    ))


@router.post("/mock-pay/{gateway_link_id}", operation_id="O106", response_class=HTMLResponse)
def mock_pay(gateway_link_id: str, conn=Depends(get_db)):
    receipt = payments_service.mock_pay(conn, gateway_link_id)
    return _page(receipts_service.document(
        "Simulated payment", "en",
        f"""<h1>Payment received ✓</h1>
<p><a href="/api/receipts/{receipt['public_token']}">Open the receipt</a></p>
<p class="label">Simulated payment · no money moves · SYNTHETIC DEMO DATA</p>""",
    ))
