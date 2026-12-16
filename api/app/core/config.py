"""Settings from environment variables (Integration Specs §3).

The API refuses to start without the settings it needs (see main.py).
Migrations need only MIGRATION_DATABASE_URL (see migrate.py).
"""

import os
import re
import secrets


def parse_origins(raw: str) -> list[str]:
    """Split comma-separated CORS origins, trimming whitespace and trailing slashes (CR-09, AD-16, API Contracts §1)."""
    return [origin.strip().rstrip("/") for origin in raw.split(",") if origin.strip()]


# The API logs in as the restricted user: it cannot change or delete audit rows (R15-BR4).
DATABASE_URL = os.environ.get("DATABASE_URL", "")
# Migrations and the seed log in as the owner of the tables (Decision Log 2026-12-09).
MIGRATION_DATABASE_URL = os.environ.get("MIGRATION_DATABASE_URL") or DATABASE_URL
JWT_SECRET = os.environ.get("JWT_SECRET", "")
# Allowed browser origins: Vercel web origin on the VM, localhost in local dev (CR-09, AD-16, API Contracts §1).
CORS_ALLOWED_ORIGINS = parse_origins(os.environ.get("CORS_ALLOWED_ORIGINS") or "http://localhost:5173")
# The address of the API as a borrower's phone sees it: receipt links and the simulated payment page use it.
PUBLIC_BASE_URL = (os.environ.get("PUBLIC_BASE_URL") or "http://localhost:8000").rstrip("/")
# Payments (Integration Specs §3). `mock` moves no money and is the default (Decision Log 2026-12-16).
RAZORPAY_MODE = os.environ.get("RAZORPAY_MODE") or "mock"
RAZORPAY_KEY_ID = os.environ.get("RAZORPAY_KEY_ID", "")
RAZORPAY_KEY_SECRET = os.environ.get("RAZORPAY_KEY_SECRET", "")
# The mock signs its own events, so without a secret it makes a random one at each start.
RAZORPAY_WEBHOOK_SECRET = os.environ.get("RAZORPAY_WEBHOOK_SECRET") or (
    secrets.token_hex(32) if RAZORPAY_MODE == "mock" else ""
)
RAZORPAY_WEBHOOK_SECRET_PREVIOUS = os.environ.get("RAZORPAY_WEBHOOK_SECRET_PREVIOUS", "")
PAYMENT_POLL_SECONDS = 5 * 60  # R10-BR4
NUDGE_LOOP_SECONDS = 60  # R08-BR3, BR4
HOURLY_JOBS_SECONDS = 60 * 60  # R11-BR4


def _allow_list(name: str) -> frozenset[str]:
    return frozenset(re.sub(r"[\s-]", "", item).lower() for item in os.environ.get(name, "").split(",") if item.strip())


# The message channels (Integration Specs §3). `mock` sends nothing and is the default (R08-BR8).
SMS_MODE = os.environ.get("SMS_MODE") or "mock"
SMSGATE_BASE_URL = (os.environ.get("SMSGATE_BASE_URL") or "https://api.sms-gate.app/3rdparty/v1").rstrip("/")
SMSGATE_USERNAME = os.environ.get("SMSGATE_USERNAME", "")
SMSGATE_PASSWORD = os.environ.get("SMSGATE_PASSWORD", "")
SMSGATE_WEBHOOK_SECRET = os.environ.get("SMSGATE_WEBHOOK_SECRET", "")
WHATSAPP_MODE = os.environ.get("WHATSAPP_MODE") or "mock"
WHATSAPP_PHONE_NUMBER_ID = os.environ.get("WHATSAPP_PHONE_NUMBER_ID", "")
WHATSAPP_ACCESS_TOKEN = os.environ.get("WHATSAPP_ACCESS_TOKEN", "")
WHATSAPP_APP_SECRET = os.environ.get("WHATSAPP_APP_SECRET", "")
WHATSAPP_VERIFY_TOKEN = os.environ.get("WHATSAPP_VERIFY_TOKEN", "")
EMAIL_MODE = os.environ.get("EMAIL_MODE") or "mock"
EMAIL_PROVIDER = os.environ.get("EMAIL_PROVIDER") or "brevo"
BREVO_API_KEY = os.environ.get("BREVO_API_KEY", "")
BREVO_SENDER_EMAIL = os.environ.get("BREVO_SENDER_EMAIL", "")  # Resend uses the same sender
BREVO_WEBHOOK_TOKEN = os.environ.get("BREVO_WEBHOOK_TOKEN", "")
RESEND_API_KEY = os.environ.get("RESEND_API_KEY", "")
# The only phones and inboxes that can get a real message (R08-BR8, CR-11).
DEMO_ALLOW_LIST_PHONES = _allow_list("DEMO_ALLOW_LIST_PHONES")
DEMO_ALLOW_LIST_EMAILS = _allow_list("DEMO_ALLOW_LIST_EMAILS")
ACCESS_TOKEN_SECONDS = 15 * 60  # R17-BR6: web and agent access tokens, 15 minutes
REFRESH_SESSION_SECONDS = 12 * 60 * 60  # R17-BR6: web refresh, 12 hours from sign-in
MIGRATIONS_DIR = os.environ.get(
    "MIGRATIONS_DIR",
    os.path.join(os.path.dirname(__file__), "..", "..", "migrations"),
)
# Voice notes are files on the VM's data disk; the database holds their path (AD-14, R20-BR5).
FILE_STORE_DIR = os.environ.get("FILE_STORE_DIR") or os.path.join(os.path.dirname(__file__), "..", "..", "data", "files")
# The AI worker's service token: it can only pull jobs and post results (Architecture §5, AD-13).
WORKER_TOKEN = os.environ.get("WORKER_TOKEN", "")
