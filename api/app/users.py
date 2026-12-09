"""Users (W16) and the first Executive (O80, O81, O82, O89; R17-BR5).

Rules (R17-BR5, Permissions Matrix §2; Decision Log 2026-12-09):
- Nobody grants a role at or above their own rank (RANK_TOO_HIGH).
- L1 creates, edits and deactivates agents and L2 managers in their region.
- The Executive creates and deactivates L1 managers. It does not edit them.
- A role does not change after creation. To change a role, deactivate the user and create a new one.
- A new user gets a one-time password. The response shows it one time only. The API keeps only its hash.
- In TK-02, the API does not create agents. An agent needs an agent profile (E5), which comes later
  (Open Questions OQ-20).
- Each change writes one audit event in the same transaction (R15-BR1, R17-AC4).
"""

import re
from typing import Annotated, Literal
from uuid import UUID

import psycopg
from fastapi import APIRouter, Depends
from pydantic import BaseModel, ConfigDict, StringConstraints

from . import audit, pii, sessions
from .db import get_db
from .errors import ApiError, field_error
from .masking import mask_email, mask_name, mask_phone
from .permissions import check_can_manage
from .scope import managed_unit_ids
from .security import Principal, hasher, new_password, require

router = APIRouter(prefix="/api")

# The kind of org unit that each role needs (E4). The Executive has none.
UNIT_KIND = {"AGENT": "BRANCH", "L2": "BRANCH", "L1": "REGION", "EXEC": None}
EMAIL = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
PHONE = re.compile(r"^\+[1-9]\d{7,14}$")  # E.164 (E4)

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


def _user_out(conn, user_id, reader_rank: int | None) -> dict:
    u = conn.execute(
        """
        SELECT u.*, o.name AS org_unit_name,
               (SELECT max(s.created_at) FROM web_session s WHERE s.user_id = u.id) AS last_sign_in_at
        FROM app_user u LEFT JOIN org_unit o ON o.id = u.org_unit_id WHERE u.id = %s
        """,
        (user_id,),
    ).fetchone()
    keys = ("id", "role", "org_unit_id", "org_unit_name", "name", "email", "phone", "state", "created_by", "last_sign_in_at")
    out = {k: u[k] for k in keys}
    if u["role"] == "AGENT" and pii.how("agent_phone", reader_rank) != pii.FULL:
        out["phone"] = None  # the Executive does not see agent phones (R16-BR1)
    return out


def _clean_email(conn, email: str | None, *, except_id=None) -> str:
    if not email:
        raise field_error("email", "REQUIRED", "A web user needs an email address.")
    email = email.lower()
    if not EMAIL.match(email):
        raise field_error("email", "INVALID", "Enter an email address such as name@bank.example.")
    taken = conn.execute(
        "SELECT 1 FROM app_user WHERE lower(email) = %s AND id IS DISTINCT FROM %s", (email, except_id)
    ).fetchone()
    if taken:
        raise field_error("email", "TAKEN", "Another account uses this email address.")
    return email


def _clean_phone(phone: str | None) -> str | None:
    if phone is None:
        return None
    phone = phone.replace(" ", "")
    if not PHONE.match(phone):
        raise field_error("phone", "INVALID", "Enter the phone number in E.164 format, for example +919800000021.")
    return phone


def _check_unit(conn, p: Principal, role: str, unit_id: UUID | None) -> UUID | None:
    """The org unit must be the kind that the role needs, and it must be in the actor's scope (R17-BR3)."""
    kind = UNIT_KIND[role]
    if kind is None:
        if unit_id is not None:
            raise field_error("org_unit_id", "NOT_ALLOWED", "An Executive has no branch or region.")
        return None
    if unit_id is None:
        raise field_error("org_unit_id", "REQUIRED", f"This role needs a {kind.lower()}.")
    unit = conn.execute("SELECT id, lender_id, kind FROM org_unit WHERE id = %s", (unit_id,)).fetchone()
    if unit is None:
        raise ApiError(404, "NOT_FOUND", "No such branch or region.")
    if unit["lender_id"] != p.lender_id or unit["id"] not in managed_unit_ids(conn, p):
        raise ApiError(403, "FORBIDDEN", "You do not have access to this.")
    if unit["kind"] != kind:
        raise field_error("org_unit_id", "WRONG_KIND", f"This role needs a {kind.lower()}, not a {unit['kind'].lower()}.")
    return unit["id"]


