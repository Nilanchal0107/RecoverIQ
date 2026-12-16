"""The public routes of the message channels: provider webhooks (O99 to O101, O103) and the unsubscribe link (O102)."""

import html

from fastapi import APIRouter, Depends, Header, Query
from fastapi.responses import HTMLResponse, PlainTextResponse

from ..core.db import get_db
from ..domain import delivery_service, receipts_service
from .payments import page, raw_body

router = APIRouter(prefix="/api")


@router.post("/webhooks/sms", operation_id="O99")  # R08-BR1, BR6
def sms_webhook(
    raw: bytes = Depends(raw_body),
    x_signature: str | None = Header(default=None),
    x_timestamp: str | None = Header(default=None),
    conn=Depends(get_db),
):
    return delivery_service.sms_webhook(conn, raw=raw, signature=x_signature, timestamp=x_timestamp)


@router.post("/webhooks/brevo", operation_id="O100")
def brevo_webhook(
    raw: bytes = Depends(raw_body), authorization: str | None = Header(default=None), conn=Depends(get_db)
):
    return delivery_service.brevo_webhook(conn, raw=raw, authorization=authorization)


@router.post("/webhooks/whatsapp", operation_id="O101")
def whatsapp_webhook(
    raw: bytes = Depends(raw_body), x_hub_signature_256: str | None = Header(default=None), conn=Depends(get_db)
):
    return delivery_service.whatsapp_webhook(conn, raw=raw, signature=x_hub_signature_256)


@router.get("/webhooks/whatsapp", operation_id="O103", response_class=PlainTextResponse)
def whatsapp_challenge(
    mode: str | None = Query(default=None, alias="hub.mode"),
    token: str | None = Query(default=None, alias="hub.verify_token"),
    challenge: str | None = Query(default=None, alias="hub.challenge"),
):
    return delivery_service.whatsapp_challenge(mode, token, challenge)


@router.get("/unsubscribe/{token}", operation_id="O102", response_class=HTMLResponse)  # R08-BR6
def unsubscribe(token: str, conn=Depends(get_db)):
    lender = html.escape(delivery_service.unsubscribe(conn, token))
    return page(receipts_service.document(
        "Emails stopped", "en",
        f'<p class="lender">{lender}</p><h1>Emails stopped ✓</h1><p>You will get no more emails about your loan.</p>'))
