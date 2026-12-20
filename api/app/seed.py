"""Synthetic demo lender: regions, branches and one Executive, L1 and L2 users.
Run: SEED_PASSWORD=... python -m app.seed [slug]. It logs in as MIGRATION_DATABASE_URL.
Load test (R22-AC1): SEED_PASSWORD=... python -m app.seed --load, on a database with the pin-code directory."""
import csv
import json
import os
import random
import sys
import uuid
from collections import defaultdict
from datetime import date, datetime, time, timedelta
from pathlib import Path

from .core import config
from .core.db import connect
from .core.errors import ApiError
from .core.security import hasher
from .domain import (
    agencies_service,
    allocation_service,
    audit,
    case_state,
    cash_service,
    classification,
    demo_service,
    disputes_service,
    messages_service,
    payments_service,
    pii,
    pincodes_service,
    promises_service,
    sync_service,
    telephony_service,
)
from .domain.auth import principal_of
from .domain.classification import IST, ensure_default_rule
from .domain.imports_service import run_import_batch
from .domain.messages_service import ensure_templates
from .domain.rules_service import ensure_portfolio_rules
from .domain.scoring import compute_v1_score, ensure_scorecard_model
from .domain.seed_generator import build_rows, csv_bytes, scripted_row
from .migrate import run

REGIONS = {"North": ["Alpha", "Bravo"], "South": ["Charlie", "Delta"]}


def seed_lender(conn, slug: str, password: str, *, with_exec: bool = True) -> dict:
    """Create one synthetic lender (R01-BR9: everything labelled synthetic). Return ids and emails by key.

    With `with_exec=False`, the lender gets a setup account and no Executive. The setup account then
    creates the first Executive (O89, R17-BR5)."""
    h = hasher.hash(password)
    lender = conn.execute(
        """INSERT INTO lender (name, type, gro_name, gro_phone, gro_email, gro_address, is_synthetic, demo_mode)
           VALUES (%s, 'NBFC', 'Synthetic GRO', '+910000000000', %s, 'Synthetic address', true, true) RETURNING id""",
        (f"{LENDER_BRAND if LENDER_BRAND and not slug.endswith('-empty') else slug.title() + ' NBFC'} (synthetic)", f"gro@{slug}.example"),
    ).fetchone()["id"]
    out = {"lender": lender, "regions": {}, "branches": {}, "users": {}}
    ensure_templates(conn, lender_id=lender)

    # The import template requires a portfolio_code. These are the two configured demo portfolios
    # in Seed Data Spec §2; importing remains configuration-driven (R01-BR3, R22-BR1).
    for code, name, product in (("PL", "Personal Loan", "PL"), ("MFI", "Microfinance", "MFI")):
        portfolio = conn.execute(
            "INSERT INTO portfolio (lender_id, code, name, product) VALUES (%s, %s, %s, %s) RETURNING id",
            (lender, code, name, product),
        ).fetchone()
        ensure_default_rule(conn, lender_id=lender, portfolio_id=portfolio["id"])
        ensure_scorecard_model(conn, lender_id=lender, portfolio_id=portfolio["id"])
        ensure_portfolio_rules(conn, lender_id=lender, portfolio_id=portfolio["id"])

    def user(key, role, unit=None):
        email = f"{key}@{slug}.example"
        out["users"][key] = (
            conn.execute(
                "INSERT INTO app_user (lender_id, role, org_unit_id, name, email, password_hash) VALUES (%s,%s,%s,%s,%s,%s) RETURNING id",
                (lender, role, unit, f"{NAMES.get(key, key)} (synthetic)", email, h),
            ).fetchone()["id"],
            email,
        )

    user("exec", "EXEC") if with_exec else user("setup", "SETUP")
    for region, branches in REGIONS.items():
        rid = conn.execute(
            "INSERT INTO org_unit (lender_id, kind, name) VALUES (%s, 'REGION', %s) RETURNING id", (lender, UNIT_NAMES.get(region, region))
        ).fetchone()["id"]
        out["regions"][region] = rid
        user(f"l1.{region.lower()}", "L1", rid)
        for b in branches:
            bid = conn.execute(
                "INSERT INTO org_unit (lender_id, kind, parent_id, name) VALUES (%s, 'BRANCH', %s, %s) RETURNING id",
                (lender, rid, UNIT_NAMES.get(b, f"{region} {b}")),
            ).fetchone()["id"]
            out["branches"][b] = bid
            user(f"l2.{b.lower()}", "L2", bid)
    return out


SEED = 20261221  # the fixed seed (Spec §5 Repeatability)
# Agents of Spec §2: (key, branch, cert, skills). cert: "valid", "none" (outside grace) or "grace" (CR-04).
AGENTS = (
    ("AG-01", "Alpha", "valid", "ALL"), ("AG-02", "Alpha", "valid", "ALL"), ("AG-03", "Alpha", "valid", "ALL"),
    ("AG-04", "Bravo", "valid", "ALL"), ("AG-05", "Bravo", "valid", "ALL"), ("AG-06", "Bravo", "valid", "ALL"),
    ("AG-07", "Charlie", "valid", "ALL"), ("AG-08", "Charlie", "none", "ALL"), ("AG-09", "Delta", "grace", "ALL"),
    ("AG-10", "Delta", "valid", "SMA_0"),
    ("AG-11", "Charlie", "valid", "ALL"),  # reserved for judges: registers the APK with an OTP from W18 (OQ-23, R17-BR6)
)
ALL_SKILLS = ["STANDARD", "SMA_0", "SMA_1", "SMA_2", "NPA"]
# Branch → (state, region). Each branch owns one real district of the directory (R04-BR2).
BRANCH_STATE = {"Alpha": "Maharashtra", "Bravo": "Maharashtra", "Charlie": "Uttar Pradesh", "Delta": "Tamil Nadu"}
REGION_OF = {b: r for r, bs in REGIONS.items() for b in bs}
# Agents the demo history gives cases to: (agent, open cases, of which paid this month). AG-08 has no cert, AG-10 is unranked.
DEMO_PLAN = {
    "Alpha": [("AG-01", 6, 4), ("AG-02", 6, 3), ("AG-03", 5, 2)],
    "Bravo": [("AG-04", 6, 4), ("AG-05", 5, 3), ("AG-06", 5, 1)],
    "Charlie": [("AG-07", 6, 3), ("AG-11", 4, 0)],  # AG-11 (judges): a worklist, but < 5 cases, so not ranked
    "Delta": [("AG-09", 5, 2), ("AG-10", 3, 1)],
}
# Display names and areas; all empty in the default (test) profile, filled by `--mumbai` (Decision: judges' demo profile).
NAMES: dict[str, str] = {}  # user key or agent key -> person's name
UNIT_NAMES: dict[str, str] = {}  # region or branch key -> org unit name
SCRIPT_NAMES: dict[str, str] = {}  # scripted case id (SC-03) -> borrower name
BRANCH_AREA: dict[str, tuple[str, list[tuple[str, str]]]] = {}  # branch -> (city, [(first, last) pin code])
LENDER_BRAND: str | None = None
AGENCY_NAMES = ("Synthetic Recovery Agency One", "Synthetic Recovery Agency Two")

