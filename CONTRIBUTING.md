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

**API, database and agent app:** setup steps are added by `TK-01` and `TK-13`. They wait on team tasks `T-12` (version pins) and `T-13` (repository layout) in the [Build Plan](docs/technical-docs/06-quality-and-delivery/Build%20Plan.md) §3.1.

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