def _masked(user: dict) -> dict:
    """The user fields that an audit payload may hold: IDs and masked values only (R15-BR2)."""
    return {
        "user_id": user["id"], "role": user["role"], "org_unit_id": user["org_unit_id"],
        "name": mask_name(user["name"]), "email": mask_email(user["email"]), "phone": mask_phone(user["phone"]),
    }


def _insert_user(conn, *, lender_id, role, org_unit_id, name, email, phone, created_by) -> tuple[dict, str]:
    password = new_password()
    try:
        user = conn.execute(
            """
            INSERT INTO app_user (lender_id, role, org_unit_id, name, email, phone, password_hash, created_by)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s) RETURNING *
            """,
            (lender_id, role, org_unit_id, name, email, phone, hasher.hash(password), created_by),
        ).fetchone()
    except psycopg.errors.UniqueViolation:  # another request took the email in the same moment
        raise field_error("email", "TAKEN", "Another account uses this email address.") from None
    return user, password


@router.get("/users", operation_id="O80")  # W16
def list_users(
    role: Literal["AGENT", "L2", "L1", "EXEC"] | None = None,
    org_unit_id: UUID | None = None,
    state: Literal["ACTIVE", "DEACTIVATED"] | None = None,
    p: Principal = Depends(require("O80")),
    conn=Depends(get_db),
):
    units = list(managed_unit_ids(conn, p))
    ids = conn.execute(
        """
        SELECT id FROM app_user
        WHERE lender_id = %(lender)s AND role <> 'SETUP'
          AND (%(whole)s OR org_unit_id = ANY(%(units)s))
          AND (%(role)s::text IS NULL OR role = %(role)s)
          AND (%(unit)s::uuid IS NULL OR org_unit_id = %(unit)s)
          AND (%(state)s::text IS NULL OR state = %(state)s)
        ORDER BY state, name
        """,
        {"lender": p.lender_id, "whole": p.org_unit_id is None, "units": units, "role": role, "unit": org_unit_id, "state": state},
    ).fetchall()
    return [_user_out(conn, r["id"], p.rank) for r in ids]


@router.post("/users", operation_id="O81", status_code=201)  # W16
def create_user(body: NewUser, p: Principal = Depends(require("O81")), conn=Depends(get_db)):
    check_can_manage(p.rank, body.role, p.ranks, edit=False)
    if body.role == "AGENT":
        raise field_error("role", "NOT_AVAILABLE", "Agent accounts need an agent profile (E5). A later ticket adds them.")
    unit_id = _check_unit(conn, p, body.role, body.org_unit_id)
    email = _clean_email(conn, body.email)
    phone = _clean_phone(body.phone)
    user, password = _insert_user(
        conn, lender_id=p.lender_id, role=body.role, org_unit_id=unit_id, name=body.name, email=email, phone=phone,
        created_by=p.user_id,
    )
    audit.record(
        conn, lender_id=p.lender_id, actor_id=p.user_id, actor_role=p.role, action="USER_CREATED", entity="app_user",
        entity_id=user["id"], payload=_masked(user), org_unit_id=unit_id,
    )
    return {**_user_out(conn, user["id"], p.rank), "initial_password": password}