# The judges' demo: 1 Executive, 2 L1, 5 L2, 20 agents, all near Mumbai. Keys stay as in the Spec, so the scripted cases
# still point at the same branches (Alpha = Thane, Bravo = MFI, Delta = SC-10). Every name is synthetic (R01-BR9).
MUMBAI = dict(
    REGIONS={"North": ["Alpha", "Bravo"], "South": ["Charlie", "Delta", "Echo"]},
    BRANCH_STATE={b: "Maharashtra" for b in ("Alpha", "Bravo", "Charlie", "Delta", "Echo")},
    AGENTS=(
        ("AG-01", "Alpha", "valid", "ALL"), ("AG-02", "Alpha", "valid", "ALL"), ("AG-03", "Alpha", "valid", "ALL"),
        ("AG-12", "Alpha", "valid", "ALL"),
        ("AG-04", "Bravo", "valid", "ALL"), ("AG-05", "Bravo", "valid", "ALL"), ("AG-06", "Bravo", "valid", "ALL"),
        ("AG-13", "Bravo", "valid", "ALL"),
        ("AG-07", "Charlie", "valid", "ALL"), ("AG-08", "Charlie", "none", "ALL"), ("AG-11", "Charlie", "valid", "ALL"),
        ("AG-14", "Charlie", "valid", "ALL"),
        ("AG-09", "Delta", "grace", "ALL"), ("AG-10", "Delta", "valid", "SMA_0"), ("AG-15", "Delta", "valid", "ALL"),
        ("AG-16", "Delta", "valid", "ALL"),
        ("AG-17", "Echo", "valid", "ALL"), ("AG-18", "Echo", "valid", "ALL"), ("AG-19", "Echo", "valid", "ALL"),
        ("AG-20", "Echo", "valid", "ALL"),
    ),
    DEMO_PLAN={
        "Alpha": [("AG-01", 6, 4), ("AG-02", 6, 3), ("AG-03", 5, 2), ("AG-12", 4, 1)],
        "Bravo": [("AG-04", 6, 4), ("AG-05", 5, 3), ("AG-06", 5, 1), ("AG-13", 4, 2)],
        "Charlie": [("AG-07", 6, 3), ("AG-11", 4, 0), ("AG-14", 5, 2)],
        "Delta": [("AG-09", 5, 2), ("AG-10", 3, 1), ("AG-15", 5, 2), ("AG-16", 4, 1)],
        "Echo": [("AG-17", 6, 3), ("AG-18", 5, 2), ("AG-19", 5, 3), ("AG-20", 4, 1)],
    },
    BRANCH_AREA={  # pin-code ranges of real Mumbai-region postal areas; the rows come from the directory (R04-BR2)
        "Alpha": ("Thane", [("400601", "400613"), ("400615", "400615"), ("421001", "421506")]),
        "Bravo": ("Navi Mumbai", [("400614", "400614"), ("400701", "400710"), ("410206", "410210")]),
        "Charlie": ("Mumbai", [("400070", "400089")]),
        "Delta": ("Mumbai", [("400049", "400069"), ("400090", "400104")]),
        "Echo": ("Mumbai", [("400001", "400039")]),
    },
    UNIT_NAMES={"North": "Thane & Navi Mumbai", "South": "Mumbai City & Suburbs", "Alpha": "Thane-Kalyan",
                "Bravo": "Navi Mumbai-Panvel", "Charlie": "Mumbai Eastern Suburbs", "Delta": "Mumbai Western Suburbs",
                "Echo": "Mumbai South and Central"},
    NAMES={
        "exec": "Meera Kulkarni", "l1.north": "Prakash Naik", "l1.south": "Jyoti Menon",
        "l2.alpha": "Sandeep Jadhav", "l2.bravo": "Neha Bhosale", "l2.charlie": "Ramesh Pillai",
        "l2.delta": "Shweta Sawant", "l2.echo": "Kiran Mhatre",
        "AG-01": "Rohan Patil", "AG-02": "Anjali Chavan", "AG-03": "Vishal More", "AG-12": "Pratik Salvi",
        "AG-04": "Suresh Wagh", "AG-05": "Kavya Nair", "AG-06": "Manoj Sharma", "AG-13": "Aarti Thorat",
        "AG-07": "Imtiyaz Khan", "AG-08": "Sneha Rane", "AG-11": "Ajay Dhuri", "AG-14": "Ganesh Kadam",
        "AG-09": "Dinesh Yadav", "AG-10": "Pallavi Desai", "AG-15": "Mohan Shetty", "AG-16": "Reshma Dsouza",
        "AG-17": "Amol Pawar", "AG-18": "Tanvi Parab", "AG-19": "Sachin Bhoir", "AG-20": "Farah Qureshi",
    },
    SCRIPT_NAMES={
        "SC-03": "Priya Nair", "SC-04": "Amit Joshi", "SC-05": "Sunita Deshmukh", "SC-06": "Kavita Menon",
        "SC-07": "Farhan Ansari", "SC-08": "Rajesh Yadav", "SC-09": "Meenakshi Iyer", "SC-10": "Vikram Chauhan",
        "SC-11": "Lakshmi Pawar", "SC-12": "Savita Shinde", "SC-13": "Rahul Mehta", "SC-14": "Pooja Kulkarni",
        "SC-15": "Imran Shaikh", "SC-16": "Deepak Gupta", "SC-17": "Nitin Kamble",
    },
    LENDER_BRAND="Konkan Urban Finance",
    AGENCY_NAMES=("Sahyadri Recovery Services", "Konkan Field Partners"),
)


def use_profile(profile: dict) -> None:
    """Switch the module to a profile such as MUMBAI. Only the `--mumbai` command line does this (the tests keep the Spec's seed).

    shortcut: module globals, one profile per process; make it an argument if two profiles must live in one process."""
    globals().update(profile)
    globals()["REGION_OF"] = {b: r for r, bs in REGIONS.items() for b in bs}


