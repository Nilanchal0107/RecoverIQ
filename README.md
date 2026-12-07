# RecoverIQ

Our entry for the Quasar 5.0 hackathon, fintech track: an AI-powered debt-collections platform for banks and NBFCs.

## What is in this repository

| Path | What it is |
|---|---|
| `docs/` | The team's Obsidian vault: research, requirements and the locked technical documents |
| `docs/agents/` | How AI agent skills use this repository (issue tracker, labels, domain docs) |
| `web/` | Manager dashboard prototype (React, Vite), synthetic data only; see `web/README.md` |
| `tools/check_vault_links.py` | Finds broken links and duplicate note names in the vault |
| `AGENTS.md` | Instructions for AI assistants working in this repository |
| `CLAUDE.md` | The same text as `AGENTS.md`, in the file Claude Code reads |
| `CONTRIBUTING.md` | How to pick a ticket, branch, test, review and merge |

The API, database and agent app are built next, beside `web/`.

## Status

The build is split into tickets `TK-01` – `TK-30` ([Build Plan](docs/technical-docs/06-quality-and-delivery/Build%20Plan.md) §3.2). Every acceptance criterion of R01–R23 must pass by **21 Dec 2026** on the hosted site, https://recover-iq-nine.vercel.app/. To write code, read [`CONTRIBUTING.md`](CONTRIBUTING.md).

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
