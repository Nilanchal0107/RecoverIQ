"""The one place that decides which org units a user may see (R17-BR3, Permissions Matrix §4 'Query')."""
from .security import Principal


def visible_org_units(conn, p: Principal) -> list[dict]:
    """Lender filter always; EXEC: whole lender; L1 (region): the region and its branches; L2 (branch): that branch and its region as the tree root."""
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
