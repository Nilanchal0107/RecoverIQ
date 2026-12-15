"""Allocation board (O11, O60, O61, O12, O62, O64, O13, O63; W05, R04)."""

from datetime import date
from typing import Literal
from uuid import UUID

from fastapi import APIRouter, Depends
from pydantic import BaseModel, ConfigDict, Field

from ..core.db import get_db
from ..domain import allocation_service as svc
from ..domain.auth import Principal, require

router = APIRouter(prefix="/api")

NoticeChannel = Literal["SMS", "EMAIL", "POST"]


class RunBody(BaseModel):
    model_config = ConfigDict(extra="forbid")
    branch_id: UUID


class ConfirmItem(BaseModel):
    model_config = ConfigDict(extra="forbid")
    allocation_id: UUID
    case_version: int
    notice_channel: NoticeChannel


class ConfirmBody(BaseModel):
    model_config = ConfigDict(extra="forbid")
    items: list[ConfirmItem] = Field(min_length=1, max_length=500)


class DiscardBody(BaseModel):
    model_config = ConfigDict(extra="forbid")
    allocation_ids: list[UUID] = Field(min_length=1, max_length=500)


class ReassignBody(BaseModel):
    model_config = ConfigDict(extra="forbid")
    case_id: UUID
    version: int
    agent_id: UUID
    reason: str = Field(max_length=500)
    notice_channel: NoticeChannel


class PostedOnBody(BaseModel):
    model_config = ConfigDict(extra="forbid")
    posted_on: date


class CapacityBody(BaseModel):
    model_config = ConfigDict(extra="forbid")
    capacity: int


@router.post("/allocations/run", status_code=201, operation_id="O11")  # R04-BR3, BR4, BR8, BR10
def run(body: RunBody, p: Principal = Depends(require("O11")), conn=Depends(get_db)):
    return svc.run_allocation(conn, p, branch_id=body.branch_id)


@router.post("/allocations/confirm", operation_id="O60")  # R04-BR8, BR9, BR14
def confirm(body: ConfirmBody, p: Principal = Depends(require("O60")), conn=Depends(get_db)):
    return svc.confirm(conn, p, items=[i.model_dump() for i in body.items])


@router.post("/allocations/discard", operation_id="O61")  # State Machines, Allocation
def discard(body: DiscardBody, p: Principal = Depends(require("O61")), conn=Depends(get_db)):
    return svc.discard(conn, p, allocation_ids=body.allocation_ids)


@router.post("/allocations/reassign", status_code=201, operation_id="O12")  # R04-BR10 – BR12
def reassign(body: ReassignBody, p: Principal = Depends(require("O12")), conn=Depends(get_db)):
    return svc.reassign(conn, p, **body.model_dump())


@router.post("/allocations/{allocation_id}/posted-on", operation_id="O62")  # R04-BR9
def posted_on(allocation_id: UUID, body: PostedOnBody, p: Principal = Depends(require("O62")), conn=Depends(get_db)):
    return svc.set_posted_on(conn, p, allocation_id=allocation_id, posted_on=body.posted_on)


@router.get("/allocations/needs-attention", operation_id="O64")  # R04-BR10, BR11
def needs_attention(branch_id: UUID, p: Principal = Depends(require("O64")), conn=Depends(get_db)):
    return svc.needs_attention(conn, p, branch_id=branch_id)


@router.get("/agents", operation_id="O13")  # R04-BR3, BR5, BR6
def list_agents(branch_id: UUID, p: Principal = Depends(require("O13")), conn=Depends(get_db)):
    return svc.list_agents(conn, p, branch_id=branch_id)


@router.patch("/agents/{agent_id}", operation_id="O63")  # R04-BR5, BR11
def set_capacity(agent_id: UUID, body: CapacityBody, p: Principal = Depends(require("O63")), conn=Depends(get_db)):
    return svc.set_capacity(conn, p, agent_id=agent_id, capacity=body.capacity)
