"""Passwords, tokens and the shared permission check (R17-BR1, R17-BR4, R17-BR6).

The shared check runs on each request, in this sequence (Permissions Matrix §4):
token is valid → its session is live → user is ACTIVE → rank holds the permission → the command
checks the scope.
"""

import secrets
import time
from dataclasses import dataclass, field
from uuid import UUID

import jwt
from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerificationError
from fastapi import Depends, Header

from . import config
from .db import get_db
from .errors import ApiError
from .permissions import permissions_of, role_ranks

hasher = PasswordHasher()
# The login uses this hash when the email is unknown. Thus the time of the answer does not
# show which emails have an account.
DUMMY_HASH = hasher.hash("not-a-real-password")


@dataclass
class Principal:
    user_id: UUID
    lender_id: UUID | None
    role: str
    org_unit_id: UUID | None
    rank: int | None
    permissions: frozenset[str] = field(default_factory=frozenset)
    ranks: dict[str, int] = field(default_factory=dict)
    session_id: UUID | None = None
    device_id: UUID | None = None


def verify_password(password: str, password_hash: str | None) -> bool:
    try:
        return hasher.verify(password_hash or DUMMY_HASH, password) and password_hash is not None
    except (VerificationError, InvalidHashError):
        return False


def new_password() -> str:
    """A one-time initial password: 16 random URL-safe characters (Decision Log 2026-12-09)."""
    return secrets.token_urlsafe(12)


def make_token(user_id, lender_id, role: str, sid: str) -> str:
    """A web access token for 15 minutes. `sid` names the session (E43)."""
    claims = {
        "sub": str(user_id),
        "sid": str(sid),
        "lender_id": str(lender_id) if lender_id else None,
        "role": role,
        "exp": int(time.time()) + config.ACCESS_TOKEN_SECONDS,
    }
    return jwt.encode(claims, config.JWT_SECRET, algorithm="HS256")


def make_agent_token(user_id, lender_id, role: str, device_id: str) -> str:
    """A 15-minute agent access token bound to one registered device (R17-BR6)."""
    claims = {
        "sub": str(user_id),
        "device_id": str(device_id),
        "lender_id": str(lender_id) if lender_id else None,
        "role": role,
        "exp": int(time.time()) + config.ACCESS_TOKEN_SECONDS,
    }
    return jwt.encode(claims, config.JWT_SECRET, algorithm="HS256")


def principal_of(conn, user: dict) -> Principal:
    ranks = role_ranks(conn, user["lender_id"])
    rank = ranks.get(user["role"])
    return Principal(
        user_id=user["id"],
        lender_id=user["lender_id"],
        role=user["role"],
        org_unit_id=user["org_unit_id"],
        rank=rank,
        permissions=permissions_of(user["role"], rank),
        ranks=ranks,
        session_id=user.get("sid"),
        device_id=user.get("device_id"),
    )


def current_principal(
    authorization: str | None = Header(default=None), conn=Depends(get_db)
) -> Principal:
    if not authorization or not authorization.startswith("Bearer "):
        raise ApiError(401, "UNAUTHENTICATED", "Sign in to continue.")
    try:
        claims = jwt.decode(
            authorization[7:],
            config.JWT_SECRET,
            algorithms=["HS256"],
            options={"require": ["exp", "sub"]},
        )
        user_id = UUID(claims["sub"])
    except (jwt.PyJWTError, ValueError, TypeError):
        raise ApiError(401, "UNAUTHENTICATED", "Sign in to continue.") from None
    has_device_id = "device_id" in claims
    has_session_id = "sid" in claims
    if has_device_id == has_session_id:
        raise ApiError(401, "UNAUTHENTICATED", "Sign in to continue.")
    if has_device_id:
        try:
            device_id = UUID(claims["device_id"])
        except (ValueError, TypeError):
            raise ApiError(401, "UNAUTHENTICATED", "Sign in to continue.") from None
        user = conn.execute(
            """
            SELECT u.*, d.id AS device_id FROM app_user u JOIN agent_device d ON d.user_id = u.id
            WHERE u.id = %s AND d.id = %s AND u.state = 'ACTIVE' AND u.role = 'AGENT'
              AND d.revoked_at IS NULL AND d.expires_at > now()
            """,
            (user_id, device_id),
        ).fetchone()
        if not user:
            raise ApiError(401, "DEVICE_REVOKED", "This device session is no longer valid.")
        return principal_of(conn, user)
    if not claims.get("sid"):
        raise ApiError(401, "UNAUTHENTICATED", "Sign in to continue.")
    try:
        sid = UUID(claims["sid"])
    except (ValueError, TypeError):
        raise ApiError(401, "UNAUTHENTICATED", "Sign in to continue.") from None
    user = conn.execute(
        """
        SELECT u.*, s.id AS sid FROM app_user u JOIN web_session s ON s.user_id = u.id
        WHERE u.id = %s AND s.id = %s AND u.state = 'ACTIVE' AND s.revoked_at IS NULL AND s.expires_at > now()
        """,
        (user_id, sid),
    ).fetchone()
    if not user:
        # After logout or deactivation, the token stops working at once (Permissions Matrix §4, Sessions).
        raise ApiError(401, "UNAUTHENTICATED", "Sign in to continue.")
    return principal_of(conn, user)


def require(permission: str):
    """A FastAPI dependency. The caller's rank must hold `permission`, or the answer is 403."""

    def check(p: Principal = Depends(current_principal)) -> Principal:
        if permission not in p.permissions:
            raise ApiError(403, "FORBIDDEN", "You do not have access to this.")
        return p

    check.__name__ = f"require_{permission}"
    check.permission = permission  # the R17-AC1 test reads it
    return check
