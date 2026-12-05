---
type: plan
status: draft
owner:
updated: 2026-12-05
tags: [plan, technical]
---

# Technical Research Plan

How we get from today's research to `locked` notes, so the 19 documents in [[Technical Docs Index]] can be written and the prototype built by 21 Dec ([[Decision Log]], 2026-12-04). Dates and wave order below are a **proposal** for the owner to confirm.

## Where we stand (5 Dec)

| Input | Count | Status | Gap |
|---|---|---|---|
| Requirement notes R01–R24 | 24 | all `researching` | Sections are filled in, but there are **79 unticked open questions** (3–4 per note) |
| Integration notes | 11 | all `stub` | Sections 2, 3, 4, 7 and 9 are empty in every note |
| Technical docs | 19 | all `stub` | Blocked: [[Conventions]] §8 allows writing only from `locked` research |
| Build-pack briefs | 4 | frozen draft | Starting material only; the stack in them was updated on 2026-12-04 |

Most R-note questions are **product design choices** (agent capacity, reassignment triggers, what each role sees, retention periods), not facts to look up. Research can propose an answer, but the owner has to decide it. Only the integration notes and the `OQ-` items in [[Open Questions]] need outside research.

## Method

1. **Outside research** (integrations, `OQ-` items): use primary sources only (vendor docs, RBI, licence pages). Each claim is labelled per [[Conventions]] §3, and each new source goes into [[Sources]].
2. **Design questions** (R-notes): batch them by the technical doc they feed. For each one, research writes a proposed answer with its reason, then the owner decides in one sitting per batch. The answer is written into the R-note, the question is ticked, and a line goes into [[Decision Log]]. Where an organiser question (Q4, Q5, Q6, Q8) is still open, build on its assumption (AS1–AS6) and say so.
3. **Lock:** when a note's questions are all ticked, a second teammate reads it and sets it to `reviewed`, then the team sets it to `locked`.
4. **Write docs** from locked notes only. If a doc needs a fact that is missing, the fact goes back into the research note first.
5. Run `python3 tools/check_vault_links.py` after each batch.

## Waves

Order follows what coding needs first: the data spine before the field app, and the field app before the analytics.

### Wave 1: integrations (5–7 Dec)

Fill sections 2–9 of each integration note. These are mostly facts, so they move fastest.

**Progress (2026-12-05):** first pass done. All 11 notes are `researching` with sections 2–9 filled from primary sources ([[Sources]] 179–204). Each note's section 9 lists what is still unverified and the **Proposals** waiting for the owner. Blocked on a logged-in browser: Kaggle licences (`OQ-01`) and the data.gov.in pin-code directory. Needs a run on team laptops: the CPU benchmark (`OQ-02`).

| Note | Key question to settle | Links |
|---|---|---|
| [[Integration - Hosting]] | Azure for Students: India region allowed? VM size within credits; Docker Compose layout | [[Decision Log]] 2026-12-04 |
| [[Integration - Offline Sync]] | Expo local DB and outbox library; conflict policy; on-device encryption and remote revoke | `OQ-17` |
| [[Integration - Payments]] | Razorpay test mode: payment links, webhooks, signature check, retries | [[Idempotency and Webhooks]] |
| [[Integration - Maps and Distance]] | PostGIS distance vs a routing engine; free map tiles for the agent app | AS1 |
| [[Integration - SMS]] · [[Integration - WhatsApp]] · [[Integration - Email]] | Free sending path for the demo, its limits, and the disclosure lines | CR-12, `OQ-11` |
| [[Integration - Speech-to-Text]] · [[Integration - Sentiment Model]] | CPU benchmark on a dev laptop (Hindi, Marathi, English clips) | `OQ-02` |
| [[Integration - Risk Model Training Data]] · [[Integration - Seed Data]] | Licences, fields we can map to our schema, synthetic-label rule | `OQ-01` |

### Wave 2: core spine R-notes (6–8 Dec)

R1, R2, R4, R15, R17, R21 · feeds docs 6 (data model), 7 (state machines), 8 (business rules), 9 (permissions), 5 (architecture).

**Progress (2026-12-05):** proposals written for all 20 open questions. Each note now has numbered draft rules (`R01-BR1` …, `R21-BR1` …) under a "Proposed, not decided" banner, and each open question points to the rules that answer it. Sources 205–207 added; new `OQ-18` (RBI DPD counting) and a proposal for `OQ-16`. **Next:** the owner decides the batch in one sitting, starting with the choices that shape the data model: account and borrower keys (R01-BR1–2), reopen-not-duplicate (R21-BR6), score scale and weights (R02-BR2–4), pin-code ownership by branch (R04-BR2), one audit chain per lender (R15-BR3), and who manages users (R17-BR5). Numbers marked "a starting point, not sourced" (weights, capacity 25, caps 3/day and 10/week, token lifetimes) are the ones most worth checking against field interviews (`OQ-06`).

**Decided (2026-12-05):** the owner accepted every wave 2 proposal in a grilling sitting (20 questions, [[Decision Log]]). R1, R2, R4, R15, R17 and R21 are **`locked`** (owner waived the second-teammate review, [[Decision Log]]). **Next:** group A of wave 5 (architecture, data model, state machines, business rules, permissions) can start.

### Wave 3: field and money R-notes (7–9 Dec)

