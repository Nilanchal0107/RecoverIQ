---
type: technical-doc
doc: 18
status: researching
owner: AI
updated: 2026-12-06
tags: [technical]
---

# Traceability Matrix

> **Status: researching (written by AI on 2026-12-06, pending team review).** Rules: [[Conventions]]. The requirement, feature and test columns come from locked notes. The screen, operation and entity columns use **draft IDs** from the frozen briefs. They are final only when documents 2, 6 and 10 in [[Technical Docs Index]] are written, and those documents may replace them.

**What it settles:** Requirement to feature, screen, API, entity and test.

**Written from:** [[Requirements Index]] (requirement → feature) · [[Feature Catalogue#Draft trace to screens, operations and entities]] (feature → screen, operation, entity) · requirement notes §10 (§4 for R21–R24) (tests) · [[PRD]]

## 1. Matrix

How to read the columns:

- **Screens** `S1`–`S23` are the screen IDs in [[02 UX Brief#Screen inventory]]. They are not the owner decisions `S1`–`S4` in [[Open Questions]].
- **Operations** `O1`–`O44` and **entities** `E1`–`E28` are from [[04 API & Data Brief#Operations]].
- When a requirement has several features, each cell is split by feature (`F4: …`).
- **Tests** are the acceptance-criteria IDs; [[PRD#5. Acceptance criteria]] gives Live, Test and Slide counts.
- **Status** is the requirement note's status, plus any criterion that cannot be checked yet.

| Req | Features | Screens (draft) | Operations (draft) | Entities (draft) | Tests | Status |
|---|---|---|---|---|---|---|
| [[R01 Case Intake\|R1]] | F1 | S12 | O26 | E6, E7, E8, E9 | R01-AC1 – R01-AC6 | R-note locked |
| [[R02 Risk Scoring and Ranked Queue\|R2]] | F2 | S3 | O3, O39 | E8, E9, E25 | R02-AC1 – R02-AC6 | R-note locked |
| [[R03 Channel Decision\|R3]] | F3 | S3, S4 | O3, O5 | E8, E22 | R03-AC1 – R03-AC5 | R-note locked |
| [[R04 Allocation\|R4]] | F4, F15 | F4: S5 · F15: S4, S5, S7, S16 | F4: O11, O12, O13 · F15: O6, O8, O11, O17, O29, O30 | F4: E5, E8, E10, E22 · F15: E11, E21, E22, E27 | R04-AC1 – R04-AC8 | R-note locked |
| [[R05 Agent Mobile App\|R5]] | F5 | S4, S14, S15, S17 | O4, O10 | E8–E16, E19, E27 | R05-AC1 – R05-AC6 | R-note locked |
| [[R06 Visit and Location Tracking\|R6]] | F6 | S15, S16 | O30 | E12, E22, E23 | R06-AC1 – R06-AC6 | R-note locked |
| [[R07 Offline Capability\|R7]] | F7 | S14, S21 | O28, O30 | E23 (carries E8–E14, E21, E28 to the phone) | R07-AC1 – R07-AC7 | R-note locked |
| [[R08 Digital Nudges\|R8]] | F8, F15 | F8: S4, S7, S23 · F15: S4, S5, S7, S16 | F8: O6, O18 · F15: O6, O8, O11, O17, O29, O30 | F8: E11, E21, E22, E28 · F15: E11, E21, E22, E27 | R08-AC1 – R08-AC7 | R-note locked |
| [[R09 Payment Collection and Receipt\|R9]] | F9 | S4, S15, S19, S23 | O7, O30, O32 | E15, E16, E18 | R09-AC1 – R09-AC6 | R-note locked |
| [[R10 Payment Confirmation\|R10]] | F10 | S4 | O32, O33, O34 | E8, E14, E15, E16, E17, E18 | R10-AC1 – R10-AC7 | R-note locked |
| [[R11 Promise-to-Pay and Escalation\|R11]] | F11 | S6, S15, S20 | O14, O15, O16, O30, O35 | E14, E19, E20 | R11-AC1 – R11-AC6 | R-note locked |
| [[R12 Dashboards\|R12]] | F12 | S2 | O2 | E8, E12, E16, E26 | R12-AC1 – R12-AC4 | R-note locked · R12-AC1 part waits on `OQ-09` |
| [[R13 Agent Leaderboard\|R13]] | F13 | S10, S22 | O23 | E5, E11, E16 | R13-AC1 – R13-AC6 | R-note locked |
| [[R14 Learning Loop\|R14]] | F14 | S8 | O19, O20, O36 | E9, E25 | R14-AC1 – R14-AC6 | R-note locked |
| [[R15 Audit and Compliance\|R15]] | F15, F16, F21 | F15: S4, S5, S7, S16 · F16: S11 · F21: S15, S17 | F15: O6, O8, O11, O17, O29, O30 · F16: O24, O25, O37 · F21: O29 | F15: E11, E21, E22, E27 · F16: E22 · F21: E11, E27 | R15-AC1 – R15-AC8 | R-note locked |
| [[R16 Security and Privacy\|R16]] | F17, F21 | F17: S1, S4, S13 · F21: S15, S17 | F17: O1, O9, O27, O37 · F21: O29 | F17: E4, E6, E22, E27 · F21: E11, E27 | R16-AC1 – R16-AC7 | R-note locked · R16-AC7 part waits on `OQ-10` |
| [[R17 Role Permissions\|R17]] | F12, F17 | F12: S2 · F17: S1, S4, S13 | F12: O2 · F17: O1, O9, O27, O37 | F12: E8, E12, E16, E26 · F17: E4, E6, E22, E27 | R17-AC1 – R17-AC6 | R-note locked |
| [[R18 Default Classification\|R18]] | F18 | S8 | O21 | E8, E24 | R18-AC1 – R18-AC5 | R-note locked |
| [[R19 Sentiment View\|R19]] | F19 | S9 | O22, O38, O41 | E13, E26 | R19-AC1 – R19-AC6 | R-note locked |
| [[R20 Borrower Note Capture\|R20]] | F20 | S15, S18 | O30, O31, O40 | E13 | R20-AC1 – R20-AC7 | R-note locked · R20-AC7 waits on `OQ-02` |
| [[R21 Shared Case Record\|R21]] | F5, F7 | F5: S4, S14, S15, S17 · F7: S14, S21 | F5: O4, O10 · F7: O28, O30 | F5: E8–E16, E19, E27 · F7: E23 (carries E8–E14, E21, E28 to the phone) | R21-AC1 – R21-AC7 | R-note locked |
| [[R22 Mobile-First Auditable Scalable\|R22]] | F1, F15, F16, F22 | F1: S12 · F15: S4, S5, S7, S16 · F16: S11 · F22: S2 | F1: O26 · F15: O6, O8, O11, O17, O29, O30 · F16: O24, O25, O37 · F22: O42 | F1: E6, E7, E8, E9 · F15: E11, E21, E22, E27 · F16: E22 · F22: E1, E2, E3 | R22-AC1 – R22-AC5 | R-note locked |
| [[R23 Prototype and Pilot-to-Scale\|R23]] | F22, F23 | F22: S2 · F23: S12 | F22: O42 · F23: O43, O44 | F22: E1, E2, E3 · F23: E6, E7, E8, E22 | R23-AC1 – R23-AC5 | R-note locked · R23-AC5 finals part waits on `Q6`/`S1` |
| [[R24 AI-Driven Approach\|R24]] | F2, F14 | F2: S3 · F14: S8 | F2: O3, O39 · F14: O19, O20, O36 | F2: E8, E9, E25 · F14: E9, E25 | R24-AC1 – R24-AC4 | R-note locked · R24-AC4 waits on evidence (`OQ-01`, `OQ-02`) |

The shared sync push `O30` is listed only against the features that create a phone-side record. It is not listed against every mobile screen ([[Feature Catalogue#Draft trace to screens, operations and entities|Feature Catalogue]]).

## 2. Gaps

**No cell in §1 is empty.** The gaps are decided behaviours that no draft screen, operation or entity carries yet. Each one leaves a part of its row untraced until the named document fills it. The list is the one in [[Feature Catalogue#What the proposed rules need that the drafts lack]]; owners are per document, because no person is named for documents 2, 6 and 10 yet ([[Build Plan]] §3).

| # | Rule | Needs | Missing | Filled by |
|---|---|---|---|---|
| G1 | [[R04 Allocation\|R04-BR2]], BR10 | Branch pin-code upload; "Unmapped pin code" and "Needs attention" lists | Screen, operation | Docs 2, 10 |
| G2 | [[R04 Allocation\|R04-BR8]] | Confirm proposed allocations (`O11` only proposes) | Operation | Doc 10 |
| G3 | [[R03 Channel Decision\|R03-BR2]], BR4 | Track-threshold editor; clear a pinned override | Screen field, operation | Docs 2, 10 |
| G4 | [[R05 Agent Mobile App\|R05-BR4]] | Agent ID card and authorisation letter on the phone | Screen element; fields on `E5` | Docs 2, 6 |
| G5 | [[R06 Visit and Location Tracking\|R06-BR9]] | Visit review queue, `ACCEPTED` / `QUERIED` | Screen, operation; review fields on `E12` | Docs 2, 6, 10 |
| G6 | [[R07 Offline Capability\|R07-BR4]], [[R17 Role Permissions\|R17-BR6]] | Revoke a device | Operation | Doc 10 |
| G7 | [[R08 Digital Nudges\|R08-BR8]] | Demo inbox for `SIMULATED` messages | Screen | Doc 2 |
| G8 | [[R10 Payment Confirmation\|R10-BR5]], BR6 | Reject a cash deposit; pending-payments list | Operation (`O32` only confirms), screen; `REJECTED` state and `POLL` source on `E16` | Docs 2, 6, 10 |
| G9 | [[R11 Promise-to-Pay and Escalation\|R11-BR5]] | Agent follow-up task ("call within 1 day") | Entity | Doc 6 |
| G10 | [[R13 Agent Leaderboard\|R13-BR1]] | Edit fair-score weights and penalties (versioned) | Screen, operation | Docs 2, 10 |
| G11 | [[R14 Learning Loop\|R14-BR5]], BR6 | Hand-drafted weights with maker-checker; "Run learning job now" | Operations | Doc 10 |
| G12 | [[R15 Audit and Compliance\|R15-BR6]], BR10 | Microfinance meeting attendance; agency master table with CSV export ([[Compliance Rules Register#CR-13 Published recovery agency list\|CR-13]]) | Screen, operation, entities | Docs 2, 6, 10 |
| G13 | [[R16 Security and Privacy\|R16-BR6]] | Due-diligence pack and exit export ([[Compliance Rules Register#CR-24 RBI outsourcing due-diligence and exit portability\|CR-24]]) | Operation | Doc 10 |
| G14 | [[R17 Role Permissions\|R17-BR5]] | Create, edit and deactivate users | Screen, operations | Docs 2, 10 |
| G15 | [[R19 Sentiment View\|R19-BR4]], BR6 | Watch-list of rising Negative share; "Run now" | Screen element, operation | Docs 2, 10 |
| G16 | [[R20 Borrower Note Capture\|R20-BR4]], BR7 | Recording consent flag; transcript versions | Fields on `E13`; operation to correct a transcript | Docs 6, 10 |

**Draft entities the decided rules contradict** (document 6 settles each; until then the entity column for these rows is wrong in the places named):

| # | Draft | Decided rule | Rows affected |
|---|---|---|---|
| G17 | `E8`: one `OPEN` case per `E7` | One case per account for life ([[R21 Shared Case Record\|R21-BR6]]) | R1, R21 |
| G18 | `E2`/`E3`: portfolio in the org tree | Portfolio is a loan attribute ([[R22 Mobile-First Auditable Scalable\|R22-BR2]]) | R22, R23 |
| G19 | `E4`: an `ADMIN` role | One-time setup account only ([[R17 Role Permissions\|R17-BR5]]) | R16, R17 |
| G20 | `E10`: an `OPTIMISER` method | Out of v1 ([[R04 Allocation\|R04-BR7]]) | R4 |

**Tests:** every row has its criteria IDs, but [[Test Plan]] (document 15) does not yet say how each one is run. It is filled when that document is written.

## 3. Open questions

- [ ] **Draft IDs:** the screen, operation and entity columns are replaced or confirmed by documents 2 ([[User Flows and Screen Inventory]]), 6 ([[Data Model and Data Dictionary]]) and 10 ([[API Contracts]]). Update this matrix when each is written. Document 2 now proposes screen IDs `W`/`M`/`B` with a column mapping each to its draft `S` ID ([[User Flows and Screen Inventory#2. Screen inventory]]); it gives a screen to G1, G3–G5, G7, G8, G10, G12, G14 and G15. Switch the Screens column when document 2 is locked.
- [ ] **Screen ID clash:** draft screen IDs `S1`–`S4` share their names with owner decisions `S1`–`S4` ([[Conventions]] §5). Document 2 should give screens a distinct prefix.
- [ ] **AC ID scheme:** add `R01-AC1` … to the ID table in [[Conventions]] §5 (owner; also in [[PRD#8. Open questions]]).
- [ ] **Owners for G1–G20:** a person for each of documents 2, 6 and 10, set in [[Build Plan]].

Vault-wide questions go in [[Open Questions]].
