---
type: technical-doc
doc: 5
status: locked
owner: AI
updated: 2026-12-17
tags: [technical]
---

# Architecture

> **Status: locked (relocked by the owner on 2026-12-07 after the web-hosting change in [[Decision Log]]; first lock: written by AI on 2026-12-06 from the Decision Log and locked notes; §8 settled 2026-12-07). Locked by the owner on 2026-12-07 ([[Decision Log]]).** Any remaining **proposed** marker was accepted at lock (lock grilling Q56). Rules: [[Conventions]]. Every choice below links to the [[Decision Log]] row or locked rule that made it. A few implementation details no note decides are marked **proposed** and listed in §8. Where this note and a locked note disagree, the locked note wins.

**What it settles:** The TRD: services, stack, deployment, and the reason for each choice.

**Written from:** [[Decision Log]] · [[Integrations Index]] and the 12 integration notes · requirement notes [[R07 Offline Capability|R7]], [[R10 Payment Confirmation|R10]], [[R15 Audit and Compliance|R15]], [[R16 Security and Privacy|R16]], [[R17 Role Permissions|R17]], [[R21 Shared Case Record|R21]], [[R22 Mobile-First Auditable Scalable|R22]], [[R24 AI-Driven Approach|R24]]

**Draft it replaces:** [[03 Technical Brief]] (frozen). Several of its rows have since changed:

- Cashfree and the zrok tunnel were dropped ([[Decision Log]] 2026-12-06).
- OR-Tools is out of v1: the `OPTIMISER` allocation method is out ([[R04 Allocation|R4]]-BR7).
- OSRM road distance is replaced by straight-line PostGIS distance ([[Integration - Maps and Distance]]).
- The telephony bridge is a mock (`S2` settled).

**Related:** [[Event Catalogue]] · [[Offline Sync Spec]] · [[Non-Functional Requirements]]

## 1. Context diagram

```mermaid
flowchart LR
  Agent([P1 Agent<br/>Android phone]) -->|HTTPS sync| RIQ
  Mgr([P2 L2 · P3 L1 · P4 Exec<br/>browser]) -->|loads web app| VCL[Vercel<br/>static web build]
  Mgr -->|HTTPS + SSE, CORS| RIQ
  Bor([P5 Borrower<br/>any phone]) -->|pays| RZP
  Bor -->|opens receipt link| RIQ
  RIQ[[RecoverIQ<br/>Azure VM, Central India]]
  RIQ -->|payment links, poll| RZP[Razorpay test mode]
  RZP -->|signed webhooks| RIQ
  RIQ -->|send SMS| SMS[SMS Gateway for Android<br/>cloud relay → team phone]
  SMS -->|signed status webhooks| RIQ
  RIQ -->|templates| WA[WhatsApp Cloud API<br/>off by default]
  RIQ -->|transactional email| BRV[Brevo]
  RIQ -.->|mock, in-process| TEL[TelephonyProvider mock]
  AIW[AI worker<br/>team laptop CPU] -->|pulls jobs, posts results| RIQ
  Mgr -->|map tiles| OSM[OpenStreetMap tiles]
```

Not shown, because they are used once at setup:
- Hugging Face, for model downloads to the AI worker;
- the data.gov.in pin-code directory, for seed and distance data;
- Let's Encrypt and the domain registrar.

