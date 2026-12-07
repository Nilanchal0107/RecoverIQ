# Domain Docs

How the engineering skills should consume this repo's domain documentation. The layout is single-context: the domain docs are the Obsidian vault in `docs/`, not a root `GLOSSARY.md` or `docs/adr/`. Do not create either of those.

## Before exploring, read these

- **`docs/Domain Language.md`**: the agreed terms. It plays the role of `GLOSSARY.md`.
- **`docs/Decision Log.md`**: decisions, with the owner's words. It plays the role of `docs/adr/`. Read the rows that touch the area you are about to work in, and remember that later rows supersede earlier ones.
- For any function, also read its requirement note in `docs/research-docs/01-requirements/` and follow the vault rules in `CLAUDE.md` (only `locked` notes are specifications).

## Use the agreed vocabulary

When your output names a domain concept (in an issue title, a refactor proposal, a hypothesis or a test name), use the term as `Domain Language.md` defines it. Don't drift to the words it lists under _Avoid_.

If the term you need is missing, either you are inventing language the project doesn't use (reconsider) or there is a real gap. In that case, propose the entry in `Domain Language.md`'s format (`/domain-modeling`, `/grill-with-docs`) and add it only when the owner agrees. The teaching explanation goes in the Glossary chapters, not there.

## Recording decisions

A new decision goes in as a row in `Decision Log.md` (Date | Decision | Owner's words | Notes), not as an ADR file. Mark rows it replaces as superseded.

## Flag decision conflicts

If your output contradicts a row in the Decision Log, say so explicitly rather than silently overriding it:

> _Contradicts Decision Log 2026-12-04 (stack), but worth reopening because…_

After editing vault notes, run `python3 tools/check_vault_links.py`.
