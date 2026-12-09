"""Read the role × operation matrix from the locked note API Contracts §3 and §4 (R17-AC1).

The test compares this matrix with app/permissions.py, cell by cell. If the note changes, the test fails
until the code agrees with the note again.
"""
import re
from pathlib import Path

DOC = Path(__file__).resolve().parents[2] / "docs/technical-docs/05-api-and-integrations/API Contracts.md"
ROLES = ("AGENT", "L2", "L1", "EXEC", "SETUP")
CODES = {"A": "AGENT", "L2": "L2", "L1": "L1", "E": "EXEC", "S": "SETUP"}

# Cells marked ⚠ in API Contracts. Permissions Matrix §5 settles them.
SETTLED = {
    "O32": {"L2"},  # §5 Q2: only the L2 of the branch confirms a deposit
    "O20": {"L1", "EXEC"},  # §5 Q1: the Executive approves another person's hand-drafted weights
    "O81": {"L1", "EXEC"},  # §5 Q1: the Executive manages L1 users
}
# §4 has the sync operations as headings, not as table rows. Only the agent app uses them
# (Permissions Matrix §2, "Pull own worklist" and "Check in a visit …").
SYNC = ("O28", "O30", "O31")


def _cells(line: str) -> list[str]:
    return [c.strip() for c in re.split(r"(?<!\\)\|", line)[1:-1]]


def read() -> dict[str, tuple[str, str]]:
    """Operation ID -> (HTTP method, roles text)."""
    text = DOC.read_text(encoding="utf-8")
    rows: dict[str, tuple[str, str]] = {}
    for line in text.splitlines():
        if re.match(r"\| `O\d+` \|", line):
            op, path, roles = _cells(line)[:3]
            rows[op.strip("`")] = (path.strip("`").split()[0], roles)
    for op in SYNC:
        method = re.search(rf"^### `{op}` `(\w+) ", text, re.MULTILINE).group(1)
        rows[op] = (method, "A")
    return rows


def roles_of(op: str, rows: dict[str, tuple[str, str]]) -> set[str]:
    """The roles that hold the operation, from the words of its Roles cell."""
    if op in SETTLED:
        return SETTLED[op]
    text = rows[op][1]
    if text == "all":
        return set(ROLES)
    same_as = re.match(r"as `(O\d+)`", text)
    if same_as:
        return roles_of(same_as.group(1), rows)
    if text.startswith("owner"):
        return {"L2", "L1"}  # an escalation or dispute owner is an L2 or an L1 (E20, E21 `level`)
    words = re.sub(r"\([^)]*\)", " ", text)  # "(own branch)", "(view)" and similar limit the scope only
    words = re.sub(r"\bnot\s+(L1|L2|A|E|S)\b", " ", words)
    return {CODES[w] for w in re.findall(r"(?<!\w)(A|L2|L1|E|S)(?!\w)", words)}
