# Quasar 5.0 2027 — Team Vault

Open this folder in Obsidian: **Open folder as vault** → pick `Quasar-Team`.

## Start here
1. [[Brief]] — the problem, rules and team scope
2. [[Rules]] — event rules
3. [[Research Report]] — the main report (read §2 primers first)
4. [[Decision Log]] — what we decided and why
5. [[Glossary]] — every finance term from first principles (DPD, SMA, NPA, PTP, NBFC, DLT…); linked words in every note open it

## Folders
- `Primers/` — concept explainers to read before building (start with [[Loan Collections in India]])
- `Glossary/` — the finance glossary: a hub ([[Glossary]]) plus 8 chapters (G1–G8), each term explained once
- `research/` — detailed research notes behind the report
- `Build Pack/` — Product, UX, Technical and API & Data briefs
- `Frameworks/` — [[Judge Lens]], [[Idea Scoring]], [[Stress Tests]]
- `sources/` — the original problem statement

Some links inside `Frameworks/` and `Primers/` point to notes that are not in this vault; Obsidian shows them faded. That is expected.

## Team rules (keep links working)
- **Rename or move notes only inside Obsidian.** Obsidian then updates every link to that note. Renaming in a file manager, the terminal or on GitHub breaks links.
- **Make links with `[[ ]]`**: type `[[` and pick the note from the list.
- **Use a unique name for every note.** Two notes called `Notes.md` in different folders confuse links. Use names like `Recovery Agent Apps - Ravi`.
- **Before renaming a note others link to, tell the team**, then sync right away. Otherwise someone else may add new links to the old name.
- **Images and PDFs go in `attachments/`** (Obsidian does this automatically).
- **Pull before you work and sync when you're done.**
- **To find broken links:** open the Graph view or search `[[` in the files; unresolved links appear faded.

## Adding your own research
1. **Make a note:** create it in `research/` in Obsidian. Give it your initials or topic in the name so it's unique, e.g. `05 Competitor Apps - RK`.
2. **Use the template:** copy the layout from `Templates/Research Note.md` (or enable the core **Templates** plugin and set the folder to `Templates`).
3. **Connect it:** add a `[[link]]` from at least one existing note, such as [[Research Report]] or a related primer. Otherwise nobody will find it.
4. **Record decisions:** if your research changes a decision, add a line to [[Decision Log]].
5. **Share it:** run **Git: Commit-and-sync** so the team gets it.
