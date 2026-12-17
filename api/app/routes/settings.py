"""Lender settings (O93, O18, W19)."""

from typing import Any, Literal

from fastapi import APIRouter, Depends
from pydantic import BaseModel, ConfigDict

from ..core.db import get_db
from ..domain import settings_service
from ..domain.auth import Principal, require

router = APIRouter(prefix="/api")


class SettingBody(BaseModel):
    model_config = ConfigDict(extra="forbid")
    value: Any


@router.get("/settings", operation_id="O93")  # W19
def get_settings(p: Principal = Depends(require("O93")), conn=Depends(get_db)):
    return settings_service.get_settings(conn, p)


@router.put("/settings/{key}", operation_id="O18")  # W10, W19 (R08-BR1, R12-BR1, R11-BR8, R06-BR5, CR-19, R16-BR2)
def put_setting(
    key: Literal[
        "unit_costs",
        "dispute_owners",
        "channel_switches",
        "far_visit_km",
        "cash_limit",
        "retention_overrides",
        "fair_score_weights",
    ],
    body: SettingBody,
    p: Principal = Depends(require("O18")),
    conn=Depends(get_db),
):
    return settings_service.put_setting(conn, p, key=key, value=body.value)
