"""Web sessions: sign-in, refresh and logout (R17-BR6, E43, O1, O45, O46).

The access token lasts 15 minutes and names its session (`sid`). The refresh token is random and
lasts 12 hours from sign-in. Each refresh gives a new refresh token, and the old one stops working.
Logout or deactivation revokes the session. Then its access token stops working at once.
"""

import hashlib
import secrets
from datetime import UTC, datetime, timedelta

from ..core import config


def _hash(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


def start(conn, user_id) -> tuple[str, str]:
    """Make a session for a user who signed in. Return (session_id, refresh_token)."""
    token = secrets.token_urlsafe(32)
    expires = datetime.now(UTC) + timedelta(seconds=config.REFRESH_SESSION_SECONDS)
    sid = conn.execute(
        "INSERT INTO web_session (user_id, refresh_token_hash, expires_at) VALUES (%s, %s, %s) RETURNING id",
        (user_id, _hash(token), expires),
    ).fetchone()["id"]
    return str(sid), token


def rotate(conn, refresh_token: str) -> tuple[dict, str, str] | None:
    """Change a live refresh token for a new one. Return (user, session_id, new_token), or None."""
    row = conn.execute(
        """
        SELECT s.id AS sid, u.* FROM web_session s JOIN app_user u ON u.id = s.user_id
        WHERE s.refresh_token_hash = %s AND s.revoked_at IS NULL AND s.expires_at > now() AND u.state = 'ACTIVE'
        FOR UPDATE OF s
        """,
        (_hash(refresh_token),),
    ).fetchone()
    if row is None:
        return None
    token = secrets.token_urlsafe(32)
    conn.execute("UPDATE web_session SET refresh_token_hash = %s WHERE id = %s", (_hash(token), row["sid"]))
    return row, str(row["sid"]), token


def revoke(conn, sid, reason: str) -> None:
    conn.execute(
        "UPDATE web_session SET revoked_at = now(), revoke_reason = %s WHERE id = %s AND revoked_at IS NULL",
        (reason, sid),
    )


def revoke_all(conn, user_id, reason: str) -> None:
    conn.execute(
        "UPDATE web_session SET revoked_at = now(), revoke_reason = %s WHERE user_id = %s AND revoked_at IS NULL",
        (reason, user_id),
    )
