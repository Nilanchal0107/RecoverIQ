"""Case intake persistence and batch orchestration (O26, O90; R01-BR1 to R01-BR9)."""

import hashlib
import json
from datetime import date
from uuid import UUID, uuid4

import psycopg

from ..core import crypto
from ..core.errors import ApiError
from . import audit, case_state, classification, outbox, pii, scoring
from .auth import Principal
from .imports_parser import normalize_account_keys, parse_rows, validate_row



def in_holdout(case_id: UUID) -> bool:
    """R14-BR3: `hash(case_id) mod 100 < 5`, fixed at creation and permanent."""
    return int.from_bytes(hashlib.sha256(case_id.bytes).digest()[:4], "big") % 100 < 5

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
            WHERE id=%s AND lender_id=%s
            """,
            [*borrower_update, lender_id],
        )
        # A new address ends the stop that a bounce of the old address made (R08-BR1).
        conn.execute("UPDATE borrower SET email_bounced_at = NULL WHERE id = %s AND email_enc IS DISTINCT FROM %s",
                     (borrower["id"], borrower["email_enc"]))
        if borrower["pincode"] != data["pincode"]:  # the borrower moved: their cases follow the new pin code (R04-BR2)
            branch = _branch_of_pincode(conn, lender_id, borrower["id"])
            conn.execute(
                "UPDATE collection_case SET branch_id = %s, version = version + 1"
                " WHERE borrower_id = %s AND lender_id = %s AND branch_id IS DISTINCT FROM %s",
                (branch, borrower["id"], lender_id, branch),
            )
    return borrower, borrower_update is not None


def _branch_of_pincode(conn, lender_id: UUID, borrower_id: UUID) -> UUID | None:
    """The branch that owns the borrower's pin code, or None: the case is then "Unmapped pin code" (R04-BR2)."""
    row = conn.execute(
        """
        SELECT bp.branch_id FROM borrower b
        JOIN branch_pincode bp ON bp.lender_id = b.lender_id AND bp.pincode = b.pincode
        WHERE b.id = %s AND b.lender_id = %s
        """,
        (borrower_id, lender_id),
    ).fetchone()
    return row["branch_id"] if row else None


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
    missed_emis: int | None,
) -> str:
    now = classification.effective_now(conn, lender_id)
    rule = classification.ensure_default_rule(conn, lender_id=lender_id, portfolio_id=portfolio_id)
    dpd = classification.calculate_dpd(due_date, as_of_date, amount)
    asset_tag = classification.bucket_for_dpd(dpd, overdue_amount=amount)
    default_flag = classification.evaluate_default_flag(
        rule["params"], dpd=dpd, missed_emis=missed_emis, overdue_amount=amount,
    )
    case_id = uuid4()
    holdout = in_holdout(case_id)
    cured_at_intake = amount <= 0
    conn.execute(
        """
        INSERT INTO collection_case
           (id, lender_id, loan_account_id, borrower_id, portfolio_id, branch_id, status, close_reason,
            dpd, asset_tag, default_flag, default_rule_version_id, track, track_since, overdue_amount,
            pending_amount, holdout, opened_at, closed_at, is_synthetic)
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, 'UNROUTED', %s, %s, 0, %s, %s, %s, true)
        """,
        (
            case_id,
            lender_id,
            loan_account_id,
            borrower_id,
            portfolio_id,
            _branch_of_pincode(conn, lender_id, borrower_id),
            "CLOSED" if cured_at_intake else "OPEN",
            "CURED_PER_LENDER_FILE" if cured_at_intake else None,
            dpd,
            asset_tag,
            False if cured_at_intake else default_flag,
            rule["id"],
            now,
            0 if cured_at_intake else amount,
            holdout,
            now,
            now if cured_at_intake else None,
        ),
    )
    outbox.emit(
        conn,
        lender_id=lender_id,
        event_type="case.created",
        entity="collection_case",
        entity_id=case_id,
        case_id=case_id,
        case_version=1,
        payload={"bucket": asset_tag, "dpd": dpd},
    )
    if cured_at_intake:
        return "closed"
    scoring.score_case(conn, lender_id=lender_id, case_id=case_id, trigger="INTAKE")
    return "created"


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
        return _insert_case(
            conn,
            lender_id=lender_id,
            loan_account_id=loan["id"],
            borrower_id=borrower["id"],
            portfolio_id=portfolio["id"],
            due_date=data["due_date"],
            as_of_date=data["as_of_date"],
            amount=amount,
            missed_emis=data["missed_emis"],
        )

    # Lock the case row before checking post-cutoff payments, cures, or status transitions (R21-BR9, R21-BR10).
    case = conn.execute(
        "SELECT * FROM collection_case WHERE loan_account_id = %s AND lender_id = %s FOR UPDATE",
        (account["id"], lender_id),
    ).fetchone()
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
        WHERE id=%s AND lender_id=%s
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
            lender_id,
        ),
    )
    if case is not None:
        return _sync_existing_case(
            conn,
            lender_id=lender_id,
            case=case,
            borrower_id=borrower["id"],
            portfolio_id=portfolio["id"],
            amount=amount,
            data=data,
        )
    return _insert_case(
        conn,
        lender_id=lender_id,
        loan_account_id=account["id"],
        borrower_id=borrower["id"],
        portfolio_id=portfolio["id"],
        due_date=data["due_date"],
        as_of_date=data["as_of_date"],
        amount=amount,
        missed_emis=data["missed_emis"],
    )


