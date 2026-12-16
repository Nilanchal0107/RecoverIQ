# Contributing to RecoverIQ

How the team builds RecoverIQ's code. This page only points to the rules; each rule lives in one place in the vault (`docs/`), and the vault wins if the two ever disagree.

## Before you start

1. Read [`AGENTS.md`](AGENTS.md): how to read the vault, which notes are specifications (only `locked` ones), and the fixed constraints.
2. Read [`docs/Conventions.md`](docs/Conventions.md), especially §5 on IDs.
3. For the ticket you build, read each requirement note it names in `docs/research-docs/01-requirements/`, and the locked technical docs those link to.

If a fact you need is missing or only in a non-locked note, stop and ask; don't guess (see `AGENTS.md`).

## Set up

**Web app** (the manager dashboard prototype, synthetic data):

```
cd web
npm install
npm run dev
```

Then open http://localhost:5173. Details: [`web/README.md`](web/README.md).

**API and database** (Docker, Python 3.12):

```
cp .env.example .env          # then edit the placeholder secrets
docker compose up --build     # API on :8000, PostgreSQL + PostGIS on a free port (`docker compose port db 5432`)
docker compose run --rm -e SEED_PASSWORD=<pick one> migrate python -m app.seed   # synthetic demo accounts
```

The API and the migrations use two different database logins (R15-BR4). The API logs in as `recoveriq_api`, which cannot change or delete audit rows. The `migrate` service logs in as the owner, applies the migrations, and stops. The seed also runs in the `migrate` service, because it needs the owner login. The `recoveriq_api` login is made only when the database volume is new. If your volume is older than TK-02, run `docker compose down -v` one time. This deletes your local data.

The API encrypts borrower phone, email, address and loan account number before it stores them (R16-BR3). It needs two keys in `.env`: `PII_ENC_KEY` and `PII_BIDX_KEY`. `.env.example` shows the command that makes a key. The API does not start without them. The tests use their own fixed test keys, so you do not need keys to run the tests.

Online payments use a mock gateway by default (`RAZORPAY_MODE=mock`). It needs no keys and moves no money. A payment link opens a page with the label "Simulated payment". Press the button on this page to pay. The API then runs the same webhook code that a real payment uses. To use Razorpay test mode, set `RAZORPAY_MODE=live` and the three `RAZORPAY_*` values in `.env`. `.env.example` gives the steps.

Messages to borrowers are simulated by default (`SMS_MODE`, `EMAIL_MODE` and `WHATSAPP_MODE` are `mock`). Nothing leaves the server, and each message shows in the demo inbox (W18). To send a real message to a team phone, set the mode to `live`, add the keys, and put the phone on `DEMO_ALLOW_LIST_PHONES`. The API never sends to a number or an inbox that is not on the allow-list (R08-BR8). `.env.example` gives the steps.

Run the web app against it with `VITE_API_BASE_URL=http://localhost:8000` (the default). Tests need a PostgreSQL + PostGIS server, never SQLite (Test Plan §1):

```
cd api && python3 -m venv .venv && .venv/bin/pip install -r requirements-dev.txt
MIGRATION_DATABASE_URL=postgresql://postgres:<POSTGRES_PASSWORD>@localhost:<db port>/postgres \
  DATABASE_URL=postgresql://postgres:<POSTGRES_PASSWORD>@localhost:<db port>/postgres \
  .venv/bin/python -m pytest
```

The tests use the owner login to make a new database for each test. The API under test logs in as a restricted test login, as in production.

`openapi.json` is regenerated with `python -c "import json; from app.main import app; json.dump(app.openapi(), open('../openapi.json','w'), indent=2)"` from `api/`. **Agent app:** setup is added by `TK-13`.

## Code structure

Keep top-level directories (`api/`, `web/`, `docs/`) and root entry files (`openapi.json`, `.env.example`, `docker-compose.yml`) in place (`T-13`). New code follows these layers:

- **Backend (`api/app/`):**
  - `core/` — config, DB connections, error bodies, field crypto/masking, password/JWT primitives. No domain imports.
  - `domain/` — business rules, permissions, scope checks, audit chain, PII views, parsers, and DB services.
  - `routes/` — thin FastAPI routers (request schema → `Depends(require("O.."))` → domain call → response).
  - Top-level entrypoints stay at `app.main` (`uvicorn app.main:app`), `app.migrate`, `app.seed`, and `app.stub_worker` (the demo AI worker, run on the worker laptop with `WORKER_TOKEN`; TK-21).
- **Frontend (`web/src/`):**
  - `api/` — `client.ts` (auth/refresh/fetch), `types.ts`, and domain endpoint modules (`auth.ts`, `users.ts`, `audit.ts`, `imports.ts`).
  - `lib/` — shared IST date/time and error-message helpers (`format.ts`).
  - `components/` — shared shell (`Layout.tsx`), badges (`ui.tsx`), and extracted feature modals/panels.
  - `pages/` — screen composition and state wiring.

## Pick a ticket

- The tickets are `TK-01` … `TK-30`, listed in [Build Plan](docs/technical-docs/06-quality-and-delivery/Build%20Plan.md) §3.2 and as GitHub Issues whose titles start with the ID.
- Only one person writes code at a time. Take the ticket the pick rule in Build Plan §4 gives you, and add the `in-progress` label to it. Issues are not assigned.
- `TK-28` – `TK-30` (R24) start only after the project is ready on 21 Dec.
- To start before the PR you depend on is merged, branch from that PR's branch and rebase once it is merged (Build Plan §4).

## Branch, commit, pull request

One ticket, one branch, one pull request.

- **Branch:** the ticket ID in lowercase, then a few words: `tk-07-score-queue`.
- **Commits and the PR title:** start with the ticket ID and cite the requirement IDs they touch: `TK-07 Rank the queue by score (R2)`.
- **PR body:** `Closes #<issue number>` and the test IDs the ticket completes.

## Test and record

- Automated tests, manual checks and their names follow [Test Plan](docs/technical-docs/06-quality-and-delivery/Test%20Plan.md) §1.
- Run every test ID the ticket lists and post the results on the issue, one PASS line per ID, in the format of Test Plan §1 "Recording results".

## Review and merge

- **Approval:** one teammate who did not build the ticket re-runs its Web and Phone checks, then approves the PR on GitHub. This is a team rule: GitHub does not enforce it on this repository.
- **Merge:** the builder merges once CI is green, every PASS line is posted, and the PR is approved.
- **Done:** as defined in Test Plan §5.

## When something fails

Open a new issue labelled `bug` that names the failed test ID (Test Plan §1). A milestone is not reached while a `bug` issue is open.

## AI coding agents

You may use an AI coding agent. Point it at `AGENTS.md`; you remain responsible for reviewing and testing everything it writes.

## Changing the vault

Follow the "Before you change anything" steps in [`README.md`](README.md) and run `python3 tools/check_vault_links.py` before you push.
