"""One error body for every error status (API Contracts §2)."""
import uuid

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse


class ApiError(Exception):
    def __init__(self, status: int, code: str, message: str):
        self.status, self.code, self.message = status, code, message


def _body(request: Request, status: int, code: str, message: str, **extra):
    return JSONResponse(
        {"code": code, "message": message, **extra, "request_id": uuid.uuid4().hex}, status_code=status
    )


def install(app: FastAPI) -> None:
    @app.exception_handler(ApiError)
    async def _api(request: Request, e: ApiError):
        return _body(request, e.status, e.code, e.message)

    @app.exception_handler(RequestValidationError)
    async def _invalid(request: Request, e: RequestValidationError):
        errors = [{"field": ".".join(str(p) for p in x["loc"][1:]), "code": "INVALID", "message": x["msg"]} for x in e.errors()]
        return _body(request, 400, "VALIDATION_FAILED", "The request is not valid.", errors=errors)
