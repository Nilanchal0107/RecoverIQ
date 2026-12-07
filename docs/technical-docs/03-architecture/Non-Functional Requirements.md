---
type: technical-doc
doc: 14
status: reviewed
owner: AI
updated: 2026-12-07
tags: [technical]
---

# Non-Functional Requirements

> **Status: reviewed. Reopened 2026-12-07 for the web-hosting change ([[Decision Log]] 2026-12-07); relock after review.** Before that: **locked (written by AI on 2026-12-06 from locked notes; §7 settled 2026-12-07). Locked by the owner on 2026-12-07 ([[Decision Log]]).** Any remaining **proposed** marker was accepted at lock (lock grilling Q56). Rules: [[Conventions]]. Every target is set by the rule cited next to it, and this note gathers them into one checklist. To change a number, change the rule; this note follows. Targets marked "a starting point, not sourced" are decisions in their notes, which field interviews (`OQ-06`) may revise.

**What it settles:** Performance, security, retention and scale targets.

**Written from:** [[R16 Security and Privacy]] · [[R22 Mobile-First Auditable Scalable]] · [[R07 Offline Capability]] · [[R10 Payment Confirmation]] · [[R15 Audit and Compliance]] · [[R17 Role Permissions]] · [[R21 Shared Case Record]] · [[Integration - Hosting]] · [[Compliance Rules Register]]

