"""Pure file parsing and row validation for case intake (R01-BR1 to R01-BR8)."""

import csv
import io
import json
import re
from datetime import date
from decimal import Decimal, InvalidOperation
from typing import Any

from ..core import crypto
from ..core.errors import ApiError

REQUIRED = {
    "loan_account_no",
    "portfolio_code",
    "borrower_name",
    "phone",
    "pincode",
    "state",
    "emi_amount",
    "overdue_principal",
    "overdue_interest",
    "oldest_unpaid_due_date",
}
OPTIONAL = {
    "email",
    "address",
    "city",
    "preferred_language",
    "penal_charges",
    "penal_reason",
    "outstanding_total",
    "missed_emis",
    "bounce_count",
}
MAX_BYTES = 10 * 1024 * 1024
MAX_ROWS = 50_000


def _error(status: int, code: str, message: str, *, field: str | None = None) -> ApiError:
    errors = [{"field": field, "code": code, "message": message}] if field else None
    return ApiError(status, code, message, errors=errors)


def _decode(raw: bytes) -> str:
    try:
        return raw.decode("utf-8-sig")
    except UnicodeDecodeError:
        raise _error(400, "VALIDATION_FAILED", "The file must use UTF-8 encoding.") from None


def parse_rows(filename: str, raw: bytes) -> tuple[str, list[dict[str, Any]]]:
    """Parse CSV/JSON and reject structural errors before creating a batch (R01-BR8)."""
    if len(raw) > MAX_BYTES:
        raise _error(413, "TOO_LARGE", "The file exceeds 10 MB.")
    text = _decode(raw)
    suffix = filename.rsplit(".", 1)[-1].lower() if "." in filename else ""
    if suffix == "csv":
        reader = csv.DictReader(io.StringIO(text))
        missing = sorted(REQUIRED - set(reader.fieldnames or []))
        if missing:
            raise ApiError(
                400,
                "MISSING_HEADER",
                "The file is missing required columns.",
                errors=[
                    {"field": name, "code": "MISSING_HEADER", "message": "Required column is missing."}
                    for name in missing
                ],
            )
        rows = list(reader)
        fmt = "CSV"
    elif suffix == "json":
        try:
            rows = json.loads(text)
        except json.JSONDecodeError:
            raise _error(400, "VALIDATION_FAILED", "The JSON file is invalid.") from None
        if not isinstance(rows, list) or any(not isinstance(row, dict) for row in rows):
            raise _error(400, "VALIDATION_FAILED", "JSON must be an array of row objects.")
        fmt = "JSON"
    else:
        raise _error(400, "VALIDATION_FAILED", "Upload a CSV or JSON file.")
    if len(rows) > MAX_ROWS:
        raise _error(413, "TOO_LARGE", "The file exceeds 50,000 rows.")
    return fmt, rows


def _text(row: dict, key: str, *, required: bool = False) -> str | None:
    value = row.get(key)
    value = value.strip() if isinstance(value, str) else value
    if value in (None, ""):
        if required:
            raise ValueError(f"{key} is required")
        return None
    if not isinstance(value, str):
        value = str(value).strip()
    return value or None


def _money(row: dict, key: str, *, required: bool = False, default: int | None = None) -> int | None:
    raw = _text(row, key)
    if raw is None:
        if required:
            raise ValueError(f"{key} is required")
        return default
    try:
        amount = Decimal(raw)
    except InvalidOperation:
        raise ValueError(f"{key} must be an integer amount in paise") from None
    if not amount.is_finite() or amount != amount.to_integral_value() or amount < 0:
        raise ValueError(f"{key} must be a non-negative integer amount in paise")
    value = int(amount)
    if key == "emi_amount" and value == 0:
        raise ValueError("emi_amount must be greater than zero")
    return value


def _count(row: dict, key: str) -> int | None:
    raw = _text(row, key)
    if raw is None:
        return None
    if not re.fullmatch(r"\d+", raw):
        raise ValueError(f"{key} must be a non-negative whole number")
    return int(raw)


def validate_row(row: dict, batch_date: date, default_language: str) -> dict:
    """Validate and coerce one intake row into normalized fields and paise amounts."""
    account_no = crypto.normalise_loan_account_no(_text(row, "loan_account_no", required=True))
    phone = crypto.normalise_phone(_text(row, "phone", required=True))
    pincode = _text(row, "pincode", required=True)
    if not re.fullmatch(r"\d{6}", pincode):
        raise ValueError("pincode must contain six digits")
    due = date.fromisoformat(_text(row, "oldest_unpaid_due_date", required=True))
    as_of = batch_date
    if due > as_of:
        raise ValueError("oldest_unpaid_due_date cannot be after as_of_date")
    language = _text(row, "preferred_language") or default_language
    if language not in {"en", "hi", "mr"}:
        raise ValueError("preferred_language must be en, hi or mr")
    penal = _money(row, "penal_charges", default=0)
    penal_reason = _text(row, "penal_reason")
    if penal and not penal_reason:
        raise ValueError("penal_reason is required when penal_charges is greater than zero")
    return {
        "account_no": account_no,
        "portfolio_code": _text(row, "portfolio_code", required=True),
        "borrower_name": _text(row, "borrower_name", required=True),
        "phone": phone,
        "pincode": pincode,
        "state": _text(row, "state", required=True),
        "email": _text(row, "email"),
        "address": _text(row, "address"),
        "city": _text(row, "city"),
        "preferred_language": language,
        "emi_amount": _money(row, "emi_amount", required=True),
        "overdue_principal": _money(row, "overdue_principal", required=True),
        "overdue_interest": _money(row, "overdue_interest", required=True),
        "penal_charges": penal,
        "penal_reason": penal_reason,
        "outstanding_total": _money(row, "outstanding_total"),
        "missed_emis": _count(row, "missed_emis"),
        "bounce_count": _count(row, "bounce_count"),
        "due_date": due,
        "as_of_date": as_of,
    }


def normalize_account_keys(rows: list[dict[str, Any]]) -> tuple[list[str | None], dict[str, int]]:
    """Normalize loan account keys across rows so all copies of duplicate keys can be rejected."""
    keys: list[str | None] = []
    counts: dict[str, int] = {}
    for row in rows:
        try:
            key = crypto.normalise_loan_account_no(_text(row, "loan_account_no") or "")
        except ValueError:
            key = None
        keys.append(key)
        if key is not None:
            counts[key] = counts.get(key, 0) + 1
    return keys, counts
