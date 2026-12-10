"""Case intake endpoints (O26, O90; R01-BR1 to R01-BR9)."""

import csv
import hashlib
import io
import json
import re
from datetime import date
from decimal import Decimal, InvalidOperation
from typing import Any
from uuid import UUID, uuid4

import psycopg
from fastapi import APIRouter, Depends, File, Form, UploadFile

from . import audit, case_state, classification, crypto, pii
from .db import get_db
from .errors import ApiError
from .security import Principal, require

router = APIRouter(prefix="/api")

REQUIRED = {
    "loan_account_no", "portfolio_code", "borrower_name", "phone", "pincode", "state",
    "emi_amount", "overdue_principal", "overdue_interest", "oldest_unpaid_due_date",
}
OPTIONAL = {
    "email", "address", "city", "preferred_language", "penal_charges", "penal_reason",
    "outstanding_total", "missed_emis", "bounce_count",
}
MAX_BYTES = 10 * 1024 * 1024
MAX_ROWS = 50_000


def _error(status: int, code: str, message: str, *, field: str | None = None) -> ApiError:
    errors = ([{"field": field, "code": code, "message": message}] if field else None)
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
            raise ApiError(400, "MISSING_HEADER", "The file is missing required columns.", errors=[
                {"field": name, "code": "MISSING_HEADER", "message": "Required column is missing."}
                for name in missing
            ])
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


def _validated(row: dict, batch_date: date, default_language: str) -> dict:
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


def _borrower_values(b: dict, row: dict) -> list | None:
    """Return updated borrower column values if any supplied contact details changed, else None."""
    changed = any(b[key] != row[value] for key, value in (
        ("name", "borrower_name"), ("pincode", "pincode"), ("state", "state"),
        ("city", "city"), ("preferred_language", "preferred_language"),
    ))
    email_enc, email_key_id = b["email_enc"], b["email_key_id"]
    address_enc, address_key_id = b["address_enc"], b["address_key_id"]
    for column, value in (("email", row["email"]), ("address", row["address"])):
        current = pii.plain(b, column, b["lender_id"])
        norm = value.strip().lower() if (value is not None and column == "email") else (value.strip() if value is not None else None)
        if norm is not None and current != norm:
            enc, key_id = crypto.encrypt(norm, lender_id=b["lender_id"], column=column)
            if column == "email":
                email_enc, email_key_id = enc, key_id
            else:
                address_enc, address_key_id = enc, key_id
            changed = True
    if not changed:
        return None
    return [row["borrower_name"], email_enc, email_key_id, address_enc, address_key_id,
            row["pincode"], row["city"], row["state"], row["preferred_language"], b["id"]]


def _insert_case(conn, *, lender_id: UUID, loan_account_id: UUID, borrower_id: UUID,
                 portfolio_id: UUID, due_date: date, as_of_date: date, amount: int,
                 missed_emis: int | None) -> str:
    now = classification.effective_now(conn, lender_id)
    rule = classification.ensure_default_rule(conn, lender_id=lender_id, portfolio_id=portfolio_id)
    dpd = classification.calculate_dpd(due_date, as_of_date, amount)
    asset_tag = classification.bucket_for_dpd(dpd, overdue_amount=amount)
    default_flag = classification.evaluate_default_flag(
        rule["params"], dpd=dpd, missed_emis=missed_emis, overdue_amount=amount,
    )
    case_id = uuid4()
    holdout = int.from_bytes(hashlib.sha256(case_id.bytes).digest()[:4], "big") % 100 < 5
    if amount <= 0:
        conn.execute(
            """INSERT INTO collection_case
               (id,lender_id,loan_account_id,borrower_id,portfolio_id,branch_id,status,close_reason,
                dpd,asset_tag,default_flag,default_rule_version_id,track,track_since,overdue_amount,
                pending_amount,holdout,opened_at,closed_at,is_synthetic)
               VALUES (%s,%s,%s,%s,%s,NULL,'CLOSED','CURED_PER_LENDER_FILE',%s,%s,false,%s,
                       'UNROUTED',%s,0,0,%s,%s,%s,true)""",
            (case_id, lender_id, loan_account_id, borrower_id, portfolio_id, dpd, asset_tag,
             rule["id"], now, holdout, now, now),
        )
        return "closed"
    conn.execute(
        """INSERT INTO collection_case
           (id,lender_id,loan_account_id,borrower_id,portfolio_id,branch_id,status,dpd,asset_tag,
            default_flag,default_rule_version_id,track,track_since,overdue_amount,pending_amount,
            holdout,opened_at,is_synthetic)
           VALUES (%s,%s,%s,%s,%s,NULL,'OPEN',%s,%s,%s,%s,'UNROUTED',%s,%s,0,%s,%s,true)""",
        (case_id, lender_id, loan_account_id, borrower_id, portfolio_id, dpd, asset_tag,
         default_flag, rule["id"], now, amount, holdout, now),
    )
    return "created"