def load_pincode_directory(conn, path: str | Path) -> int:
    """Load the data.gov.in pin-code directory into E31; only rows with usable coordinates (Spec §1 rule 4).

    Run as the owner login: the API login cannot write E31. Columns are matched by name, ignoring case:
    pincode, district, statename (or state), latitude, longitude."""
    n = 0
    with open(path, newline="", encoding="utf-8-sig") as f:
        for r in csv.DictReader(f):
            r = {k.strip().lower(): (v or "").strip() for k, v in r.items()}
            try:
                lat, lon = float(r["latitude"]), float(r["longitude"])
            except (KeyError, ValueError):
                continue
            if not (6 <= lat <= 38 and 68 <= lon <= 98) or not r.get("pincode", "").isdigit():  # inside India
                continue
            n += conn.execute(
                """INSERT INTO pincode (pincode, district, state, centroid)
                   VALUES (%s, %s, %s, ST_SetSRID(ST_MakePoint(%s, %s), 4326)::geography) ON CONFLICT DO NOTHING""",
                (r["pincode"], r["district"].title(), (r.get("statename") or r["state"]).title(), lon, lat),
            ).rowcount
    return n


def _refuse_real_data(conn, lender_id) -> None:
    """R23-AC4: never seed over a lender that holds real data."""
    for table in ("borrower", "loan_account", "collection_case", "import_batch"):
        if conn.execute(f"SELECT 1 FROM {table} WHERE lender_id = %s AND NOT is_synthetic LIMIT 1", (lender_id,)).fetchone():
            raise ApiError(409, "REAL_DATA_PRESENT", "This lender holds real data; the seed will not run.", rule_ids=["R23-AC4"])


def _districts(conn, state: str) -> list[tuple[str, list[str]]]:
    rows = conn.execute(
        "SELECT district, array_agg(pincode ORDER BY pincode) AS pins FROM pincode"
        " WHERE state = %s AND centroid IS NOT NULL GROUP BY district ORDER BY count(*) DESC, district",
        (state,),
    ).fetchall()
    return [(r["district"], r["pins"]) for r in rows]


def _who(conn, a: dict, key: str):
    uid = a["users"][key][0]
    return principal_of(conn, conn.execute("SELECT * FROM app_user WHERE id = %s", (uid,)).fetchone())


def _case_of(conn, lender_id, account_no: str) -> dict:
    loan = pii.find_loan_account(conn, lender_id, account_no)
    return conn.execute("SELECT * FROM collection_case WHERE loan_account_id = %s", (loan["id"],)).fetchone()


def _import(conn, p, name: str, rows: list[dict], as_of: date) -> dict:
    out = run_import_batch(conn, p=p, filename=name, raw=csv_bytes(rows), as_of_date=as_of, is_synthetic=True)
    if out.get("rejected"):  # a generator bug, not a data problem: stop and show it
        raise RuntimeError(f"{name}: generated rows were rejected: {out['rejected'][:3]}")
    return out


def _own_districts(conn, a: dict, l1: dict) -> tuple[dict, dict]:
    """Each branch owns one district of the directory; Maharashtra has two branches, so two districts (R04-BR2)."""
    owned: dict[str, list[tuple[str, str]]] = {}
    districts = {s: _districts(conn, s) for s in set(BRANCH_STATE.values())}
    next_district = defaultdict(int)
    for branch, state in BRANCH_STATE.items():
        if not BRANCH_AREA and next_district[state] >= len(districts[state]):
            raise ApiError(409, "NO_PINCODES", f"The pin-code directory has too few districts with coordinates for {state}.")
        if BRANCH_AREA:
            district, ranges = BRANCH_AREA[branch]
            pins = [r["pincode"] for lo, hi in ranges for r in conn.execute(
                "SELECT pincode FROM pincode WHERE state = %s AND centroid IS NOT NULL AND pincode BETWEEN %s AND %s"
                " ORDER BY pincode", (state, lo, hi)).fetchall()]
            if not pins:
                raise ApiError(409, "NO_PINCODES", f"The pin-code directory has no pin code with coordinates for {UNIT_NAMES.get(branch, branch)}.")
        else:
            district, pins = districts[state][next_district[state]]
            next_district[state] += 1
        owned[branch] = [(p, district) for p in pins]
        pincodes_service.replace_branch_pincodes(
            conn, l1[REGION_OF[branch]], branch_id=a["branches"][branch], raw=("pincode\n" + "\n".join(pins) + "\n").encode()
        )
    return owned, districts


LOAD_CASES = 50_000  # R22-BR1 pilot-lender target; also the import's MAX_ROWS, so one file


def seed_load(conn, password: str, *, cases: int = LOAD_CASES, seed: int = SEED, slug: str = "load") -> dict:
    """Seed Data Spec §5 Load-test variant: a separate synthetic lender, `cases` cases, history skipped (R22-AC1)."""
    a = seed_lender(conn, slug, password)
    as_of = date.today()
    l1 = {"North": _who(conn, a, "l1.north"), "South": _who(conn, a, "l1.south")}
    owned, _ = _own_districts(conn, a, l1)
    state_pins = {s: [pc for b, st in BRANCH_STATE.items() if st == s for pc in owned[b]] for s in set(BRANCH_STATE.values())}
    _import(conn, l1["North"], "load-cases.csv", build_rows(seed, as_of, cases, state_pins, mfi_pins=owned["Bravo"]), as_of)
    return a


