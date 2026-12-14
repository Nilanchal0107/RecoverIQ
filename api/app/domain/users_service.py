"""User management and first-Executive setup business logic (O80, O81, O82, O89; R17-BR5)."""

import re
from uuid import UUID

import psycopg

from ..core.errors import ApiError, field_error
from ..core.masking import mask_email, mask_name, mask_phone
from ..core.security import hasher, new_password
from . import allocation_service, audit, pii, sessions
from .auth import Principal
from .permissions import check_can_manage
from .scope import managed_unit_ids

# The kind of org unit that each role needs (E4). The Executive has none.
UNIT_KIND = {"AGENT": "BRANCH", "L2": "BRANCH", "L1": "REGION", "EXEC": None}
EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
PHONE_RE = re.compile(r"^\+[1-9]\d{7,14}$")  # E.164 (E4)

_USER_KEYS = (
    "id",
    "role",
    "org_unit_id",
    "org_unit_name",
    "name",
    "email",
    "phone",
    "state",
    "created_by",
    "last_sign_in_at",
)
_USER_SELECT = """
SELECT u.*, o.name AS org_unit_name,
       (SELECT max(s.created_at) FROM web_session s WHERE s.user_id = u.id) AS last_sign_in_at
FROM app_user u
LEFT JOIN org_unit o ON o.id = u.org_unit_id
"""


def _format_user(row: dict, reader_rank: int | None) -> dict:
    out = {k: row[k] for k in _USER_KEYS}
    if row["role"] == "AGENT" and pii.how("agent_phone", reader_rank) != pii.FULL:
        out["phone"] = None  # the Executive does not see agent phones (R16-BR1)
    return out


def _user_out(conn, user_id: UUID, reader_rank: int | None) -> dict:
    row = conn.execute(f"{_USER_SELECT} WHERE u.id = %s", (user_id,)).fetchone()
    return _format_user(row, reader_rank)


def _clean_email(conn, email: str | None, *, except_id=None) -> str:
    if not email:
        raise field_error("email", "REQUIRED", "A web user needs an email address.")
    email = email.lower()
    if not EMAIL_RE.match(email):
        raise field_error("email", "INVALID", "Enter an email address such as name@bank.example.")
    taken = conn.execute(
        "SELECT 1 FROM app_user WHERE lower(email) = %s AND id IS DISTINCT FROM %s",
        (email, except_id),
    ).fetchone()
    if taken:
        raise field_error("email", "TAKEN", "Another account uses this email address.")
    return email


def _clean_phone(phone: str | None) -> str | None:
    if phone is None:
        return None
    phone = phone.replace(" ", "")
    if not PHONE_RE.match(phone):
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
        raise field_error(
            "org_unit_id",
            "WRONG_KIND",
            f"This role needs a {kind.lower()}, not a {unit['kind'].lower()}.",
        )
    return unit["id"]


