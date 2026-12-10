"""Authentication, profile (`O47`), and org-unit tree (`O42`) business logic."""

from uuid import UUID

from ..core import config
from ..core.errors import ApiError
from ..core.masking import mask_email
from ..core.security import make_token, verify_password
from . import agent_auth_service, audit, sessions
from .auth import Principal, principal_of
from .permissions import roles_managed
from .scope import visible_org_units


def _user_summary(user: dict) -> dict:
    return {
        "id": user["id"],
        "name": user["name"],
        "email": user["email"],
        "role": user["role"],
    }


def _tokens_payload(user: dict, sid: str, refresh_token: str) -> dict:
    return {
        "access_token": make_token(user["id"], user["lender_id"], user["role"], sid),
        "expires_in": config.ACCESS_TOKEN_SECONDS,
        "refresh_token": refresh_token,
        "user": _user_summary(user),
    }


def login_user(conn, *, email: str, password: str) -> dict:
    user = conn.execute(
        "SELECT * FROM app_user WHERE lower(email) = lower(%s)",
        (email.strip(),),
    ).fetchone()
    password_ok = verify_password(password, user["password_hash"] if user else None)
    if user is None:
        # No account has this email, so no lender chain can hold the event. Not audited
        # (Decision Log 2026-12-09). The answer is the same as for a wrong password.
        raise ApiError(401, "BAD_CREDENTIALS", "Wrong email or password.")
    principal = principal_of(conn, user)
    cause = (
        "WRONG_PASSWORD"
        if not password_ok
        else "DEACTIVATED"
        if user["state"] != "ACTIVE"
        else "NO_WEB_ACCESS"
        if "O1" not in principal.permissions  # agents sign in on the phone (O27)
        else None
    )
    payload = {"user_id": user["id"], "email": mask_email(user["email"])}
    if cause:
        if user["lender_id"]:
            audit.record(
                conn,
                lender_id=user["lender_id"],
                actor_id=user["id"],
                actor_role=user["role"],
                action="LOGIN_FAILED",
                entity="app_user",
                entity_id=user["id"],
                payload={**payload, "cause": cause},
                result="REJECTED",
                org_unit_id=user["org_unit_id"],
            )
            conn.commit()  # keep the event: the error below rolls back the rest of the request (R15-BR1)
        raise ApiError(401, "BAD_CREDENTIALS", "Wrong email or password.")
    sid, refresh_token = sessions.start(conn, user["id"])
    if user["lender_id"]:
        audit.record(
            conn,
            lender_id=user["lender_id"],
            actor_id=user["id"],
            actor_role=user["role"],
            action="LOGIN",
            entity="app_user",
            entity_id=user["id"],
            payload={**payload, "session_id": sid},
            org_unit_id=user["org_unit_id"],
        )
    return _tokens_payload(user, sid, refresh_token)


def refresh_session(conn, *, refresh_token: str) -> dict:
    # A refresh changes only the session token. R15-BR1 does not list it, so it is not audited.
    rotated = sessions.rotate(conn, refresh_token)
    if rotated is None:
        return agent_auth_service.rotate_device_refresh(conn, refresh_token=refresh_token)
    user, sid, new_refresh_token = rotated
    return _tokens_payload(user, sid, new_refresh_token)


def logout_session(conn, p: Principal) -> None:
    if p.device_id:
        agent_auth_service.revoke_device(conn, device_id=p.device_id, reason="LOGOUT")
    else:
        sessions.revoke(conn, p.session_id, "LOGOUT")
    if p.lender_id:
        payload = {"user_id": p.user_id}
        if p.session_id:
            payload["session_id"] = p.session_id
        if p.device_id:
            payload["device_id"] = p.device_id
        audit.record(
            conn,
            lender_id=p.lender_id,
            actor_id=p.user_id,
            actor_role=p.role,
            action="LOGOUT",
            entity="app_user",
            entity_id=p.user_id,
            payload=payload,
            device_id=p.device_id,
            org_unit_id=p.org_unit_id,
        )


def get_me_profile(conn, p: Principal) -> dict:
    user = conn.execute("SELECT * FROM app_user WHERE id = %s", (p.user_id,)).fetchone()
    lender = conn.execute(
        "SELECT *, now() + coalesce(simulated_offset, '0') AS simulated_now FROM lender WHERE id = %s",
        (p.lender_id,),
    ).fetchone()
    unit = conn.execute("SELECT id, kind, name FROM org_unit WHERE id = %s", (p.org_unit_id,)).fetchone()
    return {
        "user": _user_summary(user),
        "role": p.role,
        "rank": p.rank,
        "permissions": sorted(p.permissions, key=lambda op: int(op[1:])),
        # The roles that this user can create and deactivate, and edit. W16 shows only these
        # (R17-BR5; API Contracts O47, Decision Log 2026-12-09).
        "user_roles": {
            "manage": roles_managed(p.rank, p.ranks, edit=False),
            "edit": roles_managed(p.rank, p.ranks, edit=True),
        },
        "scope": unit or {"kind": "LENDER"},
        "lender": lender
        and {
            "id": lender["id"],
            "name": lender["name"],
            "demo_mode": lender["demo_mode"],
            "simulated_now": lender["simulated_now"],
            "is_synthetic": lender["is_synthetic"],
            "gro": {k: lender["gro_" + k] for k in ("name", "phone", "email", "address")},
        },
    }


def get_org_units_tree(conn, p: Principal) -> dict:
    rows = visible_org_units(conn, p)
    branches: dict[UUID, list] = {}
    for row in rows:
        if row["kind"] == "BRANCH":
            branches.setdefault(row["parent_id"], []).append(
                {"id": row["id"], "name": row["name"], "state": row["state"], "city": row["city"]}
            )
    lender = conn.execute("SELECT id, name FROM lender WHERE id = %s", (p.lender_id,)).fetchone()
    regions = [
        {"id": row["id"], "name": row["name"], "branches": branches.get(row["id"], [])}
        for row in rows
        if row["kind"] == "REGION"
    ]
    portfolios = conn.execute(
        "SELECT id, code, name, product FROM portfolio WHERE lender_id = %s ORDER BY code",
        (p.lender_id,),
    ).fetchall()
    return {"lender": lender, "regions": regions, "portfolios": portfolios}