def seed_demo(conn, a: dict, *, cases: int = 2000, seed: int = SEED, as_of: date | None = None,
              team: dict | None = None, files_dir: str | Path | None = None) -> dict:
    """Fill the lender `a` (from seed_lender) with the demo data, through the import path (R01-BR9, R23-AC4).

    Done here: Spec §5 steps 2, 3 and 5 for SC-01 – SC-17. SC-21 is the empty second lender.
    SC-20 is the labelled history of the learning loop. Not yet: the 90-day history (step 4), SC-18 and SC-19.
    `team` holds the local phone and email of the scripted borrowers (never committed)."""
    lender_id = a["lender"]
    _refuse_real_data(conn, lender_id)
    as_of = as_of or date.today()
    team = {"phone": "+919800000003", "email": "team@example.test", **(team or {})}
    l1 = {"North": _who(conn, a, "l1.north"), "South": _who(conn, a, "l1.south")}
    region_of = REGION_OF

    owned, districts = _own_districts(conn, a, l1)
    owned_pins = {p for rows in owned.values() for p, _ in rows}
    spare = [p for s in districts["Maharashtra"] for p in s[1] if p not in owned_pins]
    if BRANCH_AREA:
        spare.sort(key=lambda p: not p.startswith("40"))  # an unmapped pin code that is still in the Mumbai region
    if not spare:
        raise ApiError(409, "NO_PINCODES", "SC-14 needs a Maharashtra pin code that no branch owns.")

    agencies = [
        agencies_service.create_agency(conn, l1["North"], body={
            "name": name, "type": "CORPORATE", "correspondence_address": "1 Synthetic Road, Mumbai",
            "engagement_start": date(2026, 1, 1), "purpose": "Field recovery visits (synthetic)"})
        for name in AGENCY_NAMES
    ]
    out = {**a, "agents": {}, "agencies": [x["id"] for x in agencies]}
    for i, (key, branch, cert, skills) in enumerate(AGENTS):
        uid = conn.execute(
            "INSERT INTO app_user (lender_id, role, org_unit_id, name, phone) VALUES (%s, 'AGENT', %s, %s, %s) RETURNING id",
            (lender_id, a["branches"][branch], f"{NAMES.get(key, key)} (synthetic)", f"+91980001{i:04d}"),
        ).fetchone()["id"]
        conn.execute(
            """INSERT INTO agent_profile (user_id, lender_id, agency_id, iibf_cert_no, iibf_valid_until,
                   engaged_before_effective_date, capacity, home_pincode, skills, id_card_no, auth_letter_ref,
                   authorised_from, authorised_until, photo_ref)
               VALUES (%s, %s, %s, %s, %s, %s, 25, %s, %s, %s, %s, %s, %s, 'photo-syn')""",
            (uid, lender_id, agencies[i % 2]["id"] if cert != "valid" else None, "IIBF-SYN" if cert == "valid" else None,
             date(2028, 12, 31) if cert == "valid" else None, cert == "grace", owned[branch][0][0],
             ALL_SKILLS if skills == "ALL" else [skills], f"ID-{key}", f"LETTER-{key}", date(2026, 1, 1), date(2027, 12, 31)),
        )
        out["agents"][key] = uid

    # Accounts: the whole file goes through the import endpoint's code (Spec §5 step 3).
    state_pins = {s: [pc for b, st in BRANCH_STATE.items() if st == s for pc in owned[b]] for s in set(BRANCH_STATE.values())}
    rows = build_rows(seed, as_of, cases, state_pins, mfi_pins=owned["Bravo"])
    imp = l1["North"]
    _import(conn, imp, "seed-cases.csv", rows, as_of)

    # Scripted cases (Spec §4). dpd, bounces and missed EMIs are chosen so the v1 score lands where the case needs it:
    # 80 is HIGH, so FIELD (R03-BR2); 25 and 45 are LOW and MEDIUM, so DIGITAL.
    def sc(account, who, branch, **kw):
        pin, city = owned[branch][0]
        return scripted_row(as_of, account, pincode=kw.pop("pincode", pin), city=city, state=BRANCH_STATE[branch],
                            name=f"{SCRIPT_NAMES.get(who, who)} (synthetic)", **kw)

    script = [
        sc("SYN-DEMO-0001", "SC-03", "Alpha", dpd=25, bounces=0, missed=1, phone=team["phone"], lang="en", email=team["email"]),
        sc("SYN-DEMO-0002", "SC-04", "Alpha", dpd=45, bounces=1, missed=2, phone="+919800010002", lang="en"),
        sc("SYN-DEMO-0003", "SC-05", "Alpha", dpd=100, bounces=3, missed=3, phone="+919800010003", lang="hi"),
        sc("SYN-DEMO-0004", "SC-06", "Alpha", dpd=25, bounces=0, missed=1, phone=team["phone"], lang="en", email=team["email"]),
        sc("SYN-DEMO-0005", "SC-07", "Alpha", dpd=100, bounces=3, missed=3, phone="+919800010005", lang="en"),
        sc("SYN-DEMO-0006", "SC-08", "Alpha", dpd=100, bounces=3, missed=3, phone="+919800010006", lang="en"),
        sc("SYN-DEMO-0007", "SC-09", "Alpha", dpd=100, bounces=3, missed=3, phone="+919800010007", lang="hi"),
        sc("SYN-DEMO-0015", "SC-15", "Alpha", dpd=45, bounces=1, missed=2, phone="+919800010015", lang="en"),
        sc("SYN-DEMO-0008", "SC-10", "Delta", dpd=100, bounces=3, missed=3, phone="+919800010008", lang="en"),
        # SC-11 & SC-12: MFI cases on Bravo demonstrating R15-BR6 / CR-14 (2 missed -> open vs 1 missed -> blocked).
        sc("SYN-DEMO-0011", "SC-11", "Bravo", dpd=95, bounces=2, missed=3, phone="+919800010011", lang="mr", portfolio="MFI"),
        sc("SYN-DEMO-0012", "SC-12", "Bravo", dpd=95, bounces=2, missed=3, phone="+919800010012", lang="mr", portfolio="MFI"),
        sc("SYN-DEMO-0016", "SC-16", "Alpha", dpd=95, bounces=2, missed=3, phone="+919800010016", lang="en"),
        # SC-17: case carrying three flagged visits (FAR, MOCK_LOCATION, CLOCK_MISMATCH) for W09 review (R06-BR9).
        sc("SYN-DEMO-0017", "SC-17", "Alpha", dpd=95, bounces=2, missed=3, phone="+919800010017", lang="en"),
        *(sc(f"SYN-DEMO-0013-{k}", "SC-13", "Bravo", dpd=20, bounces=0, missed=1, phone="+919800010013", lang="en", email="sc13@example.test")
          for k in (1, 2, 3)),
        # SC-14: a Maharashtra pin code that no branch owns, so the case lands in "Unmapped pin code" (R04-AC4).
        sc("SYN-DEMO-0014", "SC-14", "Alpha", dpd=40, bounces=1, missed=1, phone="+919800010014", lang="mr", pincode=spare[0]),
    ]
    _import(conn, imp, "seed-scripted.csv", script, as_of)
    scripted_ids = {
        _case_of(conn, lender_id, row["loan_account_no"])["id"]
        for row in script
    }

    # Allocate SC-05, SC-07, SC-10, SC-16 and SC-17 ten days back, so their `visitable_from` has already passed (CR-03). 11:00 India time
    # is inside the contact window (CR-07). The clock is cleared at the end.
    ag01 = principal_of(conn, conn.execute("SELECT * FROM app_user WHERE id = %s", (out["agents"]["AG-01"],)).fetchone())
    l2_alpha = _who(conn, a, "l2.alpha")

    def promise(account: str, due: date) -> uuid.UUID:
        case = _case_of(conn, lender_id, account)
        return promises_service.create(conn, l2_alpha, case_id=case["id"], version=case["version"],
                                       amount=case["overdue_amount"], due_date=due, borrower_words=None)["id"]

    try:
        # SC-08: a promise that broke 20 days ago. The agent called one hour later, so its task is done (R11-BR5).
        demo_service.set_simulated_time(conn, imp, datetime.combine(as_of - timedelta(days=22), time(11, 0), tzinfo=IST))
        sc08 = _case_of(conn, lender_id, "SYN-DEMO-0006")
        allocation_service.reassign(conn, l1["North"], case_id=sc08["id"], version=sc08["version"],
                                    agent_id=out["agents"]["AG-01"], reason="Seeded scripted case", notice_channel="SMS")
        broken = promise("SYN-DEMO-0006", as_of - timedelta(days=22))
        judged = datetime.combine(as_of - timedelta(days=20), time(11, 0), tzinfo=IST)
        demo_service.set_simulated_time(conn, imp, judged)
        promises_service.judge(conn, lender_id, broken)
        called = judged + timedelta(hours=1)
        demo_service.set_simulated_time(conn, imp, called)
        sync_service._apply_outcome(conn, ag01, _case_of(conn, lender_id, "SYN-DEMO-0006"), {
            "client_uuid": uuid.uuid4(), "device_time": called, "gps_time": None,
            "payload": {"contact_attempt_id": str(uuid.uuid4()), "who_reached": "BORROWER", "result": "REFUSED"}})

        _seed_full_history(conn, as_of=as_of, imp=imp, l2=l2_alpha, agent=ag01, pin=owned["Alpha"][0][0])

        day11 = datetime.combine(as_of - timedelta(days=10), time(11, 0), tzinfo=IST)
        demo_service.set_simulated_time(conn, imp, day11)
        for account, agent, branch in (
            ("SYN-DEMO-0003", "AG-01", "Alpha"),
            ("SYN-DEMO-0005", "AG-01", "Alpha"),
            ("SYN-DEMO-0008", "AG-09", "Delta"),
            ("SYN-DEMO-0011", "AG-04", "Bravo"),
            ("SYN-DEMO-0012", "AG-04", "Bravo"),
            ("SYN-DEMO-0016", "AG-01", "Alpha"),
            ("SYN-DEMO-0017", "AG-01", "Alpha"),
        ):
            case = _case_of(conn, lender_id, account)
            allocation_service.reassign(conn, l1[region_of[branch]], case_id=case["id"], version=case["version"],
                                        agent_id=out["agents"][agent], reason="Seeded scripted case", notice_channel="SMS")

        # SC-11 (2 missed meetings -> home visit allowed) and SC-12 (1 missed meeting -> home visit blocked).
        ag04_principal = principal_of(conn, conn.execute("SELECT * FROM app_user WHERE id = %s", (out["agents"]["AG-04"],)).fetchone())
        for account, days_offsets in (("SYN-DEMO-0011", (14, 7)), ("SYN-DEMO-0012", (7,))):
            mfi_case = _case_of(conn, lender_id, account)
            for days_back in days_offsets:
                mtg_dt = datetime.combine(as_of - timedelta(days=days_back), time(10, 0), tzinfo=IST)
                demo_service.set_simulated_time(conn, imp, mtg_dt)
                sync_service._apply_mfi_meeting(
                    conn,
                    ag04_principal,
                    mfi_case,
                    {
                        "client_uuid": uuid.uuid4(),
                        "action_type": "MFI_MEETING",
                        "case_id": mfi_case["id"],
                        "device_time": mtg_dt,
                        "gps_time": mtg_dt,
                        "payload": {"meeting_date": (as_of - timedelta(days=days_back)).isoformat(), "attended": False},
                    },
                )
        demo_service.set_simulated_time(conn, imp, datetime.combine(as_of, time(11, 0), tzinfo=IST))
        # SC-13: two messages already sent today, so the next one reaches the cap of three (R15-BR5).
        first = _case_of(conn, lender_id, "SYN-DEMO-0013-1")
        # The send loop then makes the day 0 message of each of the three loans: one goes, and the daily cap blocks two (CR-06).
        for channel in ("SMS", "EMAIL"):
            messages_service.send_nudge(conn, l1["North"], case_id=first["id"], template_key="REMINDER", channel=channel)

        # SC-17: three flagged visits five days back (FAR, MOCK_LOCATION, CLOCK_MISMATCH) for W09 review queue.
        sc17 = _case_of(conn, lender_id, "SYN-DEMO-0017")
        pin_coord = conn.execute(
            "SELECT ST_Y(centroid::geometry) AS lat, ST_X(centroid::geometry) AS lng FROM pincode WHERE pincode = %s",
            (owned["Alpha"][0][0],),
        ).fetchone()
        base_lat, base_lng = float(pin_coord["lat"]), float(pin_coord["lng"])
        for idx, (gps_off, dev_off, d_lat, d_lng, acc, mocked) in enumerate((
            (time(11, 0), time(11, 0), 0.0, 0.12, 20.0, False),       # FAR (~12+ km east of centroid)
            (time(12, 0), time(12, 0), 0.0, 0.002, 15.0, True),       # MOCK_LOCATION
            (time(13, 0), time(13, 12), 0.001, 0.001, 22.0, False),   # CLOCK_MISMATCH (12 min apart)
        )):
            visit_day = as_of - timedelta(days=5)
            gps_dt = datetime.combine(visit_day, gps_off, tzinfo=IST)
            dev_dt = datetime.combine(visit_day, dev_off, tzinfo=IST)
            demo_service.set_simulated_time(conn, imp, gps_dt)
            sc17_fresh = _case_of(conn, lender_id, "SYN-DEMO-0017")
            row = {
                "client_uuid": uuid.uuid4(),
                "action_type": "VISIT_CHECKIN",
                "case_id": sc17_fresh["id"],
                "device_time": dev_dt,
                "gps_time": gps_dt,
                "uptime_ms": 60000 + idx * 600000,
                "payload": {
                    "lat": base_lat + d_lat,
                    "lng": base_lng + d_lng,
                    "accuracy_m": acc,
                    "fix_source": "FRESH",
                    "mocked": mocked,
                },
            }
            sync_service._apply_visit_checkin(conn, ag01, sc17_fresh, row)

        # SC-16: cash of ₹4,000 from the newest day whose deposit time is over. That is yesterday, if the seed runs after
        # 12:00 on a working day (R10-BR5).
        taken = datetime.combine(as_of - timedelta(days=1), time(11, 0), tzinfo=IST)
        while cash_service.deposit_due(taken) >= datetime.now(IST):
            taken -= timedelta(days=1)
        demo_service.set_simulated_time(conn, imp, taken)
        sc16_cash = uuid.uuid4()
        # The phone uses the real clock. The server moves it to the simulated time.
        cash_service.record(conn, ag01, case=_case_of(conn, lender_id, "SYN-DEMO-0016"), payment_id=sc16_cash,
                            amount=400_000, captured_at=datetime.now(IST), gps_time=None)
        _seed_demo_history(conn, a=a, out=out, as_of=as_of, l1=l1, region_of=region_of, scripted_ids=scripted_ids)
    finally:
        demo_service.set_simulated_time(conn, imp, None)

    cash_service.escalate_deposit(conn, lender_id, sc16_cash)  # the hourly job does this too
    # SC-07 and SC-08: an open promise, due on the day after the seed. Demo step 6 moves the clock and breaks them (R11-AC2).
    tomorrow = classification.effective_today(conn, lender_id) + timedelta(days=1)
    for account in ("SYN-DEMO-0005", "SYN-DEMO-0006"):
        promise(account, tomorrow)
    # SC-15: an open dispute, so the reminders stop (R11-BR7).
    sc15 = _case_of(conn, lender_id, "SYN-DEMO-0015")
    disputes_service.create(conn, l2_alpha, case_id=sc15["id"], version=sc15["version"], kind="AMOUNT_WRONG",
                            note="The borrower says the penal charge is wrong (synthetic)")

    # SC-06: an active link. It is valid for 7 days of real time, so make the golden dump again after that (R09-BR2).
    payments_service.create_link(
        conn, imp, case_id=_case_of(conn, lender_id, "SYN-DEMO-0004")["id"], amount=None, purpose="MANAGER"
    )

    _seed_learning_history(conn, lender_id=lender_id, as_of=as_of, seed=seed, scripted_ids=scripted_ids)
    if files_dir:
        _write_demo_files(Path(files_dir), as_of, owned["Alpha"])
    return out


