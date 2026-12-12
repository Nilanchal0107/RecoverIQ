"""Branch pin-code load (O65, W06)."""

from uuid import UUID

from fastapi import APIRouter, Depends, File, UploadFile

from ..core.db import get_db
from ..domain.auth import Principal, require
from ..domain.imports_parser import MAX_BYTES
from ..domain.pincodes_service import replace_branch_pincodes

router = APIRouter(prefix="/api")


@router.put("/org-units/{branch_id}/pincodes", operation_id="O65")  # W06 (R04-BR2)
async def put_pincodes(
    branch_id: UUID,
    file: UploadFile = File(...),
    p: Principal = Depends(require("O65")),
    conn=Depends(get_db),
):
    return replace_branch_pincodes(conn, p, branch_id=branch_id, raw=await file.read(MAX_BYTES + 1))
