"""Authentication, current user (`O47`), and org-unit tree (`O42`) endpoints."""

from fastapi import APIRouter, Depends, Response
from pydantic import BaseModel

from ..core.db import get_db
from ..domain import auth_service
from ..domain.auth import Principal, require

router = APIRouter()


class Login(BaseModel):
    email: str
    password: str


class Refresh(BaseModel):
    refresh_token: str


@router.post("/api/auth/login", operation_id="O1")  # W01
def login(body: Login, conn=Depends(get_db)):
    return auth_service.login_user(conn, email=body.email, password=body.password)


@router.post("/api/auth/refresh", operation_id="O45")
def refresh(body: Refresh, conn=Depends(get_db)):
    return auth_service.refresh_session(conn, refresh_token=body.refresh_token)


@router.post("/api/auth/logout", operation_id="O46", status_code=204)  # W01
def logout(p: Principal = Depends(require("O46")), conn=Depends(get_db)):
    auth_service.logout_session(conn, p)
    return Response(status_code=204)


@router.get("/api/me", operation_id="O47")
def me(p: Principal = Depends(require("O47")), conn=Depends(get_db)):
    return auth_service.get_me_profile(conn, p)


@router.get("/api/org-units", operation_id="O42")  # W02, W03
def org_units(p: Principal = Depends(require("O42")), conn=Depends(get_db)):
    return auth_service.get_org_units_tree(conn, p)
