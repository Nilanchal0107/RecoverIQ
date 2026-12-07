---
type: technical-doc
doc: 19
status: stub
owner: 
updated: 2026-12-07
tags: [technical]
---

# Build Plan

> **Status: stub. Do not build from this note yet.** Rules: [[Conventions]]. Write from `locked` research only; a missing fact goes back into the research note first.

**What it settles:** Task order, owners and dates.

**Written from:** [[PRD]] · [[Open Questions]] (S3)

**Draft to start from:** [[03 Technical Brief]] (frozen, not a specification)

## 1. Constraints

_Cover: Event dates from [[Rules]], team size and the zero budget._

## 2. Milestones

_Cover: What works at each checkpoint, with a date._

## 3. Task list

_Cover: Table: task, requirement IDs, depends on, owner, due, status._

**Team tasks moved here from research notes (2026-12-06, lock rule in [[Conventions]] §4).** Owners and dates are set when this plan is written.

| ID | Task | From |
|---|---|---|
| T-01 | Create the Azure for Students subscription; read its Allowed locations and B-family quota; if India is not allowed, stop and ask ([[Compliance Rules Register#CR-09 Data stored in India\|CR-09]]) | [[Integration - Hosting]] |
| T-02 | Read disk, public IP and egress prices for the chosen setup in the Azure pricing calculator; check against the credit | [[Integration - Hosting]] |
| T-03 | Download the data.gov.in pin-code directory with coordinates in a browser; record row count and missing-coordinate rate | [[Integration - Maps and Distance]] |
| T-04 | Run the `OQ-02` speech-to-text CPU benchmark (incl. the int8/ONNX build and sentiment CPU time per 1,000 notes) | [[Integration - Speech-to-Text]] · [[Integration - Sentiment Model]] |
| T-05 | Write the labelled sentiment test set (Hindi, Marathi, English, Hinglish), labelled synthetic | [[Integration - Sentiment Model]] |
| T-06 | Copy the Home Credit column definitions once `OQ-01` clears | [[Integration - Risk Model Training Data]] |
| T-07 | Set up the WhatsApp test number; record the recipient limit and test-number terms shown in the dashboard; send a real webhook and confirm `X-Hub-Signature-256` is an HMAC-SHA256 of the raw body with the app secret | [[Integration - WhatsApp]] |
| T-08 | Send a 20-message burst through the SMS gateway; record any rate limit. Set up the phone for incoming SMS (`RECEIVE_SMS`, RCS off, battery optimisation off) and check a `STOP` reply arrives as `sms:received` | [[Integration - SMS]] |
| T-09 | Hindi and Marathi wording sessions with outside testers | [[P1 Field Recovery Agent]] |
| T-10 | One-page breach runbook (72-hour board report, borrower notice) | [[Compliance Rules Register#CR-10 Masking, logs and breach reporting\|CR-10]] |
| T-11 | Register the team's free student domain (held by a teammate, name not recorded); point it at the VM; authenticate it in Brevo | [[Integration - Hosting]] · [[Integration - Email]] |
| T-12 | Pin Python, PostgreSQL, PostGIS and web library versions in the repository when the code starts | [[Architecture]] |
| T-13 | Decide the repository layout for application code (API package root, where `openapi.json` and the env file template live) | [[API Contracts]] |
| T-14 | Test every agent (**M**) screen on the team's lowest-spec phone, outdoors at midday and at the largest font size | [[Wireframes]] · [[UX Guidelines Research]] |
| T-15 | Read the Vercel project's plan terms and build limits; check its settings: root directory `web/`, production branch `main`, single-page-app rewrites so deep links load, `VITE_API_BASE_URL` set | [[Integration - Hosting]] |
| T-16 | From 21 Dec until the results, once a week: open `https://recover-iq-nine.vercel.app/`, sign in with a demo account, check the queue loads and the nightly reset ran; restart the VM if not | [[Non-Functional Requirements]] NFR-A10 |

## 4. Order of work

_Cover: Critical path and what can run in parallel._

## 5. Risks

_Cover: Slippage risks and the response. No must-have requirement may be cut._

## 6. Open questions

_Anything unanswered. Vault-wide questions go in [[Open Questions]]._

- [ ] 
