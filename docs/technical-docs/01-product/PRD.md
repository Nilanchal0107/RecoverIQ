---
type: technical-doc
doc: 1
status: locked
owner: AI
updated: 2026-12-07
tags: [technical]
---

# PRD

> **Status: locked (written by AI on 2026-12-06 from locked research; open questions settled 2026-12-07). Locked by the owner on 2026-12-07 ([[Decision Log]]).** Rules: [[Conventions]]. Every source note below is `locked`. This document adds no fact of its own: each line links to the note that holds the fact. Where the two disagree, the source note wins.

**What it settles:** Features, priorities and acceptance criteria for each requirement.

**Written from:** [[Requirements Index]] · [[Customers Index]] · [[Feature Catalogue]] · requirement notes [[R01 Case Intake|R1]]–[[R24 AI-Driven Approach|R24]] · [[Differentiator Register]] · [[Decision Log]]

**Draft it replaces:** [[01 Product Brief]] (frozen, not a specification)

## 1. Product summary

**Problem.** Lenders chase overdue loans with spreadsheets and field work nobody can see. Case, field, digital and payment data sit in separate places, so nobody can prove conduct when the RBI recovery-agent directions take effect on 1 Jan 2027 ([[01 Product Brief#Context|01 Product Brief › Context]], [[Original-Problem-Statement]], [[Compliance Rules Register]]).

**Product.** RecoverIQ turns each overdue account into one scored case ([[R01 Case Intake|R1]], [[R02 Risk Scoring and Ranked Queue|R2]]). It routes the case to a field agent or to digital nudges ([[R03 Channel Decision|R3]]) and tracks it until the payment gateway confirms payment ([[R10 Payment Confirmation|R10]]). The Compliance Guard checks every action before it happens and writes it to a tamper-evident log ([[R15 Audit and Compliance|R15]]).

**What the demo must prove.** The demo path in [[R23 Prototype and Pilot-to-Scale#5. Approach|R23-BR1]] has nine steps; steps 1–5 and 9 run live. Its live steps show:

- the two chosen differentiators: [[Differentiator Register#D1 Compliance Guard|D1 Compliance Guard]] and [[Differentiator Register#D5 Field-Proof App|D5 field-proof app]];
- the money flow.

Demo data is synthetic and labelled as synthetic ([[R01 Case Intake|R01-BR9]], [[Assumptions#AS6 Data|AS6]]).

## 2. Users

Who each persona is, with evidence, lives in their note. The table below gives the job each one needs done and the requirements that serve it.

| ID | Who | Job they need done | Main requirements |
|---|---|---|---|
| [[P1 Field Recovery Agent\|P1]] | Field recovery agent | Work the assigned cases without wasted trips. Receipt every rupee so cash disputes never start. Stay inside the legal limits automatically, on a budget phone that survives the shift ([[P1 Field Recovery Agent#3. Goals\|P1 §3]]) | R5, R6, R7, R9, R11, R13, R20 |
| [[P2 Level-2 Manager\|P2]] | Branch collections manager | Prioritise the branch's cases and see the field work. Keep agents inside the RBI rules. Settle end-of-day cash against confirmed payments ([[P2 Level-2 Manager#3. Goals\|P2 §3]]) | R1–R4, R6, R10, R11, R12 |
| [[P3 Level-1 Manager\|P3]] | Regional manager; owns policy and compliance | Answer for agency conduct. Approve every change to scores, rules and thresholds through a versioned, explainable log ([[P3 Level-1 Manager#3. Goals\|P3 §3]]) | R3, R12, R14, R15, R18 |
| [[P4 Executive\|P4]] | Head of collections / CXO | See collection rate, cost and stress across regions and portfolios, read-only and without raw personal data ([[P4 Executive#3. Goals\|P4 §3]]) | R12, R13, R16, R19 |
| [[P5 Borrower\|P5]] | Overdue borrower (no login) | Settle dues without harassment, in their own language. Get proof of payment that stops further contact, and have disputes heard ([[P5 Borrower#3. Goals\|P5 §3]]) | R8, R9, R10, R11, R15 |
| [[P6 Lender as Buyer\|P6]] | Lender evaluating and buying | Pilot one branch in days from a CSV. Pass RBI conduct, outsourcing and DPDP checks. Measure return without lock-in ([[P6 Lender as Buyer#3. Goals\|P6 §3]]) | R1, R16, R22, R23 |

The four internal roles and their seniority are set by [[R17 Role Permissions|R17]]-BR1; `L1` above `L2` is [[Assumptions#AS2 Manager seniority|AS2]], waiting on `Q5`.

## 3. Scope

- **In:** all 23 must-have requirements, R1–R23 (fixed constraint, [[Brief#Scope (confirmed by owner, 2026-11-09)|Brief › Scope]]). **R24** (AI) is a bonus: every AI step has a rule-based fallback ([[R24 AI-Driven Approach#5. Approach|R24-BR1]]).
- **Features:** `F1`–`F23` from [[Feature Catalogue]], all Must. Additions found during research were folded into existing features; no new feature IDs were created ([[Feature Catalogue#Candidate additions from research (decided)|Feature Catalogue › Candidate additions]]).
- **Built versus shown as a plan:** [[R22 Mobile-First Auditable Scalable#5. Approach|R22-BR3]].
- **Out:** [[01 Product Brief#Out of scope (Won't, this hackathon)|01 Product Brief › Out of scope]]. Other items are out of v1 under the R-notes that decided them:
  - payment refunds ([[R10 Payment Confirmation|R10]]-BR7);
  - the `OPTIMISER` allocation method ([[R04 Allocation|R4]]-BR7);
  - a separate tele-calling track ([[R03 Channel Decision|R3]]-BR1);
  - recording whole in-person visits ([[Feature Catalogue#Candidate additions from research (decided)|Feature Catalogue]]).
- **Waiting:** [[Differentiator Register#D6 Borrower Self-Cure Page|D6]] (borrower self-cure page) joins only if `S1` picks finals plan (a) ([[Assumptions#AS8 Finals format|AS8]]).

## 4. Features by requirement

Behaviour is defined by the business rules in each note's §3 (§5 for R21–R24). The lines below summarise those rules; they do not restate their values.

### R1 Case intake
- **Features:** F1 · **Priority:** Must
- **Behaviour:** A CSV or JSON file creates one case per `(lender, loan account)`. Re-importing updates the case instead of duplicating it. DPD and bucket are computed on import. Bad rows are rejected one by one with a reason ([[R01 Case Intake#3. Business rules|R01-BR1 – BR9]]).

### R2 Risk scoring and ranked queue
- **Features:** F2 (with D8 reason codes) · **Priority:** Must
- **Behaviour:** A v1 points scorecard gives each case a score from 0 to 100, a band and up to three plain-language reasons. Place and identity fields are never inputs. The queue is ranked by score; an AI model replaces the scorecard only after approval ([[R02 Risk Scoring and Ranked Queue#3. Business rules|R02-BR1 – BR8]]).

### R3 Channel decision
- **Features:** F3 · **Priority:** Must
- **Behaviour:** Each case is on one of two tracks, `FIELD` or `DIGITAL`, set by band and default flag. Automatic moves go from digital to field only. A manager override needs a reason and pins the track; only L1 may change the threshold ([[R03 Channel Decision#3. Business rules|R03-BR1 – BR5]]).

### R4 Allocation
- **Features:** F4, F15 · **Priority:** Must
- **Behaviour:**
  - "Run allocation" proposes an agent for each field case. Candidates must pass hard filters (branch pin code, bucket skill, certificate, capacity) and are ranked greedily. The microfinance gate blocks the visit, not the allocation (R04-BR3). Nothing is active until L2 confirms.
  - Confirmation sends the 24-hour notice and sets "visitable from".
  - Reassignment has defined triggers and handles the losing agent's offline work ([[R04 Allocation#3. Business rules|R04-BR1 – BR14]]).

### R5 Agent mobile app
- **Features:** F5 · **Priority:** Must
- **Behaviour:** One worklist in the same order as the manager's queue. A case screen with the amount breakdown, reasons, timeline, and the agent's ID card and authorisation letter. A fixed list of allowed and forbidden actions, fixed outcome codes, and Hindi and Marathi app text ([[R05 Agent Mobile App#3. Business rules|R05-BR1 – BR8]]).

### R6 Visit and location tracking
- **Features:** F6 (with D9 visit authenticity) · **Priority:** Must
- **Behaviour:** A check-in captures GPS with accuracy and time from foreground location only; a missing fix never blocks the visit. Visits that are far off, mocked or have a clock mismatch are flagged and go to an L2 review queue. Notice and contact-window gates apply ([[R06 Visit and Location Tracking#3. Business rules|R06-BR1 – BR9]]).

### R7 Offline capability
- **Features:** F7 (D5) · **Priority:** Must
- **Behaviour:**
  - Defined actions work without signal and the rest show "Needs network".
  - An encrypted local store holds the data. An ordered outbox delivers each action exactly once, and server-owned fields win in a conflict.
  - Each user has one registered device. Pending, sent and failed counts are always visible ([[R07 Offline Capability#3. Business rules|R07-BR1 – BR10]]).

### R8 Digital nudges
- **Features:** F8, F15 · **Priority:** Must
- **Behaviour:**
  - SMS, WhatsApp and email go in a fixed channel order with fallback, never on two channels for one step.
  - Per-borrower caps and the contact window are checked at send time. A day-0/3/7/14 cadence runs on the digital track. Messages use templates in the borrower's language.
  - Defined events stop nudges. In the demo, a message is sent only to allow-listed team phones; any other is recorded as `SIMULATED` ([[R08 Digital Nudges#3. Business rules|R08-BR1 – BR8]]).

### R9 Payment collection and receipt
- **Features:** F9 (D2) · **Priority:** Must
- **Behaviour:** Payment is by link or QR, with one active link per case, or by cash within the legal limit. Cash gets a provisional receipt; a confirmed payment gets a final receipt with fixed contents. A partial payment lowers the amount due without changing the case status ([[R09 Payment Collection and Receipt#3. Business rules|R09-BR1 – BR6]]).

### R10 Payment confirmation
- **Features:** F10 (D2) · **Priority:** Must
- **Behaviour:**
  - Only three paths can set `PAID`: a verified webhook, the poller, and an L2-confirmed cash deposit.
  - Duplicate or out-of-order events post once. A poller catches missed webhooks.
  - L2 confirms or rejects cash deposits. Each role sees its own pending view. Refunds are out of v1 ([[R10 Payment Confirmation#3. Business rules|R10-BR1 – BR7]]).

### R11 Promise-to-pay and escalation
- **Features:** F11 · **Priority:** Must
- **Behaviour:**
  - A promise is bounded in amount and date and is judged kept, partially kept or broken on confirmed payments only.
  - A breach job sets the next action. Repeat breaches and stale escalations move up a level.
  - Disputes pause contact and go to an owner by type ([[R11 Promise-to-Pay and Escalation#3. Business rules|R11-BR1 – BR8]]).

### R12 Dashboards
- **Features:** F12 · **Priority:** Must
- **Behaviour:** Collection rate, ageing, cost per recovery, agent performance and field activity, from fixed formulas over confirmed payments. Each role sees its own scope. The map is live and period metrics refresh on a timer. Every number drills down to the cases or events behind it ([[R12 Dashboards#3. Business rules|R12-BR1 – BR4]]).

### R13 Agent leaderboard
- **Features:** F13 (D4) · **Priority:** Must
- **Behaviour:** Agents are ranked by a versioned fair score built only from confirmed, attributed payments and penalties. Agents see their own rank without other agents' names. Every row opens its evidence and audit hashes, and agents with too few cases are not ranked ([[R13 Agent Leaderboard#3. Business rules|R13-BR1 – BR6]]).

### R14 Learning loop
- **Features:** F14 (5 % hold-out from D3) · **Priority:** Must
- **Behaviour:** Outcome labels feed a learning job that only proposes changes. L1 reviews current against proposed values, with validation and a fairness check, and approves. A hold-out group keeps every notice except `REMINDER`. No lift figure is claimed from simulated data ([[R14 Learning Loop#3. Business rules|R14-BR1 – BR6]]).

### R15 Audit and compliance
- **Features:** F15 (D1), F16, F21 · **Priority:** Must
- **Behaviour:**
  - Every listed action writes one hash-chained, append-only audit event.
  - Hard blocks are refused online and flagged on sync. Warnings are logged without blocking. A microfinance designated-place gate applies.
  - Evidence packs export as PDF and JSON, by role. Calls go through the masked bridge, which is a mock in the demo ([[R15 Audit and Compliance#3. Business rules|R15-BR1 – BR10]], [[Integration - Telephony]]).

### R16 Security and privacy
- **Features:** F17, F21 · **Priority:** Must
- **Behaviour:** Each personal field is masked by role. Personal data is encrypted at rest with a blind index for lookup. TLS 1.2 or higher in transit, and no key in the repository. A retention purge leaves tombstones and respects legal hold. A due-diligence and exit pack is available ([[R16 Security and Privacy#3. Business rules|R16-BR1 – BR6]]).

### R17 Role permissions
- **Features:** F12, F17 · **Priority:** Must
- **Behaviour:** Four roles ranked by configuration, a role × action matrix enforced on the server, and a data scope per role. Nobody grants a role at or above their own. Agents unlock with OTP then PIN on one bound device ([[R17 Role Permissions#3. Business rules|R17-BR1 – BR6]]).

### R18 Default classification
- **Features:** F18 · **Priority:** Must
- **Behaviour:** The RBI asset tag (SMA or NPA), counted by RBI's day count, is kept separate from the lender's default flag. L1 edits the default rule within bounds and sees an impact preview first. The flag moves a case to `FIELD` without changing its score ([[R18 Default Classification#3. Business rules|R18-BR1 – BR5]]).

### R19 Sentiment view
- **Features:** F19 · **Priority:** Must
- **Behaviour:** Each signal gets a sentiment label with its reason and model version. A recency-weighted person score rolls up to city and state, with small groups hidden. Sentiment is never a score input. Each role sees its own level, and keyword rules score the text when the model is down ([[R19 Sentiment View#3. Business rules|R19-BR1 – BR6]]).

### R20 Borrower note capture
- **Features:** F20 · **Priority:** Must
- **Behaviour:** Typed or voice notes in the supported languages. Recording needs consent and has length limits. Audio is transcribed on our own server and deleted from the phone once the server confirms receipt. Corrections are kept as versions, and every note is time-stamped ([[R20 Borrower Note Capture#3. Business rules|R20-BR1 – BR8]]).

### R21 Shared case record
- **Features:** F5, F7 · **Priority:** Must (quality)
- **Behaviour:**
  - Case statuses change only through fixed transitions, each with a fixed cause and actor.
  - A paid case reopens instead of being duplicated.
  - The web updates by push; the app updates by pull on defined triggers.
  - Manager edits carry a version check, system transitions win, and offline actions never override a terminal status ([[R21 Shared Case Record#5. Approach|R21-BR1 – BR11]]).

### R22 Mobile-first, auditable, scalable
- **Features:** F1, F15, F16, F22 · **Priority:** Must (quality)
- **Behaviour:** Scale targets are stated in numbers. The org tree is lender → region → branch, with pin codes owned by branches and portfolio as an attribute of the loan. A new portfolio is added by configuration. The note lists what is built and what is shown only as a plan ([[R22 Mobile-First Auditable Scalable#5. Approach|R22-BR1 – BR3]]).

### R23 Prototype and pilot-to-scale
- **Features:** F22, F23 · **Priority:** Must (quality)
- **Behaviour:** A nine-step demo path with its live steps fixed, plus a 90-second cut for Round 0. Phase 0 is a one-branch pilot with stated success measures. The finals deliverable waits on `Q6` / `S1` ([[R23 Prototype and Pilot-to-Scale#5. Approach|R23-BR1 – BR3]]).

### R24 AI-driven approach
- **Features:** F2, F14 · **Priority:** Bonus
- **Behaviour:** AI is used only where R24-BR1 lists it, each use with a rule fallback. Every output is labelled "AI" or "rules". Each claim waits for its evidence ([[R24 AI-Driven Approach#5. Approach|R24-BR1 – BR3]]).

## 5. Acceptance criteria

There are 147 acceptance criteria. Their text lives in each requirement note's §10 (§4 for R21–R24) and is not copied here. Each ID is also the test ID in [[Traceability Matrix]] and [[Test Plan]]. **Live**: shown in the demo · **Test**: automated test · **Slide**: shown as evidence, not run.

| Req | Criteria | Live | Test | Slide | Not yet checkable |
|---|---|---|---|---|---|
| R1 | [[R01 Case Intake#10. Acceptance criteria\|R01-AC1 – AC6]] | 2 | 4 | 0 | |
| R2 | [[R02 Risk Scoring and Ranked Queue#10. Acceptance criteria\|R02-AC1 – AC6]] | 2 | 4 | 0 | |
| R3 | [[R03 Channel Decision#10. Acceptance criteria\|R03-AC1 – AC5]] | 2 | 3 | 0 | |
| R4 | [[R04 Allocation#10. Acceptance criteria\|R04-AC1 – AC8]] | 3 | 5 | 0 | |
| R5 | [[R05 Agent Mobile App#10. Acceptance criteria\|R05-AC1 – AC6]] | 3 | 3 | 0 | |
| R6 | [[R06 Visit and Location Tracking#10. Acceptance criteria\|R06-AC1 – AC6]] | 2 | 4 | 0 | |
| R7 | [[R07 Offline Capability#10. Acceptance criteria\|R07-AC1 – AC8]] | 3 | 5 | 0 | |
| R8 | [[R08 Digital Nudges#10. Acceptance criteria\|R08-AC1 – AC7]] | 3 | 4 | 0 | |
| R9 | [[R09 Payment Collection and Receipt#10. Acceptance criteria\|R09-AC1 – AC6]] | 3 | 3 | 0 | |
| R10 | [[R10 Payment Confirmation#10. Acceptance criteria\|R10-AC1 – AC7]] | 2 | 5 | 0 | |
| R11 | [[R11 Promise-to-Pay and Escalation#10. Acceptance criteria\|R11-AC1 – AC6]] | 2 | 4 | 0 | |
| R12 | [[R12 Dashboards#10. Acceptance criteria\|R12-AC1 – AC4]] | 3 | 1 | 0 | R12-AC1, part: product unit-cost defaults (`OQ-09`); the demo values are decided |
| R13 | [[R13 Agent Leaderboard#10. Acceptance criteria\|R13-AC1 – AC6]] | 2 | 4 | 0 | |
| R14 | [[R14 Learning Loop#10. Acceptance criteria\|R14-AC1 – AC6]] | 1 | 4 | 1 | |
| R15 | [[R15 Audit and Compliance#10. Acceptance criteria\|R15-AC1 – AC8]] | 4 | 4 | 0 | |
| R16 | [[R16 Security and Privacy#10. Acceptance criteria\|R16-AC1 – AC7]] | 1 | 5 | 1 | R16-AC7, part: the formal RBI checklist (`OQ-10`); the draft pack exists |
| R17 | [[R17 Role Permissions#10. Acceptance criteria\|R17-AC1 – AC6]] | 1 | 5 | 0 | |
| R18 | [[R18 Default Classification#10. Acceptance criteria\|R18-AC1 – AC5]] | 1 | 4 | 0 | |
| R19 | [[R19 Sentiment View#10. Acceptance criteria\|R19-AC1 – AC6]] | 1 | 5 | 0 | |
| R20 | [[R20 Borrower Note Capture#10. Acceptance criteria\|R20-AC1 – AC7]] | 1 | 5 | 1 | R20-AC7: word error rate waits on `OQ-02` (Build Plan `T-04`) |
| R21 | [[R21 Shared Case Record#4. How we prove it to judges\|R21-AC1 – AC7]] | 2 | 5 | 0 | |
| R22 | [[R22 Mobile-First Auditable Scalable#4. How we prove it to judges\|R22-AC1 – AC5]] | 2 | 2 | 1 | |
| R23 | [[R23 Prototype and Pilot-to-Scale#4. How we prove it to judges\|R23-AC1 – AC5]] | 3 | 1 | 1 | R23-AC5, finals part: `Q6` / `S1` ([[Assumptions#AS8 Finals format\|AS8]]) |
| R24 | [[R24 AI-Driven Approach#4. How we prove it to judges\|R24-AC1 – AC4]] | 1 | 2 | 1 | R24-AC4: each claim waits on its evidence (`OQ-01`, `OQ-02`) |
| **Total** | 147 | 50 | 91 | 6 | |

## 6. Differentiators

Decided in [[Decision Log]] (2026-11-09) and recorded in [[Differentiator Register]].

| ID | Differentiator | Built? |
|---|---|---|
| [[Differentiator Register#D1 Compliance Guard\|D1]] | Compliance Guard + evidence pack | **Yes, headline:** F15, F16, F21 (R4, R8, R15) |
| [[Differentiator Register#D5 Field-Proof App\|D5]] | Field-proof app | **Yes, headline:** F5, F7 (R5, R7, R21) |
| [[Differentiator Register#D2 Payment Truth\|D2]] | Payment truth | Yes, as how R9/R10 are built (F9, F10) |
| [[Differentiator Register#D4 Fair Leaderboard\|D4]] | Fair leaderboard | Yes, as how R13 is built (F13) |
| [[Differentiator Register#D8 Plain-Language Reason Codes\|D8]] | Plain-language reason codes | Yes, as how R2 is built (F2) |
| [[Differentiator Register#D9 Visit Authenticity Check\|D9]] | Visit authenticity check | Yes, as how R6 is built (F6) |
| [[Differentiator Register#D3 Uplift Targeting\|D3]] | Uplift targeting + hold-out | Hold-out only, inside R14 (F14); uplift modelling not built |
| [[Differentiator Register#D6 Borrower Self-Cure Page\|D6]] | Borrower self-cure page | Waits on `S1` ([[Assumptions#AS8 Finals format\|AS8]]) |
| [[Differentiator Register#D7 LLM Voice Negotiator\|D7]] | LLM voice negotiator | Cut |
| [[Differentiator Register#D10 Pre-Delinquency Early Warning\|D10]] | Pre-delinquency early warning | Cut |

## 7. Dependencies and risks

**Build order**, read from each requirement note's §9 (§3 for R21–R24):

1. **Foundations first:**
   - roles and data scope ([[R17 Role Permissions|R17]]);
   - masking and encryption ([[R16 Security and Privacy|R16]]);
   - the audit log ([[R15 Audit and Compliance|R15]]-BR1 – BR4).

   Every later endpoint checks a role, masks fields and writes an audit event, so these come first.
2. **Case pipeline, in order:** intake ([[R01 Case Intake|R1]]) → asset tag and default flag ([[R18 Default Classification|R18]]) → score ([[R02 Risk Scoring and Ranked Queue|R2]]) → track ([[R03 Channel Decision|R3]]) → allocation ([[R04 Allocation|R4]]). R1's DPD formula comes from R18-BR2, and R3 reads R2's band and R18's flag.
3. **Field app:** the case state machine ([[R21 Shared Case Record|R21]]) and offline sync ([[R07 Offline Capability|R7]]) come before the app's actions:
   - worklist and case screen ([[R05 Agent Mobile App|R5]]);
   - check-in ([[R06 Visit and Location Tracking|R6]]);
   - cash and QR payment ([[R09 Payment Collection and Receipt|R9]]);
   - promises ([[R11 Promise-to-Pay and Escalation|R11]]);
   - notes ([[R20 Borrower Note Capture|R20]]).
4. **Money:** payment collection ([[R09 Payment Collection and Receipt|R9]]) → gateway confirmation ([[R10 Payment Confirmation|R10]]). Then four things that count only confirmed payments:
   - promise judgement ([[R11 Promise-to-Pay and Escalation|R11]]);
   - nudge stops ([[R08 Digital Nudges|R8]]-BR6);
   - dashboards ([[R12 Dashboards|R12]]);
   - the leaderboard ([[R13 Agent Leaderboard|R13]]).
5. **Built on top:**
   - learning loop ([[R14 Learning Loop|R14]]): needs R2 score rows and 30-day labels;
   - sentiment ([[R19 Sentiment View|R19]]): needs R20 notes;
   - multi-tenant hierarchy and seed data ([[R22 Mobile-First Auditable Scalable|R22]], [[R23 Prototype and Pilot-to-Scale|R23]]).

**Risks:**

| Risk | Blocks | Where it is tracked |
|---|---|---|
| Azure for Students may not allow an India region | Hosting under [[Compliance Rules Register#CR-09 Data stored in India\|CR-09]], R16, R22 | Build Plan `T-01` |
| Speech-to-text may be too slow on a laptop CPU | R20-AC7, R24 claims; live step 4 falls back to a pre-made transcript | `OQ-02`, Build Plan `T-04` |
| Risk-model training data licence not cleared | v2 model under R02-BR8; the v1 scorecard is unaffected | `OQ-01`, Build Plan `T-06` |
| Finals format unknown | R23-BR3, D6 | `Q6`, `S1`, [[Assumptions#AS8 Finals format\|AS8]] |
| Unsourced starting numbers (cadence, caps, weights, thresholds) may be wrong in the field | R3, R8, R13, R14, R19 values | `OQ-06`, [[Assumptions#AS7 Field practice\|AS7]] |
| The 20 gaps the drafts had (behaviours with no screen, operation or entity) | Nothing now: all are closed by locked documents (corrected 2026-12-07) | [[Traceability Matrix#2. Gaps]] |
| Live WhatsApp and SMS delivery limits on test accounts | Live step 3 delivery; it falls back to the demo inbox (R08-BR8) | Build Plan `T-07`, `T-08` |

## 8. Open questions

- [x] **AC ID scheme:** the acceptance-criteria IDs (`R01-AC1` …) are used here and in [[Traceability Matrix]] as test IDs. The owner should add them to the ID table in [[Conventions]] §5.
  - **Decided 2026-12-07:** added to [[Conventions]] §5.
- [x] **Team review:** this document was written by AI. The team should review it and then set it to `locked` ([[Conventions]] §4).
  - **Decided 2026-12-07:** a technical doc locks once its open questions are settled and one teammate has read it end to end. Reader for this note: Nilanchal ([[Decision Log]] 2026-12-07).

Vault-wide questions that touch this document stay in [[Open Questions]]: `Q5` (covered by AS2), `Q6` / `S1` (covered by AS8), `Q8` (covered by AS1 and AS3), `OQ-01`, `OQ-02`, `OQ-06` (covered by AS7), `OQ-09`, `OQ-10`. None of them blocks code; each is covered by a named assumption or a decided demo value.
