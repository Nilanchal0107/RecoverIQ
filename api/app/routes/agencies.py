"""Agency master list and CSV export (O85–O88, W17)."""

from datetime import date
from typing import Literal
from uuid import UUID

from fastapi import APIRouter, Depends
from fastapi.responses import Response
from pydantic import BaseModel, ConfigDict

from ..core.db import get_db
from ..domain import agencies_service
from ..domain.auth import Principal, require

router = APIRouter(prefix="/api")


class AgencyCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    name: str
    type: Literal["CORPORATE", "INDIVIDUAL"]
    correspondence_address: str
    engagement_start: date
    engagement_end: date | None = None
    purpose: str


class AgencyPatch(BaseModel):
    model_config = ConfigDict(extra="forbid")
    name: str | None = None
    type: Literal["CORPORATE", "INDIVIDUAL"] | None = None
    correspondence_address: str | None = None
    engagement_start: date | None = None
    engagement_end: date | None = None
    purpose: str | None = None


@router.get("/agencies", operation_id="O85")  # W17 (R15-BR10)
def list_agencies(p: Principal = Depends(require("O85")), conn=Depends(get_db)):
    return agencies_service.list_agencies(conn, p)


@router.post("/agencies", status_code=201, operation_id="O86")  # W17 (CR-13)
def create_agency(body: AgencyCreate, p: Principal = Depends(require("O86")), conn=Depends(get_db)):
    return agencies_service.create_agency(conn, p, body=body.model_dump())


@router.patch("/agencies/{agency_id}", operation_id="O87")  # W17 (CR-13)
def update_agency(agency_id: UUID, body: AgencyPatch, p: Principal = Depends(require("O87")), conn=Depends(get_db)):
    # A field that is sent as null is a change (refused for a required field); a field that is left out is not.
    return agencies_service.update_agency(conn, p, agency_id=agency_id, body=body.model_dump(exclude_unset=True))


@router.get("/agencies/export.csv", operation_id="O88")  # W17 (R15-BR10)
def export_agencies(p: Principal = Depends(require("O88")), conn=Depends(get_db)):
    return Response(
        agencies_service.export_csv(conn, p),
        media_type="text/csv",
        headers={"Content-Disposition": 'attachment; filename="agencies.csv"'},
    )
