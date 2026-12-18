"""W12 Sentiment map and watch-list (O22, O78; R19-BR3 – BR6)."""

from typing import Literal
from uuid import UUID

from fastapi import APIRouter, Depends

from ..core.db import get_db
from ..domain import sentiment_service
from ..domain.auth import Principal, require

router = APIRouter(prefix="/api")


@router.get("/sentiment", operation_id="O22")
def sentiment(level: Literal["STATE", "CITY"] = "STATE", org_unit_id: UUID | None = None,
              p: Principal = Depends(require("O22")), conn=Depends(get_db)):
    return sentiment_service.get_view(conn, p, level=level, org_unit_id=org_unit_id)


@router.post("/sentiment/run", status_code=202, operation_id="O78")
def run(p: Principal = Depends(require("O78")), conn=Depends(get_db)):
    return sentiment_service.run_now(conn, p)
