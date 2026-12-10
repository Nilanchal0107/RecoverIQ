"""Personal data: store it encrypted, and show each field as the reader's role allows (R16-BR1, R16-BR3).

Every response that holds borrower fields uses `borrower_view`. No route builds its own masking
(Permissions Matrix §4, "Response").

The masking table is Permissions Matrix §3. It is written here with the default role names, so it is
easy to read. At import, each name changes to its default rank number. At run time, the code reads the
rank of the reader, as the permission check does (R17-BR1).
"""

from uuid import UUID

from ..core import crypto
from ..core.masking import mask_email, mask_loan_account_no, mask_name, mask_phone
from .permissions import DEFAULT_RANKS

# How each role sees each borrower field (Permissions Matrix §3):
# FULL: the plain value. MASKED: the mask format. HIDDEN: not sent (null).
# INITIALS: the first letter of each word. PINCODE: the pin code instead of the address.
FULL, MASKED, HIDDEN, INITIALS, PINCODE = "FULL", "MASKED", "HIDDEN", "INITIALS", "PINCODE"
_POLICY = {
    "name": {"AGENT": FULL, "L2": FULL, "L1": FULL, "EXEC": INITIALS},
    "phone": {"AGENT": HIDDEN, "L2": MASKED, "L1": MASKED, "EXEC": MASKED},  # agents call through the bridge
    "email": {"AGENT": MASKED, "L2": MASKED, "L1": MASKED, "EXEC": MASKED},
    "address": {"AGENT": FULL, "L2": FULL, "L1": FULL, "EXEC": PINCODE},
    "loan_account_no": {"AGENT": MASKED, "L2": MASKED, "L1": MASKED, "EXEC": MASKED},
    "agent_phone": {"AGENT": FULL, "L2": FULL, "L1": FULL, "EXEC": HIDDEN},  # agents see only their own
}
POLICY: dict[str, dict[int, str]] = {
    field: {DEFAULT_RANKS[role]: how for role, how in roles.items()} for field, roles in _POLICY.items()
}

# The fields that O9 can unmask, and the column of each (API Contracts O9).
UNMASKABLE = {"PHONE": "phone", "EMAIL": "email", "LOAN_ACCOUNT_NO": "loan_account_no"}


def how(field: str, rank: int | None) -> str:
    """How a reader of this rank sees the field. A reader with no rank (the setup account) sees nothing."""
    return POLICY[field].get(rank, HIDDEN) if rank is not None else HIDDEN


def plain(row: dict, column: str, lender_id) -> str | None:
    """Decrypt one encrypted column from a borrower or loan_account row."""
    if row.get(f"{column}_enc") is None:
        return None
    return crypto.decrypt(row[f"{column}_enc"], row[f"{column}_key_id"], lender_id=lender_id, column=column)


def borrower_view(borrower: dict, loan: dict | None, rank: int | None) -> dict:
    """The borrower block of a response, masked for the reader's rank (R16-BR1).

    A field that the reader sees masked is never decrypted, except where the mask needs the plain value
    (phone and email). The loan account number uses the plain last 4.
    """
    lender_id = borrower["lender_id"]
    view: dict = {
        "id": borrower["id"],
        "pincode": borrower["pincode"],
        "city": borrower["city"],
        "state": borrower["state"],
        "preferred_language": borrower["preferred_language"],
    }

    rule = how("name", rank)
    view["name"] = borrower["name"] if rule == FULL else mask_name(borrower["name"]) if rule == INITIALS else None

    for field, mask in (("phone", mask_phone), ("email", mask_email)):
        rule = how(field, rank)
        if rule == HIDDEN:
            view[field] = None
        else:
            value = plain(borrower, field, lender_id)
            view[field] = value if rule == FULL else mask(value)

    rule = how("address", rank)
    view["address"] = (
        plain(borrower, "address", lender_id)
        if rule == FULL
        else borrower["pincode"]
        if rule == PINCODE
        else None
    )

    if loan is not None:
        rule = how("loan_account_no", rank)
        view["loan_account_no"] = (
            plain(loan, "loan_account_no", lender_id)
            if rule == FULL
            else mask_loan_account_no(loan["loan_account_last4"])
            if rule == MASKED
            else None
        )
    return view


