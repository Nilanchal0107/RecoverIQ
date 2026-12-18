# RecoverIQ

Our entry for the Quasar 5.0 hackathon, fintech track: an AI-powered debt-collections platform for banks and NBFCs.

## What is in this repository

| Path | What it is |
|---|---|
| `api/` | FastAPI backend, PostgreSQL + PostGIS migrations, and pytest suite |
| `web/` | Manager & executive web app (React, Vite, TypeScript), synthetic data only; see [`web/README.md`](web/README.md) |
| `docs/` | The team's Obsidian vault: research, requirements, and locked technical documents |
| `docs/agents/` | How AI agent skills use this repository (issue tracker, labels, domain docs) |
| `tools/` | Vault link checker (`check_vault_links.py`), gitleaks scan (`secret_scan.sh`), hosting checks (`verify_tk04.sh`), demo reset (`reset_demo.sh`), and TK-27 ops checks: Locust queue load test (`load_test.sh`, `load/`), nightly backup to Azure Blob (`backup.sh`), restore and chain check (`restore_check.sh`), laptop failover (`failover_laptop.sh`) |
| `docker-compose.yml` | Local and Azure VM stack (`db`, `migrate`, `api`, and `caddy` under `hosted` profile) |
| `Caddyfile` | TLS 1.2/1.3 reverse proxy config for the hosted API |
| `openapi.json` | Generated FastAPI OpenAPI specification |
| `.env.example` | Environment variable template (placeholders only) |
| `AGENTS.md` | Instructions for AI assistants working in this repository |
| `CLAUDE.md` | The same text as `AGENTS.md`, in the file Claude Code reads |
| `CONTRIBUTING.md` | Setup, code structure conventions, branching, testing, and PR workflow |

The mobile agent app is added in `TK-13`.

## Folder structure

```text
RecoverIQ/
├── api/
│   ├── app/
│   │   ├── main.py                # FastAPI app factory, lifespan checks, CORS, router mounting
│   │   ├── migrate.py             # SQL migration runner (`python -m app.migrate`)
│   │   ├── seed.py                # Synthetic demo lender & users (`python -m app.seed`)
│   │   ├── core/                  # Config, DB connections, errors, AES-GCM/HMAC crypto, masking, JWT/Argon2
│   │   ├── domain/                # Business rules, permissions, scope, PII view, audit chain, services & parsers
│   │   └── routes/                # Thin FastAPI routers (auth, users, cases, audit, imports, demo)
│   ├── db-init/                   # Postgres init script creating the restricted `recoveriq_api` role
│   ├── migrations/                # Ordered SQL migrations (`0001_*.sql` …)
│   ├── tests/                     # Pytest integration suite against PostgreSQL + PostGIS (`test_r01` … `test_r23`)
│   ├── Dockerfile
│   ├── pyproject.toml             # Ruff lint/format configuration
│   ├── requirements.txt
│   └── requirements-dev.txt
├── web/
│   ├── public/
│   ├── src/
│   │   ├── main.tsx               # App entry and React Router routes
│   │   ├── styles.css
│   │   ├── api/                   # Fetch client with refresh mutex (`client.ts`), types, and domain API modules
│   │   ├── lib/                   # Shared IST date/time and API error formatters (`format.ts`)
│   │   ├── components/            # Shared shell (`Layout.tsx`), badges (`ui.tsx`), and feature modals (`users/`)
│   │   ├── pages/                 # Screen components (live `W01`/`W14`/`W15`/`W16` and mock prototype screens)
│   │   └── data/                  # Synthetic prototype fixtures (`mock.ts`)
│   ├── package.json
│   ├── tsconfig.json
│   ├── vercel.json                # Vercel SPA rewrite rules
│   └── vite.config.ts
├── docs/                          # Obsidian vault (open `docs/` as the vault root)
├── tools/                         # vault, secret and hosting checks; demo reset; load test, backup, restore, failover
├── .github/workflows/ci.yml       # CI jobs: `api`, `web`, and `secret-scan`
├── Caddyfile
├── docker-compose.yml
├── openapi.json
├── .env.example
├── AGENTS.md
└── CONTRIBUTING.md
```

## Status

The build is split into tickets `TK-01` – `TK-30` ([Build Plan](docs/technical-docs/06-quality-and-delivery/Build%20Plan.md) §3.2). Every acceptance criterion of R01–R23 must pass by **21 Dec 2026** on the hosted site, https://recover-iq-nine.vercel.app/. To set up and write code, read [`CONTRIBUTING.md`](CONTRIBUTING.md).

## Opening the vault

1. Install [Obsidian](https://obsidian.md).
2. Choose **Open folder as vault** and pick the `docs` folder (not the repository root).
3. Open the note called **Home**.

If you opened the repository root as a vault before 13 Nov 2026, close that vault and open `docs` instead.

## Before you change anything

Read `docs/Conventions.md`. The short version:

- Rename and move notes only inside Obsidian, so links keep working.
- Give every note a unique name.
- Link only to notes inside the vault.
- Pull before you work, run `python3 tools/check_vault_links.py`, then sync when you are done.
