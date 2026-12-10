"""Case intake persistence and batch orchestration (O26, O90; R01-BR1 to R01-BR9)."""

import hashlib
import json
from datetime import date
from uuid import UUID, uuid4

import psycopg

from ..core import crypto
from ..core.errors import ApiError
from . import audit, pii
from .auth import Principal
from .imports_parser import normalize_account_keys, parse_rows, validate_row


def calculate_dpd(due_date: date, as_of_date: date) -> int:
    """Days past due for an overdue loan account relative to `as_of_date`."""
    return max(0, (as_of_date - due_date).days + 1)


def bucket_for_dpd(dpd: int) -> str:
    """Map DPD to RBI asset classification bucket (SMA/NPA)."""
    if dpd == 0:
        return "STANDARD"
    if dpd <= 30:
        return "SMA_0"
    if dpd <= 60:
        return "SMA_1"
    if dpd <= 90:
        return "SMA_2"
    return "NPA"


def _borrower_values(borrower: dict, row: dict) -> list | None:
    """Return updated borrower column values if any supplied contact details changed, else None."""
    changed = any(
        borrower[key] != row[value]
        for key, value in (
            ("name", "borrower_name"),
            ("pincode", "pincode"),
            ("state", "state"),
            ("city", "city"),
            ("preferred_language", "preferred_language"),
        )
    )
    email_enc, email_key_id = borrower["email_enc"], borrower["email_key_id"]
    address_enc, address_key_id = borrower["address_enc"], borrower["address_key_id"]
    for column, value in (("email", row["email"]), ("address", row["address"])):
        current = pii.plain(borrower, column, borrower["lender_id"])
        norm = (
            value.strip().lower()
            if (value is not None and column == "email")
            else (value.strip() if value is not None else None)
        )
        if norm is not None and current != norm:
            enc, key_id = crypto.encrypt(norm, lender_id=borrower["lender_id"], column=column)
            if column == "email":
                email_enc, email_key_id = enc, key_id
            else:
                address_enc, address_key_id = enc, key_id
            changed = True
    if not changed:
        return None
    return [
        row["borrower_name"],
        email_enc,
        email_key_id,
        address_enc,
        address_key_id,
        row["pincode"],
        row["city"],
        row["state"],
        row["preferred_language"],
        borrower["id"],
    ]


def _sync_borrower(conn, *, lender_id: UUID, data: dict) -> tuple[dict, bool]:
    borrower = pii.find_borrower_by_phone(conn, lender_id, data["phone"])
    if borrower is None:
        created = pii.insert_borrower(
            conn,
            lender_id=lender_id,
            name=data["borrower_name"],
            phone=data["phone"],
            pincode=data["pincode"],
            state=data["state"],
            preferred_language=data["preferred_language"],
            is_synthetic=True,
            email=data["email"],
            address=data["address"],
            city=data["city"],
        )
        return created, False
    if not borrower["is_synthetic"]:
        raise ValueError("REAL_DATA_CONFLICT")
    borrower_update = _borrower_values(borrower, data)
    if borrower_update is not None:
        conn.execute(
            """
            UPDATE borrower
            SET name=%s, email_enc=%s, email_key_id=%s, address_enc=%s, address_key_id=%s,
                pincode=%s, city=%s, state=%s, preferred_language=%s
            WHERE id=%s
            """,
            borrower_update,
        )
    return borrower, borrower_update is not None


def _insert_case(
    conn,
    *,
    lender_id: UUID,
    loan_account_id: UUID,
    borrower_id: UUID,
    portfolio_id: UUID,
    due_date: date,
    as_of_date: date,
    amount: int,
) -> None:
    dpd = calculate_dpd(due_date, as_of_date)
    case_id = uuid4()
    holdout = int.from_bytes(hashlib.sha256(case_id.bytes).digest()[:4], "big") % 100 < 5
    conn.execute(
        """
        INSERT INTO collection_case
           (id, lender_id, loan_account_id, borrower_id, portfolio_id, branch_id, status, dpd, asset_tag,
            default_flag, track, track_since, overdue_amount, pending_amount, holdout, is_synthetic)
        VALUES (%s, %s, %s, %s, %s, NULL, 'OPEN', %s, %s, false, 'UNROUTED', now(), %s, 0, %s, true)
        """,
        (
            case_id,
            lender_id,
            loan_account_id,
            borrower_id,
            portfolio_id,
            dpd,
            bucket_for_dpd(dpd),
            amount,
            holdout,
        ),
    )


