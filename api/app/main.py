"""The RecoverIQ API. Each route has the operation ID of API Contracts §3 as its `operation_id`.
Each route that needs a signed-in user declares its permission with `require("O..")` (R17-BR4)."""

from contextlib import asynccontextmanager
from uuid import UUID

from fastapi import APIRouter, Depends, FastAPI, Response
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from . import audit, audit_routes, config, errors, sessions, users
from . import agent_auth
from .db import connect, get_db
from .errors import ApiError
from .masking import mask_email
from .permissions import roles_managed
from .scope import visible_org_units
from .security import Principal, make_token, principal_of, require, verify_password


def least_privilege_problem(conn) -> str | None:
    """Return a message if the database user of the API can change audit rows (R15-BR4), else None."""
    row = conn.execute(
        "SELECT has_table_privilege('audit_event', 'UPDATE') OR has_table_privilege('audit_event', 'DELETE') AS bad"
    ).fetchone()
    if row["bad"]:
        return "DATABASE_URL must log in as the restricted API user, which cannot change audit rows (R15-BR4)."
    return None


@asynccontextmanager
async def lifespan(_app: FastAPI):
    # Refuse to start with missing settings or with a database user that can change audit rows.
    if not config.DATABASE_URL or not config.JWT_SECRET:
        raise RuntimeError("Set DATABASE_URL and JWT_SECRET (Integration Specs §3).")
    with connect() as conn:
        problem = least_privilege_problem(conn)
    if problem:
        raise RuntimeError(problem)
    yield


router = APIRouter()


def create_app(cors_origins: list[str] | None = None) -> FastAPI:
    """Build the FastAPI application with CORS configured for Vercel and localhost (CR-09, AD-16, API Contracts §1)."""
    application = FastAPI(title="RecoverIQ API", lifespan=lifespan)
    errors.install(application)
    # No cookies, so no credentialed requests (API Contracts §1 CORS).
    application.add_middleware(
        CORSMiddleware,
        allow_origins=config.CORS_ALLOWED_ORIGINS if cors_origins is None else cors_origins,
        allow_headers=["Authorization", "Content-Type", "Last-Event-ID"],
        allow_methods=["*"],
    )
    application.include_router(router)
    application.include_router(users.router)
    application.include_router(agent_auth.router)
    application.include_router(audit_routes.router)
    return application


class Login(BaseModel):
    email: str
    password: str


class Refresh(BaseModel):
    refresh_token: str


def _user(u: dict) -> dict:
    return {"id": u["id"], "name": u["name"], "email": u["email"], "role": u["role"]}


def _tokens(u: dict, sid: str, refresh_token: str) -> dict:
    return {
        "access_token": make_token(u["id"], u["lender_id"], u["role"], sid),
        "expires_in": config.ACCESS_TOKEN_SECONDS,
        "refresh_token": refresh_token,
        "user": _user(u),
    }


@router.post("/api/auth/login", operation_id="O1")  # W01
def login(body: Login, conn=Depends(get_db)):
    u = conn.execute("SELECT * FROM app_user WHERE lower(email) = lower(%s)", (body.email.strip(),)).fetchone()
    password_ok = verify_password(body.password, u["password_hash"] if u else None)
    if u is None:
        # No account has this email, so no lender chain can hold the event. Not audited
        # (Decision Log 2026-12-09). The answer is the same as for a wrong password.
        raise ApiError(401, "BAD_CREDENTIALS", "Wrong email or password.")
    p = principal_of(conn, u)
    cause = (
        "WRONG_PASSWORD" if not password_ok
        else "DEACTIVATED" if u["state"] != "ACTIVE"
        else "NO_WEB_ACCESS" if "O1" not in p.permissions  # agents sign in on the phone (O27)
        else None
    )
    payload = {"user_id": u["id"], "email": mask_email(u["email"])}
    if cause:
        if u["lender_id"]:
            audit.record(
                conn, lender_id=u["lender_id"], actor_id=u["id"], actor_role=u["role"], action="LOGIN_FAILED",
                entity="app_user", entity_id=u["id"], payload={**payload, "cause": cause}, result="REJECTED",
                org_unit_id=u["org_unit_id"],
            )
            conn.commit()  # keep the event: the error below rolls back the rest of the request (R15-BR1)
        raise ApiError(401, "BAD_CREDENTIALS", "Wrong email or password.")
    sid, refresh_token = sessions.start(conn, u["id"])
    if u["lender_id"]:
        audit.record(
            conn, lender_id=u["lender_id"], actor_id=u["id"], actor_role=u["role"], action="LOGIN",
            entity="app_user", entity_id=u["id"], payload={**payload, "session_id": sid}, org_unit_id=u["org_unit_id"],
        )
    return _tokens(u, sid, refresh_token)