def _process_row(conn, *, lender_id: UUID, batch_id: UUID, row: dict, batch_date: date,
                 default_language: str) -> str:
    data = _validated(row, batch_date, default_language)
    portfolio = conn.execute(
        "SELECT id FROM portfolio WHERE lender_id = %s AND code = %s",
        (lender_id, data["portfolio_code"]),
    ).fetchone()
    if not portfolio:
        raise ValueError("UNKNOWN_PORTFOLIO")

    borrower = pii.find_borrower_by_phone(conn, lender_id, data["phone"])
    borrower_changed = False
    if borrower is None:
        borrower = pii.insert_borrower(
            conn, lender_id=lender_id, name=data["borrower_name"], phone=data["phone"],
            pincode=data["pincode"], state=data["state"], preferred_language=data["preferred_language"],
            is_synthetic=True, email=data["email"], address=data["address"], city=data["city"],
        )
    else:
        if not borrower["is_synthetic"]:
            raise ValueError("REAL_DATA_CONFLICT")
        borrower_update = _borrower_values(borrower, data)
        borrower_changed = borrower_update is not None
        if borrower_update is not None:
            conn.execute(
                """UPDATE borrower SET name=%s,email_enc=%s,email_key_id=%s,address_enc=%s,address_key_id=%s,
                   pincode=%s,city=%s,state=%s,preferred_language=%s WHERE id=%s AND lender_id=%s""",
                [*borrower_update, lender_id],
            )

    account = pii.find_loan_account(conn, lender_id, data["account_no"])
    if account is not None and not account["is_synthetic"]:
        raise ValueError("REAL_DATA_CONFLICT")
    amount = data["overdue_principal"] + data["overdue_interest"] + data["penal_charges"]
    if account is None:
        loan = pii.insert_loan_account(
            conn, lender_id=lender_id, portfolio_id=portfolio["id"], borrower_id=borrower["id"],
            loan_account_no=data["account_no"],
            emi_amount=data["emi_amount"], overdue_principal=data["overdue_principal"],
            overdue_interest=data["overdue_interest"], penal_charges=data["penal_charges"],
            penal_reason=data["penal_reason"], outstanding_total=data["outstanding_total"],
            oldest_unpaid_due_date=data["due_date"], missed_emis=data["missed_emis"],
            bounce_count=data["bounce_count"], as_of_date=data["as_of_date"],
            last_import_batch_id=batch_id, is_synthetic=True,
        )
        return _insert_case(
            conn, lender_id=lender_id, loan_account_id=loan["id"], borrower_id=borrower["id"],
            portfolio_id=portfolio["id"], due_date=data["due_date"], as_of_date=data["as_of_date"],
            amount=amount, missed_emis=data["missed_emis"],
        )

    # Lock the case row before checking post-cutoff payments, cures, or status transitions (R21-BR9, R21-BR10).
    case = conn.execute(
        "SELECT * FROM collection_case WHERE loan_account_id = %s AND lender_id = %s FOR UPDATE",
        (account["id"], lender_id),
    ).fetchone()
    current = {key: account[key] for key in (
        "portfolio_id", "borrower_id", "emi_amount", "overdue_principal", "overdue_interest", "penal_charges",
        "penal_reason", "outstanding_total", "oldest_unpaid_due_date", "missed_emis", "bounce_count", "as_of_date",
    )}
    wanted = {
        "portfolio_id": portfolio["id"], "borrower_id": borrower["id"], "emi_amount": data["emi_amount"],
        "overdue_principal": data["overdue_principal"], "overdue_interest": data["overdue_interest"],
        "penal_charges": data["penal_charges"], "penal_reason": data["penal_reason"],
        "outstanding_total": data["outstanding_total"], "oldest_unpaid_due_date": data["due_date"],
        "missed_emis": data["missed_emis"], "bounce_count": data["bounce_count"], "as_of_date": data["as_of_date"],
    }
    if not (borrower_changed or current != wanted):
        return "unchanged"

    number = crypto.normalise_loan_account_no(data["account_no"])
    enc, key_id = crypto.encrypt(number, lender_id=lender_id, column="loan_account_no")
    conn.execute(
        """UPDATE loan_account SET portfolio_id=%s,borrower_id=%s,loan_account_no_enc=%s,
           loan_account_no_key_id=%s,loan_account_last4=%s,emi_amount=%s,overdue_principal=%s,
           overdue_interest=%s,penal_charges=%s,penal_reason=%s,outstanding_total=%s,
           oldest_unpaid_due_date=%s,missed_emis=%s,bounce_count=%s,as_of_date=%s,last_import_batch_id=%s
           WHERE id=%s AND lender_id=%s""",
        (portfolio["id"], borrower["id"], enc, key_id, number[-4:], data["emi_amount"],
         data["overdue_principal"], data["overdue_interest"], data["penal_charges"], data["penal_reason"],
         data["outstanding_total"], data["due_date"], data["missed_emis"], data["bounce_count"],
         data["as_of_date"], batch_id, account["id"], lender_id),
    )
    if case is not None:
        return _sync_existing_case(
            conn, lender_id=lender_id, case=case, borrower_id=borrower["id"],
            portfolio_id=portfolio["id"], amount=amount, data=data,
        )
    return _insert_case(
        conn, lender_id=lender_id, loan_account_id=account["id"], borrower_id=borrower["id"],
        portfolio_id=portfolio["id"], due_date=data["due_date"], as_of_date=data["as_of_date"],
        amount=amount, missed_emis=data["missed_emis"],
    )


