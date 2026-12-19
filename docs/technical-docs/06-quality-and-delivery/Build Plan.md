---
type: technical-doc
doc: 19
status: reviewed
owner: AI
updated: 2026-12-07
tags: [technical]
---

# Build Plan

> **Status: reviewed (written by AI on 2026-12-07 from locked notes and the build-plan grilling of 2026-12-07).** Rules: [[Conventions]]. Everything except the ticket list (§3.2) is settled. The tickets are written in a separate `/to-tickets` session; lock this note when §3.2 is filled.

**What it settles:** Task order, owners and dates.

**Written from:** [[PRD#7. Dependencies and risks]] (build order) · [[Test Plan]] · [[Traceability Matrix]] · [[Decision Log]] 2026-12-04 (event timing, S3) and 2026-12-07 (schedule, hosting, judging access, build and test workflow)

## 1. Constraints

- **Dates:**
  - the whole project is due on **21 Dec 2026**, when presentations start ([[Decision Log]] 2026-12-04, 2026-12-07);
  - the finals are on 23–24 Jan 2027 ([[Rules#Timeline]]);
  - from 21 Dec until the results, judges may open the hosted site at any time ([[Non-Functional Requirements]] NFR-A10).
- **Scope:** every acceptance criterion of R01–R23 passes by 21 Dec. R24 is built only after that. No must-have is cut.
- **Team:** three developers (Jamil, Nilanchal, Mahipal). Only one writes code at a time; there are no fixed coding hours. The other two may do team tasks and manual testing meanwhile ([[Decision Log]] 2026-12-07).
- **How code is written:** agent-assisted. Developers implement tickets with an AI coding agent, then review and test the result.
- **Budget:** ₹0. Open-source and free tiers only.
- **Data:** synthetic only, labelled synthetic.
- **Hosting:** the web app is built in `web/` and served by Vercel from `main`; the API and data run on the Azure VM ([[Architecture#4. Deployment]]). The hosted link may break during the build, but it must show the finished work from 21 Dec.

## 2. Milestones

The order follows [[PRD#7. Dependencies and risks]]: foundations, then the case pipeline, then the field app and money, then what is built on confirmed payments.

| Milestone | Date | What works | Requirements |
|---|---|---|---|
| **M1** Platform and foundations | 9 Dec | Repository and Docker Compose; database with migrations; sign-in, roles and data scope; masking and field encryption; audit chain. API on the VM over HTTPS; the web shell on Vercel reaches it | R17, R16 (masking, encryption), R15 (audit, R15-BR1 – BR4) |
| **M2** Case pipeline and manager screens | 13 Dec | Import → asset tag and default flag → score → track → allocation, on the web; case state machine; Compliance Guard; portfolios and lenders by configuration; seed, reset and demo controls | R1, R18, R2, R3, R4, R21, R15 (Guard), R22, R23 |
| **M3** Field app and money | 17 Dec | Agent app offline with sync; worklist and case; check-in; cash and QR; payment confirmation; promises and escalation; notes; nudges. APK published on a GitHub Release | R7, R5, R6, R9, R10, R11, R20, R8 |
| **M4** Built on top, test pass, freeze | 20 Dec | Dashboards and leaderboard on confirmed payments; learning loop; sentiment view. Load test; full milestone test pass; bug fixes; freeze | R12, R13, R14, R19; then every remaining criterion |
| **Ready** | 21 Dec | The ready conditions in [[Test Plan#5. Entry and exit criteria]] hold on `https://recover-iq-nine.vercel.app/` | R01–R23 |
| **R24 phase** | after Ready | Real speech-to-text, the sentiment model and the v2 risk score replace the fallbacks | R24 |

**Which criteria a milestone checks:** each ticket lists the test IDs it completes. A criterion that needs a later requirement, for example R15-AC1 (hard blocks on visits and nudges), is checked at the milestone where its last part lands. Every criterion is checked again before Ready.

**AI worker before Ready:** R20 is built with the job queue, the worker endpoints and a stub worker that returns a pre-made transcript (R20-AC1 allows it) and can be made to fail (R20-AC4). R19 uses its keyword rules and R2 the v1 scorecard (R24-BR1 fallbacks).

**APK:** built locally with the Android SDK (`expo run:android` / Gradle), not with Expo's cloud build service. The first agent-app ticket makes this build work.

## 3. Task list

### 3.1 Team tasks

Tasks that are not code. Moved here from research notes (2026-12-06, lock rule in [[Conventions]] §4). **Owner** "open" means any teammate; a named owner holds the account the task needs ([[Decision Log]] 2026-12-07). **Status** is "open" until the owner reports it done.

| ID | Task | From | Owner | Due | Status |
|---|---|---|---|---|---|
| T-01 | Create the Azure for Students subscription; read its Allowed locations and B-family quota; if India is not allowed, stop and ask ([[Compliance Rules Register#CR-09 Data stored in India\|CR-09]]) | [[Integration - Hosting]] | Nilanchal | M1, 9 Dec | open |
| T-02 | Read disk, public IP and egress prices for the chosen setup in the Azure pricing calculator; check against the credit, including running the VM without a break from 21 Dec to the results | [[Integration - Hosting]] | open | M1, 9 Dec | open |
| T-03 | Download the data.gov.in pin-code directory with coordinates in a browser; record row count and missing-coordinate rate | [[Integration - Maps and Distance]] | open | M2, 13 Dec | done 2026-12-18: 157,126 rows, 8.6 % without coordinates (`OQ-22`) |
| T-04 | Run the `OQ-02` speech-to-text CPU benchmark (incl. the int8/ONNX build and sentiment CPU time per 1,000 notes) | [[Integration - Speech-to-Text]] · [[Integration - Sentiment Model]] | open | R24 phase | open |
| T-05 | Write the labelled sentiment test set (Hindi, Marathi, English, Hinglish), labelled synthetic | [[Integration - Sentiment Model]] | open | M4, 20 Dec | open |
| T-06 | Copy the Home Credit column definitions once `OQ-01` clears | [[Integration - Risk Model Training Data]] | Nilanchal | when `OQ-01` clears | open |
| T-07 | Set up the WhatsApp test number; record the recipient limit and test-number terms shown in the dashboard; send a real webhook and confirm `X-Hub-Signature-256` is an HMAC-SHA256 of the raw body with the app secret | [[Integration - WhatsApp]] | open | M3, 17 Dec | open |
| T-08 | Send a 20-message burst through the SMS gateway; record any rate limit. Set up the phone for incoming SMS (`RECEIVE_SMS`, RCS off, battery optimisation off) and check a `STOP` reply arrives as `sms:received` | [[Integration - SMS]] | Nilanchal | M3, 17 Dec | open |
| T-09 | Hindi and Marathi wording sessions with outside testers | [[P1 Field Recovery Agent]] | open | M4, 20 Dec | open |
| T-10 | One-page breach runbook (72-hour board report, borrower notice) | [[Compliance Rules Register#CR-10 Masking, logs and breach reporting\|CR-10]] | open | M4, 20 Dec | open |
| T-11 | Register the team's free student domain; point it at the VM; authenticate it in Brevo | [[Integration - Hosting]] · [[Integration - Email]] | Nilanchal | M1, 9 Dec | open |
| T-12 | Pin Python, PostgreSQL, PostGIS and web library versions in the repository when the code starts | [[Architecture]] | open | M1, 9 Dec | done 2026-12-07 |
| T-13 | Decide the repository layout for application code (API package root, where `openapi.json` and the env file template live) | [[API Contracts]] | open | M1, 9 Dec | done 2026-12-07 |
| T-14 | Test every agent (**M**) screen on the team's lowest-spec phone, outdoors at midday and at the largest font size | [[Wireframes]] · [[UX Guidelines Research]] | open | M3, 17 Dec | open |
| T-15 | Read the Vercel project's plan terms and build limits; check its settings: root directory `web/`, production branch `main`, single-page-app rewrites so deep links load, `VITE_API_BASE_URL` set | [[Integration - Hosting]] | open | M1, 9 Dec | open |
| T-16 | From 21 Dec until the results, once a week: open `https://recover-iq-nine.vercel.app/`, sign in with a demo account, check the queue loads and the nightly reset ran; restart the VM if not | [[Non-Functional Requirements]] NFR-A10 | open | weekly from 21 Dec | open |

### 3.2 Tickets

Code work, as vertical slices: each one a narrow but complete path through database, API, screen and tests, small enough for about a day including testing ([[Decision Log]] 2026-12-07), and described well enough for an agent to start from the issue alone.

- **IDs:** `TK-01`, `TK-02`, … ([[Conventions]] §5). Each GitHub Issue title starts with its `TK-` ID.
- **Each ticket lists:** what it delivers, the tickets that block it, its milestone, its R-IDs and the test IDs it completes ([[Test Plan#2. Test cases]]).
- **Owner:** none. Issues are not assigned; the builder adds the `in-progress` label.
- **Written in:** a separate `/to-tickets` session that reads this note and publishes the list to GitHub Issues. The list is added here when that session ends.

Written in the `/to-tickets` session of 2026-12-07: 27 tickets up to Ready and 3 for the R24 phase. The pick rule (§4) skips TK-28 – TK-30 until Ready. Each ticket is built with `/implement`: one ticket per session, one PR. Criteria not listed here are checked at milestone passes (R05-AC6, R22-AC4, R23-AC1, R23-AC2) or are slide evidence (R14-AC6, R22-AC5, R23-AC5).

| ID    | Ticket                                                                                            | Milestone | Blocked by                      | Requirements                       | Test IDs it completes                                                                                                       |
| ----- | ------------------------------------------------------------------------------------------------- | --------- | ------------------------------- | ---------------------------------- | --------------------------------------------------------------------------------------------------------------------------- |
| TK-01 | API skeleton, CI on a real database, web sign-in with data scope                                  | M1        | T-12, T-13                      | R17                                | R17-AC2, R17-AC3                                                                                                            |
| TK-02 | Permission matrix, audit chain (W14), users and devices (W16)                                     | M1        | TK-01                           | R15, R17                           | R17-AC1, R17-AC4, R17-AC6, R15-AC3 (actions built so far), R15-AC4 (tamper part), R15-AC5                                   |
| TK-03 | Field encryption, masking by role, audited unmask                                                 | M1        | TK-02                           | R16                                | R16-AC1, R16-AC2, R16-AC3                                                                                                   |
| TK-04 | Hosted: API on the VM over HTTPS, web on Vercel, secret scan                                      | M1        | TK-01, T-01, T-11, T-15         | CR-09, R16                         | R16-AC4, R16-AC6, CR-09                                                                                                     |
| TK-05 | Simulated time and case import (W15)                                                              | M2        | TK-02, TK-03                    | R01, R23                           | R23-AC3, R01-AC1, R01-AC3, R01-AC4, R01-AC6                                                                                 |
| TK-06 | DPD, SMA/NPA, default flag, case state machine                                                    | M2        | TK-05                           | R01, R18, R21                      | R01-AC2, R01-AC5, R18-AC1, R18-AC2, R21-AC3, R21-AC4, R21-AC5, R21-AC6                                                      |
| TK-07 | v1 score, ranked queue (W03), case detail (W04) with live updates                                 | M2        | TK-06                           | R02, R21                           | R02-AC1, R02-AC2, R02-AC3, R02-AC4, R02-AC5, R02-AC6, R21-AC1 (part; completed in TK-18)                                    |
| TK-08 | Track decision, override, rule configuration (W11)                                                | M2        | TK-07                           | R03, R18                           | R03-AC1, R03-AC2, R03-AC3, R03-AC4, R03-AC5, R18-AC3, R18-AC4, R18-AC5                                                      |
| TK-09 | Compliance Guard, contact windows (W10), message outbox and demo inbox (W18)                      | M2        | TK-06                           | CR-07, CR-11, CR-12, R08, R15, R22 | R22-AC2, R15-AC1 (contact-window part), R08-AC7, CR-07, CR-11, CR-12                                                        |
| TK-10 | Lender and branch setup: pin codes (W06), second lender, agencies (W17), settings (W19)           | M2        | TK-05, T-03                     | CR-13, R04, R22                    | R04-AC4, R22-AC3, CR-13                                                                                                     |
| TK-11 | Allocation (W05): filters, proposals, confirm with notice, lifecycle                              | M2        | TK-08, TK-09, TK-10             | R04                                | R04-AC1, R04-AC2, R04-AC3, R04-AC5 (web part), R04-AC7, R04-AC8                                                             |
| TK-12 | Seed generator, scripted cases, reset                                                             | M2        | TK-10, TK-11                    | NFR-A10, R23                       | R23-AC4, NFR-A10 (nightly reset part)                                                                                       |
| TK-13 | Agent app shell, OTP then PIN, local APK on a GitHub Release                                      | M3        | TK-02, TK-04                    | R17                                | R17-AC5 (sign-in part)                                                                                                      |
| TK-14 | Offline sync: outbox, push/pull, conflicts, lost and second phone                                 | M3        | TK-06, TK-13                    | R07, R17, R21                      | R07-AC1, R07-AC2, R07-AC3, R07-AC4, R07-AC5, R07-AC6 (Sync T9; T10 in TK-21), R07-AC7, R07-AC8, R21-AC2, R17-AC5 (Sync T12) |
| TK-15 | Worklist (M02), case (M03), ID card (M14), outcome logging (M06)                                  | M3        | TK-11, TK-14                    | R05                                | R05-AC1, R05-AC2, R05-AC3, R05-AC4, R05-AC5                                                                                 |
| TK-16 | Visit check-in (M04), visit flags and review (W09)                                                | M3        | TK-15                           | CR-20, R06                         | R06-AC1, R06-AC2, R06-AC3, R06-AC4, R06-AC5, CR-20                                                                          |
| TK-17 | Guard on the phone: visit window, home-visit rules, microfinance meeting (M11), call bridge (M05) | M3        | TK-09, TK-16                    | CR-18, R04, R06, R15               | R06-AC6, R04-AC5 (phone part), R04-AC6, R15-AC2, R15-AC7, R15-AC8, CR-18                                                    |
| TK-18 | Online payment: link and QR (M08), webhook, poller, FINAL receipt (B03)                           | M3        | TK-15                           | R09, R10, R21                      | R09-AC1, R09-AC2, R09-AC5, R09-AC6, R10-AC1, R10-AC2, R10-AC3, R10-AC4, R10-AC5, R10-AC7, R21-AC1                           |
| TK-19 | Cash: PROVISIONAL receipt, ₹2 lakh limit, deposits (W08), double payment                          | M3        | TK-14, TK-18                    | R09, R10, R21                      | R09-AC3, R09-AC4, R10-AC6, R21-BR5 double-payment check (Test Plan §4)                                                      |
| TK-20 | Promises (M09), judgement, escalations and disputes (W07, M10)                                    | M3        | TK-18                           | R11, R21                           | R11-AC1, R11-AC2, R11-AC3, R11-AC4, R11-AC5, R11-AC6, R21-AC7                                                               |
| TK-21 | Borrower notes (M07) with stub transcription worker                                               | M3        | TK-15                           | R07, R20                           | R20-AC1, R20-AC2, R20-AC3, R20-AC4, R20-AC5, R20-AC6, R07-AC6 (Sync T10)                                                    |
| TK-22 | Nudges: cadence, guards, SMS/WhatsApp/email with fallback                                         | M3        | TK-09, TK-18, TK-20, T-07, T-08 | CR-16, R08, R15                    | R08-AC1, R08-AC2, R08-AC3, R08-AC4, R08-AC5, R08-AC6, R15-AC1, CR-16                                                        |
| TK-23 | Dashboard (W02), leaderboard (W13), My progress (M13)                                             | M4        | TK-19                           | R12, R13                           | R12-AC1, R12-AC2, R12-AC3, R12-AC4, R13-AC1, R13-AC2, R13-AC3, R13-AC4, R13-AC5, R13-AC6                                    |
| TK-24 | Learning loop (W11)                                                                               | M4        | TK-07, TK-22                    | R14                                | R14-AC1, R14-AC2, R14-AC3, R14-AC4, R14-AC5                                                                                 |
| TK-25 | Sentiment scoring and map (W12)                                                                   | M4        | TK-21, T-05                     | R19                                | R19-AC1, R19-AC2, R19-AC3, R19-AC4, R19-AC5, R19-AC6                                                                        |
| TK-26 | Retention purge, evidence pack (W04), due-diligence pack (W19)                                    | M4        | TK-10, TK-20, TK-21             | R15, R16                           | R16-AC5, R16-AC7, R15-AC4 (purge part), R15-AC6                                                                             |
| TK-27 | Load test at 50,000 cases; backup, restore, failover                                              | M4        | TK-04, TK-07                    | NFR-A1, NFR-A2, R22                | R22-AC1, NFR-A1, NFR-A2                                                                                                     |
| TK-28 | Real speech-to-text worker                                                                        | R24 phase | TK-21, T-04                     | R20, R24                           | R20-AC7, R24-AC1 (part)                                                                                                     |
| TK-29 | Sentiment model with rules fallback                                                               | R24 phase | TK-25                           | R24                                | R24-AC1 (part), R24-AC2 (part)                                                                                              |
| TK-30 | v2 risk model, AI chips and fallbacks                                                             | R24 phase | TK-24, T-06                     | R24                                | R24-AC1, R24-AC2, R24-AC3, R24-AC4                                                                                          |

## 4. Order of work

**Critical path:** with one person coding at a time, every ticket is on it. The order is the milestone order in §2, and inside each milestone the order in [[PRD#7. Dependencies and risks]]:

1. **M1:** repository layout and version pins (`T-13`, `T-12`) → Compose and database → roles and scope (R17) → masking and encryption (R16) → audit chain (R15) → deploy: VM over HTTPS (`T-01`, `T-11`) and the web shell on Vercel (`T-15`).
2. **M2:** intake (R1) → asset tag and default flag (R18) → score (R2) → track (R3) → allocation (R4), with the case state machine (R21) and the Compliance Guard (R15) as the pipeline needs them; then lenders and portfolios (R22) and seed, reset and demo controls (R23).
3. **M3:** sync (R7) and the agent app shell with its local APK build → worklist and case (R5) → check-in (R6) → cash and QR (R9) → payment confirmation (R10) → promises and escalation (R11) → notes (R20) → nudges (R8).
4. **M4:** dashboards (R12) → leaderboard (R13) → learning loop (R14) → sentiment view (R19) → load test (R22-AC1) → milestone test pass, bug fixes, freeze.
5. **After Ready:** R24.

**Pick rule:** the builder takes the lowest-numbered open ticket whose blockers are all closed. A ticket may start before the PR it depends on is merged by branching from that PR's branch, then rebasing once it is merged ([[Decision Log]] 2026-12-07).

**In parallel with the coder:**
- the team tasks in §3.1, by their due dates;
- manual checks (Web, Phone) of merged tickets;
- the milestone test pass by someone who did not build the tickets ([[Test Plan#1. Approach]]).

## 5. Risks

| Risk | Effect | Response |
|---|---|---|
| **No fixed coding hours**, one coder at a time, 147 criteria in 13 days | Milestones slip | Compare progress with each milestone date. If a milestone is missed, cut in this order: (1) R24; (2) visual polish; (3) Slide criteria shown as evidence only. Live and Test criteria are never dropped ([[Decision Log]] 2026-12-07) |
| M4 holds four requirements, the load test and the full test pass in 3 days | Too little time to test and fix | Run each milestone's test pass as soon as its tickets merge, not only on 20 Dec |
| Central India not allowed on the student subscription (`T-01`) | Hosting cannot meet [[Compliance Rules Register#CR-09 Data stored in India\|CR-09]]; M1 blocked | Stop and ask before choosing a region ([[Architecture#7. Risks and fallbacks]]) |
| HTTPS on the API not ready (`T-11`) | The hosted web app cannot call the API | Domain and TLS are due at M1; DuckDNS is the fallback ([[Architecture#4. Deployment]]) |
| The local APK build fails | No agent app for M3 or for judges | The first agent-app ticket makes the build work before any feature work |
| SMS or WhatsApp limits (`T-07`, `T-08`) | Live nudge delivery | The labelled demo inbox (R08-BR8) |
| Speech-to-text too slow (`OQ-02`) | R20-AC7 and R24 claims | Stub worker and pre-made transcript before Ready (§2); real models only in the R24 phase |
| One person holds four account-bound tasks (`T-01`, `T-06`, `T-08`, `T-11`) | Those tasks wait on one person | Due dates in §3.1 put three of them by M1 or M3; status is checked at each milestone |
| VM down while judges look (21 Dec to the results) | Empty dashboard | `T-16` weekly check ([[Architecture#7. Risks and fallbacks]]) |

## 6. Open questions

- [x] **Ticket list (§3.2):** added by the `/to-tickets` session on 2026-12-07. Lock this note after the owner reads it.

Vault-wide questions go in [[Open Questions]].
