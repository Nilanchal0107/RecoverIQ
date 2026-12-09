from fastapi import Depends, FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from . import config, errors
from .db import get_db
from .scope import visible_org_units
from .security import Principal, make_token, permissions_of, require, role_ranks, verify_password
from .errors import ApiError

app = FastAPI(title="RecoverIQ API")
errors.install(app)
# No cookies, so no credentialed requests (API Contracts §1 CORS).
app.add_middleware(
    CORSMiddleware, allow_origins=config.CORS_ALLOWED_ORIGINS, allow_headers=["Authorization", "Content-Type", "Last-Event-ID"], allow_methods=["*"]
)

WEB_ROLES = {"L2", "L1", "EXEC"}  # R17-BR6: web sign-in. AGENT uses the phone app; SETUP lands with TK-02.


class Login(BaseModel):
    email: str
    password: str


def _user(u: dict) -> dict:
    return {"id": u["id"], "name": u["name"], "email": u["email"], "role": u["role"]}


@app.post("/api/auth/login")  # O1, W01
def login(body: Login, conn=Depends(get_db)):
    u = conn.execute("SELECT * FROM app_user WHERE email = %s", (body.email,)).fetchone()
    ok = verify_password(body.password, u["password_hash"] if u else None)
    if not (ok and u["state"] == "ACTIVE" and u["role"] in WEB_ROLES):
        raise ApiError(401, "BAD_CREDENTIALS", "Wrong email or password.")
    # shortcut: no refresh token (O45), failed-login audit (R15-BR1) yet; both land with the audit ticket TK-02.
    return {"access_token": make_token(u["id"], u["lender_id"], u["role"]), "expires_in": config.ACCESS_TOKEN_SECONDS, "user": _user(u)}


@app.get("/api/me")  # O47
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
        "permissions": permissions_of(p.rank),
        "scope": unit or {"kind": "LENDER"},
        "lender": {
            "id": lender["id"], "name": lender["name"], "demo_mode": lender["demo_mode"],
            "simulated_now": lender["simulated_now"], "is_synthetic": lender["is_synthetic"],
            "gro": {k: lender["gro_" + k] for k in ("name", "phone", "email", "address")},
        },
    }


@app.get("/api/org-units")  # O42, W02/W03
def org_units(p: Principal = Depends(require("O42")), conn=Depends(get_db)):
    rows = visible_org_units(conn, p)
    branches = {}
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
