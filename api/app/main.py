"""The RecoverIQ API. Each route has the operation ID of API Contracts §3 as its `operation_id`.
Each route that needs a signed-in user declares its permission with `require("O..")` (R17-BR4)."""

import asyncio
import logging
from contextlib import asynccontextmanager, suppress

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .core import config, crypto, errors
from .core.db import connect
from .domain import channels, jobs_service, nudges_service, payment_gateway, payments_service
from .routes import (
    agencies,
    agent_auth,
    allocations,
    audit,
    auth,
    calls,
    cases,
    dashboards,
    demo,
    exports,
    followups,
    imports,
    learning,
    leaderboard,
    notes,
    nudges,
    payments,
    pincodes,
    rules,
    sentiment,
    settings,
    sync,
    users,
    visits,
    webhooks,
    worker,
)

logger = logging.getLogger(__name__)


def least_privilege_problem(conn) -> str | None:
    """Return a message if the database user of the API can change audit rows (R15-BR4), else None."""
    row = conn.execute(
        "SELECT has_table_privilege('audit_event', 'UPDATE') OR has_table_privilege('audit_event', 'DELETE') AS bad"
    ).fetchone()
    if row["bad"]:
        return "DATABASE_URL must log in as the restricted API user, which cannot change audit rows (R15-BR4)."
    return None


async def _payment_poller():
    """The first timed job of the API process (AD-13): every 5 minutes, find the payments that the webhook missed."""
    while True:
        await asyncio.sleep(config.PAYMENT_POLL_SECONDS)
        try:
            await asyncio.to_thread(payments_service.poll)
        except Exception as e:  # for example, the database is down: try again in the next cycle
            logger.error("Payment poller failed with %s", type(e).__name__)


async def _hourly_jobs():
    """Judge the promises and move late work up (R11-BR4 to R11-BR6, BR8): at the start, then every hour."""
    while True:
        try:
            await asyncio.to_thread(jobs_service.run)
        except Exception as e:
            logger.error("Hourly jobs failed with %s", type(e).__name__)
        await asyncio.sleep(config.HOURLY_JOBS_SECONDS)


async def _nudge_loop():
    """Send the messages that are due (R08-BR3, BR4): at the start, then every minute."""
    while True:
        try:
            await asyncio.to_thread(nudges_service.run)
        except Exception as e:
            logger.error("Nudge loop failed with %s", type(e).__name__)
        await asyncio.sleep(config.NUDGE_LOOP_SECONDS)


@asynccontextmanager
async def lifespan(_app: FastAPI):
    # Refuse to start with missing settings or with a database user that can change audit rows.
    if not config.DATABASE_URL or not config.JWT_SECRET:
        raise RuntimeError("Set DATABASE_URL and JWT_SECRET (Integration Specs §3).")
    crypto.check_keys()  # the personal-field keys must be present and correct (R16-BR3, R16-BR5)
    with connect() as conn:
        problem = least_privilege_problem(conn) or payment_gateway.settings_problem() or channels.settings_problem()
    if problem:
        raise RuntimeError(problem)
    jobs = [asyncio.create_task(_payment_poller()), asyncio.create_task(_hourly_jobs()),
            asyncio.create_task(_nudge_loop())]
    yield
    for job in jobs:
        job.cancel()
        with suppress(asyncio.CancelledError):
            await job


def create_app(cors_origins: list[str] | None = None) -> FastAPI:
    """Build the FastAPI application with CORS configured for Vercel and localhost (CR-09, AD-16, API Contracts §1)."""
    application = FastAPI(title="RecoverIQ API", lifespan=lifespan)
    errors.install(application)
    # No cookies, so no credentialed requests (API Contracts §1 CORS).
    application.add_middleware(
        CORSMiddleware,
        allow_origins=config.CORS_ALLOWED_ORIGINS if cors_origins is None else cors_origins,
        allow_headers=["Authorization", "Content-Type", "Last-Event-ID"],
        allow_methods=["*"],
    )
    application.include_router(auth.router)
    application.include_router(agent_auth.router)
    application.include_router(users.router)
    application.include_router(audit.router)
    application.include_router(cases.router)
    application.include_router(dashboards.router)
    application.include_router(demo.router)
    application.include_router(exports.router)
    application.include_router(imports.router)
    application.include_router(leaderboard.router)
    application.include_router(rules.router)
    application.include_router(pincodes.router)
    application.include_router(agencies.router)
    application.include_router(settings.router)
    application.include_router(nudges.router)
    application.include_router(allocations.router)
    application.include_router(sync.router)
    application.include_router(payments.router)
    application.include_router(visits.router)
    application.include_router(followups.router)
    application.include_router(calls.router)
    application.include_router(notes.router)
    application.include_router(webhooks.router)
    application.include_router(worker.router)
    application.include_router(sentiment.router)
    application.include_router(learning.router)
    return application


app = create_app()