LEARNING_CASES = 400  # SC-20: per portfolio; at least 200 labelled cases each, so "Run learning job now" proposes (R14-BR2)


def _seed_learning_history(conn, *, lender_id, as_of: date, seed: int, scripted_ids: set) -> None:
    """SC-20: one score row 45 days old per case, with its 30-day label drawn by the synthetic generator (R14-BR6).

    Simulated outcomes, not payments: the chance of not paying rises with the score, and bounced EMIs weigh more
    than the v1 points say, so the learning job has a change to propose. No lift is claimed from them."""
    rng = random.Random(seed + 20)
    at = datetime.combine(as_of - timedelta(days=45), time(11, 0), tzinfo=IST)
    rows = conn.execute(
        """SELECT c.id, c.portfolio_id, c.dpd, l.bounce_count, l.missed_emis, l.loan_account_no_enc,
                  l.loan_account_no_key_id FROM collection_case c
           JOIN loan_account l ON l.id = c.loan_account_id
           WHERE c.lender_id = %s AND c.status IN ('OPEN', 'IN_PROGRESS', 'PTP')""",
        (lender_id,),
    ).fetchall()
    # By account number, not by the random case id, so the same seed draws the same labels (Spec §5 Repeatability).
    rows.sort(key=lambda c: pii.plain(c, "loan_account_no", lender_id))
    taken: dict = defaultdict(int)
    for c in rows:
        if c["id"] in scripted_ids or taken[c["portfolio_id"]] >= LEARNING_CASES:
            continue
        taken[c["portfolio_id"]] += 1
        model = ensure_scorecard_model(conn, lender_id=lender_id, portfolio_id=c["portfolio_id"])
        inputs = {"dpd": max(1, c["dpd"] - 45), "bounce_count": c["bounce_count"] or 0,
                  "missed_emis": c["missed_emis"] or 0, "broken_90d": 0, "kept_90d": 0,
                  "has_answered_contact_14d": False}
        value, band, reasons = compute_v1_score(model["params"], **inputs, latest_broken_amount=None,
                                                latest_broken_due_date=None)
        score_id = conn.execute(
            """INSERT INTO score (lender_id, case_id, value, band, reasons, model_version_id, source, trigger,
                                  computed_at, inputs)
               VALUES (%s, %s, %s, %s, %s::jsonb, %s, 'RULES', 'NIGHTLY_AGEING', %s, %s::jsonb) RETURNING id""",
            (lender_id, c["id"], value, band, json.dumps(reasons), model["id"], at,
             json.dumps({**inputs, "track": "DIGITAL"})),
        ).fetchone()["id"]
        bad = 0.15 + 0.12 * min(inputs["bounce_count"], 3) + 0.04 * min(inputs["missed_emis"], 3) + 0.1 * (inputs["dpd"] > 60)
        conn.execute("INSERT INTO outcome_label (score_id, lender_id, label, labelled_at) VALUES (%s, %s, %s, %s)",
                     (score_id, lender_id, "BAD" if rng.random() < min(bad, 0.9) else "GOOD", at + timedelta(days=30)))


