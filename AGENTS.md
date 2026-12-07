# RecoverIQ

A debt-collections platform for banks and NBFCs, built for the Quasar 5.0 hackathon (fintech track). The repository currently holds only the documentation vault in `docs/`; application code will sit beside it.

## How to read the vault

`docs/` is an Obsidian vault. Links are `[[Note Name]]` and resolve by file name anywhere under `docs/`, not by path. `[[Note#Heading]]` points at a heading and `[[Note#^id]]` at a block.

1. Start at `docs/Home.md` for the map and `docs/Conventions.md` for the rules. Follow the conventions when writing notes.
2. For any function, read its requirement note in `docs/research-docs/01-requirements/` (`R01` to `R24`), then follow its links to the registers.
3. The registers are the single home of shared facts: `docs/Decision Log.md`, `docs/Assumptions.md`, `docs/Open Questions.md`, `docs/research-docs/04-rules-and-compliance/Compliance Rules Register.md`.

## Rules for working from the vault

- **Check `status` in a note's front matter.** Only `locked` notes are specifications. `stub`, `researching` and `reviewed` notes are not; text under "Current plan (draft)" in a stub is a proposal copied from earlier research.
- **Do not fill gaps with assumptions.** If a fact needed for code or a document is missing, unlabelled, or only in a non-locked note, stop and ask, and record the question in the note's "Open questions" section or in `Open Questions.md`.
- **Live notes win.** Where `research-docs/00-foundation/` or `technical-docs/build-pack/` disagrees with a live note, the live note wins.
- **One fact, one place.** Link to a rule, assumption or decision; do not restate it.
- **Cite IDs** (`R4`, `R04-BR2`, `CR-01`, `AS1`, `D1`) in code comments, commit messages and documents so work traces back to the vault.
- **Never rename or move notes with shell commands** unless every link to them is updated in the same change. Note names must stay unique across the vault.
- **No links to notes outside `docs/`**, and no secrets or real customer data in the vault.
- After changing notes, run `python3 tools/check_vault_links.py` and fix what it reports.

## Fixed constraints

- All 23 must-have requirements are in scope; none may be cut. R24 (AI) is a bonus.
- Budget is ₹0: open-source and free tiers only.
- Demo data is synthetic and must be labelled as synthetic.

## Agent skills

### Issue tracker

GitHub Issues on Nilanchal0107/Quasar-Team. The owner creates issues by hand, and agents only draft them or read them. See `docs/agents/issue-tracker.md`.

### Triage labels

The default five labels (`needs-triage`, `needs-info`, `ready-for-agent`, `ready-for-human`, `wontfix`), applied by the owner. See `docs/agents/triage-labels.md`.

### Domain docs

Single-context: the vault's `Domain Language.md` serves as the glossary and `Decision Log.md` holds the decisions. See `docs/agents/domain.md`.