**Draft it replaces:** [[03 Technical Brief#Non-functional requirements]] (frozen). Its "sync of 20 changes < 5 s on 4G" is now [[R07 Offline Capability|R7]]-BR11 (decided 2026-12-07) and target NFR-P16.

## 1. Performance

| ID | Target | Value | Rule |
|---|---|---|---|
| NFR-P1 | Case queue load at pilot scale (50,000 open cases, on the Azure VM) | < 2 s at p95; result recorded with date and VM size | [[R22 Mobile-First Auditable Scalable\|R22]]-BR1 |
| NFR-P2 | Status change visible in other web sessions | ≤ 2 s after commit, no reload | [[R21 Shared Case Record\|R21]]-BR7 |
| NFR-P3 | Gateway webhook to `PAID` visible on the web | < 5 s end to end | R21-BR7, [[R10 Payment Confirmation\|R10]]-AC1 |
| NFR-P4 | Webhook answered | `2xx` within 5 s | R10-BR2 |
| NFR-P5 | Missed webhook recovered by the poller | within one 5-min cycle | R10-BR4 |
| NFR-P6 | Synced check-in on the live map | ≤ 5 s | [[R12 Dashboards\|R12]]-BR3 |
| NFR-P7 | Dashboard period metrics | refreshed every 5 min and on "refresh", with "as of hh:mm" | R12-BR3 |
| NFR-P8 | Mobile pull while open and online | every 60 s, plus on open, reconnect, after a push and pull-to-refresh | R21-BR8 |
| NFR-P9 | Sync push batch | ≤ 50 rows per request; retries 5 s, 30 s, 2 min, then every 5 min | [[R07 Offline Capability\|R7]]-BR5 |
| NFR-P10 | GPS fix wait before using the last known fix | 20 s; last known ≤ 10 min old | [[R06 Visit and Location Tracking\|R6]]-BR3 |
| NFR-P11 | Import file | ≤ 10 MB and ≤ 50,000 rows, UTF-8 | [[R01 Case Intake\|R1]]-BR8 |
| NFR-P12 | Voice note | ≤ 2 min and < 2 MB | [[R20 Borrower Note Capture\|R20]]-BR3 |
| NFR-P13 | Final receipt after a digital payment | within seconds of confirmation | [[R09 Payment Collection and Receipt\|R9]]-AC5 |
| NFR-P14 | Agent app on the team's lowest-spec Android phone | every demo-path agent step runs | R22-AC4 |
| NFR-P15 | Speech-to-text and sentiment | background jobs, never blocking a user. Sentiment never runs alongside STT. Speed is **not set** until `OQ-02` is measured (`T-04`) | [[R19 Sentiment View\|R19]]-BR6, R20-BR6 |
| NFR-P16 | Sync of 20 queued changes | pushed and applied in < 5 s on 4G | [[R07 Offline Capability\|R7]]-BR11 |

## 2. Security and privacy

| ID | Requirement | Rule |
|---|---|---|
| NFR-S1 | HTTPS everywhere with TLS 1.2 or newer. API and data traffic ends at Caddy on the India-region host; the static web app is served over HTTPS by Vercel ([[Decision Log]] 2026-12-07). Plain HTTP only redirects | [[R16 Security and Privacy\|R16]]-BR4 |
| NFR-S2 | Phone, email, address and loan account number are encrypted in the application with AES-256-GCM before they reach PostgreSQL. Each value carries its key ID. Phone and loan account number also get an HMAC-SHA-256 blind index with a separate key | R16-BR3 |
| NFR-S3 | Two keys per environment, stored in an env file outside the repository and database, readable only by the API's system user. No key in the repository, database or vault | R16-BR5 |
| NFR-S4 | Every response masks fields by role (R16-BR1 table). The agent never receives a raw phone number. Every unmask and playback is audited | R16-BR1, [[R17 Role Permissions\|R17]]-BR2 |
| NFR-S5 | Every endpoint checks permission, rank and data scope on the server; out of scope returns `403` | R17-BR4 |
| NFR-S6 | Sessions: web access token 15 min, refresh 12 h. Agent: OTP at registration, then PIN, one active device, refresh 30 days | R17-BR6 |
| NFR-S7 | Phone database encrypted with SQLCipher (key in the Android Keystore through `expo-secure-store`). The app refuses to store data without it. A revoked device wipes on next contact | [[R07 Offline Capability\|R7]]-BR4 |
| NFR-S8 | Inbound webhooks are signature-checked before parsing; a bad signature returns `400` and has no effect | [[R10 Payment Confirmation\|R10]]-BR2 |
| NFR-S9 | Anything sent to an AI or speech service is pseudonymised first. No audio is sent to an outside service | R16-BR1, [[R20 Borrower Note Capture\|R20]]-AC6 |
| NFR-S10 | All data is held in India: VM in Central India (to be confirmed, `T-01`). The one exception is the AI worker, a team laptop in India, which handles audio and transcripts of **synthetic demo data only**; a pilot with real borrowers runs the worker on an India-region VM ([[Architecture]] AD-3, [[Decision Log]] 2026-12-07) | [[Compliance Rules Register#CR-09 Data stored in India\|CR-09]] |
| NFR-S11 | Consent: recording needs "Borrower agreed", stored with the note. Calls carry the recording notice | R20-BR4, [[Compliance Rules Register#CR-02 Call recording and retention\|CR-02]] |
| NFR-S12 | Location: foreground permission only; never background location | [[R06 Visit and Location Tracking\|R6]]-AC1 |
| NFR-S13 | Lender isolation: no endpoint returns another lender's data | [[R22 Mobile-First Auditable Scalable\|R22]]-AC3 |
| NFR-S14 | Breach procedure, including the 72-hour report: a one-page runbook | [[Compliance Rules Register#CR-10 Masking, logs and breach reporting\|CR-10]], `T-10` |

## 3. Retention and audit

**Retention periods:** set by the table in [[R16 Security and Privacy|R16]]-BR2, not copied here. In short:
- **Recordings and voice notes:** 6 months.
- **Borrower personal fields:** 1 year after `PAID` or `CLOSED`.
- **Audit events:** the life of the lender's account, and at least 1 year.
- **Phone cache:** until the case leaves the agent.

| ID | Requirement | Rule |
|---|---|---|
| NFR-R1 | A daily purge deletes or erases what is past its period, leaving a tombstone. A `legal_hold` stops every deletion for that case | R16-BR2 |
| NFR-R2 | A lender may set a **longer** period per data type, never a shorter one. On exit, data is handed back through the exit export, then deleted | R16-BR2, [[Compliance Rules Register#CR-24 RBI outsourcing due-diligence and exit portability\|CR-24]] |
| NFR-R3 | One audit event per logged action (R15-BR1 list), with the R15-BR2 fields, and never raw personal data in the payload | [[R15 Audit and Compliance\|R15]]-BR1, BR2 |
| NFR-R4 | One hash chain per lender: `hash = SHA-256(prev_hash ‖ payload_hash ‖ seq)`. Written in the same transaction as the change; appends serialised with an advisory lock | R15-BR3 |
| NFR-R5 | Append-only: the application's database user can only insert and read audit rows. A purge replaces the payload and keeps `payload_hash`, so the chain still verifies | R15-BR4 |
| NFR-R6 | Backups hold only ciphertext for the encrypted fields | R16-BR3 |

## 4. Scale

The numbers come from [[R22 Mobile-First Auditable Scalable|R22]]-BR1 (a starting point, not sourced; to be checked with a lender, `OQ-04`, `OQ-06`):

| | Demo | Pilot-lender design target |
|---|---|---|
| Lenders | 1 (plus 1 empty, to show isolation) | 1 |
| Portfolios | 2 (one microfinance) | 3 |
| Regions · branches | 2 · 4 | 5 · 50 |
| Agents | 10 | 300 |
| Open cases | 2,000 | 50,000 |
| Nudges per day | ~300 | ~20,000 |

**Pilot:** Phase 0 is one branch, about 10 agents, for 4 weeks ([[R23 Prototype and Pilot-to-Scale|R23]]-BR2).

**Path from branch to multi-region:**
- **Hierarchy:** Lender → Region → Branch, with portfolio as an attribute of the loan (R22-BR2).
- **Adding a portfolio:** configuration only (R22-AC2).
- **Adding a lender:** isolated by `lender_id` and its own audit chain.

**Shown as a plan only, not built** (R22-BR3):
- multi-lender onboarding;
- DLT, WhatsApp Business account and `1600`-series production channels;
- partitioning and high availability;
- the full due-diligence pack.

## 5. Availability and recovery

No uptime percentage is set for the demo: the goal is that the demo works whenever it is opened and no data is lost. A pilot target waits on `OQ-10` ([[Open Questions]]).

| ID | Requirement | Source |
|---|---|---|
| NFR-A1 | Nightly `pg_dump` of the database, copied to Azure Blob Storage in the same India region (cost checked under Build Plan `T-02`). The worst-case loss is one day of server data; phone work not yet synced survives on the phones | [[Decision Log]] 2026-12-06, [[Integration - Hosting]] |
| NFR-A2 | VM down: run the same Docker Compose file on a laptop. Webhooks are replayed from saved payloads, since no tunnel is used | Integration - Hosting §7 |
| NFR-A3 | Credit used up: a teammate's subscription takes over from the same Compose file | Integration - Hosting §7 |
| NFR-A4 | Webhook disabled or missed: the poller reconciles; webhook health is checked before each demo | [[R10 Payment Confirmation\|R10]]-BR4 |
| NFR-A5 | AI worker down: scoring falls back to the v1 scorecard in the API, sentiment to keyword rules; transcripts show "pending" or "failed" | [[R24 AI-Driven Approach\|R24]]-BR1 |
| NFR-A6 | Channel down: the next allowed channel is used, never two for one step; in the demo, the labelled demo inbox | [[R08 Digital Nudges\|R8]]-BR1, BR8 |
| NFR-A7 | Network down for an agent: work continues offline and nothing is dropped ([[Offline Sync Spec]]) | [[R07 Offline Capability\|R7]]-BR1, BR5 |
| NFR-A8 | API restart: no event lost (events stay in the outbox table until processed, [[Event Catalogue#3. Failure handling]]) | proposed |
| NFR-A9 | Demo path: live steps must run live; steps 6–8 may fall back to a recording | [[R23 Prototype and Pilot-to-Scale\|R23]]-BR1 |
| NFR-A10 | Judging window: from 21 Dec until the results, the VM runs without stopping and the hosted web app shows live data; checked weekly (Build Plan `T-16`). The demo data resets every night ([[Seed Data Spec#5. Generation and reset]]) | [[Decision Log]] 2026-12-07 |

## 6. How each is verified

| Target | Check | Criteria / test ID |
|---|---|---|
| NFR-P1 | Load 50,000 synthetic cases on the VM; measure queue p95; record date and VM size | R22-AC1 |
| NFR-P2, P3 | Live: pay with Razorpay test mode while the case is open in a second browser; time it | R21-AC1, R10-AC1 |
| NFR-P4, P5 | Disable the webhook; the poller posts within one cycle with source `POLL` | R10-AC4 |
| NFR-P6, P7 | Sync a check-in; time it on the map; check "as of" and the refresh | R12-AC3 |
| NFR-P8, P9 | Offline sync scenarios T2–T5 | R07-AC2, R07-AC3, R21-AC2 |
| NFR-P10 | No-fix test | R06-AC2 |
| NFR-P11 | Oversized and bad-header files | R01-AC4 |
| NFR-P12 | Record past 2 min | R20-AC3 |
| NFR-P13 | Digital payment receipt | R09-AC5 |
| NFR-P14 | Demo path on the lowest-spec phone | R22-AC4 |
| NFR-P15 | STT and sentiment CPU benchmark | `T-04` (`OQ-02`), R20-AC7 |
| NFR-P16 | Queue 20 changes in airplane mode, reconnect on 4G, time until all are applied | R07-AC8 |
| NFR-S1 | HTTP redirect; TLS 1.1 refused | R16-AC4 |
| NFR-S2 | Inspect PostgreSQL columns; lookup by phone works | R16-AC3 |
| NFR-S3 | Secret scan of repository, database dump and vault | R16-AC6 |
| NFR-S4, S5 | Generated per-role, per-operation tests; masked fields per role | R16-AC1, R16-AC2, R17-AC1, R17-AC2 |
| NFR-S6 | OTP once, then PIN; second phone revokes; 30-day session | R17-AC5 |
| NFR-S7 | `PRAGMA cipher_version`; no raw phone; revoke wipes | R07-AC5 |
| NFR-S8 | Bad signature → `400`, no change | R10-AC2 |
| NFR-S9 | No outbound audio; payload inspection of AI jobs | R20-AC6 |
| NFR-S10 | Azure resource region; data-flow diagram in the due-diligence pack | `T-01`, R16-AC7 |
| NFR-S11 | Recording disabled without consent; recording notice on every call | R20-AC2, R15-AC8 |
| NFR-S12 | App permissions list | R06-AC1 |
| NFR-S13 | Empty second lender sees nothing | R22-AC3 |
| NFR-S14 | Runbook exists | `T-10` |
| NFR-R1, R2 | Simulated-time purge test with and without `legal_hold` | R16-AC5 |
| NFR-R3 | Every logged action writes exactly one event; no raw personal data | R15-AC3 |
| NFR-R4, R5 | Tamper with a row → check fails at its `seq`; a purge keeps the chain valid; the database user cannot update or delete | R15-AC4, R15-AC5 |
| NFR-A1 | Restore last night's dump to a fresh container and run the chain check | proposed; add to [[Test Plan]] |
| NFR-A2 | Rehearse a laptop failover once before 21 Dec | proposed; add to [[Test Plan]] |
| NFR-A5 | Stop the AI worker; each fallback keeps its step working | R24-AC2, R02-AC5, R19-AC6 |
| NFR-A6 | Switch a channel off | R08-AC4 |
| NFR-A7 | Offline sync scenarios | [[Offline Sync Spec#6. Test scenarios]] |
| NFR-A9 | Full demo-path rehearsal | R23-AC1 |
| NFR-A10 | Open `https://recover-iq-nine.vercel.app/`, sign in with a demo account and see the queue load; next morning, check the nightly reset ran | Build Plan `T-16`; add to [[Test Plan]] |

## 7. Open questions

- [x] **Uptime and recovery targets:** no locked note sets an availability or recovery-time target for the pilot. For the demo, §5 is enough. A pilot lender will ask (`OQ-10`), so the owner should set one before a pilot.
  - **Decided 2026-12-07:** no demo target; a pilot target is moved to `OQ-10` in [[Open Questions]].
- [x] **Backup copy location:** the nightly dump is on the same VM unless copied off. Where does the copy go, and is it kept in India ([[Compliance Rules Register#CR-09 Data stored in India|CR-09]])? Also raised in [[Architecture#8. Open questions]].
  - **Decided 2026-12-07:** Azure Blob Storage in the same India region; cost checked under Build Plan `T-02` (NFR-A1).
- [x] **Sync speed target:** the frozen brief's "20 changes < 5 s on 4G" has no locked source. Should it become a rule in [[R07 Offline Capability]]?
  - **Decided 2026-12-07:** yes; now [[R07 Offline Capability|R7]]-BR11 and NFR-P16.
- [x] **AI data off the VM:** speech and sentiment run on a team laptop ([[Architecture]] AD-3). How does that fit NFR-S9 and NFR-S10 for a real pilot? Owner decision, tracked in [[Architecture#8. Open questions]].
  - **Decided 2026-12-07:** allowed for synthetic demo data only; a pilot runs the worker on an India-region VM (NFR-S10).

Vault-wide questions go in [[Open Questions]].