def _sync_existing_case(conn, *, lender_id: UUID, case: dict, borrower_id: UUID,
                        portfolio_id: UUID, amount: int, data: dict) -> str:
    """Recompute DPD, bucket, default flag, cure, or reopen state for an existing case on re-import."""
    rule = classification.ensure_default_rule(conn, lender_id=lender_id, portfolio_id=portfolio_id)
    # Deduct confirmed payments posted on/after as_of_date end-of-day IST so stale snapshots never erase newer cash (Data Model §3 E8, R10-BR1).
    cutoff = classification.end_of_ist_day(data["as_of_date"])
    confirmed_after = conn.execute(
        "SELECT coalesce(sum(amount), 0) AS total FROM payment"
        " WHERE case_id = %s AND lender_id = %s AND state = 'CONFIRMED' AND confirmed_at >= %s",
        (case["id"], lender_id, cutoff),
    ).fetchone()["total"]
    effective_amount = max(0, amount - confirmed_after)
    dpd = classification.calculate_dpd(data["due_date"], data["as_of_date"], effective_amount)
    reopening = case["status"] in case_state.TERMINAL_STATUSES and effective_amount > 0
    # R18-BR3: sticky NPA persists on open cases, while reopened cases start a new default evaluation without carrying prior NPA.
    asset_tag = classification.bucket_for_dpd(
        dpd,
        current_asset_tag=None if reopening else case["asset_tag"],
        overdue_amount=effective_amount,
    )
    default_flag = classification.evaluate_default_flag(
        rule["params"], dpd=dpd, missed_emis=data["missed_emis"], overdue_amount=effective_amount,
    )

    if case["status"] in case_state.TERMINAL_STATUSES:
        if reopening:
            # R21-BR6: reopening restores the same case row to OPEN / UNROUTED with history preserved.
            reopened = case_state.transition_case(
                conn,
                lender_id=lender_id,
                case_id=case["id"],
                to_status="OPEN",
                cause="REIMPORT_OVERDUE",
                actor_id=case_state.SYSTEM_ACTOR_ID,
                actor_role="SYSTEM",
                expected_version=case["version"],
                extra_updates={
                    "borrower_id": borrower_id,
                    "portfolio_id": portfolio_id,
                    "dpd": dpd,
                    "asset_tag": asset_tag,
                    "default_flag": default_flag,
                    "default_rule_version_id": rule["id"],
                    "overdue_amount": effective_amount,
                    "is_synthetic": True,
                },
            )
            classification.record_default_flag_change(
                conn, lender_id=lender_id, case=case, new_flag=default_flag, rule=rule, new_version=reopened["version"],
            )
        else:
            conn.execute(
                """UPDATE collection_case
                   SET borrower_id=%s,portfolio_id=%s,overdue_amount=0,dpd=0,asset_tag='STANDARD',
                       default_flag=false,is_synthetic=true,version=version+1
                   WHERE id=%s AND lender_id=%s AND version=%s""",
                (borrower_id, portfolio_id, case["id"], lender_id, case["version"]),
            )
        return "updated"

    if amount == 0:
        # R01-BR6: file-reported cure closes as CURED_PER_LENDER_FILE unless provisional cash or open dispute holds it open.
        has_provisional_cash = conn.execute(
            "SELECT 1 FROM payment WHERE case_id = %s AND lender_id = %s AND source = 'CASH' AND state = 'PROVISIONAL' LIMIT 1",
            (case["id"], lender_id),
        ).fetchone() is not None
        has_open_dispute = conn.execute(
            "SELECT 1 FROM dispute WHERE case_id = %s AND lender_id = %s AND state = 'OPEN' LIMIT 1",
            (case["id"], lender_id),
        ).fetchone() is not None
        if has_provisional_cash or has_open_dispute:
            target_rule_id = rule["id"] if case["default_flag"] else case["default_rule_version_id"]
            updated_case = conn.execute(
                """UPDATE collection_case
                   SET borrower_id=%s,portfolio_id=%s,dpd=0,asset_tag=%s,default_flag=false,
                       default_rule_version_id=%s,overdue_amount=0,is_synthetic=true,version=version+1
                   WHERE id=%s AND lender_id=%s AND version=%s
                   RETURNING version""",
                (
                    borrower_id,
                    portfolio_id,
                    "NPA" if case["asset_tag"] == "NPA" else "STANDARD",
                    target_rule_id,
                    case["id"],
                    lender_id,
                    case["version"],
                ),
            ).fetchone()
            classification.record_default_flag_change(
                conn, lender_id=lender_id, case=case, new_flag=False, rule=rule, new_version=updated_case["version"],
            )
            case_state.open_cure_held_escalation(conn, case=case)
            return "updated"
        cured = case_state.transition_case(
            conn,
            lender_id=lender_id,
            case_id=case["id"],
            to_status="CLOSED",
            cause="CURED_PER_LENDER_FILE",
            actor_id=case_state.SYSTEM_ACTOR_ID,
            actor_role="SYSTEM",
            expected_version=case["version"],
            extra_updates={
                "borrower_id": borrower_id,
                "portfolio_id": portfolio_id,
                **({"default_rule_version_id": rule["id"]} if case["default_flag"] else {}),
                "is_synthetic": True,
            },
        )
        classification.record_default_flag_change(
            conn, lender_id=lender_id, case=case, new_flag=False, rule=rule, new_version=cured["version"],
        )
        return "closed"

    if effective_amount == 0:
        # Post-cutoff confirmed payments covered this row's arrears -> PAID rather than CURED_PER_LENDER_FILE (R10-BR1, R18-BR3).
        case_state.transition_case(
            conn,
            lender_id=lender_id,
            case_id=case["id"],
            to_status="PAID",
            cause="PAYMENT_CONFIRMED",
            actor_id=case_state.SYSTEM_ACTOR_ID,
            actor_role="SYSTEM",
            expected_version=case["version"],
            extra_updates={
                "borrower_id": borrower_id,
                "portfolio_id": portfolio_id,
                "dpd": 0,
                "asset_tag": "STANDARD",
                "overdue_amount": 0,
                **({"default_rule_version_id": rule["id"]} if case["default_flag"] else {}),
                "is_synthetic": True,
            },
        )
        return "updated"

    flag_changed = default_flag != case["default_flag"]
    target_rule_id = rule["id"] if (flag_changed or case["default_rule_version_id"] is None) else case["default_rule_version_id"]
    updated_case = conn.execute(
        """UPDATE collection_case
           SET borrower_id=%s,portfolio_id=%s,dpd=%s,asset_tag=%s,default_flag=%s,
               default_rule_version_id=%s,overdue_amount=%s,is_synthetic=true,version=version+1
           WHERE id=%s AND lender_id=%s AND version=%s
           RETURNING version""",
        (borrower_id, portfolio_id, dpd, asset_tag, default_flag, target_rule_id, effective_amount, case["id"], lender_id, case["version"]),
    ).fetchone()
    classification.record_default_flag_change(
        conn, lender_id=lender_id, case=case, new_flag=default_flag, rule=rule, new_version=updated_case["version"],
    )
    return "updated"


