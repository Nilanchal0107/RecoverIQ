---
type: index
status: researching
owner: AI
updated: 2026-12-05
tags: [features]
---

# Feature Catalogue

> **Status: researching (drafted by AI on 2026-12-01, pending teammate review).** Index of the 23 draft features (`F1`–`F23`) from [[01 Product Brief#Features|Product Brief › Features]], mapped to [[Requirements Index|R1–R24]]. Details, business rules, compliance rules, and acceptance criteria live in each requirement note and [[Compliance Rules Register]] rather than here (`one fact, one place` in [[Conventions]] §1). Features stay **draft** until their parent requirement notes are `locked` ([[Conventions]] §4).

## To do before locking

- [ ] Confirm or revise each feature (`F1`–`F23`) once its parent requirement notes (`R1`–`R24`) are `locked`.
- [ ] Review candidate additions below when locking the linked requirement notes (without renumbering `F1`–`F23` per [[Conventions]] §5).
- [ ] Decide whether this catalogue stays here, in [[01 Product Brief]], or moves into Document 1 (PRD) in [[Technical Docs Index]].
  - **Proposal (AI, 2026-12-05):** it stays here as the one home of `F1`–`F23` and their trace. [[PRD]] §4 links to it per requirement instead of copying the table ([[Conventions]] §1); [[01 Product Brief]] is frozen and cannot take changes.

## Draft features (`F1`–`F23`)

| F-id | Short name | Requirement(s) |
|---|---|---|
| F1 | Case intake | [[R01 Case Intake\|R1]], [[R22 Mobile-First Auditable Scalable\|R22]] |
| F2 | Risk scoring with reasons | [[R02 Risk Scoring and Ranked Queue\|R2]], [[R24 AI-Driven Approach\|R24]] |
| F3 | Channel decision | [[R03 Channel Decision\|R3]] |
| F4 | Allocation and reassignment | [[R04 Allocation\|R4]] |
| F5 | Agent worklist and case timeline | [[R05 Agent Mobile App\|R5]], [[R21 Shared Case Record\|R21]] |
| F6 | GPS visit check-in | [[R06 Visit and Location Tracking\|R6]] |
| F7 | Offline outbox sync | [[R07 Offline Capability\|R7]], [[R21 Shared Case Record\|R21]] |
| F8 | Nudge orchestrator | [[R08 Digital Nudges\|R8]] |
| F9 | Payment collection and receipts | [[R09 Payment Collection and Receipt\|R9]] |
| F10 | Gateway confirmation and ledger | [[R10 Payment Confirmation\|R10]] |
| F11 | PTP, escalation and disputes | [[R11 Promise-to-Pay and Escalation\|R11]] |
| F12 | Role dashboards | [[R12 Dashboards\|R12]], [[R17 Role Permissions\|R17]] |
| F13 | Fair leaderboard and progress | [[R13 Agent Leaderboard\|R13]] |
| F14 | Learning loop | [[R14 Learning Loop\|R14]], [[R24 AI-Driven Approach\|R24]] |
| F15 | Compliance Guard and evidence pack | [[R15 Audit and Compliance\|R15]], [[R08 Digital Nudges\|R8]], [[R04 Allocation\|R4]], [[R22 Mobile-First Auditable Scalable\|R22]] |
| F16 | Hash-chained audit log | [[R15 Audit and Compliance\|R15]], [[R22 Mobile-First Auditable Scalable\|R22]] |
| F17 | RBAC, masking, encryption and retention | [[R16 Security and Privacy\|R16]], [[R17 Role Permissions\|R17]] |
| F18 | Default classification rule | [[R18 Default Classification\|R18]] |
| F19 | Sentiment pipeline and map | [[R19 Sentiment View\|R19]] |
| F20 | Borrower note capture and STT | [[R20 Borrower Note Capture\|R20]] |
| F21 | Telephony bridge *(pending `S2`)* | [[R15 Audit and Compliance\|R15]], [[R16 Security and Privacy\|R16]] |
| F22 | Multi-tenant hierarchy and deployment | [[R22 Mobile-First Auditable Scalable\|R22]], [[R23 Prototype and Pilot-to-Scale\|R23]] |
| F23 | Seed data and demo controls | [[R23 Prototype and Pilot-to-Scale\|R23]] |

Cross-references: [[Customers Index|personas (`P1`–`P6`)]], [[Differentiator Register|differentiators (`D1`–`D10`)]], [[02 UX Brief#Screen inventory|UX screens (`S1`–`S23`)]], [[04 API & Data Brief#Operations|API operations (`O1`–`O44`)]], and [[04 Stress Test|stress-test fixes (`K1`–`K21`)]]. For the reverse mapping (`R1`–`R24` → `F1`–`F23`), see [[Requirements Index]].

## Draft trace to screens, operations and entities

> **Proposed by AI on 2026-12-05 (input to [[Traceability Matrix]]), not decided.** Read off the frozen drafts: screens `S1`–`S23` from [[02 UX Brief#Screen inventory|02 UX Brief › Screen inventory]] ("Actions → F" column), operations `O1`–`O44` and entities `E1`–`E28` from [[04 API & Data Brief#Operations|04 API & Data Brief › Operations]]. Trimmed by hand where the shared sync push (`O30`) would list every mobile screen and entity against every feature. Test IDs are the acceptance criteria `R01-AC1` … in each requirement note's §10 (§4 for R21–R24). The IDs are frozen-draft IDs until documents 2, 6 and 10 in [[Technical Docs Index]] are written; those documents confirm or replace them.

| F-id | Screens | Operations | Entities |
|---|---|---|---|
| F1 | S12 | O26 | E6, E7, E8, E9 |
| F2 | S3 | O3, O39 | E8, E9, E25 |
| F3 | S3, S4 | O3, O5 | E8, E22 |
| F4 | S5 | O11, O12, O13 | E5, E8, E10, E22 |
| F5 | S4, S14, S15, S17 | O4, O10 | E8–E16, E19, E27 |
| F6 | S15, S16 | O30 | E12, E22, E23 |
| F7 | S14, S21 | O28, O30 | E23 (carries E8–E14, E21, E28 to the phone) |
| F8 | S4, S7, S23 | O6, O18 | E11, E21, E22, E28 |
| F9 | S4, S15, S19, S23 | O7, O30, O32 | E15, E16, E18 |
| F10 | S4 | O32, O33, O34 | E8, E14, E15, E16, E17, E18 |
| F11 | S6, S15, S20 | O14, O15, O16, O30, O35 | E14, E19, E20 |
| F12 | S2 | O2 | E8, E12, E16, E26 |
| F13 | S10, S22 | O23 | E5, E11, E16 |
| F14 | S8 | O19, O20, O36 | E9, E25 |
| F15 | S4, S5, S7, S16 | O6, O8, O11, O17, O29, O30 | E11, E21, E22, E27 |
| F16 | S11 | O24, O25, O37 | E22 |
| F17 | S1, S4, S13 | O1, O9, O27, O37 | E4, E6, E22, E27 |
| F18 | S8 | O21 | E8, E24 |
| F19 | S9 | O22, O38, O41 | E13, E26 |
| F20 | S15, S18 | O30, O31, O40 | E13 |
| F21 | S15, S17 | O29 | E11, E27 |
| F22 | S2 | O42 | E1, E2, E3 |
| F23 | S12 | O43, O44 | E6, E7, E8, E22 |

### What the proposed rules need that the drafts lack

The wave 2–4 proposals in the requirement notes add behaviour with no screen, operation or entity in the frozen drafts. Each becomes an empty cell in [[Traceability Matrix]] §2 until documents 2, 6 and 10 give it one. No IDs are assigned here.

| Proposed rule | Needs | Missing from the drafts |
|---|---|---|
| [[R04 Allocation\|R4]]-BR2, BR10 | Branch pin-code upload; "Unmapped pin code" and "Needs attention" lists | Screen and operation |
| [[R04 Allocation\|R4]]-BR8 | Confirm proposed allocations (`O11` only proposes) | Operation |
| [[R03 Channel Decision\|R3]]-BR2, BR4 | Track-threshold editor; clear a pinned override | Screen field and operation |
| [[R05 Agent Mobile App\|R5]]-BR4 | Agent ID card and authorisation letter on the phone | Screen element, entity fields on `E5` |
| [[R06 Visit and Location Tracking\|R6]]-BR9 | Visit review queue, `ACCEPTED` / `QUERIED` | Screen, operation, `E12` review fields |
| [[R07 Offline Capability\|R7]]-BR4, [[R17 Role Permissions\|R17]]-BR6 | Revoke a device (`OQ-17`) | Operation |
| [[R08 Digital Nudges\|R8]]-BR8 | Demo inbox for `SIMULATED` messages | Screen |
| [[R10 Payment Confirmation\|R10]]-BR5, BR6 | Reject a cash deposit; pending-payments list | Operation (`O32` only confirms); screen; `REJECTED` state and `POLL` source on `E16` |
| [[R11 Promise-to-Pay and Escalation\|R11]]-BR5 | Agent follow-up task ("call within 1 day") | Entity |
| [[R13 Agent Leaderboard\|R13]]-BR1 | Edit fair-score weights and penalties (versioned) | Screen and operation |
| [[R14 Learning Loop\|R14]]-BR5, BR6 | Hand-drafted weights with maker-checker; "Run learning job now" | Operations |
| [[R15 Audit and Compliance\|R15]]-BR6, BR10 | Microfinance meeting attendance; agency master table with CSV export (`CR-13`) | Screen, operation, entities |
| [[R16 Security and Privacy\|R16]]-BR6 | Due-diligence pack and exit export (`CR-24`) | Operation |
| [[R17 Role Permissions\|R17]]-BR5 | Create, edit and deactivate users | Screen and operations |
| [[R19 Sentiment View\|R19]]-BR4, BR6 | Watch-list of rising Negative share; "Run now" | Screen element and operation |
| [[R20 Borrower Note Capture\|R20]]-BR4, BR7 | Recording consent flag; transcript versions | `E13` fields; operation to correct a transcript |

Draft entities that the proposals contradict, for document 6 to settle: `E8` says "one OPEN case per E7" where [[R21 Shared Case Record|R21]]-BR6 proposes one case per account for life; `E2`/`E3` put portfolio in the org tree where [[R22 Mobile-First Auditable Scalable|R22]]-BR2 makes it a loan attribute; `E4`'s `ADMIN` role becomes the one-time setup account under [[R17 Role Permissions|R17]]-BR5; `E10`'s `OPTIMISER` method is out of v1 under [[R04 Allocation|R4]]-BR7.

## Candidate additions from research (unconfirmed)

Items surfaced by [[Customers Index|customer]], [[01 Domain and Regulation|regulatory]], and [[Competitor Matrix|competitor]] research to evaluate when locking the linked requirements (no scope decision taken here):

- **Published empanelled agency list (`7`-day update SLA)** ([[01 Domain and Regulation#2.1 RBI recovery-agent directions 2026 (final; effective 1 Jan 2027). THE core rulebook|01 Domain §2.1 R5]], [[P3 Level-1 Manager|P3]], [[P6 Lender as Buyer|P6]]) → [[R15 Audit and Compliance|R15]] / [[R22 Mobile-First Auditable Scalable|R22]]
- **Microfinance designated-place visit gate & product hours** ([[01 Domain and Regulation#2.1 RBI recovery-agent directions 2026 (final; effective 1 Jan 2027). THE core rulebook|01 Domain §2.1 R11]], [[P1 Field Recovery Agent|P1]], [[P3 Level-1 Manager|P3]]) → [[R04 Allocation|R4]], [[R06 Visit and Location Tracking|R6]], [[R15 Audit and Compliance|R15]]
- **State coercive-recovery overlays** ([[01 Domain and Regulation#2.9 State laws (coercive recovery)|01 Domain §2.9]], [[P1 Field Recovery Agent|P1]], [[P3 Level-1 Manager|P3]]) → [[R15 Audit and Compliance|R15]]
- **RBI Outsourcing exit export & due-diligence metadata** ([[Sources#^src-168|168]], [[P6 Lender as Buyer|P6]]) → [[R15 Audit and Compliance|R15]] / [[R22 Mobile-First Auditable Scalable|R22]]
- **Mobile agent UI translations (`i18n`) & outside-tester validation** ([[04 Stress Test]] #20, [[P1 Field Recovery Agent|P1]]) → [[R05 Agent Mobile App|R5]]
- **Consented in-person visit audio capture** ([[04 Stress Test]] #1, [[02 UX Brief#Screen inventory|02 UX Brief › S16]]) → [[R15 Audit and Compliance|R15]], [[R20 Borrower Note Capture|R20]]
- **[[Differentiator Register#D6 Borrower Self-Cure Page|D6]] Borrower self-cure portal** (runner-up in [[Decision Log]], [[P5 Borrower|P5]]) → candidate only if `S1` selects finals plan (a)

## Out of scope & open questions

- **Out of scope:** See [[01 Product Brief#Out of scope (Won't, this hackathon)|01 Product Brief › Out of scope]] and [[Decision Log]].
- **Open questions:** Confirm `S1`–`S4`, `Q4`–`Q6`, `Q8`, and `OQ-01`–`OQ-05` in [[Open Questions]]; resolve per-requirement questions in `01-requirements/`.