R5, R6, R7, R9, R10, R11, R16 · feeds docs 7, 8, 12 (offline sync), 13 (integration specs), 14 (NFRs).

**Progress (2026-12-05):** proposals written for all 24 open questions (`R05-BR1`–8, `R06-BR1`–9, `R07-BR1`–10, `R09-BR1`–6, `R10-BR1`–7, `R11-BR1`–8, `R16-BR1`–6), same "Proposed, not decided" banner as wave 2. Sources 208–213 added (expo-location, Android `Location`, Razorpay fetch, cancel, partial payments, webhook events); the poller endpoint in [[Integration - Payments]] is now verified. Two new questions: refunds after `PAID` ([[R10 Payment Confirmation|R10]] §11) and the lender's longer legal retention ([[R16 Security and Privacy|R16]] §11). **Next:** the owner decides the batch, starting with the choices that shape the data model and sync: the append-only conflict policy and per-row push results (R07-BR5, R07-BR6), one active link per case with `accept_partial = false` (R09-BR2), the payment paths that may set `PAID` (R10-BR1), the promise rules (R11-BR2, R11-BR3), and the masking and retention tables (R16-BR1, R16-BR2). Numbers marked "a starting point, not sourced" (GPS bands, 5 km flag, grace day, 99 %, escalation days, deposit deadline) are the ones to check in field interviews (`OQ-06`).

**Decided and locked (2026-12-05):** the owner accepted every wave 3 proposal in a grilling sitting (24 questions, [[Decision Log]]); refunds are out of v1 and the lender's longer retention is configuration. R5, R6, R7, R9, R10, R11 and R16 are `locked` (second-teammate review waived). `OQ-17` is answered; `OQ-10` stays open at slide level. **Next:** group B of wave 5 (offline sync, integration specs, seed data, NFRs) can start once the wave 1 integration notes are locked.

### Wave 4: channels, analytics and AI R-notes (8–10 Dec)

R3, R8, R12, R13, R14, R18, R19, R20, R22, R23, R24 · feeds docs 1 (PRD), 2 (flows), 8, 14.

**Progress (2026-12-05):** proposals written for all 33 open questions (`R03-BR1`–5, `R08-BR1`–8, `R12-BR1`–4, `R13-BR1`–6, `R14-BR1`–6, `R18-BR1`–5, `R19-BR1`–6, `R20-BR1`–8; for the quality notes `R22-BR1`–3, `R23-BR1`–3, `R24-BR1`–3 in §5), same "Proposed, not decided" banner. Sources 214–215 added (RBI IRACP clarification circular, Meta template categorization). `OQ-18` answered: RBI counts the due date as day 1, so [[R01 Case Intake|R1]]-BR4 is one day short (fix proposed in R18-BR2). Found a wording conflict: [[R22 Mobile-First Auditable Scalable|R22]] §2 puts portfolio inside the org tree, R17-BR3 does not (R22-BR2 proposes portfolio as a loan attribute). **Next:** the owner decides the batch, starting with what changes the data model: the DPD formula (R18-BR2 with R01-BR4), portfolio outside the tree (R22-BR2), the track rules (R03-BR2, R03-BR3), the stop conditions for nudges (R08-BR6), and the fair-score formula (R13-BR1). `R23-BR3` stays blocked on `Q6`; cost per recovery needs `OQ-09`.

### Wave 5: write the technical docs (8–13 Dec, overlapping)

Each group starts once the notes it is written from are locked ([[Technical Docs Index]] has the mapping).

| Group | Docs | Starts after |
|---|---|---|
| A | 5 Architecture · 6 Data model · 7 State machines · 8 Business rules · 9 Permissions | Wave 2 |
| B | 12 Offline sync · 13 Integration specs · 16 Seed data · 14 NFRs | Waves 1 and 3 |
| C | 10 API contracts · 11 Event catalogue | Group A |
| D | 1 PRD · 2 Flows · 3 Wireframes · 4 Design system | Wave 4 |
| E | 15 Test plan · 17 Demo script · 18 Traceability · 19 Build plan | All of the above |

Coding of the spine can start as soon as group A is locked. It does not need to wait for groups D and E.

**Progress (2026-12-05), docs 1 and 18:** the research inputs are done; the documents themselves stay stubs until their notes are locked. Proposed acceptance criteria (146 lines, `R01-AC1` … `R24-AC4`) are in §10 of every R-note (§4 for R21–R24). Each one cites the rules it tests and is marked Live, Test or Slide. The draft trace F → screen → operation → entity is in [[Feature Catalogue#Draft trace to screens, operations and entities]], with 16 proposed behaviours that have no screen, operation or entity yet, and 4 draft entities the proposals contradict. What blocks each section is listed under "Open questions" in [[PRD]] and [[Traceability Matrix]]. **Next:** the owner accepts the acceptance criteria along with the wave 2–4 rules they test, and confirms the `RNN-ACn` ID scheme for [[Conventions]] §5.

## Decisions needed from the owner

- [ ] Confirm the wave order and dates above, or adjust them.
- [ ] Assign an owner per wave (4 team members, [[Decision Log]] 2026-12-04).
- [ ] Decide whether docs 3, 4 and 18 can be written lighter for the 21 Dec prototype and deepened before the finals.
- [ ] `OQ-16`: which of CR-13, CR-14 and CR-18 are in v1. This blocks locking R4.
