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
| T-03 | Download the data.gov.in pin-code directory with coordinates in a browser; record row count and missing-coordinate rate | [[Integration - Maps and Distance]] | open | M2, 13 Dec | open |
| T-04 | Run the `OQ-02` speech-to-text CPU benchmark (incl. the int8/ONNX build and sentiment CPU time per 1,000 notes) | [[Integration - Speech-to-Text]] · [[Integration - Sentiment Model]] | open | R24 phase | open |
| T-05 | Write the labelled sentiment test set (Hindi, Marathi, English, Hinglish), labelled synthetic | [[Integration - Sentiment Model]] | open | M4, 20 Dec | open |
| T-06 | Copy the Home Credit column definitions once `OQ-01` clears | [[Integration - Risk Model Training Data]] | Nilanchal | when `OQ-01` clears | open |
| T-07 | Set up the WhatsApp test number; record the recipient limit and test-number terms shown in the dashboard; send a real webhook and confirm `X-Hub-Signature-256` is an HMAC-SHA256 of the raw body with the app secret | [[Integration - WhatsApp]] | open | M3, 17 Dec | open |
| T-08 | Send a 20-message burst through the SMS gateway; record any rate limit. Set up the phone for incoming SMS (`RECEIVE_SMS`, RCS off, battery optimisation off) and check a `STOP` reply arrives as `sms:received` | [[Integration - SMS]] | Nilanchal | M3, 17 Dec | open |
| T-09 | Hindi and Marathi wording sessions with outside testers | [[P1 Field Recovery Agent]] | open | M4, 20 Dec | open |
| T-10 | One-page breach runbook (72-hour board report, borrower notice) | [[Compliance Rules Register#CR-10 Masking, logs and breach reporting\|CR-10]] | open | M4, 20 Dec | open |
| T-11 | Register the team's free student domain; point it at the VM; authenticate it in Brevo | [[Integration - Hosting]] · [[Integration - Email]] | Nilanchal | M1, 9 Dec | open |
| T-12 | Pin Python, PostgreSQL, PostGIS and web library versions in the repository when the code starts | [[Architecture]] | open | M1, 9 Dec | open |
| T-13 | Decide the repository layout for application code (API package root, where `openapi.json` and the env file template live) | [[API Contracts]] | open | M1, 9 Dec | open |
| T-14 | Test every agent (**M**) screen on the team's lowest-spec phone, outdoors at midday and at the largest font size | [[Wireframes]] · [[UX Guidelines Research]] | open | M3, 17 Dec | open |
| T-15 | Read the Vercel project's plan terms and build limits; check its settings: root directory `web/`, production branch `main`, single-page-app rewrites so deep links load, `VITE_API_BASE_URL` set | [[Integration - Hosting]] | open | M1, 9 Dec | open |
| T-16 | From 21 Dec until the results, once a week: open `https://recover-iq-nine.vercel.app/`, sign in with a demo account, check the queue loads and the nightly reset ran; restart the VM if not | [[Non-Functional Requirements]] NFR-A10 | open | weekly from 21 Dec | open |

### 3.2 Tickets

Code work, as vertical slices: each one a narrow but complete path through database, API, screen and tests, small enough for about half a day including testing, and described well enough for an agent to start from the issue alone.

- **IDs:** `TK-01`, `TK-02`, … ([[Conventions]] §5). Each GitHub Issue title starts with its `TK-` ID.
- **Each ticket lists:** what it delivers, the tickets that block it, its milestone, its R-IDs and the test IDs it completes ([[Test Plan#2. Test cases]]).
- **Owner:** none. Issues are not assigned; the builder adds the `in-progress` label.
- **Written in:** a separate `/to-tickets` session that reads this note and publishes the list to GitHub Issues. The list is added here when that session ends.

_Ticket list: to be added by the `/to-tickets` session._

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

- [ ] **Ticket list (§3.2):** written in the `/to-tickets` session. Lock this note after it is added.

Vault-wide questions go in [[Open Questions]].