def _pay_online(conn, manager, *, case_id, amount: int) -> None:
    """The borrower pays a link of the manager. The signed mock event goes through the real webhook code (R10-BR1).

    This always uses the mock, so a seed with real test keys makes no links for old payments at Razorpay."""
    mode, config.RAZORPAY_MODE = config.RAZORPAY_MODE, "mock"
    try:
        payments_service.create_link(conn, manager, case_id=case_id, amount=amount, purpose="MANAGER")
        link = conn.execute("SELECT gateway_link_id FROM payment_link WHERE case_id = %s AND status = 'CREATED'",
                            (case_id,)).fetchone()
        payments_service.mock_pay(conn, link["gateway_link_id"])
    finally:
        config.RAZORPAY_MODE = mode


def _seed_full_history(conn, *, as_of: date, imp, l2, agent, pin: str) -> None:
    """SC-09: one case with each kind of record, for the evidence pack (R15-BR8, demo step 9).

    Each step uses the service of the product at its own simulated time, so the audit chain is complete."""
    lender_id = imp.lender_id
    case = lambda: _case_of(conn, lender_id, "SYN-DEMO-0007")  # noqa: E731

    def at(days_back: int, hour: int) -> datetime:
        now = datetime.combine(as_of - timedelta(days=days_back), time(hour, 0), tzinfo=IST)
        demo_service.set_simulated_time(conn, imp, now)
        return now

    def row(now: datetime, payload: dict, action: str = "NOTE_TEXT") -> dict:
        return {"client_uuid": uuid.uuid4(), "action_type": action, "case_id": case()["id"], "device_time": now,
                "gps_time": now, "uptime_ms": 60_000, "payload": payload}

    def call(now: datetime, seconds: int, result: str) -> None:
        attempt = telephony_service.start_call(conn, agent, case_id=case()["id"])["contact_attempt_id"]
        telephony_service.end_call(conn, agent, call_id=str(attempt), duration_s=seconds)
        sync_service._apply_outcome(conn, agent, case(), row(now, {
            "contact_attempt_id": str(attempt), "who_reached": "BORROWER", "result": result}, "OUTCOME"))

    def visit(now: datetime, north: float) -> None:
        point = conn.execute("SELECT ST_Y(centroid::geometry) AS lat, ST_X(centroid::geometry) AS lng FROM pincode"
                             " WHERE pincode = %s", (pin,)).fetchone()
        sync_service._apply_visit_checkin(conn, agent, case(), row(now, {
            "lat": float(point["lat"]) + north, "lng": float(point["lng"]), "accuracy_m": 14.0, "fix_source": "FRESH",
            "mocked": False}, "VISIT_CHECKIN"))

    def note(now: datetime, language: str, text: str) -> None:
        sync_service._apply_note(conn, agent, case(), row(now, {
            "language": language, "text": text, "captured_at": now.isoformat()}))

    at(21, 11)
    allocation_service.reassign(conn, imp, case_id=case()["id"], version=case()["version"], agent_id=agent.user_id,
                                reason="Seeded scripted case", notice_channel="SMS")
    call(at(19, 11), 95, "REFUSED")
    now = at(18, 12)
    visit(now, 0.002)
    note(now, "hi", "उधारकर्ता ने कहा कि वेतन इस सप्ताह मिलेगा")
    at(17, 11)
    promise_id = promises_service.create(
        conn, l2, case_id=case()["id"], version=case()["version"], amount=200_000, due_date=as_of - timedelta(days=15),
        borrower_words="I will pay 2,000 after my salary (synthetic)")["id"]
    at(15, 12)
    _pay_online(conn, l2, case_id=case()["id"], amount=200_000)
    at(13, 11)
    promises_service.judge(conn, lender_id, promise_id)  # the hourly job does this too
    dispute = disputes_service.create(
        conn, l2, case_id=case()["id"], version=case()["version"], kind="AMOUNT_WRONG",
        note="The borrower asks why the interest changed (synthetic)")
    at(12, 11)
    disputes_service.resolve(conn, l2, dispute_id=dispute["id"], outcome="RESOLVED_FOR_LENDER",
                             note="The interest is correct. The manager explained it (synthetic)")
    call(at(11, 11), 140, "REFUSED")
    now = at(11, 13)
    visit(now, 0.001)
    note(now, "mr", "कर्जदाराने पुढील हप्त्याबद्दल विचारले")


