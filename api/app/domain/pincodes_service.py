"""Branch pin codes: the CSV load that replaces a branch's list (O65; R04-BR2, E30)."""

import csv
import io
from uuid import UUID

from ..core.errors import ApiError, field_error
from . import audit
from .auth import Principal
from .imports_parser import MAX_BYTES
from .scope import managed_unit_ids


def _parse(raw: bytes) -> tuple[dict[str, int], list[dict]]:
    """Return the valid pin codes (once each) with their row numbers, and the rejected rows. Row 1 is the header."""
    if len(raw) > MAX_BYTES:
        raise ApiError(413, "TOO_LARGE", "The file exceeds 10 MB.")
    try:
        text = raw.decode("utf-8-sig")
    except UnicodeDecodeError:
        raise field_error("file", "INVALID", "The file must use UTF-8 encoding.") from None
    reader = csv.DictReader(io.StringIO(text))
    if "pincode" not in (reader.fieldnames or []):
        raise ApiError(
            400, "MISSING_HEADER", "The file needs a pincode column.",
            errors=[{"field": "pincode", "code": "MISSING_HEADER", "message": "Required column is missing."}],
        )
    codes: dict[str, int] = {}
    rejected: list[dict] = []
    for row_no, row in enumerate(reader, start=2):
        code = (row.get("pincode") or "").strip()
        if not code:
            continue
        if not (len(code) == 6 and code.isascii() and code.isdigit()):
            rejected.append({"row": row_no, "error": "INVALID_PINCODE"})
        elif code in codes:
            rejected.append({"row": row_no, "error": "DUPLICATE_PINCODE_IN_FILE"})
        else:
            codes[code] = row_no
    return codes, rejected


def replace_branch_pincodes(conn, p: Principal, *, branch_id: UUID, raw: bytes) -> dict:
    """Make the file the branch's whole list, then re-map the cases of every pin code that moved (O65)."""
    branch = conn.execute(
        "SELECT id, kind FROM org_unit WHERE id = %s AND lender_id = %s", (branch_id, p.lender_id)
    ).fetchone()
    if branch is None:
        raise ApiError(404, "NOT_FOUND", "No such branch.")
    if branch["kind"] != "BRANCH" or branch_id not in managed_unit_ids(conn, p):
        raise ApiError(403, "FORBIDDEN", "You do not have access to this branch.")
    codes, rejected = _parse(raw)

    # A pin code that another branch owns is not taken over silently: the row is rejected (E30 UNIQUE).
    owned = {
        r["pincode"]: r["branch_id"]
        for r in conn.execute(
            "SELECT pincode, branch_id FROM branch_pincode WHERE lender_id = %s AND pincode = ANY(%s)",
            (p.lender_id, list(codes)),
        )
    }
    taken = {c for c in codes if owned.get(c, branch_id) != branch_id}
    rejected += [{"row": codes[c], "error": "OWNED_BY_OTHER_BRANCH"} for c in taken]
    wanted = set(codes) - taken

    current = {
        r["pincode"]
        for r in conn.execute(
            "SELECT pincode FROM branch_pincode WHERE lender_id = %s AND branch_id = %s", (p.lender_id, branch_id)
        )
    }
    removed, added = sorted(current - wanted), sorted(wanted - current)
    conn.execute(
        "DELETE FROM branch_pincode WHERE lender_id = %s AND branch_id = %s AND pincode = ANY(%s)",
        (p.lender_id, branch_id, removed),
    )
    conn.execute(
        "INSERT INTO branch_pincode (lender_id, branch_id, pincode) SELECT %s, %s, unnest(%s::text[])",
        (p.lender_id, branch_id, added),
    )
    # Open and closed cases alike follow their borrower's pin code (R04-BR2); a changed owner bumps `version` (R21-BR8).
    conn.execute(
        """
        UPDATE collection_case c
        SET branch_id = (SELECT bp.branch_id FROM branch_pincode bp
                         WHERE bp.lender_id = c.lender_id AND bp.pincode = b.pincode),
            version = c.version + 1
        FROM borrower b
        WHERE b.id = c.borrower_id AND c.lender_id = %(lender)s AND b.pincode = ANY(%(moved)s)
          AND c.branch_id IS DISTINCT FROM (SELECT bp.branch_id FROM branch_pincode bp
                                            WHERE bp.lender_id = c.lender_id AND bp.pincode = b.pincode)
        """,
        {"lender": p.lender_id, "moved": added + removed},
    )
    audit.record(
        conn,
        lender_id=p.lender_id,
        actor_id=p.user_id,
        actor_role=p.role,
        action="BRANCH_PINCODES_REPLACED",
        entity="branch_pincode",
        entity_id=branch_id,
        rule_ids=["R04-BR2"],
        payload={"branch_id": branch_id, "added": len(added), "removed": len(removed), "rejected": len(rejected)},
        org_unit_id=branch_id,
    )
    return {"added": len(added), "removed": len(removed), "rejected": rejected}
