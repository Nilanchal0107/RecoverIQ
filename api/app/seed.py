"""Synthetic demo lender: regions, branches and one Executive, L1 and L2 users.
Run: SEED_PASSWORD=... python -m app.seed [slug]. It logs in as MIGRATION_DATABASE_URL."""
import json
import os
import sys

from .core import config
from .core.db import connect
from .core.security import hasher
from .domain.classification import ensure_default_rule
from .domain.messages_service import ensure_templates
from .domain.rules_service import ensure_portfolio_rules
from .domain.scoring import ensure_scorecard_model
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
        (f"{slug.title()} NBFC (synthetic)", f"gro@{slug}.example"),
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
                (lender, role, unit, f"{key} (synthetic)", email, h),
            ).fetchone()["id"],
            email,
        )

    user("exec", "EXEC") if with_exec else user("setup", "SETUP")
    for region, branches in REGIONS.items():
        rid = conn.execute(
            "INSERT INTO org_unit (lender_id, kind, name) VALUES (%s, 'REGION', %s) RETURNING id", (lender, region)
        ).fetchone()["id"]
        out["regions"][region] = rid
        user(f"l1.{region.lower()}", "L1", rid)
        for b in branches:
            bid = conn.execute(
                "INSERT INTO org_unit (lender_id, kind, parent_id, name) VALUES (%s, 'BRANCH', %s, %s) RETURNING id",
                (lender, rid, f"{region} {b}"),
            ).fetchone()["id"]
            out["branches"][b] = bid
            user(f"l2.{b.lower()}", "L2", bid)
    return out


if __name__ == "__main__":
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
        # The second lender stays empty, to show that lenders are isolated (SC-21, R22-AC3).
        empty = seed_lender(c, f"{slug}-empty", os.environ["SEED_PASSWORD"])
        print("seeded", f"{slug}-empty", "users:", [e for _, e in empty["users"].values()])