def _sync_existing_case(
    conn,
    *,
    lender_id: UUID,
    case: dict,
    borrower_id: UUID,
    portfolio_id: UUID,
    amount: int,
    data: dict,
) -> str:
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
            scoring.score_case(conn, lender_id=lender_id, case_id=case["id"], trigger="INTAKE")
        else:
            conn.execute(
                """
                UPDATE collection_case
                SET borrower_id=%s, portfolio_id=%s, overdue_amount=0, dpd=0, asset_tag='STANDARD',
                    default_flag=false, is_synthetic=true, version=version+1
                WHERE id=%s AND lender_id=%s AND version=%s
                """,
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
                """
                UPDATE collection_case
                SET borrower_id=%s, portfolio_id=%s, dpd=0, asset_tag=%s, default_flag=false,
                    default_rule_version_id=%s, overdue_amount=0, is_synthetic=true, version=version+1
                WHERE id=%s AND lender_id=%s AND version=%s
                RETURNING version
                """,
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
            scoring.score_case(conn, lender_id=lender_id, case_id=case["id"], trigger="INTAKE")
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
        scoring.score_case(conn, lender_id=lender_id, case_id=case["id"], trigger="PAYMENT_CONFIRMED")
        return "updated"

    flag_changed = default_flag != case["default_flag"]
    target_rule_id = rule["id"] if (flag_changed or case["default_rule_version_id"] is None) else case["default_rule_version_id"]
    updated_case = conn.execute(
        """
        UPDATE collection_case
        SET borrower_id=%s, portfolio_id=%s, dpd=%s, asset_tag=%s, default_flag=%s,
            default_rule_version_id=%s, overdue_amount=%s, is_synthetic=true, version=version+1
        WHERE id=%s AND lender_id=%s AND version=%s
        RETURNING version
        """,
        (borrower_id, portfolio_id, dpd, asset_tag, default_flag, target_rule_id, effective_amount, case["id"], lender_id, case["version"]),
    ).fetchone()
    classification.record_default_flag_change(
        conn, lender_id=lender_id, case=case, new_flag=default_flag, rule=rule, new_version=updated_case["version"],
    )
    scoring.score_case(conn, lender_id=lender_id, case_id=case["id"], trigger="INTAKE")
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
    lender = conn.execute("SELECT default_language FROM lender WHERE id=%s", (p.lender_id,)).fetchone()
    if not lender:
        raise ApiError(404, "NOT_FOUND", "Lender not found.")

    fmt, rows = parse_rows(filename, raw)
    upload_date = as_of_date or classification.effective_today(conn, p.lender_id)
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
        WHERE id=%s AND lender_id=%s
        """,
        (
            counts["created"],
            counts["updated"],
            counts["unchanged"],
            counts["closed"],
            json.dumps(rejected),
            batch_id,
            p.lender_id,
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