@router.post("/api/auth/refresh", operation_id="O45")
def refresh(body: Refresh, conn=Depends(get_db)):
    # A refresh changes only the session token. R15-BR1 does not list it, so it is not audited.
    rotated = sessions.rotate(conn, body.refresh_token)
    if rotated is None:
        return agent_auth.rotate_device_refresh(body.refresh_token, conn)
    u, sid, refresh_token = rotated
    return _tokens(u, sid, refresh_token)


@router.post("/api/auth/logout", operation_id="O46", status_code=204)  # W01
def logout(p: Principal = Depends(require("O46")), conn=Depends(get_db)):
    if p.device_id:
        conn.execute(
            "UPDATE agent_device SET revoked_at = now(), revoke_reason = 'LOGOUT' "
            "WHERE id = %s AND revoked_at IS NULL",
            (p.device_id,),
        )
    else:
        sessions.revoke(conn, p.session_id, "LOGOUT")
    if p.lender_id:
        payload = {"user_id": p.user_id}
        if p.session_id:
            payload["session_id"] = p.session_id
        if p.device_id:
            payload["device_id"] = p.device_id
        audit.record(
            conn, lender_id=p.lender_id, actor_id=p.user_id, actor_role=p.role, action="LOGOUT",
            entity="app_user", entity_id=p.user_id, payload=payload, device_id=p.device_id,
            org_unit_id=p.org_unit_id,
        )
    return Response(status_code=204)


@router.get("/api/me", operation_id="O47")
def me(p: Principal = Depends(require("O47")), conn=Depends(get_db)):
    u = conn.execute("SELECT * FROM app_user WHERE id = %s", (p.user_id,)).fetchone()
    lender = conn.execute(
        "SELECT *, now() + coalesce(simulated_offset, '0') AS simulated_now FROM lender WHERE id = %s", (p.lender_id,)
    ).fetchone()
    unit = conn.execute("SELECT id, kind, name FROM org_unit WHERE id = %s", (p.org_unit_id,)).fetchone()
    return {
        "user": _user(u),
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
        "lender": lender and {
            "id": lender["id"], "name": lender["name"], "demo_mode": lender["demo_mode"],
            "simulated_now": lender["simulated_now"], "is_synthetic": lender["is_synthetic"],
            "gro": {k: lender["gro_" + k] for k in ("name", "phone", "email", "address")},
        },
    }


@router.get("/api/org-units", operation_id="O42")  # W02, W03
def org_units(p: Principal = Depends(require("O42")), conn=Depends(get_db)):
    rows = visible_org_units(conn, p)
    branches: dict[UUID, list] = {}
    for r in rows:
        if r["kind"] == "BRANCH":
            branches.setdefault(r["parent_id"], []).append(
                {"id": r["id"], "name": r["name"], "state": r["state"], "city": r["city"]}
            )
    lender = conn.execute("SELECT id, name FROM lender WHERE id = %s", (p.lender_id,)).fetchone()
    regions = [
        {"id": r["id"], "name": r["name"], "branches": branches.get(r["id"], [])} for r in rows if r["kind"] == "REGION"
    ]
    # shortcut: portfolios (E2) are not built yet, so the tree has none.
    return {"lender": lender, "regions": regions}


app = create_app()