def unmask(borrower: dict, loan: dict, field: str) -> str | None:
    """The plain value of one O9 field. The caller checks the permission and scope, and audits it."""
    column = UNMASKABLE[field]
    return plain(loan if column == "loan_account_no" else borrower, column, borrower["lender_id"])


def _enc(value: str | None, lender_id, column: str) -> tuple[bytes | None, str | None]:
    return crypto.encrypt(value, lender_id=lender_id, column=column) if value else (None, None)


def insert_borrower(
    conn,
    *,
    lender_id: UUID,
    name: str,
    phone: str,
    pincode: str,
    state: str,
    preferred_language: str,
    is_synthetic: bool,
    email: str | None = None,
    address: str | None = None,
    city: str | None = None,
) -> dict:
    """Insert one borrower with encrypted fields (R16-BR3). The case import (TK-05) uses it."""
    phone = crypto.normalise_phone(phone)
    phone_enc, phone_key = _enc(phone, lender_id, "phone")
    email_enc, email_key = _enc(email.strip().lower() if email else None, lender_id, "email")
    address_enc, address_key = _enc(address.strip() if address else None, lender_id, "address")
    return conn.execute(
        """
        INSERT INTO borrower (
            lender_id, name, phone_enc, phone_key_id, phone_bidx, email_enc, email_key_id,
            address_enc, address_key_id, pincode, city, state, preferred_language, is_synthetic
        )
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s) RETURNING *
        """,
        (
            lender_id,
            name,
            phone_enc,
            phone_key,
            crypto.blind_index(phone, lender_id=lender_id, kind="phone"),
            email_enc,
            email_key,
            address_enc,
            address_key,
            pincode,
            city,
            state,
            preferred_language,
            is_synthetic,
        ),
    ).fetchone()


def insert_loan_account(
    conn,
    *,
    lender_id: UUID,
    portfolio_id: UUID,
    borrower_id: UUID,
    loan_account_no: str,
    **amounts,
) -> dict:
    """Insert one loan account with the encrypted number, its blind index and its plain last 4 (E7)."""
    number = crypto.normalise_loan_account_no(loan_account_no)
    enc, key_id = crypto.encrypt(number, lender_id=lender_id, column="loan_account_no")
    columns = [
        "lender_id",
        "portfolio_id",
        "borrower_id",
        "loan_account_no_enc",
        "loan_account_no_key_id",
        "loan_account_no_bidx",
        "loan_account_last4",
        *amounts,
    ]
    values = [
        lender_id,
        portfolio_id,
        borrower_id,
        enc,
        key_id,
        crypto.blind_index(number, lender_id=lender_id, kind="loan_account_no"),
        number[-4:],
        *amounts.values(),
    ]
    return conn.execute(
        f"INSERT INTO loan_account ({', '.join(columns)}) VALUES ({', '.join(['%s'] * len(columns))}) RETURNING *",
        values,
    ).fetchone()


def find_borrower_by_phone(conn, lender_id: UUID, phone: str) -> dict | None:
    """Find a borrower by phone through the blind index, without the plain value in the database."""
    bidx = crypto.blind_index(crypto.normalise_phone(phone), lender_id=lender_id, kind="phone")
    return conn.execute(
        "SELECT * FROM borrower WHERE lender_id = %s AND phone_bidx = %s",
        (lender_id, bidx),
    ).fetchone()


def find_loan_account(conn, lender_id: UUID, loan_account_no: str) -> dict | None:
    bidx = crypto.blind_index(
        crypto.normalise_loan_account_no(loan_account_no),
        lender_id=lender_id,
        kind="loan_account_no",
    )
    return conn.execute(
        "SELECT * FROM loan_account WHERE lender_id = %s AND loan_account_no_bidx = %s",
        (lender_id, bidx),
    ).fetchone()
