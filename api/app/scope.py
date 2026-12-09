"""The one place that decides which org units a user may see (R17-BR3, Permissions Matrix §4 "Query")."""
from .security import Principal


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