def _seed_demo_history(conn, *, a: dict, out: dict, as_of: date, l1: dict, region_of: dict, scripted_ids: set) -> None:
    """Populate realistic MTD/90d history on non-scripted cases so W02, W13 (incl. AG-10 unranked), and M13 have live data."""
    lender_id = a["lender"]
    imp = l1["North"]
    alloc_dt = datetime.combine(as_of - timedelta(days=9), time(11, 0), tzinfo=IST)
    today_dt = datetime.combine(as_of, time(10, 30), tzinfo=IST)

    # Branch agent targets: keep AG-08 unallocated (no cert) and AG-10 <= 3 cases (< 5 -> not ranked on W13/M13).
    plan = DEMO_PLAN

    demo_service.set_simulated_time(conn, imp, alloc_dt)
    allocated: list[tuple[dict, str, str, int, int]] = []
    for branch, items in plan.items():
        branch_id = a["branches"][branch]
        pool = conn.execute(
            """
            SELECT * FROM collection_case
            WHERE lender_id = %s AND branch_id = %s AND deleted_at IS NULL
              AND status IN ('OPEN', 'IN_PROGRESS', 'PTP')
            ORDER BY dpd DESC, overdue_amount DESC, id
            LIMIT 40
            """,
            (lender_id, branch_id),
        ).fetchall()
        pool = [c for c in pool if c["id"] not in scripted_ids]
        cursor_idx = 0
        for agent_key, target_cases, paid_cases in items:
            agent_id = out["agents"][agent_key]
            mgr = l1[region_of[branch]]
            slice_cases = pool[cursor_idx : cursor_idx + target_cases]
            cursor_idx += len(slice_cases)
            for idx, c in enumerate(slice_cases):
                conn.execute("UPDATE collection_case SET track = 'FIELD' WHERE id = %s", (c["id"],))
                prop = conn.execute(
                    """
                    INSERT INTO allocation (lender_id, case_id, agent_id, method, state, eligibility, reason, created_at, created_by)
                    VALUES (%s, %s, %s, 'MANUAL', 'PROPOSED', '{}'::jsonb, 'Demo MTD history', %s, %s) RETURNING id
                    """,
                    (lender_id, c["id"], agent_id, alloc_dt, mgr.user_id),
                ).fetchone()
                conn.execute(
                    """
                    UPDATE allocation SET state = 'ACTIVE', confirmed_by = %s, confirmed_at = %s,
                           notice_channel = 'SMS', notice_sent_at = %s, visitable_from = %s,
                           overdue_at_allocation = %s, asset_tag_at_allocation = %s
                    WHERE id = %s
                    """,
                    (mgr.user_id, alloc_dt, alloc_dt, alloc_dt + timedelta(hours=24),
                     c["overdue_amount"], c["asset_tag"], prop["id"]),
                )
                allocated.append((c, agent_key, branch, idx, paid_cases))

    demo_service.set_simulated_time(conn, imp, today_dt)
    branch_coords = {
        r["branch_id"]: (float(r["lat"]), float(r["lng"]))
        for r in conn.execute(
            """
            SELECT bp.branch_id, AVG(ST_Y(pc.centroid::geometry)) AS lat, AVG(ST_X(pc.centroid::geometry)) AS lng
            FROM branch_pincode bp
            JOIN pincode pc ON pc.pincode = bp.pincode AND pc.centroid IS NOT NULL
            WHERE bp.lender_id = %s
            GROUP BY bp.branch_id
            """,
            (lender_id,),
        ).fetchall()
    }

    month_start_dt = datetime.combine(as_of.replace(day=1), time(9, 0), IST)
    seen_visit_agents: set[str] = set()
    for c, agent_key, branch, idx, paid_cases in allocated:
        agent_id = out["agents"][agent_key]
        if idx < paid_cases:
            pay_amt = c["overdue_amount"] if idx % 2 == 0 else max(100, c["overdue_amount"] // 2)
            paid_at_dt = max(month_start_dt, today_dt - timedelta(days=idx % 3))
            demo_service.set_simulated_time(conn, imp, paid_at_dt)
            _pay_online(conn, l1[region_of[branch]], case_id=c["id"], amount=pay_amt)
            demo_service.set_simulated_time(conn, imp, today_dt)
        if agent_key not in seen_visit_agents and c["branch_id"] in branch_coords:
            seen_visit_agents.add(agent_key)
            lat, lng = branch_coords[c["branch_id"]]
            conn.execute(
                """
                INSERT INTO visit (
                  lender_id, case_id, agent_id, lat, lng, geog, accuracy_m, accuracy_band,
                  fix_source, mocked, gps_time, device_time, uptime_ms, distance_m, sync_result, review_state
                ) VALUES (
                  %s, %s, %s, %s, %s, ST_SetSRID(ST_MakePoint(%s, %s), 4326)::geography,
                  14, 'GOOD', 'FRESH', false, %s, %s, 15000, 180, 'APPLIED', 'NOT_FLAGGED'
                )
                """,
                (lender_id, c["id"], agent_id, lat + 0.002 * len(seen_visit_agents), lng + 0.002,
                 lng + 0.002, lat + 0.002 * len(seen_visit_agents), today_dt, today_dt),
            )
            conn.execute(
                """
                INSERT INTO contact_attempt (
                  lender_id, case_id, borrower_id, kind, channel, status, guard_result, requested_by, call_duration_s, created_at
                ) VALUES (%s, %s, %s, 'CALL', 'BRIDGE', 'COMPLETED', 'ALLOW', %s, 180, %s)
                """,
                (lender_id, c["id"], c["borrower_id"], agent_id, today_dt),
            )
    # Seed default demo unit costs when unset so W02 cost per recovery shows demo values out of the box (OQ-09, R12-BR1).
    conn.execute(
        """
        INSERT INTO lender_setting (lender_id, key, version, value)
        SELECT %s, 'unit_costs', 1, %s::jsonb
        WHERE NOT EXISTS (SELECT 1 FROM lender_setting WHERE lender_id = %s AND key = 'unit_costs')
        """,
        (lender_id, json.dumps({"sms": 0.25, "email": 0, "whatsapp": 0.115, "call_per_minute": 1, "visit": 150}), lender_id),
    )

    # Demo 90-day / MTD history and today's field activity (Seed Data Spec step 4, R12-BR1, R13-AC6).
    for row in [c for c, _, _, _, _ in allocated[:2]]:
        audit.record(
            conn, lender_id=lender_id, actor_id=case_state.SYSTEM_ACTOR_ID, actor_role="SYSTEM",
            action="CASE_AGED", entity="collection_case", entity_id=row["id"], org_unit_id=row["branch_id"],
            payload={"from_asset_tag": "SMA_0", "to_asset_tag": row["asset_tag"], "from_dpd": 28, "to_dpd": row["dpd"]},
        )


def _write_demo_files(d: Path, as_of: date, pins: list[tuple[str, str]]) -> None:
    """SC-01 and SC-02: files the demo uploads live, so they are not loaded at seed time."""
    d.mkdir(parents=True, exist_ok=True)
    pin, city = pins[0]
    mk = lambda n, **kw: scripted_row(as_of, f"SYN-IMPORT-{n:04d}", dpd=10 + n, bounces=0, missed=1, pincode=pin, city=city,  # noqa: E731
                                      state="Maharashtra", name=f"Import demo {n} (synthetic)", phone=f"+91981{n:07d}", lang="mr", **kw)
    (d / "import-demo.csv").write_bytes(csv_bytes([mk(n) for n in range(1, 51)]))
    (d / "import-bad-header.csv").write_bytes(csv_bytes([mk(1)]).replace(b"phone,", b"", 1))  # one header missing: whole file 400
    bad = [mk(n) for n in range(60, 66)]
    bad[1]["pincode"] = "12"  # bad row
    bad[2]["phone"] = "not-a-phone"  # bad row
    bad[4]["loan_account_no"] = bad[3]["loan_account_no"]  # one key repeated
    (d / "import-bad-rows.csv").write_bytes(csv_bytes(bad))


if __name__ == "__main__" and "--mumbai" in sys.argv:  # the judges' demo: python -m app.seed [slug] --mumbai
    sys.argv.remove("--mumbai")
    use_profile(MUMBAI)

if __name__ == "__main__" and sys.argv[1:] == ["--load"]:
    with connect(config.MIGRATION_DATABASE_URL) as c:
        run(c)
        directory = os.environ.get("PINCODE_DIRECTORY_CSV")
        if directory and not c.execute("SELECT 1 FROM pincode LIMIT 1").fetchone():
            print("pin codes loaded:", load_pincode_directory(c, directory))
        loaded = seed_load(c, os.environ["SEED_PASSWORD"])
        print("seeded load-test lender", loaded["lender"], "users:", [e for _, e in loaded["users"].values()])
elif __name__ == "__main__":
    slug = sys.argv[1] if len(sys.argv) > 1 else "demo"
    with connect(config.MIGRATION_DATABASE_URL) as c:
        run(c)
        seeded = seed_lender(c, slug, os.environ["SEED_PASSWORD"])
        # Demo unit costs, "demo value" until OQ-09 closes (Decision Log 2026-12-06; R12-BR1).
        c.execute(
            "INSERT INTO lender_setting (lender_id, key, version, value) VALUES (%s, 'unit_costs', 1, %s::jsonb)",
            (seeded["lender"], json.dumps({"sms": 0.25, "email": 0, "whatsapp": 0.115, "call_per_minute": 1, "visit": 150})),
        )
        # The demo tenant has WhatsApp on, for the test number's recipients; a new lender starts off (CR-12).
        c.execute(
            "INSERT INTO lender_setting (lender_id, key, version, value) VALUES (%s, 'channel_switches', 1, %s::jsonb)",
            (seeded["lender"], json.dumps({"sms": True, "email": True, "whatsapp": True})),
        )
        print("seeded", slug, "users:", [e for _, e in seeded["users"].values()])
        # The pin-code directory is the file Build Plan T-03 downloads; the team contacts are an untracked local file (Spec §1 rule 6).
        directory = os.environ.get("PINCODE_DIRECTORY_CSV")
        if directory and not c.execute("SELECT 1 FROM pincode LIMIT 1").fetchone():
            print("pin codes loaded:", load_pincode_directory(c, directory))
        if c.execute("SELECT 1 FROM pincode LIMIT 1").fetchone():
            team_file = os.environ.get("SEED_TEAM_CONFIG")
            team = json.loads(Path(team_file).read_text()) if team_file else None
            files = os.environ.get("SEED_FILES_DIR", "demo-files")
            demo = seed_demo(c, seeded, team=team, files_dir=files)
            print("seeded demo data:", len(demo["agents"]), "agents; demo files in", files)
        else:  # also the case in CI, which has no directory and no personal-field keys (R16-AC6 scans this seed)
            print("no pin-code directory: skipped the demo cases. Set PINCODE_DIRECTORY_CSV to load them (OQ-22).")
        # The second lender stays empty, to show that lenders are isolated (SC-21, R22-AC3).
        empty = seed_lender(c, f"{slug}-empty", os.environ["SEED_PASSWORD"])
        print("seeded", f"{slug}-empty", "users:", [e for _, e in empty["users"].values()])