@router.patch("/users/{user_id}", operation_id="O82")  # W16
def change_user(user_id: UUID, body: UserChange, p: Principal = Depends(require("O82")), conn=Depends(get_db)):
    changes = body.model_dump(exclude_unset=True)
    if not changes:
        raise field_error("body", "EMPTY", "Send at least one field to change.")
    target = conn.execute("SELECT * FROM app_user WHERE id = %s FOR UPDATE", (user_id,)).fetchone()
    if target is None:
        raise ApiError(404, "NOT_FOUND", "No such user.")
    in_scope = target["lender_id"] == p.lender_id and (
        p.org_unit_id is None or target["org_unit_id"] in managed_unit_ids(conn, p)
    )
    if not in_scope:
        raise ApiError(403, "FORBIDDEN", "You do not have access to this.")
    edits = {k: v for k, v in changes.items() if k != "state"}
    if "state" in changes:
        check_can_manage(p.rank, target["role"], p.ranks, edit=False)
    if edits:
        check_can_manage(p.rank, target["role"], p.ranks, edit=True)
    if target["state"] != "ACTIVE":
        raise ApiError(409, "ALREADY_DONE", "This user is already deactivated.")

    new = dict(target)
    if "name" in edits:
        if edits["name"] is None:
            raise field_error("name", "REQUIRED", "A user needs a name.")
        new["name"] = edits["name"]
    if "email" in edits:
        new["email"] = _clean_email(conn, edits["email"], except_id=target["id"])
    if "phone" in edits:
        new["phone"] = _clean_phone(edits["phone"])
    if "org_unit_id" in edits:
        new["org_unit_id"] = _check_unit(conn, p, target["role"], edits["org_unit_id"])
    if "state" in changes:
        new["state"] = "DEACTIVATED"
        # Sign the user out everywhere at once (Permissions Matrix §4, Sessions).
        sessions.revoke_all(conn, target["id"], "DEACTIVATED")
        # shortcut: R4-BR11 (an agent's cases return to unassigned) waits for allocations (TK-11), and the
        # device revoke (E32) waits for the agent app (TK-13). TK-02 does not create agents.
    try:
        conn.execute(
            "UPDATE app_user SET name = %s, email = %s, phone = %s, org_unit_id = %s, state = %s WHERE id = %s",
            (new["name"], new["email"], new["phone"], new["org_unit_id"], new["state"], target["id"]),
        )
    except psycopg.errors.UniqueViolation:
        raise field_error("email", "TAKEN", "Another account uses this email address.") from None

    before, after = _masked(target), _masked(new)
    changed = {k: {"from": before[k], "to": after[k]} for k in after if before[k] != after[k]}
    if "state" in changes:
        changed["state"] = {"from": "ACTIVE", "to": "DEACTIVATED"}
    audit.record(
        conn, lender_id=p.lender_id, actor_id=p.user_id, actor_role=p.role,
        action="USER_DEACTIVATED" if "state" in changes else "USER_UPDATED", entity="app_user",
        entity_id=target["id"], payload={"user_id": target["id"], "role": target["role"], "changes": changed},
        org_unit_id=new["org_unit_id"],
    )
    return _user_out(conn, target["id"], p.rank)


@router.post("/setup/first-exec", operation_id="O89", status_code=201)  # W01
def first_exec(body: FirstExec, p: Principal = Depends(require("O89")), conn=Depends(get_db)):
    """The setup account creates the lender's first Executive. Then the setup account is
    deactivated (R17-BR5, R17-AC4)."""
    if p.lender_id is None:
        raise ApiError(403, "FORBIDDEN", "This setup account has no lender.")
    # Lock the lender row, so two requests cannot both create a first Executive.
    conn.execute("SELECT id FROM lender WHERE id = %s FOR UPDATE", (p.lender_id,))
    if conn.execute("SELECT 1 FROM app_user WHERE lender_id = %s AND role = 'EXEC'", (p.lender_id,)).fetchone():
        raise ApiError(409, "ALREADY_DONE", "This lender already has an Executive.")
    email = _clean_email(conn, body.email)
    user, password = _insert_user(
        conn, lender_id=p.lender_id, role="EXEC", org_unit_id=None, name=body.name, email=email, phone=None,
        created_by=p.user_id,
    )
    conn.execute("UPDATE app_user SET state = 'DEACTIVATED' WHERE id = %s", (p.user_id,))
    sessions.revoke_all(conn, p.user_id, "DEACTIVATED")
    audit.record(
        conn, lender_id=p.lender_id, actor_id=p.user_id, actor_role=p.role, action="FIRST_EXEC_CREATED",
        entity="app_user", entity_id=user["id"],
        payload={**_masked(user), "setup_user_id": p.user_id, "setup_state": "DEACTIVATED"},
    )
    return {**_user_out(conn, user["id"], p.rank), "initial_password": password}