def _process_row(
    conn,
    *,
    lender_id: UUID,
    batch_id: UUID,
    row: dict,
    batch_date: date,
    default_language: str,
) -> str:
    data = validate_row(row, batch_date, default_language)
    portfolio = conn.execute(
        "SELECT id FROM portfolio WHERE lender_id = %s AND code = %s",
        (lender_id, data["portfolio_code"]),
    ).fetchone()
    if not portfolio:
        raise ValueError("UNKNOWN_PORTFOLIO")

    borrower, borrower_changed = _sync_borrower(conn, lender_id=lender_id, data=data)
    account = pii.find_loan_account(conn, lender_id, data["account_no"])
    if account is not None and not account["is_synthetic"]:
        raise ValueError("REAL_DATA_CONFLICT")
    amount = data["overdue_principal"] + data["overdue_interest"] + data["penal_charges"]
    if account is None:
        loan = pii.insert_loan_account(
            conn,
            lender_id=lender_id,
            portfolio_id=portfolio["id"],
            borrower_id=borrower["id"],
            loan_account_no=data["account_no"],
            emi_amount=data["emi_amount"],
            overdue_principal=data["overdue_principal"],
            overdue_interest=data["overdue_interest"],
            penal_charges=data["penal_charges"],
            penal_reason=data["penal_reason"],
            outstanding_total=data["outstanding_total"],
            oldest_unpaid_due_date=data["due_date"],
            missed_emis=data["missed_emis"],
            bounce_count=data["bounce_count"],
            as_of_date=data["as_of_date"],
            last_import_batch_id=batch_id,
            is_synthetic=True,
        )
        _insert_case(
            conn,
            lender_id=lender_id,
            loan_account_id=loan["id"],
            borrower_id=borrower["id"],
            portfolio_id=portfolio["id"],
            due_date=data["due_date"],
            as_of_date=data["as_of_date"],
            amount=amount,
        )
        return "created"

    case = conn.execute("SELECT * FROM collection_case WHERE loan_account_id = %s", (account["id"],)).fetchone()
    current = {
        key: account[key]
        for key in (
            "portfolio_id",
            "borrower_id",
            "emi_amount",
            "overdue_principal",
            "overdue_interest",
            "penal_charges",
            "penal_reason",
            "outstanding_total",
            "oldest_unpaid_due_date",
            "missed_emis",
            "bounce_count",
            "as_of_date",
        )
    }
    wanted = {
        "portfolio_id": portfolio["id"],
        "borrower_id": borrower["id"],
        "emi_amount": data["emi_amount"],
        "overdue_principal": data["overdue_principal"],
        "overdue_interest": data["overdue_interest"],
        "penal_charges": data["penal_charges"],
        "penal_reason": data["penal_reason"],
        "outstanding_total": data["outstanding_total"],
        "oldest_unpaid_due_date": data["due_date"],
        "missed_emis": data["missed_emis"],
        "bounce_count": data["bounce_count"],
        "as_of_date": data["as_of_date"],
    }
    if not borrower_changed and current == wanted:
        return "unchanged"

    number = crypto.normalise_loan_account_no(data["account_no"])
    enc, key_id = crypto.encrypt(number, lender_id=lender_id, column="loan_account_no")
    conn.execute(
        """
        UPDATE loan_account
        SET portfolio_id=%s, borrower_id=%s, loan_account_no_enc=%s, loan_account_no_key_id=%s,
            loan_account_last4=%s, emi_amount=%s, overdue_principal=%s, overdue_interest=%s,
            penal_charges=%s, penal_reason=%s, outstanding_total=%s, oldest_unpaid_due_date=%s,
            missed_emis=%s, bounce_count=%s, as_of_date=%s, last_import_batch_id=%s
        WHERE id=%s
        """,
        (
            portfolio["id"],
            borrower["id"],
            enc,
            key_id,
            number[-4:],
            data["emi_amount"],
            data["overdue_principal"],
            data["overdue_interest"],
            data["penal_charges"],
            data["penal_reason"],
            data["outstanding_total"],
            data["due_date"],
            data["missed_emis"],
            data["bounce_count"],
            data["as_of_date"],
            batch_id,
            account["id"],
        ),
    )
    if case:
        dpd = calculate_dpd(data["due_date"], data["as_of_date"])
        conn.execute(
            """
            UPDATE collection_case
            SET borrower_id=%s, portfolio_id=%s, dpd=%s, asset_tag=%s, overdue_amount=%s,
                is_synthetic=true, version=version+1
            WHERE id=%s
            """,
            (borrower["id"], portfolio["id"], dpd, bucket_for_dpd(dpd), amount, case["id"]),
        )
    else:
        _insert_case(
            conn,
            lender_id=lender_id,
            loan_account_id=account["id"],
            borrower_id=borrower["id"],
            portfolio_id=portfolio["id"],
            due_date=data["due_date"],
            as_of_date=data["as_of_date"],
            amount=amount,
        )
    return "updated"


