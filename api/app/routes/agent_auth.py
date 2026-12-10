"""Agent OTP and device registration routes (O48, O27; R17-BR6)."""

from typing import Annotated

from fastapi import APIRouter, Depends
from pydantic import BaseModel, ConfigDict, StringConstraints

from ..core.db import get_db
from ..domain import agent_auth_service

router = APIRouter(prefix="/api")

Phone = Annotated[str, StringConstraints(strip_whitespace=True, pattern=r"^\+[1-9]\d{7,14}$")]


class OtpRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    phone: Phone


class DeviceRegister(BaseModel):
    model_config = ConfigDict(extra="forbid")
    phone: Phone
    otp: Annotated[str, StringConstraints(pattern=r"^\d{6}$")]
    device_uid: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=200)]


@router.post("/auth/device/otp", status_code=202, operation_id="O48")  # M01 (R17-BR6)
def request_otp(body: OtpRequest, conn=Depends(get_db)):
    return agent_auth_service.request_otp(conn, phone=body.phone)


@router.post("/auth/device/register", status_code=201, operation_id="O27")  # M01 (R17-BR6)
def register_device(body: DeviceRegister, conn=Depends(get_db)):
    return agent_auth_service.register_device(
        conn,
        phone=body.phone,
        otp=body.otp,
        device_uid=body.device_uid,
    )
