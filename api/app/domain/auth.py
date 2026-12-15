"""Principal resolution and FastAPI permission dependencies (R17-BR1, R17-BR4, R17-BR6).

The shared check runs on each request, in this sequence (Permissions Matrix §4):
token is valid -> its session or device is live -> user is ACTIVE -> rank holds the permission ->
the command checks the scope.
"""

from dataclasses import dataclass, field
from uuid import UUID

from fastapi import Depends, Header

from ..core.db import get_db
from ..core.errors import ApiError
from ..core.security import decode_any_token
from .permissions import permissions_of, role_ranks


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
    authorization: str | None = Header(default=None),
    conn=Depends(get_db),
) -> Principal:
    if not authorization or not authorization.startswith("Bearer "):
        raise ApiError(401, "UNAUTHENTICATED", "Sign in to continue.")
    user_id, sid, device_id = decode_any_token(authorization[7:])
    if device_id is not None:
        user = conn.execute(
            """
            SELECT u.*, d.id AS device_id, d.expires_at <= now() AS device_expired FROM app_user u
            JOIN agent_device d ON d.user_id = u.id
            WHERE u.id = %s AND d.id = %s AND u.state = 'ACTIVE' AND u.role = 'AGENT' AND d.revoked_at IS NULL
            """,
            (user_id, device_id),
        ).fetchone()
        if not user:
            raise ApiError(401, "DEVICE_REVOKED", "This device session is no longer valid.")
        if user["device_expired"]:
            # Not a revoke: the phone keeps its database and unsent rows, and signs in again (R07-BR4).
            raise ApiError(401, "SESSION_EXPIRED", "Your 30-day device session has expired.")
        return principal_of(conn, user)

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