def run_import_batch(
    conn,
    *,
    p: Principal,
    filename: str,
    raw: bytes,
    as_of_date: date | None,
    is_synthetic: bool,
) -> dict:
    """Validate and apply one synthetic intake file, returning batch summary and rejected rows."""
    if not is_synthetic:
        raise ApiError(422, "RULE_BLOCKED", "Prototype imports must be synthetic.", rule_ids=["R01-BR9"])
    lender = conn.execute(
        """
        SELECT default_language,
               ((now() + CASE WHEN demo_mode THEN coalesce(simulated_offset, '0') ELSE interval '0' END)
                AT TIME ZONE 'Asia/Kolkata')::date AS sim_date
        FROM lender WHERE id=%s
        """,
        (p.lender_id,),
    ).fetchone()
    if not lender:
        raise ApiError(404, "NOT_FOUND", "Lender not found.")

    fmt, rows = parse_rows(filename, raw)
    upload_date = as_of_date or lender["sim_date"]
    digest = hashlib.sha256(raw).hexdigest()
    keys, key_counts = normalize_account_keys(rows)

    batch = conn.execute(
        """
        INSERT INTO import_batch
           (lender_id, uploaded_by, source, file_name, file_sha256, format, as_of_date, state, is_synthetic)
        VALUES (%s, %s, 'FILE', %s, %s, %s, %s, 'VALIDATING', true) RETURNING id
        """,
        (p.lender_id, p.user_id, filename, digest, fmt, upload_date),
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
            result = _process_row(
                conn,
                lender_id=p.lender_id,
                batch_id=batch_id,
                row=row,
                batch_date=upload_date,
                default_language=lender["default_language"],
            )
            conn.execute("RELEASE SAVEPOINT import_row")
            counts[result] += 1
        except (ValueError, KeyError, TypeError, psycopg.Error) as exc:
            conn.execute("ROLLBACK TO SAVEPOINT import_row")
            conn.execute("RELEASE SAVEPOINT import_row")
            reason = (
                str(exc)
                if isinstance(exc, ValueError) and str(exc) in {"UNKNOWN_PORTFOLIO", "REAL_DATA_CONFLICT"}
                else "INVALID_ROW"
            )
            rejected.append({"row": index, "error": reason})

    conn.execute(
        """
        UPDATE import_batch
        SET state='COMPLETED', created_count=%s, updated_count=%s, unchanged_count=%s,
            closed_count=%s, rejected=%s
        WHERE id=%s
        """,
        (
            counts["created"],
            counts["updated"],
            counts["unchanged"],
            counts["closed"],
            json.dumps(rejected),
            batch_id,
        ),
    )
    audit.record(
        conn,
        lender_id=p.lender_id,
        actor_id=p.user_id,
        actor_role=p.role,
        action="CASE_IMPORT_COMPLETED",
        entity="import_batch",
        entity_id=batch_id,
        payload={
            **{f"{key}_count": value for key, value in counts.items()},
            "rejected_count": len(rejected),
            "is_synthetic": True,
        },
        org_unit_id=p.org_unit_id,
    )
    return {
        "id": batch_id,
        "state": "COMPLETED",
        **{f"{key}_count": value for key, value in counts.items()},
        "rejected": rejected,
    }


def get_import_batch(conn, *, batch_id: UUID, lender_id: UUID) -> dict:
    batch = conn.execute(
        """
        SELECT id, state, created_count, updated_count, unchanged_count, closed_count, rejected
        FROM import_batch WHERE id=%s AND lender_id=%s
        """,
        (batch_id, lender_id),
    ).fetchone()
    if not batch:
        raise ApiError(404, "NOT_FOUND", "No such import.")
    return batch
