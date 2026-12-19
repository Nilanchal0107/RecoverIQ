---
type: technical-doc
doc: 16
status: locked
owner: AI
updated: 2026-12-18
tags: [technical]
---

# Seed Data Spec

> **Status: locked (relocked by the owner on 2026-12-07 after the web-hosting change in [[Decision Log]]; first lock: written by AI on 2026-12-06 from the locked [[Integration - Seed Data]] note and the requirement notes; §6 settled 2026-12-07). Locked by the owner on 2026-12-07 ([[Decision Log]]).** Any remaining **proposed** marker was accepted at lock (lock grilling Q56). Rules: [[Conventions]]. Sizes, states and payment patterns are decided. Percentages, the branch layout, the history method and the scripted records are **proposed** here so the demo path and the acceptance tests have something fixed to run against; they are listed in §6. Where this note and a locked note disagree, the locked note wins.

**What it settles:** The synthetic dataset the demo needs.

**Written from:** [[Integration - Seed Data]] · [[R22 Mobile-First Auditable Scalable|R22]]-BR1 (sizes) · [[R23 Prototype and Pilot-to-Scale|R23]]-BR1 (demo path) · acceptance criteria in the requirement notes

**Draft it replaces:** the "Seed / demo data" table in [[04 API & Data Brief#Seed / demo data]] (frozen). It said 3 states and 6 branches; R22-BR1 now says 2 regions and 4 branches.

**Related:** [[Data Model and Data Dictionary]] (entities `E…`) · [[Business Rules Catalogue]] · [[Demo Script]]

## 1. Rules

1. **Synthetic only, and labelled** ([[Assumptions#AS6 Data|AS6]], [[Compliance Rules Register#CR-23 Hackathon originality, IP and third-party attribution|CR-23]]):
   - Every imported row stores `is_synthetic = true`.
   - Every screen and export that shows it carries a "Synthetic data" badge ([[R01 Case Intake|R01]]-BR9).
   - Every dashboard of the demo tenant shows the banner ([[R12 Dashboards|R12]]-BR4).
   - Receipts say "SYNTHETIC DEMO DATA" ([[R09 Payment Collection and Receipt|R09]]-BR4).
2. **Same path as real data:** the generator writes accounts through the import path, so the demo also exercises validation (R01-BR9, [[Integration - Seed Data]] §5).
3. **Never over real data:** seeding refuses with `409` if the target lender holds any row with `is_synthetic = false` (R23-AC4).
4. **People from Faker, places from the directory:**
   - Faker `en_IN` gives names, phone numbers and street text only.
   - Pin code, district, state and coordinates are drawn together from the data.gov.in pin-code directory (GODL).
   - Only pin codes with real coordinates are used (decided 2026-12-06, [[Integration - Seed Data]] §3, §9).
5. **Repeatable:** a fixed seed gives the same data every time ([[Integration - Seed Data]] §2).
6. **No real numbers in the vault or the repository:** Faker phone numbers may belong to real people, so nothing is sent to them. Live sends go only to the team allow-list ([[R08 Digital Nudges|R08]]-BR8); everything else is `SIMULATED`. The few scripted borrowers who receive live messages use team phones and inboxes. Those come from a local configuration file that is not committed ([[R16 Security and Privacy|R16]]-BR5, [[Conventions]] §6).
7. **Synthetic names for organisations:** the lender is named with "(synthetic)", and agencies are invented. No real lender or agency is named.

## 2. Volumes

| Item | Count | Source |
|---|---|---|
| Lenders | 1 seeded + 1 empty (to show isolation) | R22-BR1, R22-AC3 |
| Portfolios | 2: `PL` and `MFI`. The live demo adds a small third portfolio, `TW`, by configuration only (R22-AC2) | R22-BR1; §6 Q1 |
| Regions · branches | 2 · 4 | R22-BR1 |
| States | Maharashtra, Uttar Pradesh, Tamil Nadu | [[Integration - Seed Data]] §9 |
| Agents | 10 | R22-BR1 |
| L2 managers | 4, one per branch | |
| L1 managers | 2, one per region | |
| Executives | 1 | |
| Setup account | 1, disabled after creating the Executive | [[R17 Role Permissions\|R17]]-BR5 |
| Open cases | 2,000 | R22-BR1 |
| Borrowers | about 1,860, so some borrowers have several loans (**proposed**: 120 with 2 loans, 10 with 3) | R01-BR2 |
| Agencies | 2 (**proposed**) | [[Compliance Rules Register#CR-13 Published recovery agency list\|CR-13]] |
| Message templates | 5 keys × SMS, email and WhatsApp × `en`, `hi`, `mr` | R08-BR5 |
| History | 90 days before the seed date (**proposed**, derived below) | |
| Load-test set | 50,000 open cases, no history, in a separate lender | R22-BR1 |

**Why 90 days of history:** several features need past data to show anything.

| Needs | How much | Rule |
|---|---|---|
| Sentiment window | 90 days of signals | [[R19 Sentiment View\|R19]]-BR2 |
| Learning labels | Score rows at least 30 days old, with ≥ 200 labelled for a proposal | [[R14 Learning Loop\|R14]]-BR1, BR2 |
| Roll rate | The bucket 30 days ago | [[R12 Dashboards\|R12]]-BR1 |
| Broken-promise history | 60-day repeat window and 90-day scorecard window | [[R11 Promise-to-Pay and Escalation\|R11]]-BR5, [[R02 Risk Scoring and Ranked Queue\|R02]]-BR2 |
| Fair score | Cases allocated ≥ 7 days in the month | [[R13 Agent Leaderboard\|R13]]-BR1 |

### Organisation

| Region | Branch | State | Portfolios served | Agents |
|---|---|---|---|---|
| Region 1 | Branch A | Maharashtra | PL | 3 |
| Region 1 | Branch B | Maharashtra | PL, MFI | 3 |
| Region 2 | Branch C | Uttar Pradesh | PL | 2 |
| Region 2 | Branch D | Tamil Nadu | PL | 2 |

Each branch owns the directory pin codes of one or two real districts ([[R04 Allocation|R04]]-BR2). Real place names are not personal data.

### Agents

| Agent | Branch | Certificate | Skills | Purpose |
|---|---|---|---|---|
| AG-01 | A | valid | all buckets | Demo agent on the team's lowest-spec phone ([[R22 Mobile-First Auditable Scalable\|R22]]-AC4) |
| AG-02, AG-03 | A | valid | mixed | Peers for the leaderboard; reassignment target |
| AG-04 – AG-06 | B | valid | mixed; one MFI specialist | MFI gate |
| AG-07 | C | valid | all | Hindi cases |
| AG-08 | C | **none, outside grace** (`engaged_before_effective_date = false`) | all | Never proposed; manual reassign returns `422` (R04-AC3) |
| AG-09 | D | **none, inside grace** (`engaged_before_effective_date = true`) | all | Eligible until 2028-01-01; the 30-day warning shows only under simulated time ([[R15 Audit and Compliance\|R15]]-BR7) |
| AG-10 | D | valid | SMA only | Bucket filter; fewer than 5 counted cases, so "not ranked" (R13-BR3) |
| AG-11 | C | valid | all | Reserved for judges: registers the APK with an OTP from W18. 4 cases, so "not ranked" (R13-BR3). Added 2026-12-18 (`OQ-23`) |

Capacity 25 each (R04-BR5). Each agent has an ID card number and an authorisation letter for M14 ([[R05 Agent Mobile App|R05]]-BR4).

## 3. Distributions

**Decided** rows come from [[Integration - Seed Data]] or [[Decision Log]]; **proposed** rows are this note's starting values, accepted on 2026-12-07 (§6 Q3).

| Dimension | Spread | Status |
|---|---|---|
| Cases by state | Maharashtra 1,200 (MFI 400 of them), Uttar Pradesh 450, Tamil Nadu 350 | Proposed. Maharashtra has most cases: decided |
| Cases by city | Most cities with ≥ 10 borrowers; one or two with fewer, to show the grey "too few to show" tile | Proposed, for R19-BR3 |
| Asset tag at the seed date | SMA-0 40 %, SMA-1 25 %, SMA-2 15 %, NPA 20 % | Proposed |
| Payment pattern | Always on time 15 %, sometimes late 30 %, chronically late 25 %, recent shock (new bounces) 20 %, stopped after the first EMIs 10 % | Five patterns decided; shares proposed |
| Chance of paying | Falls as the score rises, so scoring and learning have a signal | Decided |
| Language | Maharashtra: `mr` 80 %, `hi` 20 %. Uttar Pradesh: `hi`. Tamil Nadu: `en` (English templates) | States decided; shares proposed |
| Missed EMIs, bounces | Drawn from the payment pattern; about 25 % reach `missed_emis ≥ 3` (default flag) | Proposed |
| Amounts | EMI ₹1,500–₹25,000 (PL), ₹500–₹3,000 (MFI); penal charges on about 30 % of cases, with a reason | Proposed; CR-16 needs some penal charges |
| Email | About 60 % of borrowers have one; about 3 % have neither phone-reachable SMS nor email, to exercise the postal notice | Proposed, for R04-BR9 |
| Outcomes in the history | Each field case: 1–6 calls or visits. Results drawn by pattern: `PROMISED`, `PAID_NOW`, `CALLBACK`, `REFUSED`, `HARDSHIP`, no contact | Proposed |
| Promises in the history | About 600, judged roughly 45 % kept, 20 % partly kept, 35 % broken | Proposed |
| Payments in the history | Digital and cash, each through its real confirmation path (§5); a few cash payments still `PROVISIONAL` at the seed date | Proposed |
| Visits | About 1 in 20 flagged (`FAR`, `CLOCK_MISMATCH`, `NO_FIX`); one `MOCK_LOCATION` | Proposed, for W09 |
| Disputes | About 20, across all five types; 3 still open | Proposed |
| Notes | Typed notes in all three languages, some code-mixed; transcripts pre-made for the demo voice note (R23-BR1 step 4) | Proposed |

The roughly 50 consented voice clips for the word-error-rate test are **not** seed data. They are recorded separately and used only for that measurement ([[R24 AI-Driven Approach|R24]]-BR3, `OQ-02`).

## 4. Scripted cases

Named records the demo and tests rely on. Each is pinned by its loan account number (prefix `SYN-`, which also marks it synthetic), so a test can find it after any reseed. Borrower names come from Faker with the fixed seed.

| ID | Record | State at seed time | Used by |
|---|---|---|---|
| SC-01 | `import-demo.csv` (50 rows) and the same file again | First load: 50 created. Second: 0 created, 50 unchanged | Demo step 1; R01-AC1 |
| SC-02 | `import-bad.csv` | One missing header (whole file `400`); a second file with 2 bad rows and one key repeated | R01-AC4 |
| SC-03 | Case `SYN-DEMO-0001`: borrower on the team phone and inbox, `DIGITAL` track | Day-0 `OVERDUE_NOTICE` due at the next window opening | Demo step 3 (nudge reaches a team phone; editing the window end blocks the next one) |
| SC-04 | Case `SYN-DEMO-0002`, `MEDIUM` score, `DIGITAL` | Unpinned | Demo step 2: audited track override; R03-AC3 |
| SC-05 | Case `SYN-DEMO-0003`, allocated to AG-01, Hindi-speaking borrower | `visitable_from` already passed | Demo step 4: airplane-mode check-in, Hindi voice note, promise |
| SC-06 | Case `SYN-DEMO-0004` with an active payment link to the team phone | `CREATED` link | Demo step 5: Razorpay test payment → webhook → `PAID` → receipt; R10-AC1 |
| SC-07 | Case `SYN-DEMO-0005` with an open promise due the day after the seed date | `PTP` | Demo step 6: simulated time breaks it → agent task |
| SC-08 | Case `SYN-DEMO-0006` with one promise broken 20 days ago and one open | `PTP` | Second broken promise → escalation to L2 (R11-BR5) |
| SC-09 | Case `SYN-DEMO-0007`, allocated to AG-01, with a full history: allocation, notice, 2 calls, 2 visits, 2 typed notes (Hindi, Marathi), a kept promise, a payment with its receipt, a resolved dispute | `IN_PROGRESS` | Demo step 9: evidence pack, then tamper with a row and verification fails (R15) |
| SC-10 | Tamil Nadu case `SYN-DEMO-0008` | Allocated to AG-09 | CR-18 banner (R15-BR7) |
| SC-11 | MFI borrower with 2 successive missed meetings | Home visit allowed | CR-14 gate open (R15-BR6) |
| SC-12 | MFI borrower with 1 missed meeting | Home visit blocked | CR-14 gate closed |
| SC-13 | Borrower with 3 loans, 2 messages already sent today | Next message reaches the daily cap of 3 | Caps across loans (R15-BR5, R01-AC3) |
| SC-14 | Case whose pin code no branch owns | In "Unmapped pin code" | R04-AC4 |
| SC-15 | Case with an open `AMOUNT_WRONG` dispute | `DISPUTED`; nudges stopped | R11-BR7 |
| SC-16 | Case `SYN-DEMO-0016`, allocated to AG-01: provisional cash ₹4,000, deposit overdue. The seed uses yesterday, or the newest earlier day whose deposit time is over | `PROVISIONAL`; escalation `DEPOSIT_OVERDUE` | W08; R10-BR5 |
| SC-17 | Flagged visits: one `FAR`, one `MOCK_LOCATION`, one `CLOCK_MISMATCH` | In the W09 review queue | R06-BR9 |
| SC-18 | `PAID` case and a later file showing it overdue again | `PAID` | Re-import reopens the same case (R21-AC5) |
| SC-19 | A city whose Negative share rose by more than 10 points against the previous 30 days | On the watch-list | R19-BR4 |
| SC-20 | Enough labelled outcomes (≥ 200 score rows older than 30 days) that "Run learning job now" makes a proposal which reorders the queue | — | Demo step 8; R14-BR6 |
| SC-21 | The empty second lender, with its own `EXEC` user | No data | R22-AC3 |

**Run-time scenarios** use these records but are not seeded states:
- reassigning SC-05 while AG-01 is offline (R04-AC6);
- cash at the ₹2,00,000 limit (R09-BR3);
- a duplicate webhook (R10-AC3).

[[Test Plan]] owns their steps.

## 5. Generation and reset

### Generation

The generator lives with the application code ([[Integration - Seed Data]] §5). One command runs every step, in order:

1. **Reference data:** load the pin-code directory into `E31` (Build Plan `T-03` downloads it).
2. **Tenant:**
   - The setup account creates the lender (`demo_mode = true`) and its first Executive, then is disabled.
   - Then, as normal commands: the regions and branches; the branch pin-code ownership CSV; the portfolios with their rule rows and default rule; templates; agencies; users and agent profiles.
   - Each step writes its audit events like any other command, so the hash chain is genuine from the first row.
3. **Accounts:** generate the 2,000-row file from the fixed seed and send it through the import endpoint (R01-BR9).
4. **History:** replay 90 days of activity under simulated time, day by day, through the same commands and jobs the product uses ([[R15 Audit and Compliance|R15]]-BR2):
   - allocation runs and confirms;
   - `SIMULATED` nudges;
   - phone actions pushed through `/sync/push` from seeded devices;
   - digital payments through signed mock webhooks into the real Razorpay handler (labelled simulated, [[Architecture#7. Risks and fallbacks]]);
   - cash deposits confirmed by the seeded L2 users;
   - the breach, ageing, label and sentiment jobs.

   Every rule then holds for the history as it does live: no row that the product could not have produced.
5. **Scripted cases:** apply SC-01 … SC-21 on top, then clear the simulated offset.
6. **Check:** run the audit chain check and the acceptance tests that read seed data. Print the counts.

### Repeatability

- **Same output:** the same seed number and the same seed date give the same records.
- **Seeds:** Faker's and the generator's random sources use the fixed seed.
- **IDs:** **proposed** UUID v5, derived from the seed and each record's natural key, so IDs also repeat.
- **Times:** stored relative to the seed date.

### Reset

The application cannot delete audit rows ([[R15 Audit and Compliance|R15]]-BR4), so a reset is **not** an API call. The operator runs a reset script:

1. Stop the API.
2. Drop and recreate the database.
3. Run migrations.
4. Restore a "golden" `pg_dump` taken right after a clean seed. Restoring is fast; re-running the generator is the slow fallback.
5. Start the API, with the simulated offset cleared.

Run the reset before every demo run. The golden dump holds synthetic data only and lives with the demo VM, not in the vault.

**Nightly reset during judging** ([[Decision Log]] 2026-12-07): from 21 Dec until the results, the same script runs every night on the VM from a scheduled job at 03:00 India time (decided 2026-12-07), so anything a judge changes is undone by morning ([[Non-Functional Requirements]] NFR-A10). Razorpay test links used by judges still count against the test-mode link cap, which a reset does not restore ([[Architecture#7. Risks and fallbacks]]).

### Demo accounts for judges

Sign-in screen W01 lists, in demo mode only, the synthetic accounts a judge can use ([[Wireframes]] W01, [[Decision Log]] 2026-12-07):

- **Web:** one seeded L2, one seeded L1 and the Executive, each with the "Demo account" badge. Their passwords come from the VM's env file and are shown on W01; they are never written in the vault or the repository.
- **Agent app:** AG-11 is reserved for judges, with a synthetic phone number, not a team phone (decided 2026-12-07). A judge registers the APK with that number; the OTP shows in the demo inbox W18 ([[R17 Role Permissions|R17]]-BR6). Registering revokes that agent's previous device, which is why it is not an agent the team demos with.

### Load-test variant

The same generator, with history skipped, writes 50,000 cases into a separate load-test lender on the Azure VM. The queue is measured at p95 and the result recorded with its date and the VM size (R22-BR1, R22-AC1).

## 6. Open questions

- [x] **Q1 Second portfolio and the "add a portfolio" step:**
  - R22-BR1 seeds 2 portfolios (one `MFI`), and R15-BR10 says the seed already has an MFI portfolio.
  - R22-AC2 shows "a second portfolio added by configuration only" live.
  - Proposed: seed `PL` and `MFI`; the live step adds a small third portfolio (for example `TW`) by configuration and imports a few rows into it.
  - Owner to confirm.
  - **Decided 2026-12-07:** seed `PL` and `MFI`; the live step adds `TW` by configuration only and imports a few rows.
- [x] **Q2 Organisation layout:** §2's regions, branches, L2 and L1 counts and agent split are proposals.
  - **Decided 2026-12-07:** accepted: 2 regions, 4 branches, 4 L2, 2 L1, 1 Executive, 10 agents.
- [x] **Q3 Percentages:** every "proposed" row in §3 is a starting value; R22 and the Seed Data note fix only sizes, states and the five patterns.
  - **Decided 2026-12-07:** accepted as starting values.
- [x] **Q4 History by replay:** §5 step 4 builds the history through real commands under simulated time, rather than inserting rows directly. This is slower, but it keeps the audit chain and payment truth honest ([[Differentiator Register#D2 Payment Truth|D2]]). Owner to confirm; the alternative is direct inserts labelled as backfill.
  - **Decided 2026-12-07:** yes: history is built by replaying real commands under simulated time.
- [x] **Q5 Seed date versus rule effective dates:** RBI rules such as CR-03 and CR-04 take effect on 2027-01-01, after the 21 Dec demo. See [[Business Rules Catalogue#7. Open questions]] Q14.
  - **Decided 2026-12-07:** the Guard enforces the configured rules regardless of date ([[Business Rules Catalogue]] §6.2).
- [x] **Q6 Team contact details:** the scripted borrowers that receive live messages need team phone numbers and inboxes in a local configuration file. Who holds it, and which phones are on the SMS allow-list (Build Plan `T-07`, `T-08`)?
  - **Decided 2026-12-07:** an untracked, gitignored local config file held by Nilanchal; the three team phones are the SMS and WhatsApp allow-list. Never in the vault or the repository.
- [x] **Q7 Pin-code directory:** depends on `T-03`. If too few pin codes have coordinates in a district, choose another district.
  - **Decided 2026-12-07:** moved to [[Build Plan]] §3 `T-03`; choose another district if coverage is too low.

Vault-wide questions go in [[Open Questions]].
