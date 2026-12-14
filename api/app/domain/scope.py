"""The one place that decides which org units, cases, and audit events a user may see (R17-BR3, R17-BR4)."""

from uuid import UUID

from ..core.errors import ApiError
from .auth import Principal


def visible_org_units(conn, p: Principal) -> list[dict]:
    """The lender filter applies always. No org unit (EXEC): the whole lender. A region (L1): the region
    and its branches. A branch (L2): that branch, and its region as the root of the tree."""
    return conn.execute(
        """
        SELECT u.* FROM org_unit u
        WHERE u.lender_id = %(lender)s AND (
          %(unit)s::uuid IS NULL
          OR u.id = %(unit)s OR u.parent_id = %(unit)s
          OR u.id = (SELECT parent_id FROM org_unit WHERE id = %(unit)s)
        )
        ORDER BY u.kind DESC, u.name
        """,
        {"lender": p.lender_id, "unit": p.org_unit_id},
    ).fetchall()


def managed_unit_ids(conn, p: Principal) -> set:
    """The org units whose users and events the user may see: their unit and the units below it.
    The region above an L2's branch is not included: that is only the root of the tree in O42."""
    return {
        r["id"]
        for r in conn.execute(
            """
            SELECT id FROM org_unit
            WHERE lender_id = %(lender)s AND (%(unit)s::uuid IS NULL OR id = %(unit)s OR parent_id = %(unit)s)
            """,
            {"lender": p.lender_id, "unit": p.org_unit_id},
        )
    }


def case_in_scope(conn, p: Principal, branch_id) -> bool:
    """May this user see a case of this branch (R17-BR3)? The caller has checked the lender.

    No org unit (the Executive): every case of the lender. A region (L1): the cases of its branches,
    and every case with no branch, because the "Unmapped pin code" list belongs to the L1 managers
    (R4-BR2; Permissions Matrix §4; Decision Log 2026-12-09). A branch (L2): the cases of that branch only.
    """
    if p.org_unit_id is None:
        return True
    if branch_id is None:
        unit = conn.execute("SELECT kind FROM org_unit WHERE id = %s", (p.org_unit_id,)).fetchone()
        return unit is not None and unit["kind"] == "REGION"
    return branch_id in managed_unit_ids(conn, p)


def case_scope_sql(conn, p: Principal) -> tuple[str, dict]:
    """SQL predicate for `collection_case c`, the same rule as `case_in_scope` (R17-BR3, R04-BR2)."""
    if p.org_unit_id is None:
        return "TRUE", {}
    kind = conn.execute("SELECT kind FROM org_unit WHERE id = %s", (p.org_unit_id,)).fetchone()["kind"]
    if kind == "REGION":
        units = list(managed_unit_ids(conn, p))
        return "(c.branch_id = ANY(%(scope_units)s) OR c.branch_id IS NULL)", {"scope_units": units}
    return "c.branch_id = %(scope_branch)s", {"scope_branch": p.org_unit_id}


def audit_scope_sql(conn, p: Principal) -> tuple[str, dict]:
    """SQL predicate and bind parameters for `audit_event e` visibility (R17-BR4; Decision Log 2026-12-09)."""
    if p.org_unit_id is None:
        return "TRUE", {}
    kind = conn.execute("SELECT kind FROM org_unit WHERE id = %s", (p.org_unit_id,)).fetchone()["kind"]
    if kind == "REGION":
        return "(e.region_id = %(unit)s OR (e.region_id IS NULL AND e.branch_id IS NULL))", {"unit": p.org_unit_id}
    return "e.branch_id = %(unit)s", {"unit": p.org_unit_id}


def load_scoped_case(conn, p: Principal, case_id: UUID, *, for_update: bool = False) -> dict:
    """Load one case and check lender and org-unit scope (`O4`, `O5`, `O10`, `O50`; R17-BR3)."""
    suffix = " FOR UPDATE" if for_update else ""
    case = conn.execute(f"SELECT * FROM collection_case WHERE id = %s{suffix}", (case_id,)).fetchone()
    if case is None:
        raise ApiError(404, "NOT_FOUND", "No such case.")
    if case["lender_id"] != p.lender_id or not case_in_scope(conn, p, case["branch_id"]):
        raise ApiError(403, "FORBIDDEN", "You do not have access to this case.")
    return case
