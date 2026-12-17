"""The packs that a manager downloads: evidence pack (O8, W04) and due-diligence pack (O92, W19)."""

from typing import Literal
from uuid import UUID

from fastapi import APIRouter, Depends, Request, Response

from ..core.db import get_db
from ..domain import due_diligence_service, evidence_service
from ..domain.auth import Principal, require

router = APIRouter(prefix="/api")
MEDIA = {"pdf": "application/pdf", "json": "application/json"}


def _file(content: bytes, name: str, fmt: str) -> Response:
    return Response(content, media_type=MEDIA[fmt], headers={
        "Content-Disposition": f'attachment; filename="{name}.{fmt}"', "Cache-Control": "no-store"})


@router.get("/cases/{case_id}/evidence-pack", operation_id="O8")  # W04 (R15-BR8, R15-BR9)
def evidence_pack(
    case_id: UUID,
    format: Literal["pdf", "json"] = "pdf",
    p: Principal = Depends(require("O8")),
    conn=Depends(get_db),
):
    return _file(evidence_service.export(conn, p, case_id=case_id, fmt=format), f"evidence-{case_id}", format)


@router.get("/exports/{kind}", operation_id="O92")  # W19 (R16-BR6). `exit` is not built (OQ-30)
def export_pack(
    kind: Literal["due-diligence"],
    request: Request,
    p: Principal = Depends(require("O92")),
    conn=Depends(get_db),
):
    operations = due_diligence_service.operations_of(request.app.openapi())
    return _file(due_diligence_service.export(conn, p, operations), "due-diligence-pack", "pdf")
