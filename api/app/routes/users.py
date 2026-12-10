"""Users (W16) and the first Executive (O80, O81, O82, O89; R17-BR5)."""

from typing import Annotated, Literal
from uuid import UUID

from fastapi import APIRouter, Depends
from pydantic import BaseModel, ConfigDict, StringConstraints

from ..core.db import get_db
from ..domain import users_service
from ..domain.auth import Principal, require

router = APIRouter(prefix="/api")

Name = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=200)]
Email = Annotated[str, StringConstraints(strip_whitespace=True, max_length=254)]


class NewUser(BaseModel):
    model_config = ConfigDict(extra="forbid")
    role: Literal["AGENT", "L2", "L1", "EXEC"]
    org_unit_id: UUID | None = None
    name: Name
    email: Email | None = None
    phone: str | None = None
    agent_profile: dict | None = None


class UserChange(BaseModel):
    # `role` is not here, so a request that sends it fails with 400 (Decision Log 2026-12-09).
    model_config = ConfigDict(extra="forbid")
    name: Name | None = None
    email: Email | None = None
    phone: str | None = None
    org_unit_id: UUID | None = None
    state: Literal["DEACTIVATED"] | None = None


class FirstExec(BaseModel):
    model_config = ConfigDict(extra="forbid")
    name: Name
    email: Email


@router.get("/users", operation_id="O80")  # W16
def list_users(
    role: Literal["AGENT", "L2", "L1", "EXEC"] | None = None,
    org_unit_id: UUID | None = None,
    state: Literal["ACTIVE", "DEACTIVATED"] | None = None,
    p: Principal = Depends(require("O80")),
    conn=Depends(get_db),
):
    return users_service.list_users(conn, p, role=role, org_unit_id=org_unit_id, state=state)


@router.post("/users", operation_id="O81", status_code=201)  # W16
def create_user(body: NewUser, p: Principal = Depends(require("O81")), conn=Depends(get_db)):
    return users_service.create_user(
        conn,
        p,
        role=body.role,
        org_unit_id=body.org_unit_id,
        name=body.name,
        email=body.email,
        phone=body.phone,
    )


@router.patch("/users/{user_id}", operation_id="O82")  # W16
def change_user(
    user_id: UUID,
    body: UserChange,
    p: Principal = Depends(require("O82")),
    conn=Depends(get_db),
):
    changes = body.model_dump(exclude_unset=True)
    return users_service.update_user(conn, p, user_id, changes=changes)


@router.post("/setup/first-exec", operation_id="O89", status_code=201)  # W01
def first_exec(body: FirstExec, p: Principal = Depends(require("O89")), conn=Depends(get_db)):
    """The setup account creates the lender's first Executive. Then the setup account is
    deactivated (R17-BR5, R17-AC4)."""
    return users_service.create_first_exec(conn, p, name=body.name, email=body.email)
