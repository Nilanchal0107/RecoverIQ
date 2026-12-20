"""Pure generation of the synthetic intake rows (Seed Data Spec §2, §3, §4). No database here.

The same seed and seed date give the same rows (Spec §5 Repeatability). Names and street text come from
Faker `en_IN`; pin codes come from the caller's directory, never from Faker (Spec §1 rule 4)."""

import csv
import io
import random
from datetime import date, timedelta

from faker import Faker

from .imports_parser import OPTIONAL, REQUIRED

HEADERS = sorted(REQUIRED | OPTIONAL)
# Cases by state, as shares of the total (Spec §3). MFI cases are Maharashtra's and are a fifth of the total.
STATE_SHARE = (("Maharashtra", 0.60), ("Uttar Pradesh", 0.225), ("Tamil Nadu", 0.175))
MFI_SHARE = 0.20
# (asset tag, share, DPD range). The ranges follow the RBI asset tags (R18).
BUCKETS = (("SMA-0", 0.40, (1, 30)), ("SMA-1", 0.25, (31, 60)), ("SMA-2", 0.15, (61, 90)), ("NPA", 0.20, (91, 400)))
# Payment patterns (Spec §3): (share, bounces range, missed EMIs range).
PATTERNS = ((0.15, (0, 0), (0, 1)), (0.30, (0, 1), (1, 2)), (0.25, (1, 3), (2, 4)), (0.20, (2, 4), (1, 3)), (0.10, (0, 2), (3, 6)))
PENAL_REASONS = ("Late payment charge", "Cheque return charge", "Default interest")
LANGUAGE = {"Uttar Pradesh": (("hi", 1.0),), "Tamil Nadu": (("en", 1.0),), "Maharashtra": (("mr", 0.8), ("hi", 0.2))}


def _pick(rng: random.Random, table, share=0):
    """One item of `table`; `share` is the index of the share in each item."""
    x, acc = rng.random(), 0.0
    for item in table:
        acc += item[share]
        if x < acc:
            return item
    return table[-1]


def csv_bytes(rows: list[dict]) -> bytes:
    out = io.StringIO(newline="")
    w = csv.DictWriter(out, fieldnames=HEADERS, lineterminator="\n", extrasaction="ignore")
    w.writeheader()
    w.writerows(rows)
    return out.getvalue().encode()


def build_rows(
    seed: int, as_of: date, total: int, pins: dict[str, list[tuple[str, str]]], *, mfi_pins: list[tuple[str, str]],
) -> list[dict]:
    """`total` intake rows. `pins` maps a state to its (pincode, city) choices; `mfi_pins` are Branch B's."""
    rng, fake = random.Random(seed), Faker("en_IN")
    fake.seed_instance(seed)
    maha, up = round(total * 0.60), round(total * 0.225)
    mfi = round(total * MFI_SHARE)
    groups = [("Maharashtra", "MFI", mfi), ("Maharashtra", "PL", maha - mfi), ("Uttar Pradesh", "PL", up),
              ("Tamil Nadu", "PL", total - maha - up)]
    if set(pins) == {"Maharashtra"}:  # the Mumbai demo: every case is in one state
        groups = [("Maharashtra", "MFI", mfi), ("Maharashtra", "PL", total - mfi)]
    # Some borrowers have two or three loans (Spec §2, R01-BR2).
    multi = [3] * round(total * 0.005) + [2] * round(total * 0.06)
    rows, phones = [], set()
    for state, portfolio, count in groups:
        while count > 0:
            k = min(multi.pop() if multi and portfolio == "PL" else 1, count)
            count -= k
            pincode, city = rng.choice(mfi_pins if portfolio == "MFI" else pins[state])
            phone = f"+91{rng.choice('6789')}{rng.randrange(10**9):09d}"
            while phone in phones:
                phone = f"+91{rng.choice('6789')}{rng.randrange(10**9):09d}"
            phones.add(phone)
            lang = _pick(rng, LANGUAGE[state], 1)[0]
            name, street = fake.name(), fake.street_address().replace("\n", ", ")
            email = f"{''.join(c for c in name.lower() if c.isalpha())[:12]}{rng.randrange(1000)}@example.test"
            email = email if rng.random() < 0.60 else ""
            for _ in range(k):
                rows.append(_row(rng, len(rows), as_of, portfolio, name, phone, pincode, city, state, lang, email, street))
    rng.shuffle(rows)
    return rows


def _row(rng, n, as_of, portfolio, name, phone, pincode, city, state, lang, email, street, **over) -> dict:
    tag, _, (lo, hi) = _pick(rng, BUCKETS, 1)
    dpd = rng.randint(lo, hi)
    _, bounces, missed = _pick(rng, PATTERNS)
    bounce, miss = rng.randint(*bounces), rng.randint(*missed)
    # EMI in paise: ₹500–₹3,000 (MFI), ₹1,500–₹25,000 (PL).
    emi = rng.randint(500, 3000) * 100 if portfolio == "MFI" else rng.randint(1500, 25000) * 100
    overdue_months = max(1, dpd // 30 + 1)
    penal = rng.random() < 0.30
    row = {
        "loan_account_no": f"SYN-{n + 1:05d}", "portfolio_code": portfolio, "borrower_name": name, "phone": phone,
        "pincode": pincode, "state": state, "city": city, "preferred_language": lang, "email": email,
        "address": street, "emi_amount": emi, "overdue_principal": emi * overdue_months * 7 // 10,
        "overdue_interest": emi * overdue_months * 3 // 10, "oldest_unpaid_due_date": (as_of - timedelta(days=dpd)).isoformat(),
        "outstanding_total": emi * 24, "missed_emis": miss, "bounce_count": bounce,
        "penal_charges": rng.randint(20_000, 150_000) // 100 * 100 if penal else 0,
        "penal_reason": rng.choice(PENAL_REASONS) if penal else "",
    }
    row.update(over)
    return row


def scripted_row(as_of: date, account: str, *, dpd: int, bounces: int, missed: int, phone: str, name: str,
                 pincode: str, city: str, state: str, lang: str, email: str = "", portfolio: str = "PL") -> dict:
    """One pinned record of Spec §4. `dpd`, `bounces` and `missed` fix its v1 score (R02-BR2)."""
    return {
        "loan_account_no": account, "portfolio_code": portfolio, "borrower_name": name, "phone": phone,
        "pincode": pincode, "state": state, "city": city, "preferred_language": lang, "email": email,
        "address": "1 Synthetic Road", "emi_amount": 500_000, "overdue_principal": 700_000, "overdue_interest": 50_000,
        "oldest_unpaid_due_date": (as_of - timedelta(days=dpd)).isoformat(), "outstanding_total": 4_000_000,
        "missed_emis": missed, "bounce_count": bounces, "penal_charges": 0, "penal_reason": "",
    }
