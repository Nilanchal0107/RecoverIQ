"""Agent OTP and device registration (R17-BR6, O48 and O27).

The OTP is sent through an SMS adapter. The PIN never leaves the phone.
This module owns only the server-side OTP/device state.
"""

import hashlib
import hmac
import json
import logging
import os
import secrets
from datetime import UTC, datetime, timedelta
from http.client import HTTPException
from urllib.error import URLError
from urllib.request import Request as UrlRequest, urlopen

import psycopg
from fastapi import APIRouter, Depends
from pydantic import BaseModel, ConfigDict, StringConstraints
from typing import Annotated

from . import audit, config
from .db import get_db
from .errors import ApiError
from .security import make_agent_token

router = APIRouter(prefix="/api")
logger = logging.getLogger(__name__)

Phone = Annotated[str, StringConstraints(strip_whitespace=True, pattern=r"^\+[1-9]\d{7,14}$")]


class OtpRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    phone: Phone


class DeviceRegister(BaseModel):
    model_config = ConfigDict(extra="forbid")
    phone: Phone
    otp: Annotated[str, StringConstraints(pattern=r"^\d{6}$")]
    device_uid: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=200)]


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


@router.post("/auth/device/otp", status_code=202)
def request_otp(body: OtpRequest, conn=Depends(get_db)):
    phone = body.phone.strip()
    user = conn.execute(
        "SELECT * FROM app_user WHERE role = 'AGENT' AND state = 'ACTIVE' AND phone = %s FOR UPDATE",
        (phone,),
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
            (user["id"], phone, salt, _hash(otp, salt), datetime.now(UTC) + timedelta(minutes=10)),
        ).fetchone()
        try:
            _send_otp(phone, otp)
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


@router.post("/auth/device/register", status_code=201)
def register_device(body: DeviceRegister, conn=Depends(get_db)):
    phone = body.phone.strip()
    user = conn.execute(
        "SELECT * FROM app_user WHERE role = 'AGENT' AND state = 'ACTIVE' AND phone = %s FOR UPDATE",
        (phone,),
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
            (user["id"], phone),
        ).fetchone()
    valid = (
        challenge is not None
        and challenge["attempts"] < 5
        and hmac.compare_digest(_hash(body.otp, challenge["otp_salt"]), challenge["otp_hash"])
        and bool(body.device_uid.strip())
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
        UPDATE agent_otp_challenge SET consumed_at = now()
        WHERE id = %s AND consumed_at IS NULL AND expires_at > now() AND attempts < 5
        """,
        (challenge["id"],),
    )
    if consumed.rowcount != 1:
        conn.rollback()
        raise ApiError(401, "BAD_CREDENTIALS", "The phone number or OTP is invalid.")

    conn.execute(
        "UPDATE agent_device SET revoked_at = now(), revoke_reason = 'DEVICE_REVOKED' "
        "WHERE user_id = %s AND revoked_at IS NULL",
        (user["id"],),
    )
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
                body.device_uid.strip(),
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
    conn.commit()
    expires_at = device["expires_at"]
    return {
        "access_token": make_agent_token(user["id"], user["lender_id"], user["role"], device["id"]),
        "expires_in": config.ACCESS_TOKEN_SECONDS,
        "refresh_token": refresh_token,
        "device_id": str(device["id"]),
        "expires_at": expires_at.isoformat(),
        "user": {"id": user["id"], "name": user["name"], "role": user["role"], "org_unit_id": user["org_unit_id"]},
    }


def rotate_device_refresh(refresh_token: str, conn) -> dict:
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
