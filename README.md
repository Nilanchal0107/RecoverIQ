# RecoverIQ

Our entry for the Quasar 5.0 hackathon, fintech track: an AI-powered debt-collections platform for banks and NBFCs.

## What is in this repository

| Path | What it is |
|---|---|
| `docs/` | The team's Obsidian vault: research and, later, technical documents |
| `tools/check_vault_links.py` | Finds broken links and duplicate note names in the vault |
| `CLAUDE.md` | Instructions for AI assistants working in this repository |

Application code will be added beside `docs/`.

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