def _masked(user: dict) -> dict:
    """The user fields that an audit payload may hold: IDs and masked values only (R15-BR2)."""
    return {
        "user_id": user["id"],
        "role": user["role"],
        "org_unit_id": user["org_unit_id"],
        "name": mask_name(user["name"]),
        "email": mask_email(user["email"]),
        "phone": mask_phone(user["phone"]),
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


def list_users(
    conn,
    p: Principal,
    *,
    role: str | None = None,
    org_unit_id: UUID | None = None,
    state: str | None = None,
) -> list[dict]:
    units = list(managed_unit_ids(conn, p))
    rows = conn.execute(
        f"""
        {_USER_SELECT}
        WHERE u.lender_id = %(lender)s AND u.role <> 'SETUP'
          AND (%(whole)s OR u.org_unit_id = ANY(%(units)s))
          AND (%(role)s::text IS NULL OR u.role = %(role)s)
          AND (%(unit)s::uuid IS NULL OR u.org_unit_id = %(unit)s)
          AND (%(state)s::text IS NULL OR u.state = %(state)s)
        ORDER BY u.state, u.name
        """,
        {
            "lender": p.lender_id,
            "whole": p.org_unit_id is None,
            "units": units,
            "role": role,
            "unit": org_unit_id,
            "state": state,
        },
    ).fetchall()
    return [_format_user(row, p.rank) for row in rows]


def create_user(
    conn,
    p: Principal,
    *,
    role: str,
    org_unit_id: UUID | None,
    name: str,
    email: str | None,
    phone: str | None,
) -> dict:
    check_can_manage(p.rank, role, p.ranks, edit=False)
    if role == "AGENT":
        raise field_error(
            "role",
            "NOT_AVAILABLE",
            "Agent accounts need an agent profile (E5). A later ticket adds them.",
        )
    unit_id = _check_unit(conn, p, role, org_unit_id)
    cleaned_email = _clean_email(conn, email)
    cleaned_phone = _clean_phone(phone)
    user, password = _insert_user(
        conn,
        lender_id=p.lender_id,
        role=role,
        org_unit_id=unit_id,
        name=name,
        email=cleaned_email,
        phone=cleaned_phone,
        created_by=p.user_id,
    )
    audit.record(
        conn,
        lender_id=p.lender_id,
        actor_id=p.user_id,
        actor_role=p.role,
        action="USER_CREATED",
        entity="app_user",
        entity_id=user["id"],
        payload=_masked(user),
        org_unit_id=unit_id,
    )
    return {**_user_out(conn, user["id"], p.rank), "initial_password": password}


def update_user(conn, p: Principal, user_id: UUID, *, changes: dict) -> dict:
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
        conn.execute(
            "UPDATE agent_device SET revoked_at = now(), revoke_reason = 'DEACTIVATED' "
            "WHERE user_id = %s AND revoked_at IS NULL",
            (target["id"],),
        )
        if target["role"] == "AGENT":
            allocation_service.end_for_agent(conn, p, target["id"], "AGENT_DEACTIVATED")  # R04-BR11 b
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
        conn,
        lender_id=p.lender_id,
        actor_id=p.user_id,
        actor_role=p.role,
        action="USER_DEACTIVATED" if "state" in changes else "USER_UPDATED",
        entity="app_user",
        entity_id=target["id"],
        payload={"user_id": target["id"], "role": target["role"], "changes": changed},
        org_unit_id=new["org_unit_id"],
    )
    return _user_out(conn, target["id"], p.rank)


def create_first_exec(conn, p: Principal, *, name: str, email: str) -> dict:
    """Create the lender's first Executive and deactivate the one-time setup account (R17-BR5, R17-AC4)."""
    if p.lender_id is None:
        raise ApiError(403, "FORBIDDEN", "This setup account has no lender.")
    # Lock the lender row, so two requests cannot both create a first Executive.
    conn.execute("SELECT id FROM lender WHERE id = %s FOR UPDATE", (p.lender_id,))
    if conn.execute("SELECT 1 FROM app_user WHERE lender_id = %s AND role = 'EXEC'", (p.lender_id,)).fetchone():
        raise ApiError(409, "ALREADY_DONE", "This lender already has an Executive.")
    cleaned_email = _clean_email(conn, email)
    user, password = _insert_user(
        conn,
        lender_id=p.lender_id,
        role="EXEC",
        org_unit_id=None,
        name=name,
        email=cleaned_email,
        phone=None,
        created_by=p.user_id,
    )
    conn.execute("UPDATE app_user SET state = 'DEACTIVATED' WHERE id = %s", (p.user_id,))
    sessions.revoke_all(conn, p.user_id, "DEACTIVATED")
    audit.record(
        conn,
        lender_id=p.lender_id,
        actor_id=p.user_id,
        actor_role=p.role,
        action="FIRST_EXEC_CREATED",
        entity="app_user",
        entity_id=user["id"],
        payload={**_masked(user), "setup_user_id": p.user_id, "setup_state": "DEACTIVATED"},
    )
    return {**_user_out(conn, user["id"], p.rank), "initial_password": password}