**Borrower contact:** the borrower never logs in ([[User Flows and Screen Inventory#1. Roles and platforms]]). They are reached by:
- messages;
- the Razorpay-hosted payment page;
- the receipt link.

## 2. Components

| Component | Responsibility | Talks to | Source |
|---|---|---|---|
| **Agent app** (Expo development build) | Screens `M01`–`M15`. Encrypted local database. Outbox. Offline Compliance Guard check against a cached rule table. GPS, audio | API (`/sync/push`, `/sync/pull`, audio upload) | [[R05 Agent Mobile App\|R5]], [[R07 Offline Capability\|R7]], [[Offline Sync Spec]] |
| **Web app** (React + Vite, in `web/`, served by Vercel) | Screens `W01`–`W19`; live case status over SSE. Static files only; holds no data | API (REST, SSE) across origins, allowed by CORS | [[User Flows and Screen Inventory]]; [[Decision Log]] 2026-12-07 |
| **API** (FastAPI, one process) | Every command and query. Owns the single case record ([[R21 Shared Case Record\|R21]]) | PostgreSQL, outside services | [[Decision Log]] 2026-12-04 |
| ↳ Auth and permissions | Web tokens, device registration and PIN, permission and scope check on every endpoint | | [[R17 Role Permissions\|R17]]-BR4, BR6 |
| ↳ Intake | CSV/JSON import, upsert, DPD and bucket | | [[R01 Case Intake\|R1]] |
| ↳ Scoring v1 | Points scorecard with reasons. Runs inside the API so scoring never depends on the AI worker | | [[R02 Risk Scoring and Ranked Queue\|R2]]-BR2, BR8 |
| ↳ Track and default rule | Field/digital split, overrides, the default-rule job | | [[R03 Channel Decision\|R3]], [[R18 Default Classification\|R18]] |
| ↳ Allocation | Hard filters, greedy ranking, confirm step, PostGIS distance | PostGIS | [[R04 Allocation\|R4]]-BR3 – BR8 |
| ↳ **Compliance Guard** | Checks every outbound contact, visit, call, allocation and nudge against rule rows. Its decision is audited | Rule tables | [[R15 Audit and Compliance\|R15]]-BR5 – BR7, [[Differentiator Register#D1 Compliance Guard\|D1]] |
| ↳ Nudge orchestrator | Cadence, stop conditions, channel order and fallback | Channel adapters | [[R08 Digital Nudges\|R8]] |
| ↳ Channel adapters | One `Channel` interface: SMS gateway, WhatsApp, Brevo, and a demo-inbox mock | Outside services | Integration notes |
| ↳ Telephony adapter | One `TelephonyProvider` interface. Mock in v1; production uses the lender's `1600`-series provider | | [[Integration - Telephony]] |
| ↳ Payments | Payment links; webhook endpoint; 5-minute poller; cash deposit confirm and reject; receipts | Razorpay | [[R09 Payment Collection and Receipt\|R9]], [[R10 Payment Confirmation\|R10]] |
| ↳ Promises, escalations, disputes | Breach job, escalation ageing, dispute owners | | [[R11 Promise-to-Pay and Escalation\|R11]] |
| ↳ Sync | Push (per-row results, idempotency keys), pull (cursor), audio upload, device revoke | Agent app | [[Offline Sync Spec]] |
| ↳ Audit | Hash-chained events, one chain per lender, written in the same transaction as the change; evidence pack; chain check | PostgreSQL | [[R15 Audit and Compliance\|R15]]-BR1 – BR4, BR8 |
| ↳ Live updates | Publishes case changes after commit; SSE endpoint `O10` | Web app | [[R21 Shared Case Record\|R21]]-BR7 |
| ↳ Dashboards, leaderboard, sentiment views | Read models over confirmed data | | [[R12 Dashboards\|R12]], [[R13 Agent Leaderboard\|R13]], [[R19 Sentiment View\|R19]] |
| ↳ Retention | Daily purge with tombstones; legal hold | | [[R16 Security and Privacy\|R16]]-BR2 |
| **Scheduler** (inside the API process, AD-13) | Runs the timed jobs in [[Event Catalogue#2. Events]] (poller, breach job, DPD ageing, purge, escalation ageing) | API modules | §8 |
| **AI worker** (same Python codebase, on a team laptop CPU) | Score v2 (LightGBM + SHAP), speech-to-text (IndicConformer; faster-whisper for English), sentiment batch (XLM-RoBERTa), learning-loop proposals. Each has a rule-based fallback | Pulls jobs from the API over HTTPS | [[Decision Log]] 2026-12-04, [[Integration - Hosting]] §2, [[R24 AI-Driven Approach\|R24]]-BR1 |
| **PostgreSQL + PostGIS** (Docker on the VM) | All data; job queue table (AD-13); `NOTIFY` for live updates (AD-5) | | [[Decision Log]] 2026-12-06 |
| **Caddy** | TLS termination (Let's Encrypt), reverse proxy to the API (which also serves the borrower receipt page `B03`) | | [[Integration - Hosting]] |

## 3. Stack

Every choice here costs nothing to run, on free tiers or open-source software.

| Layer | Choice | Version | Reason | Decision |
|---|---|---|---|---|
| Agent app | React Native, Expo **development build** (not Expo Go), `expo-sqlite` with SQLCipher, `expo-secure-store`, `expo-location`, `expo-audio`, `expo-background-task`, NetInfo | Expo SDK 58 (current docs, [[Sources#^src-185\|185]]) | TypeScript skills; SQLCipher needs a development build | [[Decision Log]] 2026-12-04; [[Integration - Offline Sync]] |
| Web app | React + Vite, Recharts, Leaflet (OSM tiles with attribution), Lucide icons | `web/package.json` (React 18, Vite 5) | Team skills | [[Decision Log]] 2026-12-04; [[Design System]] |
| API and AI worker | Python, FastAPI, one codebase | FastAPI ≥ 0.135.0 for built-in SSE ([[Sources#^src-207\|207]]); Python 3.12 (`api/requirements.txt`) | One language for API and AI | [[Decision Log]] 2026-12-04 |
| Database | PostgreSQL + PostGIS in Docker, nightly `pg_dump` | PostgreSQL 16, PostGIS 3.5 (`postgis/postgis:16-3.5`) | PostGIS for distance; Docker saves the managed-database cost | [[Decision Log]] 2026-12-04, 2026-12-06 |
| Distance | PostGIS `geography`: `ST_Distance`, `ST_DWithin`, `<->` | | Straight-line distance is enough for v1 | [[Integration - Maps and Distance]] |
| AI models | IndicConformer 600M (Hindi, Marathi); faster-whisper `small` int8 (English); `cardiffnlp/twitter-xlm-roberta-base-sentiment`; LightGBM + SHAP | | CPU only | [[Decision Log]] 2026-12-04 |
| Payments | Razorpay test mode | | No KYC in test mode | [[Integration - Payments]] |
| SMS | SMS Gateway for Android via its cloud relay; local-server mode as fallback | | No ₹0 DLT route | [[Integration - SMS]] |
| WhatsApp | Meta Cloud API test number, behind a per-lender switch, off by default | | Policy question `OQ-11` | [[Integration - WhatsApp]] |
| Email | Brevo transactional; Resend as fallback | | Free plan | [[Integration - Email]] |
| Telephony | Mock `TelephonyProvider` | | `S2` settled | [[Integration - Telephony]] |
| PDF packs | `fpdf2` and `uharfbuzz`, with the Noto Sans fonts in `api/app/assets/fonts` | `api/requirements.txt` | Hindi and Marathi letters must join; free licences | [[Decision Log]] 2026-12-17 |
| Seed data | Faker `en_IN` for people; a real pin-code directory for places | | | [[Integration - Seed Data]] |
| Hosting | Azure for Students, one Standard_B2ls_v2 VM (2 vCPU, 4 GiB), Central India, Docker Compose, Caddy | | Student credit, no card | [[Integration - Hosting]] |
| Web hosting | Vercel, built from `web/` on `main` | | The deck already links to `https://recover-iq-nine.vercel.app/` | [[Decision Log]] 2026-12-07; [[Integration - Hosting]] |

## 4. Deployment

```mermaid
flowchart TB
  subgraph VM[Azure B2ls_v2 · Central India · Docker Compose]
    C[caddy :443<br/>TLS] --> A[api<br/>FastAPI + scheduler]
    A --> D[(postgres + postgis<br/>volume, nightly pg_dump)]
  end
  V[Vercel<br/>web build from web/ on main]
  L[AI worker on team laptop] -->|HTTPS, worker token| C
  P[Agent phones] -->|HTTPS| C
  B[Browsers] -->|loads web app| V
  B -->|HTTPS API calls, CORS| C
```

- **Environments:**
  - **Local:** each developer runs the same Compose file.
  - **Demo:** the VM for the API and data, and Vercel for the web app at `https://recover-iq-nine.vercel.app/`, the link in the deck. Together they also serve the pilot-style demo.
  - **No staging environment.** Every change to `web/` on `main` redeploys the hosted web app; it may break during the build, but from 21 Dec it must show the finished work ([[Decision Log]] 2026-12-07).

  The local Compose file is also the fallback when the VM fails ([[Integration - Hosting]] §7).
- **Region:** Central India, required by [[Compliance Rules Register#CR-09 Data stored in India|CR-09]]. Whether the student subscription allows it is Build Plan `T-01`. If India is not allowed, stop and ask.
- **Domain and TLS:** the team's free student domain with a Let's Encrypt certificate through Caddy; DuckDNS as fallback (`T-11`). The same domain authenticates Brevo. The Vercel page is served over HTTPS, and browsers block its calls to a plain-HTTP API, so the API must be on HTTPS before the hosted web app can work.
- **CORS:** the API allows the Vercel origin and `localhost` (development) only. Tokens travel in the `Authorization` header, not cookies, so no cross-site cookie is needed ([[API Contracts#1. Conventions]]).
- **Secrets:** stored only in environment files on the VM, readable by the API's system user. This covers the encryption key, blind-index key, Razorpay keys, webhook secrets and channel tokens. None go in the repository, database or vault ([[R16 Security and Privacy|R16]]-BR5).
- **Release (proposed):** `git pull` on the VM, then `docker compose up -d --build`. Database migrations run on API start. A release happens only when no demo is running.
- **Release of the web app:** merging a change to `web/` into `main` redeploys Vercel; no step on the VM.
- **Cost control:** a budget alert on the subscription. Before 21 Dec, stop the VM when not in use; from 21 Dec until the results it runs without stopping, with a weekly check (`T-16`, [[Decision Log]] 2026-12-07). If the credit runs out, a teammate's subscription takes over from the same Compose file ([[Integration - Hosting]]).

## 5. Cross-cutting concerns

| Concern | How | Source |
|---|---|---|
| **Authentication** | Web: access token 15 min, refresh 12 h. Agent: OTP at device registration, then a device PIN; refresh 30 days; one active device per agent. AI worker: its own service token, which can only pull jobs and post results | [[R17 Role Permissions\|R17]]-BR6; worker token proposed (§8) |
| **Authorisation** | Every endpoint checks a named permission, the role's rank and the data scope (agent → own cases, L2 → branch, L1 → region, EXEC → lender). No code checks a role name | R17-BR1, BR3, BR4 |
| **Lender isolation** | Every row carries `lender_id`; every query is filtered by it; there is one audit chain per lender | [[R22 Mobile-First Auditable Scalable\|R22]]-BR3, [[R15 Audit and Compliance\|R15]]-BR3 |
| **Audit** | The audit event is written in the same transaction as the change it records. Writes to one chain are serialised with a transaction-level advisory lock. The app's database user may only insert and read audit rows | R15-BR1 – BR4 |
| **Compliance Guard** | Rules are data (rows per portfolio), checked in three places: on the server before every outbound action; on the phone offline, from the cached rule table; and again on sync, where late violations are flagged | R15-BR5, [[R07 Offline Capability\|R7]]-BR10, [[R22 Mobile-First Auditable Scalable\|R22]]-BR2 |
| **Concurrency** | Every case write carries `version`, and a stale write returns `409`. System transitions always apply and bump the version | [[R21 Shared Case Record\|R21]]-BR9, BR10 |
| **Idempotency** | Each source has its own UNIQUE key: client UUIDs on outbox rows, Razorpay event ID and `gateway_payment_id`, link `reference_id`, audio SHA-256, channel message IDs | R7-BR5, [[R10 Payment Confirmation\|R10]]-BR2, BR3 |
| **Personal data** | Application-level AES-256-GCM on phone, email, address and loan account number, each value tagged with its key ID. HMAC-SHA-256 blind index on phone and loan account number. Masking by role in every response. Pseudonymisation before anything goes to an AI or speech service | [[R16 Security and Privacy\|R16]]-BR1, BR3 |
| **Time** | Each event can carry several times: `real_time` (server, UTC), `device_time` and `gps_time` from the phone, and `simulated_time` in demo mode only. Business rules use simulated time when set; the audit records both | R15-BR2, [[R11 Promise-to-Pay and Escalation\|R11]]-BR4 |
| **Errors** | `400` bad input or signature; `403` out of scope; `409` stale version or already done; `410` sync cursor too old; `422` a rule refused it (body names the rule ID). Blocked actions always name the rule ([[Design System#1. Principles]]) | R-notes §10 |
| **Configuration** | Per lender: channel switches, unit costs, dispute owners, role ranks. Per portfolio: contact window, caps, default rule, track threshold. Versioned rows with audit events; no code change to add a portfolio | [[R22 Mobile-First Auditable Scalable\|R22]]-AC2 |
| **Honesty flags** | `is_synthetic` on every imported row; demo mode; simulated-time banner; "AI" or "rules" on each model output | [[R01 Case Intake\|R01]]-BR9, [[R24 AI-Driven Approach\|R24]]-BR2 |
| **Languages** | English, Hindi and Marathi for app text, score reasons and templates | [[R05 Agent Mobile App\|R5]]-BR8, [[R02 Risk Scoring and Ranked Queue\|R2]]-BR5, [[R08 Digital Nudges\|R8]]-BR5 |

## 6. Decision records

Each record summarises the decision; the decision itself lives in the [[Decision Log]] or the locked rule linked.

| # | Decision | Context and options | Consequences | Where decided |
|---|---|---|---|---|
| AD-1 | React Native (Expo) + React/Vite + FastAPI + PostgreSQL/PostGIS | Replaced Spring Boot, MySQL and Next.js. One language for the API and AI | AI and API share models and code; Expo needs a development build for SQLCipher | [[Decision Log]] 2026-12-04 |
| AD-2 | One Azure for Students VM in Central India, database in Docker | Oracle needed a card. The managed database was not used, to keep one Compose file | 4 GiB RAM ceiling; nightly `pg_dump` is the only backup; credit ends the demo if spent | [[Decision Log]] 2026-12-04, 2026-12-06 |
| AD-3 | AI worker on team laptop CPUs, not on the VM | No GPU; the VM has 4 GiB | Notes are transcribed in the background; worker downtime falls back to rules. Data leaves the VM for a laptop in India: allowed for **synthetic demo data only**; a pilot with real borrowers runs the worker on an India-region VM ([[Decision Log]] 2026-12-07) | [[Decision Log]] 2026-12-04; [[Integration - Hosting]] §2 |
| AD-4 | Own sync on `expo-sqlite`, per-row push results | Realm is end of life. PowerSync was the fallback but is not used | We own the protocol: [[Offline Sync Spec]] | [[R07 Offline Capability\|R7]]-BR5, BR6 |
| AD-5 | SSE for web live updates, pull for mobile | Polling only (heavier, slower), or WebSockets/FCM (extra service, no need) | One-way push is enough because writes are commands | [[R21 Shared Case Record\|R21]]-BR7, BR8 |
| AD-6 | Audit chain per lender, in the same transaction, advisory lock | One global chain would bottleneck and mix lenders | Chain check runs per lender; exportable on exit | [[R15 Audit and Compliance\|R15]]-BR3 |
| AD-7 | Application-level encryption + blind index | Random-IV encryption alone breaks UNIQUE and lookup | Names stay plain for search; keys sit in env files | [[R16 Security and Privacy\|R16]]-BR3, BR5 |
| AD-8 | Payment truth only from webhook, poller or L2 deposit confirmation | A "mark paid" button would be trusted user input | No endpoint sets `PAID` directly | [[R10 Payment Confirmation\|R10]]-BR1, [[Differentiator Register#D2 Payment Truth\|D2]] |
| AD-9 | Mock telephony bridge | Exotel trial lapses before the demo | Calls are simulated and labelled; compliance behaviour is real | [[Decision Log]] 2026-12-06 |
| AD-10 | PostGIS straight-line distance, no OSRM | OSRM needs RAM the VM lacks | Distance is "as the crow flies", shown in km | [[Decision Log]] 2026-12-06 |
| AD-11 | Greedy allocation only | `OPTIMISER` (OR-Tools) is out of v1 | Deterministic, testable on fixtures | [[R04 Allocation\|R4]]-BR7 |
| AD-12 | WhatsApp off by default; SMS through a team phone; Razorpay only | Policy and DLT block every compliant free route | Demo channels are labelled demo-only | [[Decision Log]] 2026-12-06 |
| AD-13 | PostgreSQL job table, pulled by the AI worker over HTTPS with its own token; timed jobs run by a scheduler inside the API process | A message broker or a separate scheduler service | No new service on the 4 GiB VM; jobs survive restarts because they are rows | [[Decision Log]] 2026-12-07 |
| AD-14 | Voice notes, recordings and ID card photos stored as files on the VM's data disk; the database holds the file reference | Object storage | Disk encryption at rest is the Azure managed-disk default (confirm under `T-01`); field encryption (R16-BR3) stays for database fields | [[Decision Log]] 2026-12-07 |
| AD-15 | Nightly `pg_dump` copied to Azure Blob Storage in the same India region | Copy kept only on the VM | Survives loss of the VM; stays in India ([[Compliance Rules Register#CR-09 Data stored in India\|CR-09]]); cost checked under `T-02` | [[Decision Log]] 2026-12-07 |
| AD-16 | Web app on Vercel; API and data on the VM | Caddy serving the web build on the VM (the earlier plan) | The deck's link keeps working with no change; two origins, so the API needs HTTPS and a CORS allow-list; no borrower data on Vercel ([[Compliance Rules Register#CR-09 Data stored in India\|CR-09]]) | [[Decision Log]] 2026-12-07 |

## 7. Risks and fallbacks

| Risk | Effect | Fallback | Tracked in |
|---|---|---|---|
| Central India not allowed on the student subscription | Data-residency rule cannot be met | Stop and ask before choosing another region | `T-01`, [[Compliance Rules Register#CR-09 Data stored in India\|CR-09]] |
| VM down while judges open the hosted site (21 Dec to the results) | The Vercel page loads but shows no data | Weekly check `T-16`; restart, or move to a teammate's subscription and repoint the domain | [[Integration - Hosting]] §7 |
| VM down on demo day | Nothing reachable | Local Compose on a laptop; webhooks replayed from saved payloads (no tunnel) | [[Integration - Hosting]] §7 |
| Razorpay webhook disabled after 24 h of failures, or unreachable | `PAID` not shown | 5-minute poller; check webhook health before each demo; mock gateway sending signed payloads, labelled simulated | [[R10 Payment Confirmation\|R10]]-BR4, [[Integration - Payments]] |
| 30-link cap in Razorpay test mode | No new links | Second teammate's test account | [[Integration - Payments]] |
| AI worker laptop off or slow | No transcripts, no sentiment, no v2 score | Scorecard v1 in the API; "transcript pending" or "failed"; keyword sentiment; pre-made transcript in the demo | [[R24 AI-Driven Approach\|R24]]-BR1, `OQ-02` / `T-04` |
| 4 GiB RAM too small (API + Postgres + Caddy) | Slow queue, OOM | Measure first; upgrade VM size only if short | [[Integration - Hosting]] §9 |
| SMS phone off or no balance | Nudge not delivered | Logged mock in the demo inbox, labelled | [[Integration - SMS]] |
| WhatsApp template rejected | No WhatsApp | Switch stays off; demo inbox + `wa.me` link | [[Integration - WhatsApp]] |
| Background sync killed by Android | Stale phone | Sync on open, on reconnect, every 60 s while open, and "Sync now" | [[Offline Sync Spec#3. Pull and push]] |
| Lost or stolen phone | Cached data exposed | SQLCipher database; revoke wipes on next contact | [[R07 Offline Capability\|R7]]-BR4 |
| Credit runs out | Demo goes down | Teammate's subscription; same Compose file | [[Integration - Hosting]] |

## 8. Open questions

- [x] **Personal data on the AI worker laptop:** audio and transcripts leave the India-region VM for a team laptop (AD-3), and audio cannot be pseudonymised ([[R16 Security and Privacy|R16]]-BR1). Is a laptop in India acceptable under [[Compliance Rules Register#CR-09 Data stored in India|CR-09]] for synthetic demo data, and what is the plan for a pilot with real borrowers? Owner decision; record it in [[Decision Log]].
  - **Decided 2026-12-07:** allowed for synthetic demo data only; a pilot runs the worker on an India-region VM (AD-3).
- [x] **Job queue and scheduler:** no note decides how jobs reach the worker or how timed jobs run. This note proposes a PostgreSQL job table that the worker pulls over HTTPS with its own token, and an in-process scheduler in the API (no new service on the 4 GiB VM). Owner to confirm.
  - **Decided 2026-12-07:** PostgreSQL job table pulled by the worker with its own token; in-process scheduler in the API (AD-13).
- [x] **Audio and recording storage:** no note says where voice notes and recordings are stored on the VM, or whether the files are encrypted at rest. [[R16 Security and Privacy|R16]]-BR3 covers fields only. Owner to decide.
  - **Decided 2026-12-07:** files on the VM's data disk, covered by Azure's default managed-disk encryption, to be confirmed under `T-01` (AD-14).
- [x] **Backups off the VM:** the nightly `pg_dump` lives on the same VM unless it is copied off. Where does the copy go? See [[Non-Functional Requirements#5. Availability and recovery]].
  - **Decided 2026-12-07:** copied to Azure Blob Storage in the same India region (AD-15).
- [x] **Version pins:** Python, PostgreSQL, PostGIS and web library versions are not pinned in any note. Pin them in the repository when the code starts; this is a team task for [[Build Plan]] §3.
  - **Decided 2026-12-07:** moved to [[Build Plan]] §3 as `T-12`.
- [x] **Live-update transport:** R21 lists PostgreSQL `NOTIFY` feeding SSE as its preferred option but leaves "Decision: not yet recorded". This note uses it. Add the row to [[Decision Log]].
  - **Decided 2026-12-07:** PostgreSQL `NOTIFY` feeding SSE; recorded in [[Decision Log]] 2026-12-07 (AD-5).

Vault-wide questions go in [[Open Questions]].
