---
type: conventions
updated: 2026-11-18
tags: [conventions]
---

# Conventions

The vault has one purpose: when someone (a teammate or an AI) writes code or a document, every fact they need is written down, in one place, with a label saying how far to trust it. These rules exist to keep that true.

## 1. One fact, one place

Each rule, number or definition lives in exactly one note. Every other note links to it and does not restate it.

- A compliance rule lives in [[Compliance Rules Register]].
- An assumption lives in [[Assumptions]].
- A decision lives in [[Decision Log]].
- A business rule for a function lives in that requirement's note.
- The agreed word for a project term lives in [[Domain Language]]. Its full explanation lives in the glossary chapters (G1–G8).

If you find the same fact in two live notes, keep one and replace the other with a link.

## 2. Frozen and live notes

Everything in `research-docs/00-foundation` and `technical-docs/build-pack` is the first research pass, frozen on 2026-11-10. Read it, link to it and cite it, but do not edit it. `glossary` and `primers` are reference material; fix mistakes, but new research does not go there. AI skills write new terms to [[Domain Language]], never to `glossary` and never to a `GLOSSARY.md` file.

New research goes into the live notes (folders `01` to `07` and the registers). Where a live note disagrees with a frozen one, the live note wins.

## 3. Label every claim

A statement in a live note is one of three things:

| Kind | How to mark it |
|---|---|
| Sourced fact | A source link straight after it: `[[Research Report#^src-12\|12]]` or `[[Sources#^src-101\|101]]` |
| Decision | A link to [[Decision Log]] |
| Assumption | Its ID, linked: `[[Assumptions#AS1 Allocation basis\|AS1]]` |

Anything with no label is a gap. Do not build on it. Add it to the note's open questions or to [[Open Questions]].

## 4. Status

Every live note has a `status` field in its properties.

| Status | Meaning | Can code be written from it? |
|---|---|---|
| `stub` | Structure only, or copied from the frozen research | No |
| `researching` | Someone is filling it in; `owner` says who | No |
| `reviewed` | Complete, and a second teammate has read it | No |
| `locked` | The team agreed it; no open questions remain | Yes |

A note can be `locked` only when every section is filled in or says "Not applicable", and its open questions are all ticked. A question the team cannot answer from its own desk is ticked as moved, not left open: a **team task** (something to build, measure or download) moves to [[Build Plan]] §3 with its ID; a question that needs **an outsider** (organisers, field interviews, a pilot lender, legal advice, a logged-in account) moves to [[Open Questions]] and is covered by a named assumption in [[Assumptions]]. Owner decisions and public facts must be answered before locking (decided 2026-12-06). To change a locked note, tell the team, set it back to `reviewed`, make the change, and add a line to [[Decision Log]].

Update the `updated` date whenever you change a note's content.

## 5. IDs

Cite these IDs in notes, commit messages and code comments. Never reuse or renumber one.

| ID | Means | Lives in |
|---|---|---|
| R1–R24 | Requirements from the problem statement | [[Requirements Index]] |
| R04-BR1 | A business rule inside a requirement | That requirement's note, section 3 |
| R01-AC1 | An acceptance criterion inside a requirement; also the test ID | That requirement's note, section 10 |
| CR-01 … | Compliance rules | [[Compliance Rules Register]] |
| AS1 … | Assumptions | [[Assumptions]] |
| Q1–Q8 | Questions for the organisers | [[Open Questions]] |
| S1–S4 | Decisions waiting for the owner | [[Open Questions]] |
| OQ-01 … | Research questions | [[Open Questions]] |
| D1–D10 | Differentiators | [[Differentiator Register]] |
| W01 …, M01 …, B01 … | Screens: web, mobile (agent app), borrower | [[User Flows and Screen Inventory]] |
| E1 … | Data entities | [[Data Model and Data Dictionary]] |
| T-01 … | Team tasks (not code) | [[Build Plan]] §3.1 |
| TK-01 … | Build tickets; each GitHub Issue title starts with its ID | [[Build Plan]] §3.2 |
| P1–P6 | Customers | [[Customers Index]] |
| F1–F23 | Draft features | [[01 Product Brief]] |
| J1–J5 | Draft user journeys | [[02 UX Brief]] |
| K1–K21 | Weaknesses found by the stress test | [[04 Stress Test]] |
| 1–83, 101 … | Sources | [[Research Report]], [[Sources]] |

Requirement note names use two digits (`R04 Allocation`) so they sort correctly. In text, write `R4`.

## 6. Names and links

- **Every note name is unique across the whole vault.** Links find notes by name, not by folder.
- **Link with `[[ ]]`.** Type `[[` and pick the note from the list.
- **Link only to notes inside this vault.** A link to a note in someone's personal vault is broken for everyone else. Copy the content in, or write the name as plain text.
- **Rename and move notes only inside Obsidian.** Obsidian then updates every link. Renaming in a file manager, a terminal or on GitHub breaks links.
- **Before renaming a note that others link to, tell the team**, then sync straight away.
- **Do not rename a heading that other notes link to** (register headings such as `AS1 Allocation basis` or `CR-01 Contact window`).
- **Images and PDFs go in `attachments`.** Obsidian does this automatically.
- **Never put a password, API key or real customer data in the vault.**

Run `python3 tools/check_vault_links.py` from the repository root before you sync. It lists broken links and duplicate note names.

## 7. Adding research

1. Find the note the research belongs in. For a function, that is its requirement note. Start from [[Home]].
2. If no note fits, create one from the matching template in `templates` (Requirement, Quality Requirement, Customer, Competitor, Rulebook, Integration, or the general Research Note). Enable the core **Templates** plugin once in Obsidian's settings to insert them.
3. Set `status: researching` and put your name in `owner`.
4. Write findings into the sections, labelling each claim (rule 3). Add new sources to [[Sources]].
5. Link the note from its folder's index note so others can find it.
6. If the research changes a decision, add a line to [[Decision Log]]. If it settles an assumption or a question, update [[Assumptions]] or [[Open Questions]].
7. Pull before you start and sync when you finish.

## 8. From research to technical docs

Technical docs are written from `locked` research notes and never introduce a new fact. If writing one reveals a missing fact, it goes back into the research note first. [[Technical Docs Index]] shows which research feeds which document.
