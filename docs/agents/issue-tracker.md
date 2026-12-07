# Issue tracker: GitHub, issues created by hand

Issues live in GitHub Issues on `Nilanchal0107/Quasar-Team`. **The owner creates every issue by hand.** Agents never run `gh issue create`, `gh issue edit`, `gh issue comment`, `gh issue close` or `gh label create`. They draft and the owner publishes.

## Conventions

- **Draft an issue**: give the title and body in a fenced markdown block that the owner can paste. A Build Plan ticket title starts with its TK ID (`TK-07 …`), and the body cites R-IDs and test IDs (see CLAUDE.md).
- **Ticket list**: TK- tickets are also listed in Build Plan §3.2, which is the source the owner works from.
- **Read an issue** (read-only, allowed): `gh issue view <number> --json number,title,body,labels,comments`.
- **List issues** (read-only, allowed): `gh issue list --state open --json number,title,labels`, with `--label` and `--state` filters.
- **Labels, sub-issues, blocking, comments, closing**: write the change in your reply (for example "add `ready-for-agent` to #12", "#14 blocked by #9") for the owner to apply.

## Pull requests as a triage surface

**PRs as a request surface: no.**

## When a skill says "publish to the issue tracker"

Draft the issue as above and hand it to the owner. Do not create it.

## When a skill says "fetch the relevant ticket"

Read it with `gh issue view`, or ask the owner for the issue number or text.

## Wayfinding operations

Used by `/wayfinder`. Follow the GitHub shape (one map issue labelled `wayfinder:map`, child issues, `Blocked by: #n` lines), but draft each map and child for the owner to create, and draft each claim, resolve comment or close as an instruction.