@router.post("/imports", operation_id="O26", status_code=202)
async def create_import(
    file: UploadFile = File(...),
    as_of_date: date | None = Form(default=None),
    is_synthetic: bool = Form(...),
    p: Principal = Depends(require("O26")),
    conn=Depends(get_db),
):
    if not is_synthetic:
        raise ApiError(422, "RULE_BLOCKED", "Prototype imports must be synthetic.", rule_ids=["R01-BR9"])
    lender = conn.execute("SELECT default_language FROM lender WHERE id=%s", (p.lender_id,)).fetchone()
    if not lender:
        raise ApiError(404, "NOT_FOUND", "Lender not found.")
    raw = await file.read(MAX_BYTES + 1)
    fmt, rows = parse_rows(file.filename or "upload", raw)
    upload_date = as_of_date or classification.effective_today(conn, p.lender_id)
    digest = hashlib.sha256(raw).hexdigest()

    # Normalize account keys before duplicate detection; all copies of a repeated key are rejected.
    keys: list[str | None] = []
    for row in rows:
        try:
            keys.append(crypto.normalise_loan_account_no(_text(row, "loan_account_no") or ""))
        except ValueError:
            keys.append(None)
    key_counts: dict[str, int] = {}
    for key in keys:
        if key is not None:
            key_counts[key] = key_counts.get(key, 0) + 1

    batch = conn.execute(
        """INSERT INTO import_batch
           (lender_id,uploaded_by,source,file_name,file_sha256,format,as_of_date,state,is_synthetic)
           VALUES (%s,%s,'FILE',%s,%s,%s,%s,'VALIDATING',true) RETURNING id""",
        (p.lender_id, p.user_id, file.filename or "upload", digest, fmt, upload_date),
    ).fetchone()
    batch_id = batch["id"]
    counts = {"created": 0, "updated": 0, "unchanged": 0, "closed": 0}
    rejected: list[dict] = []

    for index, (row, key) in enumerate(zip(rows, keys), start=1):
        if key is not None and key_counts[key] > 1:
            rejected.append({"row": index, "error": "DUPLICATE_KEY_IN_FILE"})
            continue
        try:
            # A savepoint isolates row-level database errors so other valid rows still import.
            conn.execute("SAVEPOINT import_row")
            result = _process_row(conn, lender_id=p.lender_id, batch_id=batch_id,
                                  row=row, batch_date=upload_date, default_language=lender["default_language"])
            conn.execute("RELEASE SAVEPOINT import_row")
            counts[result] += 1
        except (ValueError, KeyError, TypeError, psycopg.Error) as exc:
            conn.execute("ROLLBACK TO SAVEPOINT import_row")
            conn.execute("RELEASE SAVEPOINT import_row")
            reason = str(exc) if isinstance(exc, ValueError) and str(exc) in {
                "UNKNOWN_PORTFOLIO", "REAL_DATA_CONFLICT",
            } else "INVALID_ROW"
            rejected.append({"row": index, "error": reason})

    conn.execute(
        """UPDATE import_batch SET state='COMPLETED',created_count=%s,updated_count=%s,
           unchanged_count=%s,closed_count=%s,rejected=%s WHERE id=%s AND lender_id=%s""",
        (counts["created"], counts["updated"], counts["unchanged"], counts["closed"],
         json.dumps(rejected), batch_id, p.lender_id),
    )
    audit.record(
        conn, lender_id=p.lender_id, actor_id=p.user_id, actor_role=p.role,
        action="CASE_IMPORT_COMPLETED", entity="import_batch", entity_id=batch_id,
        payload={**{f"{key}_count": value for key, value in counts.items()},
                 "rejected_count": len(rejected), "is_synthetic": True},
        org_unit_id=p.org_unit_id,
    )
    return {"id": batch_id, "state": "COMPLETED", **{f"{key}_count": value for key, value in counts.items()},
            "rejected": rejected}


@router.get("/imports/{batch_id}", operation_id="O90")
def get_import(batch_id: UUID, p: Principal = Depends(require("O90")), conn=Depends(get_db)):
    batch = conn.execute(
        """SELECT id,state,created_count,updated_count,unchanged_count,closed_count,rejected
           FROM import_batch WHERE id=%s AND lender_id=%s""",
        (batch_id, p.lender_id),
    ).fetchone()
    if not batch:
        raise ApiError(404, "NOT_FOUND", "No such import.")
    return batch
