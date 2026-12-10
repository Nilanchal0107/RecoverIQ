"""Password hashing and JWT access-token primitives (R17-BR6)."""

import secrets
import time
from uuid import UUID

import jwt
from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerificationError

from . import config
from .errors import ApiError

hasher = PasswordHasher()
# The login uses this hash when the email is unknown. Thus the time of the answer does not
# show which emails have an account.
DUMMY_HASH = hasher.hash("not-a-real-password")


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


def decode_token(token: str) -> tuple[UUID, UUID]:
    """Verify a bearer JWT and return (user_id, session_id)."""
    try:
        claims = jwt.decode(
            token,
            config.JWT_SECRET,
            algorithms=["HS256"],
            options={"require": ["exp", "sub", "sid"]},
        )
        return UUID(claims["sub"]), UUID(claims["sid"])
    except (jwt.PyJWTError, ValueError, TypeError):
        raise ApiError(401, "UNAUTHENTICATED", "Sign in to continue.") from None
