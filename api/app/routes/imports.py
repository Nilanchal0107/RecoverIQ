"""Case intake endpoints (O26, O90; R01-BR1 to R01-BR9)."""

from datetime import date
from uuid import UUID

from fastapi import APIRouter, Depends, File, Form, UploadFile

from ..core.db import get_db
from ..domain.auth import Principal, require
from ..domain.imports_parser import MAX_BYTES
from ..domain.imports_service import get_import_batch, run_import_batch

router = APIRouter(prefix="/api")


@router.post("/imports", operation_id="O26", status_code=202)
async def create_import(
    file: UploadFile = File(...),
    as_of_date: date | None = Form(default=None),
    is_synthetic: bool = Form(...),
    p: Principal = Depends(require("O26")),
    conn=Depends(get_db),
):
    raw = await file.read(MAX_BYTES + 1)
    return run_import_batch(
        conn,
        p=p,
        filename=file.filename or "upload",
        raw=raw,
        as_of_date=as_of_date,
        is_synthetic=is_synthetic,
    )


@router.get("/imports/{batch_id}", operation_id="O90")
def get_import(batch_id: UUID, p: Principal = Depends(require("O90")), conn=Depends(get_db)):
    return get_import_batch(conn, batch_id=batch_id, lender_id=p.lender_id)
