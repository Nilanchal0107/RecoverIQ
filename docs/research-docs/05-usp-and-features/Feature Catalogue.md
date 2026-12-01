---
type: index
status: researching
owner: AI
updated: 2026-12-01
tags: [features]
---

# Feature Catalogue

> **Status: researching (drafted by AI on 2026-12-01, pending teammate review).** Index of the 23 draft features (`F1`–`F23`) from [[01 Product Brief#Features|Product Brief › Features]], mapped to [[Requirements Index|R1–R24]]. Details, business rules, compliance rules, and acceptance criteria live in each requirement note and [[Compliance Rules Register]] rather than here (`one fact, one place` in [[Conventions]] §1). Features stay **draft** until their parent requirement notes are `locked` ([[Conventions]] §4).

## To do before locking

- [ ] Confirm or revise each feature (`F1`–`F23`) once its parent requirement notes (`R1`–`R24`) are `locked`.
- [ ] Review candidate additions below when locking the linked requirement notes (without renumbering `F1`–`F23` per [[Conventions]] §5).
- [ ] Decide whether this catalogue stays here, in [[01 Product Brief]], or moves into Document 1 (PRD) in [[Technical Docs Index]].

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
- **Open questions:** Confirm `S1`–`S4`, `Q4`–`Q6`, `Q8`, and `OQ-01`–`OQ-05` in [[Open Questions]]; resolve per-requirement questions in `01-requirements/` ([[Research Split Draft]]).
