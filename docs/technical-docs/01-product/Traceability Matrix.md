---
type: technical-doc
doc: 18
status: locked
owner: AI
updated: 2026-12-17
tags: [technical]
---

# Traceability Matrix

> **Status: locked (written by AI on 2026-12-06; IDs switched to the locked documents on 2026-12-07). Locked by the owner on 2026-12-07 ([[Decision Log]]).** Rules: [[Conventions]]. Every column now comes from a locked note; no draft ID remains.

**What it settles:** Requirement to feature, screen, API, entity, timed job and test.

**Written from:** [[Requirements Index]] (requirement → feature) · [[User Flows and Screen Inventory#2. Screen inventory]] (screens) · [[API Contracts]] (operations) · [[Data Model and Data Dictionary#3. Data dictionary]] (entities) · [[Event Catalogue#Timed jobs that emit the events above]] (jobs) · requirement notes §10 (§4 for R21–R24) (tests) · [[PRD]]

## 1. Matrix

How to read the columns:

- **Screens** are `W` (web), `M` (agent app) and `B` (borrower-facing) from [[User Flows and Screen Inventory#2. Screen inventory]]. That note's **Draft** column maps each one back to the old `S` IDs.
- **Operations** are from [[API Contracts]]. `O1`–`O44` keep their draft numbers, except:
  - `O39`–`O41` (AI service endpoints) are replaced by the worker endpoints `O95`–`O98`;
  - `O34`–`O38` (poller, breach, learning, retention and sentiment jobs) are not endpoints; they are in the **Timed jobs** column.
- **Entities** are from [[Data Model and Data Dictionary]]. `E1`–`E28` keep their draft numbers; `E29` onwards are new.
- **Timed jobs** are the scheduler jobs in [[Event Catalogue#Timed jobs that emit the events above]].
- Each cell lists the IDs for the whole requirement. Which feature owns which ID is in [[Feature Catalogue]].
- **Tests** are the acceptance-criteria IDs, which are also the test IDs in [[Test Plan]]; [[PRD#5. Acceptance criteria]] gives Live, Test and Slide counts.
- **Status** is the requirement note's status, plus any criterion that cannot be checked yet.
- **How the cells were filled:** the draft IDs mapped to their final IDs, plus every screen, operation and entity whose locked note cites the requirement (the Requirements column of the screen inventory, the rule column of each operation, the citation line under each entity).

| Req | Features | Screens | Operations | Entities | Timed jobs | Tests | Status |
|---|---|---|---|---|---|---|---|
| [[R01 Case Intake\|R1]] | F1 | W15 | O26, O43, O90 | E6, E7, E8, E9, E20, E29 | — | R01-AC1 – R01-AC6 | R-note locked |
| [[R02 Risk Scoring and Ranked Queue\|R2]] | F2 | W03, W04, W11, M03 | O3 | E8, E9, E25 | DPD ageing and rescore | R02-AC1 – R02-AC6 | R-note locked |
| [[R03 Channel Decision\|R3]] | F3 | W03, W04, W11 | O3, O5, O17, O50, O94 | E8, E21, E22, E25 | — | R03-AC1 – R03-AC5 | R-note locked |
| [[R04 Allocation\|R4]] | F4, F15 | W04, W05, W06, W10, M02, M04 | O3, O6, O8, O11, O12, O13, O17, O29, O30, O60, O62, O63, O64, O65, O82 | E5, E8, E10, E11, E21, E22, E23, E27, E30 | No-activity check | R04-AC1 – R04-AC8 | R-note locked |
| [[R05 Agent Mobile App\|R5]] | F5 | W04, M02, M03, M05, M06, M14, M15 | O4, O10, O29 | E5, E8, E9, E10, E11, E12, E13, E14, E15, E16, E19, E27, E33 | — | R05-AC1 – R05-AC6 | R-note locked |
| [[R06 Visit and Location Tracking\|R6]] | F6 | W09, M03, M04 | O30, O69, O70 | E12, E20, E22, E23, E40 | — | R06-AC1 – R06-AC6 | R-note locked |
| [[R07 Offline Capability\|R7]] | F7 | W16, M01, M02, M03, M12 | O27, O28, O30, O83, O84 | E8, E9, E10, E11, E12, E13, E14, E21, E23, E28, E32, E34 | — | R07-AC1 – R07-AC8 | R-note locked |
| [[R08 Digital Nudges\|R8]] | F8, F15 | W04, W05, W10, W18, M04, B01 | O6, O8, O11, O17, O18, O29, O30, O74, O75, O91, O99, O100, O101, O102, O103 | E6, E11, E18, E21, E22, E27, E28, E40, E41 | Nudge send loop | R08-AC1 – R08-AC7 | R-note locked |
| [[R09 Payment Collection and Receipt\|R9]] | F9 | W04, W08, M03, M08, B01, B02, B03 | O7, O30, O32, O68, O105, O107 | E15, E16, E18 | — | R09-AC1 – R09-AC6 | R-note locked |
| [[R10 Payment Confirmation\|R10]] | F10 | W04, W08, B03 | O32, O33, O66, O67, O106 | E8, E14, E15, E16, E17, E18, E20 | Payment poller · Deposit deadline | R10-AC1 – R10-AC7 | R-note locked |
| [[R11 Promise-to-Pay and Escalation\|R11]] | F11 | W04, W07, W19, M02, M03, M09, M10 | O14, O15, O16, O30, O52, O54, O71 | E14, E19, E20, E34, E40 | Promise breach · Escalation ageing · Dispute ageing | R11-AC1 – R11-AC6 | R-note locked |
| [[R12 Dashboards\|R12]] | F12 | W02, W19 | O2, O18, O49 | E8, E12, E16, E26, E40 | — | R12-AC1 – R12-AC4 | R-note locked · R12-AC1 part waits on `OQ-09` |
| [[R13 Agent Leaderboard\|R13]] | F13 | W13, M13 | O18, O23, O79 | E5, E11, E15, E16, E40 | — | R13-AC1 – R13-AC6 | R-note locked |
| [[R14 Learning Loop\|R14]] | F14 | W11 | O19, O20, O76, O77 | E8, E9, E25, E39 | Learning labels / proposal | R14-AC1 – R14-AC6 | R-note locked |
| [[R15 Audit and Compliance\|R15]] | F15, F16, F21 | W04, W05, W07, W10, W14, W17, M03, M04, M05, M06, M11, B01 | O1, O6, O8, O9, O11, O17, O24, O25, O29, O30, O44, O46, O85, O88, O94 | E10, E11, E12, E20, E21, E22, E27, E35, E36 | Agency list reminder | R15-AC1 – R15-AC8 | R-note locked |
| [[R16 Security and Privacy\|R16]] | F17, F21 | W01, W04, W14, W19, M01, M03, M05, M06 | O1, O9, O18, O27, O29, O56, O57, O92, O95 | E4, E6, E8, E11, E22, E27, E40 | Retention purge | R16-AC1 – R16-AC7 | R-note locked · R16-AC7 part waits on `OQ-10` |
| [[R17 Role Permissions\|R17]] | F12, F17 | W01, W02, W04, W16, M01 | O1, O2, O3, O9, O18, O27, O45, O47, O48, O80, O81, O82, O84, O89 | E1, E3, E4, E6, E8, E12, E16, E22, E26, E27, E32, E40 | — | R17-AC1 – R17-AC6 | R-note locked |
| [[R18 Default Classification\|R18]] | F18 | W03, W04, W11, M03 | O21, O73 | E8, E24 | DPD ageing and rescore · Default-rule job | R18-AC1 – R18-AC5 | R-note locked |
| [[R19 Sentiment View\|R19]] | F19 | W02, W04, W12, M03 | O22, O78 | E6, E13, E26, E37, E41 | Sentiment batch | R19-AC1 – R19-AC6 | R-note locked |
| [[R20 Borrower Note Capture\|R20]] | F20 | W04, M03, M07 | O30, O31, O57, O58, O59, O97, O98 | E13, E38 | — | R20-AC1 – R20-AC7 | R-note locked · R20-AC7 waits on `OQ-02` |
| [[R21 Shared Case Record\|R21]] | F5, F7 | W03, W04, M02, M03, M05, M06, M12 | O4, O10, O28, O30, O51, O52, O53 | E8, E9, E10, E11, E12, E13, E14, E15, E16, E19, E21, E23, E27, E28 | — | R21-AC1 – R21-AC7 | R-note locked |
| [[R22 Mobile-First Auditable Scalable\|R22]] | F1, F15, F16, F22 | W02, W04, W05, W10, W14, W15, M04 | O6, O8, O11, O17, O24, O25, O26, O29, O30, O42, O104 | E1, E2, E3, E6, E7, E8, E9, E11, E21, E22, E27 | — | R22-AC1 – R22-AC5 | R-note locked |
| [[R23 Prototype and Pilot-to-Scale\|R23]] | F22, F23 | W02, W15 | O42, O43, O44, O47 | E1, E2, E3, E6, E7, E8, E22 | — | R23-AC1 – R23-AC5 | R-note locked · R23-AC5 finals part waits on `Q6`/`S1` |
| [[R24 AI-Driven Approach\|R24]] | F2, F14 | W03, W11 | O3, O19, O20, O95, O96, O97 | E8, E9, E25, E37 | — | R24-AC1 – R24-AC4 | R-note locked · R24-AC4 waits on evidence (`OQ-01`, `OQ-02`) |

The shared sync calls `O28` (pull) and `O30` (push) carry every phone-side record; they are listed against the requirements whose rows create or need those records, not against every mobile screen.

## 2. Gaps

**All closed.** Gaps `G1`–`G20` were behaviours the drafts did not carry, or draft entities the rules contradicted. Each is now carried by a locked document:

| # | Rule | Closed by |
|---|---|---|
| G1 | [[R04 Allocation\|R04-BR2]], BR10: branch pin-code upload, "Unmapped" and "Needs attention" lists | W05, W06 · `O64`, `O65` · `E30` |
| G2 | [[R04 Allocation\|R04-BR8]]: confirm proposed allocations | `O60` |
| G3 | [[R03 Channel Decision\|R03-BR2]], BR4: track threshold; clear a pinned override | W11 · `O17`, `O94` (threshold in `E21`) · `O50` |
| G4 | [[R05 Agent Mobile App\|R05-BR4]]: agent ID card and letter | M14 · fields on `E5` |
| G5 | [[R06 Visit and Location Tracking\|R06-BR9]]: visit review | W09 · `O69`, `O70` · review fields on `E12` |
| G6 | [[R07 Offline Capability\|R07-BR4]], [[R17 Role Permissions\|R17-BR6]]: revoke a device | W16 · `O83`, `O84` · `E32` |
| G7 | [[R08 Digital Nudges\|R08-BR8]]: demo inbox | W18 · `O91` |
| G8 | [[R10 Payment Confirmation\|R10-BR5]], BR6: reject a deposit; pending payments | W08 · `O66`, `O67` · `E16` states |
| G9 | [[R11 Promise-to-Pay and Escalation\|R11-BR5]]: agent follow-up task | `E34` |
| G10 | [[R13 Agent Leaderboard\|R13-BR1]]: fair-score weights | W13 · `O18` (key in `E40`) |
| G11 | [[R14 Learning Loop\|R14-BR5]], BR6: hand-drafted weights; "Run now" | W11 · `O76`, `O77` |
| G12 | [[R15 Audit and Compliance\|R15-BR6]], BR10: microfinance attendance; agency list | M11, W17 · `O85`, `O88` · `E35`, `E36` |
| G13 | [[R16 Security and Privacy\|R16-BR6]]: due-diligence and exit pack | W19 · `O92` |
| G14 | [[R17 Role Permissions\|R17-BR5]]: manage users | W16 · `O80`–`O82` |
| G15 | [[R19 Sentiment View\|R19-BR4]], BR6: watch-list; "Run now" | W12 · `O78` |
| G16 | [[R20 Borrower Note Capture\|R20-BR4]], BR7: consent flag; transcript versions | `E13`, `E38` · `O58`, `O59` |
| G17 | One case per account for life ([[R21 Shared Case Record\|R21-BR6]]) | `E8` `UNIQUE(loan_account_id)` |
| G18 | Portfolio is a loan attribute ([[R22 Mobile-First Auditable Scalable\|R22-BR2]]) | `E2`, `E3`, `E7` |
| G19 | One-time setup account, no `ADMIN` role ([[R17 Role Permissions\|R17-BR5]]) | `E4` role `SETUP` |
| G20 | No `OPTIMISER` in v1 ([[R04 Allocation\|R04-BR7]]) | `E10` method `GREEDY` or `MANUAL` |

## 3. Open questions

- [x] **Draft IDs:** replaced by the IDs of the locked documents 2, 6 and 10 (2026-12-07).
- [x] **Screen ID clash:** screens now use `W`, `M` and `B`, so no screen ID clashes with owner decisions `S1`–`S4`.
- [x] **AC ID scheme:** `R01-AC1` … is in the ID table in [[Conventions]] §5.
- [x] **Owners for G1–G20:** no longer needed; every gap is closed by a locked document (§2).

Vault-wide questions go in [[Open Questions]].
