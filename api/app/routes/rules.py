"""Portfolio rules, track thresholds, and default-rule preview/confirm routes (O94, O17, O73, O21)."""

from typing import Any, Literal
from uuid import UUID

from fastapi import APIRouter, Depends
from pydantic import BaseModel, ConfigDict

from ..core.db import get_db
from ..domain import rules_service
from ..domain.auth import Principal, require

router = APIRouter(prefix="/api")

PortfolioRuleKind = Literal["TRACK_THRESHOLD", "CONTACT_WINDOW", "CONTACT_CAPS", "MFI_MEETING_GATE"]


class PortfolioRuleUpdateRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    params: dict[str, Any]


class DefaultRulePreviewRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    params: dict[str, Any]


class DefaultRuleApplyRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    params: dict[str, Any]
    preview_id: UUID


@router.get("/portfolios/{portfolio_id}/rules", operation_id="O94")  # W10, W11 (R03-BR2, R15-BR5)
def get_portfolio_rules(
    portfolio_id: UUID,
    p: Principal = Depends(require("O94")),
    conn=Depends(get_db),
):
    return rules_service.get_portfolio_rules(conn, p, portfolio_id=portfolio_id)


@router.put("/portfolios/{portfolio_id}/rules/{kind}", operation_id="O17")  # W10, W11 (R03-BR2, R15-BR5)
def update_portfolio_rule(
    portfolio_id: UUID,
    kind: PortfolioRuleKind,
    body: PortfolioRuleUpdateRequest,
    p: Principal = Depends(require("O17")),
    conn=Depends(get_db),
):
    return rules_service.update_portfolio_rule(conn, p, portfolio_id=portfolio_id, kind=kind, params=body.params)


@router.post("/portfolios/{portfolio_id}/default-rule/preview", operation_id="O73")  # W11 (R18-BR4)
def preview_default_rule(
    portfolio_id: UUID,
    body: DefaultRulePreviewRequest,
    p: Principal = Depends(require("O73")),
    conn=Depends(get_db),
):
    return rules_service.preview_default_rule(conn, p, portfolio_id=portfolio_id, params=body.params)


@router.put("/portfolios/{portfolio_id}/default-rule", status_code=202, operation_id="O21")  # W11 (R18-BR4)
def apply_default_rule(
    portfolio_id: UUID,
    body: DefaultRuleApplyRequest,
    p: Principal = Depends(require("O21")),
    conn=Depends(get_db),
):
    return rules_service.apply_default_rule_with_preview(
        conn,
        p,
        portfolio_id=portfolio_id,
        params=body.params,
        preview_id=body.preview_id,
    )
