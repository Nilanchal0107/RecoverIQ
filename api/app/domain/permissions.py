"""Permissions by rank (R17-BR1, R17-BR2, Permissions Matrix §2).

Each operation ID is one permission (API Contracts §1).
A permission belongs to rank numbers. It does not belong to role names.
The lender setting `role_ranks` gives each role its rank. The default is AS2.
Thus, if you swap the L1 and L2 ranks, you swap their powers. You change no code (R17-AC3).

The table below writes each cell with the default role names. This makes it easy to read.
At import, the code changes each name to its default rank number.
At run time, the code compares rank numbers only.

No rank gets the actions of a different rank. Each cell is explicit (R17-BR2).
The test `test_r17_ac1_*` compares this table with API Contracts §3, cell by cell.
"""

import uuid

from ..core.errors import ApiError

BUSINESS_ROLES = ("AGENT", "L2", "L1", "EXEC")
DEFAULT_RANKS = {"AGENT": 1, "L2": 2, "L1": 3, "EXEC": 4}  # AS2

# The setup account has no rank (R17-BR5). It can sign in and create the first Executive.
SETUP_PERMISSIONS = frozenset({"O1", "O45", "O46", "O47", "O89"})

_ALL = "AGENT L2 L1 EXEC"

# Operation ID -> roles that hold it, with the default ranks. Source: API Contracts §3 and §4.
# A role in a cell gets the permission. Scope words ("own", "own branch", "owner") are not
# permissions. The scope helper and each command check them.
# Cells that API Contracts marks with ⚠ follow Permissions Matrix §5:
#   O32: the branch's L2 only (§5 Q2).  O81, O82: the Executive manages L1 users (§5 Q1).
#   O20: the Executive approves a different person's hand-drafted weights (§5 Q1).
_MATRIX: dict[str, str] = {
    # 3.1 Session and identity
    "O1": "L2 L1 EXEC",
    "O45": _ALL,
    "O46": _ALL,
    "O47": _ALL,
    # 3.2 Cases
    "O3": "L2 L1 EXEC",
    "O4": "L2 L1 EXEC",
    "O10": "L2 L1 EXEC",
    "O5": "L2 L1",
    "O50": "L2 L1",
    "O51": "L1",
    "O9": "L2 L1",
    "O8": "L2 L1 EXEC",
    # 3.3 Contact and field work
    "O6": "L2 L1",
    "O29": "AGENT",
    "O55": "AGENT",
    "O56": "AGENT L2 L1",
    "O57": "AGENT L2 L1",
    "O58": "L2 L1 EXEC",
    "O59": "AGENT",
    "O52": "L2",
    "O53": "L2",
    "O54": "L2",
    "O69": "L2",
    "O70": "L2",
    # 3.4 Payments
    "O7": "AGENT L2 L1",
    "O66": "L2 L1 EXEC",
    "O32": "L2",
    "O67": "L2",
    "O107": "AGENT",
    # 3.5 Allocation and org tree
    "O11": "L2 L1",
    "O60": "L2 L1",
    "O61": "L2 L1",
    "O12": "L2 L1",
    "O62": "L2",
    "O64": "L2 L1",
    "O13": "L2 L1",
    "O63": "L2",
    "O65": "L1",
    "O42": "L2 L1 EXEC",
    # 3.6 Escalations and disputes
    "O14": "L2 L1",
    "O15": "L2 L1",
    "O72": "L2 L1",
    "O71": "L2 L1",
    "O16": "L2 L1",
    # 3.7 Rules, settings and templates
    "O94": "L2 L1 EXEC",
    "O17": "L1",
    "O73": "L1",
    "O21": "L1",
    "O93": "L2 L1 EXEC",
    "O18": "L1",
    "O74": "L2 L1",
    "O75": "L1",
    "O104": "L1",
    # 3.8 Scoring and learning
    "O19": "L1 EXEC",
    "O76": "L1",
    "O20": "L1 EXEC",
    "O77": "L1",
    # 3.9 Insight
    "O2": "L2 L1 EXEC",
    "O49": "L2 L1 EXEC",
    "O22": "L2 L1 EXEC",
    "O78": "L1",
    "O23": _ALL,
    "O79": _ALL,
    # 3.10 Audit
    "O24": "L2 L1 EXEC",
    "O25": "L2 L1 EXEC",
    # 3.11 Users, devices, agencies and exports
    "O80": "L1 EXEC",
    "O81": "L1 EXEC",
    "O82": "L1 EXEC",
    "O83": "L1",
    "O84": "L1",
    "O85": "L1",
    "O86": "L1",
    "O87": "L1",
    "O88": "L1",
    "O92": "L1",
    # 3.12 Import and demo
    "O26": "L2 L1",
    "O90": "L2 L1",
    "O43": "L1",
    "O44": "L1",
    "O91": "L2 L1",
    # 4 Sync (the agent app)
    "O28": "AGENT",
    "O30": "AGENT",
    "O31": "AGENT",
}

