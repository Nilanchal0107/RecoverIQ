"""Agent OTP challenges and device registration service (R17-BR6, O48, O27).

The OTP is sent through an SMS adapter; in a demo-mode lender, an OTP for a phone not on the allow-list shows in the
demo inbox (W18) instead (R17-BR6). The PIN never leaves the phone.
This module owns only server-side OTP/device state.
"""

from datetime import UTC, datetime, timedelta
import hashlib
import hmac
from http.client import HTTPException
import json
import logging
import os
import secrets
from urllib.error import URLError
from urllib.request import Request as UrlRequest, urlopen
from uuid import UUID

import psycopg

from ..core import config
from ..core.errors import ApiError
from ..core.security import make_agent_token
from . import audit, outbox
from .channels import on_allow_list

logger = logging.getLogger(__name__)


def _hash(value: str, salt: str) -> str:
    return hashlib.sha256((salt + ":" + value).encode()).hexdigest()


def _send_otp(phone: str, otp: str) -> None:
    """SMS adapter seam. No provider is called unless its environment is configured."""
    url = os.environ.get("SMS_OTP_WEBHOOK_URL")
    if not url:
        raise RuntimeError("SMS_OTP_WEBHOOK_URL is not configured")
    request = UrlRequest(
        url,
        data=json.dumps({"phone": phone, "otp": otp}).encode(),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urlopen(request, timeout=5):
        pass


def request_otp(conn, *, phone: str) -> dict:
    """Generate and deliver an OTP for an active AGENT without revealing account existence (O48)."""
    cleaned_phone = phone.strip()
    user = conn.execute(
        "SELECT * FROM app_user WHERE role = 'AGENT' AND state = 'ACTIVE' AND phone = %s FOR UPDATE",
        (cleaned_phone,),
    ).fetchone()
    if user:
        recent_requests = conn.execute(
            """
            SELECT count(*) AS total FROM agent_otp_challenge
            WHERE user_id = %s AND created_at > now() - interval '10 minutes'
            """,
            (user["id"],),
        ).fetchone()["total"]
        if recent_requests >= 3:
            conn.commit()
            return {"accepted": True}
        otp = f"{secrets.randbelow(1_000_000):06d}"
        salt = secrets.token_urlsafe(24)
        challenge = conn.execute(
            """
            INSERT INTO agent_otp_challenge
              (user_id, phone, otp_salt, otp_hash, expires_at)
            VALUES (%s, %s, %s, %s, %s)
            RETURNING id
            """,
            (user["id"], cleaned_phone, salt, _hash(otp, salt), datetime.now(UTC) + timedelta(minutes=10)),
        ).fetchone()
        demo = conn.execute("SELECT demo_mode FROM lender WHERE id = %s", (user["lender_id"],)).fetchone()["demo_mode"]
        if demo and not on_allow_list("SMS", cleaned_phone):  # R17-BR6: shown in W18, never sent
            conn.execute("UPDATE agent_otp_challenge SET demo_otp = %s WHERE id = %s", (otp, challenge["id"]))
            conn.commit()
            return {"accepted": True}
        try:
            _send_otp(cleaned_phone, otp)
        except (HTTPException, URLError, TimeoutError, OSError, RuntimeError, ValueError):
            conn.execute(
                "UPDATE agent_otp_challenge SET consumed_at = now(), attempts = 5 WHERE id = %s",
                (challenge["id"],),
            )
            conn.commit()
            logger.warning("OTP delivery failed; challenge invalidated")
            return {"accepted": True}
    conn.commit()
    return {"accepted": True}


def register_device(conn, *, phone: str, otp: str, device_uid: str) -> dict:
    """Verify OTP and bind a single active device for the agent, revoking any prior device (O27, R17-BR6)."""
    cleaned_phone = phone.strip()
    cleaned_uid = device_uid.strip()
    user = conn.execute(
        "SELECT * FROM app_user WHERE role = 'AGENT' AND state = 'ACTIVE' AND phone = %s FOR UPDATE",
        (cleaned_phone,),
    ).fetchone()
    challenge = None
    if user:
        challenge = conn.execute(
            """
            SELECT * FROM agent_otp_challenge
            WHERE user_id = %s AND phone = %s AND consumed_at IS NULL
              AND expires_at > now()
            ORDER BY created_at DESC LIMIT 1
            FOR UPDATE
            """,
            (user["id"], cleaned_phone),
        ).fetchone()
    valid = (
        challenge is not None
        and challenge["attempts"] < 5
        and hmac.compare_digest(_hash(otp, challenge["otp_salt"]), challenge["otp_hash"])
        and bool(cleaned_uid)
    )
    if not valid:
        if challenge is not None:
            conn.execute(
                "UPDATE agent_otp_challenge SET attempts = attempts + 1 "
                "WHERE id = %s AND attempts < 5 AND consumed_at IS NULL",
                (challenge["id"],),
            )
        if user and user["lender_id"]:
            audit.record(
                conn,
                lender_id=user["lender_id"],
                actor_id=user["id"],
                actor_role=user["role"],
                action="LOGIN_FAILED",
                entity="app_user",
                entity_id=user["id"],
                payload={"user_id": user["id"], "cause": "WRONG_OTP"},
                result="REJECTED",
                org_unit_id=user["org_unit_id"],
            )
        conn.commit()
        raise ApiError(401, "BAD_CREDENTIALS", "The phone number or OTP is invalid.")

    consumed = conn.execute(
        """
        UPDATE agent_otp_challenge SET consumed_at = now(), demo_otp = NULL
        WHERE id = %s AND consumed_at IS NULL AND expires_at > now() AND attempts < 5
        """,
        (challenge["id"],),
    )
    if consumed.rowcount != 1:
        conn.rollback()
        raise ApiError(401, "BAD_CREDENTIALS", "The phone number or OTP is invalid.")

    old_device = conn.execute(
        "UPDATE agent_device SET revoked_at = now(), revoke_reason = 'DEVICE_REVOKED' "
        "WHERE user_id = %s AND revoked_at IS NULL RETURNING id, unsent_rows_at_last_contact",
        (user["id"],),
    ).fetchone()
    refresh_token = secrets.token_urlsafe(32)
    try:
        device = conn.execute(
            """
            INSERT INTO agent_device
              (user_id, device_uid, refresh_token_hash, expires_at)
            VALUES (%s, %s, %s, %s)
            RETURNING *
            """,
            (
                user["id"],
                cleaned_uid,
                _hash(refresh_token, ""),
                datetime.now(UTC) + timedelta(days=30),
            ),
        ).fetchone()
    except psycopg.errors.UniqueViolation as exc:
        if exc.diag.constraint_name != "one_active_agent_device":
            raise
        conn.rollback()
        raise ApiError(401, "BAD_CREDENTIALS", "The phone number or OTP is invalid.") from None
    audit.record(
        conn,
        lender_id=user["lender_id"],
        actor_id=user["id"],
        actor_role=user["role"],
        action="DEVICE_REGISTERED",
        entity="agent_device",
        entity_id=device["id"],
        payload={"user_id": user["id"], "device_id": device["id"]},
        org_unit_id=user["org_unit_id"],
    )
    if old_device is not None:
        _record_revoke(conn, user, old_device)
    conn.commit()
    return {
        "access_token": make_agent_token(user["id"], user["lender_id"], user["role"], device["id"]),
        "expires_in": config.ACCESS_TOKEN_SECONDS,
        "refresh_token": refresh_token,
        "device_id": str(device["id"]),
        "expires_at": device["expires_at"].isoformat(),
        "user": {"id": user["id"], "name": user["name"], "role": user["role"], "org_unit_id": user["org_unit_id"]},
    }


def _record_revoke(conn, user: dict, old_device: dict) -> None:
    """A new phone revoked the old one; L2 is warned when it had unsent rows at its last contact (R07-BR6)."""
    unsent = old_device["unsent_rows_at_last_contact"] or 0
    payload = {"user_id": user["id"], "device_id": old_device["id"], "unsent_rows_at_last_contact": unsent}
    seq = audit.record(
        conn, lender_id=user["lender_id"], actor_id=user["id"], actor_role=user["role"], action="DEVICE_REVOKED",
        entity="agent_device", entity_id=old_device["id"], payload=payload, org_unit_id=user["org_unit_id"],
    )
    outbox.emit(
        conn, lender_id=user["lender_id"], event_type="device.revoked", entity="agent_device",
        entity_id=old_device["id"], actor_id=user["id"], actor_role=user["role"], audit_seq=seq,
        payload={**payload, "warn_l2": unsent > 0},
    )


def rotate_device_refresh(conn, *, refresh_token: str) -> dict:
    """Rotate a registered agent device's 30-day refresh token (O45, R17-BR6)."""
    token_hash = _hash(refresh_token, "")
    row = conn.execute(
        """
        SELECT d.id AS device_id, d.revoked_at, d.expires_at,
               d.expires_at <= now() AS expired, u.id AS user_id,
               u.lender_id, u.role, u.state AS user_state
        FROM agent_device d
        JOIN app_user u ON u.id = d.user_id
        WHERE d.refresh_token_hash = %s
        FOR UPDATE OF d
        """,
        (token_hash,),
    ).fetchone()
    if row is None:
        raise ApiError(401, "UNAUTHENTICATED", "Sign in to continue.")
    if row["revoked_at"] is not None or row["user_state"] != "ACTIVE" or row["role"] != "AGENT":
        raise ApiError(401, "DEVICE_REVOKED", "This device session is no longer valid.")
    if row["expired"]:
        raise ApiError(401, "SESSION_EXPIRED", "Your 30-day device session has expired.")
    new_token = secrets.token_urlsafe(32)
    conn.execute(
        "UPDATE agent_device SET refresh_token_hash = %s WHERE id = %s",
        (_hash(new_token, ""), row["device_id"]),
    )
    conn.commit()
    return {
        "access_token": make_agent_token(row["user_id"], row["lender_id"], row["role"], row["device_id"]),
        "expires_in": config.ACCESS_TOKEN_SECONDS,
        "refresh_token": new_token,
        "expires_at": row["expires_at"].isoformat(),
    }


def revoke_device(conn, *, device_id: UUID, reason: str = "LOGOUT") -> None:
    conn.execute(
        "UPDATE agent_device SET revoked_at = now(), revoke_reason = %s WHERE id = %s AND revoked_at IS NULL",
        (reason, device_id),
    )
