"""Passwords, tokens, ranks and the shared permission check (R17-BR1, BR4, BR6)."""
import time
from dataclasses import dataclass
from uuid import UUID

import jwt
from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError
from fastapi import Depends, Header

from . import config
from .db import get_db
from .errors import ApiError

hasher = PasswordHasher()
DUMMY_HASH = hasher.hash("not-a-real-password")  # verified when the email is unknown, so timing does not reveal accounts

DEFAULT_RANKS = {"AGENT": 1, "L2": 2, "L1": 3, "EXEC": 4}  # AS2; overridden by lender_setting 'role_ranks'

# Permission (named by operation ID) -> the rank numbers that hold it. Checked against the user's
# configured rank, never the role name, so swapping L1 and L2 ranks swaps their powers (R17-AC3).
# TK-02 replaces this with the full Permissions Matrix.
PERMISSIONS: dict[str, set[int]] = {
    "O42": {2, 3, 4},  # GET /org-units: L2, L1, EXEC
    "O47": {1, 2, 3, 4},  # GET /me: all
}


@dataclass
class Principal:
    user_id: UUID
    lender_id: UUID
    role: str
    org_unit_id: UUID | None
    rank: int


def verify_password(password: str, password_hash: str | None) -> bool:
    try:
        return hasher.verify(password_hash or DUMMY_HASH, password) and password_hash is not None
    except VerifyMismatchError:
        return False


def make_token(user_id, lender_id, role: str) -> str:
    claims = {"sub": str(user_id), "lender_id": str(lender_id), "role": role, "exp": int(time.time()) + config.ACCESS_TOKEN_SECONDS}
    return jwt.encode(claims, config.JWT_SECRET, algorithm="HS256")


def role_ranks(conn, lender_id) -> dict[str, int]:
    row = conn.execute(
        "SELECT value FROM lender_setting WHERE lender_id = %s AND key = 'role_ranks' AND active", (lender_id,)
    ).fetchone()
    return row["value"] if row else DEFAULT_RANKS


def permissions_of(rank: int) -> list[str]:
    return sorted(p for p, ranks in PERMISSIONS.items() if rank in ranks)


def require(permission: str):
    def check(authorization: str | None = Header(default=None), conn=Depends(get_db)) -> Principal:
        if not authorization or not authorization.startswith("Bearer "):
            raise ApiError(401, "UNAUTHENTICATED", "Sign in to continue.")
        try:
            claims = jwt.decode(authorization[7:], config.JWT_SECRET, algorithms=["HS256"])
        except jwt.PyJWTError:
            raise ApiError(401, "UNAUTHENTICATED", "Sign in to continue.")
        u = conn.execute("SELECT * FROM app_user WHERE id = %s AND state = 'ACTIVE'", (claims["sub"],)).fetchone()
        if not u or u["role"] == "SETUP":
            raise ApiError(401, "UNAUTHENTICATED", "Sign in to continue.")
        rank = role_ranks(conn, u["lender_id"])[u["role"]]
        if rank not in PERMISSIONS[permission]:
            raise ApiError(403, "FORBIDDEN", "You do not have access to this.")
        return Principal(u["id"], u["lender_id"], u["role"], u["org_unit_id"], rank)

    return check