# User management: the actor's role -> the roles of the users that it can manage (Permissions Matrix §2,
# rows "Create, edit, deactivate agents and L2 managers" and "… L1 managers"; R17-BR5).
# At import, both sides change to rank numbers. Thus a rank swap moves these powers too (R17-BR1).
# "Manage" is create and deactivate. "Edit" is the change of name, email, phone or branch.
# The Executive can only create and deactivate L1 users. It cannot edit them (R17-BR2, R17-AC6;
# Decision Log 2026-12-09).
_MANAGES = {"L1": "AGENT L2", "EXEC": "L1"}
_EDITS = {"L1": "AGENT L2"}

# Operations that no user role holds: a service token, a provider signature or the public.
NON_USER_OPERATIONS = frozenset(
    {"O48", "O27", "O68", "O102", "O95", "O96", "O97", "O98", "O33", "O99", "O100", "O101", "O103", "O105", "O106", "O108"}
)


def _to_ranks(roles: str) -> frozenset[int]:
    return frozenset(DEFAULT_RANKS[role] for role in roles.split())


RANK_PERMISSIONS: dict[str, frozenset[int]] = {op: _to_ranks(r) for op, r in _MATRIX.items()}
MANAGE_RANKS: dict[int, frozenset[int]] = {DEFAULT_RANKS[a]: _to_ranks(t) for a, t in _MANAGES.items()}
EDIT_RANKS: dict[int, frozenset[int]] = {DEFAULT_RANKS[a]: _to_ranks(t) for a, t in _EDITS.items()}


def validate_role_ranks(value: object) -> dict[str, int]:
    """Make sure that a ranking gives each business role one rank from 1 to 4."""
    if not isinstance(value, dict) or set(value) != set(BUSINESS_ROLES):
        raise ValueError("role_ranks must name AGENT, L2, L1 and EXEC")
    ranks = list(value.values())
    if not all(type(r) is int for r in ranks) or sorted(ranks) != [1, 2, 3, 4]:
        raise ValueError("role_ranks must use the ranks 1, 2, 3 and 4 one time each")
    return dict(value)


def role_ranks(conn, lender_id: uuid.UUID | None) -> dict[str, int]:
    """The active `role_ranks` setting of the lender (E40), or the default ranks."""
    if lender_id is None:
        return dict(DEFAULT_RANKS)
    row = conn.execute(
        "SELECT value FROM lender_setting WHERE lender_id = %s AND key = 'role_ranks' AND active",
        (lender_id,),
    ).fetchone()
    return validate_role_ranks(row["value"]) if row else dict(DEFAULT_RANKS)


def permissions_of(role: str, rank: int | None) -> frozenset[str]:
    if role == "SETUP":
        return SETUP_PERMISSIONS
    if rank is None:
        return frozenset()
    return frozenset(op for op, ranks in RANK_PERMISSIONS.items() if rank in ranks)


def roles_managed(rank: int | None, ranks: dict[str, int], *, edit: bool) -> list[str]:
    """The roles of the users that this rank can manage (or edit), lowest rank first. W16 uses it."""
    table = EDIT_RANKS if edit else MANAGE_RANKS
    allowed = table.get(rank, frozenset()) if rank is not None else frozenset()
    return sorted((r for r in BUSINESS_ROLES if ranks[r] in allowed and ranks[r] < rank), key=ranks.get)


def check_can_manage(actor_rank: int | None, target_role: str, ranks: dict[str, int], *, edit: bool) -> None:
    """Apply R17-BR5 to one user change. Raise the API error if the change is not permitted.

    1. Nobody grants or changes a role at or above their own rank (RANK_TOO_HIGH).
    2. The matrix must give the actor's rank this power over the target's rank (FORBIDDEN).
    """
    target_rank = ranks.get(target_role)
    if actor_rank is None or target_rank is None or target_rank >= actor_rank:
        raise ApiError(403, "RANK_TOO_HIGH", "You can only manage roles ranked below your own.")
    table = EDIT_RANKS if edit else MANAGE_RANKS
    if target_rank not in table.get(actor_rank, frozenset()):
        raise ApiError(403, "FORBIDDEN", "You do not have access to this.")
