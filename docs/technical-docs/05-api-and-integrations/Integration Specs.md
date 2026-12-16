---
type: technical-doc
doc: 13
status: locked
owner: AI
updated: 2026-12-17
tags: [technical]
---

# Integration Specs

> **Status: locked (relocked by the owner on 2026-12-07 after the web-hosting change in [[Decision Log]]; first lock: written by AI on 2026-12-07 from the 12 locked integration notes and the locked requirement notes; §4 settled 2026-12-07). Locked by the owner on 2026-12-07 ([[Decision Log]]).** Any remaining **proposed** marker was accepted at lock (lock grilling Q56). Rules: [[Conventions]]. Provider facts (limits, endpoints, payload fields, setup steps) live in each integration note and are linked, not copied. This note adds what the code does with them: the adapter call, how each error maps to our states, the fallback, and the demo mock. Timeouts, retry counts and variable names are **proposed** and listed in §4. Where this note and a locked note disagree, the locked note wins.

**What it settles:** Setup, calls and fallbacks for each outside service.

**Written from:** [[Integrations Index]] and its 12 notes · [[R08 Digital Nudges]] · [[R09 Payment Collection and Receipt]] · [[R10 Payment Confirmation]] · [[R16 Security and Privacy]] · [[R20 Borrower Note Capture]] · [[R24 AI-Driven Approach]]

**Draft it replaces:** [[04 API & Data Brief#External API calls]] (frozen). Changed since: Cashfree dropped, no tunnel, OSRM replaced by PostGIS, telephony is a mock, WhatsApp is off by default ([[Architecture]], "Draft it replaces").

**Related:** [[API Contracts]] (§5 there is the inbound webhook contract) · [[Architecture#7. Risks and fallbacks]] · [[Event Catalogue#3. Failure handling]]

## 1. Common rules

### Secrets

- Every key, password, token and webhook secret is an environment variable on the VM, readable only by the API's system user. None goes in the repository, the database or the vault ([[R16 Security and Privacy|R16]]-BR5, [[Architecture#4. Deployment]]).
- The AI worker holds only its worker token and its Hugging Face read token, on the laptop.
- §3 lists the variable **names**; values are never written down here.

### Adapters

Each kind of outside service sits behind one interface in the API, so a provider or a mock can be swapped by configuration ([[Architecture#2. Components]]):

| Interface | Implementations | Called by |
|---|---|---|
| `Channel` | `SmsGatewayChannel`, `WhatsAppChannel`, `BrevoChannel`, `ResendChannel` (fallback), `DemoInboxChannel` (mock) | Nudge orchestrator, receipt sender, `AGENT_ASSIGNED` notice |
| `TelephonyProvider` | `MockTelephony` (v1); a `1600`-series provider later | `O29` / `O55` in [[API Contracts]] |
| `PaymentGateway` (**proposed** name) | `RazorpayGateway`, `MockGateway` | `O7`, the poller, the webhook |

Speech-to-text and sentiment are not adapters in the API: they run in the AI worker, which pulls jobs ([[API Contracts#3.13 AI worker]]).

**The Compliance Guard runs before any adapter is called.** An adapter never decides whether a contact is allowed; it only sends ([[R15 Audit and Compliance|R15]]-BR5).

### Timeouts and retries

| Call | Timeout | On timeout, `5xx` or network error | On a `4xx` |
|---|---|---|---|
| Channel send (SMS, WhatsApp, email) | 10 s | **Error or `5xx`:** attempt `FAILED`; the same cadence step goes to the next allowed channel. **Timeout:** attempt `UNKNOWN`, because the message may have gone out; no fallback until a status callback arrives or the next send-loop run ([[R08 Digital Nudges\|R8]]-BR1). **No retry on the same channel**, so a message is never sent twice | Attempt `FAILED` with the provider's error; next channel |
| Razorpay create link | 10 s | Retry once with the **same** `reference_id`. A duplicate-reference rejection means the first call worked: look the link up by `reference_id` | `422` or `503` to the caller, per [[API Contracts#2. Error format]] |
| Razorpay fetch or cancel link | 10 s | Next poller cycle (5 min) tries again | Log; the link keeps its state |
| Inbound webhook handling | answer within 5 s (Razorpay) or 30 s (SMS gateway) | Provider retries ([[Event Catalogue#3. Failure handling]]) | — |

Fallback to the next channel follows [[R08 Digital Nudges|R8]]-BR1, including the `UNKNOWN` rule for a timeout (decided 2026-12-07).

### Logging

- Each outbound call logs: provider, operation, our row ID, the provider's ID (`plink_…`, `messageId`, WAMID), HTTP status and duration.
- **Never logged:** message text, phone numbers, email addresses, names, API keys, raw webhook bodies ([[R15 Audit and Compliance|R15]]-BR2, [[Compliance Rules Register#CR-10 Masking, logs and breach reporting|CR-10]]).
- Webhook payloads are stored in `E17.payload` with personal fields removed (**proposed** in [[Data Model and Data Dictionary]]).
- A Compliance Guard decision is an audit event, not a log line ([[R15 Audit and Compliance|R15]]-BR1).

### Mock mode for the demo

Every outside service has a mock that behaves the same towards the rest of the code and is **labelled** wherever its output shows ([[Assumptions#AS4 Live versus simulated channels|AS4]], [[R01 Case Intake|R1]]-BR9).

| Service | Live in the demo | Mock | Label |
|---|---|---|---|
| SMS | To the team allow-list only | Every other recipient: `SIMULATED`, shown in the demo inbox (W18) | "Simulated" |
| WhatsApp | Switch off by default; when on, only the test number's verified recipients | Demo inbox, plus a `wa.me` link the agent sends by hand | "Simulated" |
| Email | Team inboxes only | Demo inbox | "Simulated" |
| Payments | Razorpay test mode | `MockGateway` posts the same signed webhook to `O33` | "Simulated payment" |
| Telephony | — | Always the mock (`S2`) | "Simulated call" |
| AI (score v2, STT, sentiment) | AI worker on a laptop | Rule fallbacks ([[R24 AI-Driven Approach\|R24]]-BR1) | "rules" chip |

- **Who is live:** a recipient is live only if it is on the allow-list **and** the service's mode is `live`. Anything else is recorded as `SIMULATED` ([[R08 Digital Nudges|R8]]-BR8).
- **Allow-list check:** the allow-list is checked by the Guard as a hard block in the prototype ([[R15 Audit and Compliance|R15]]-BR5), and again inside the live adapter as a second lock.

### Personal data leaving the VM

- Anything sent to an AI or speech service is pseudonymised first ([[R16 Security and Privacy|R16]]-BR1).
- Audio never goes to an outside service in v1 ([[R20 Borrower Note Capture|R20]]-BR5). So the Sarvam fallback in [[Integration - Speech-to-Text]] §1 is **not used** in v1; R20 is the later, locked rule.
- Outbound messages carry the loan number masked to its last 4 digits ([[R08 Digital Nudges|R8]]-BR5).

### Before every demo

- Check the Razorpay webhook is enabled and healthy ([[R10 Payment Confirmation|R10]]-BR4).
- Send a test SMS to the allow-list and check its `sms:delivered` webhook arrives.

## 2. Services

One subsection per note in [[Integrations Index]]. **Setup** links to the note's §5; limits to its §4. The tables give our side of each call.

### 2.1 Payments: Razorpay test mode

**Note:** [[Integration - Payments]] · **Used by:** [[R09 Payment Collection and Receipt|R9]], [[R10 Payment Confirmation|R10]] · **Setup:** note §5 · **Limits that bite:** 30 links per business in test mode; standard links only, no UPI links; `reference_id` ≤ 40 characters (note §4).

| Our operation | Provider call | Our side |
|---|---|---|
| Create link (`O7`) | `POST /v1/payment_links/`, Basic auth | Body: `amount` (paise), `currency: INR`, `reference_id` = case ID + attempt number, `accept_partial: false`, `notify: { sms: false, email: false }`, `expire_by` (24 h for `QR`, 7 days for a nudge or manager link), `notes.case_id`. Before creating, cancel the case's `CREATED` link ([[R09 Payment Collection and Receipt\|R9]]-BR2). Store `id`, `short_url`, `status` in `E15` |
| Cancel link | `POST /v1/payment_links/:id/cancel` | Only while `created`. If Razorpay refuses because the link is already paid, the poller or webhook will post it |
| Poll (every 5 min) | `GET /v1/payment_links/:id` | For each `E15` still `CREATED` until `poll_until`. A payment in `payments[]` whose `gateway_payment_id` is not posted → confirm with `source = POLL` ([[R10 Payment Confirmation\|R10]]-BR4) |
| Find by reference | `GET /v1/payment_links/?reference_id=…` | After a duplicate-reference rejection |
| Receive | `payment_link.paid`, `.partially_paid`, `.expired`, `.cancelled` | [[API Contracts#5. Webhooks]] `O33` |

| Provider result | Our state |
|---|---|
| `paid` (or `partially_paid`) | Link `PAID`; payment `CONFIRMED` in the same transaction as the case update ([[State Machines#2. Payment]] `P6`) |
| `expired` | Link `EXPIRED` |
| `cancelled` | Link `CANCELLED` |
| `expired` or `cancelled` after `paid` | Stored, ignored; link stays `PAID` |
| Create fails: 30-link cap | `503` to the caller; switch to the second teammate's test account (note §7) |
| Razorpay unreachable | `503` to the caller; demo day: `MockGateway` |

**Fallback:** second teammate's test account, then `MockGateway`. **Mock:** `MockGateway.create` returns a fake `plink_…` and `short_url` pointing at a local "pay" page; its pay button posts a `payment_link.paid` payload signed with `RAZORPAY_WEBHOOK_SECRET` to `O33`, so the real verification path runs ([[Integration - Payments]] §7). The page is `O105` and its button is `O106`. The mock works only for a lender in demo mode.

### 2.2 SMS: SMS Gateway for Android

**Note:** [[Integration - SMS]] · **Used by:** [[R08 Digital Nudges|R8]] (nudges, `AGENT_ASSIGNED`), [[R09 Payment Collection and Receipt|R9]] (receipts) · **Setup:** note §5 (cloud relay; local mode as fallback) · **Limits that bite:** not DLT-registered, so team phones only; send rate unknown (team task, note §9).

| Our operation | Provider call | Our side |
|---|---|---|
| Send | `POST {SMSGATE_BASE_URL}/message`, Basic auth; body `{ id, textMessage: { text }, phoneNumbers: ["+91…"] }`; `id` is our `E11` row ID, so a status that comes after a timeout still finds its attempt | Text rendered from the active `E28` template in the borrower's language. Store the returned message ID as `E11.provider_message_id` |
| Register webhooks (once, at setup) | `POST /webhooks` for `sms:sent`, `sms:delivered`, `sms:failed`, `sms:received` | URL = `{PUBLIC_BASE_URL}/api/webhooks/sms` |
| Receive | Status webhooks and incoming SMS (`sms:received`: `STOP` → opt-out; any other text → `message.received`) | [[API Contracts#5. Webhooks]] `O99` |

| Provider result | `E11.status` |
|---|---|
| Send accepted | `SENT` |
| `sms:delivered` (once per part of a multipart SMS; the first part moves it) | `DELIVERED`; on a first delivery the case moves `OPEN → IN_PROGRESS` ([[State Machines#1. Case]] `C2`) |
| `sms:failed` | `FAILED`; next channel |
| Phone off, no signal, no balance (send fails) | `FAILED`; next channel; in the demo the message shows in the demo inbox |
| Send call times out | `UNKNOWN`; no fallback until a status arrives or the next send-loop run |

**Phone setup for incoming SMS:** `RECEIVE_SMS` permission, RCS off in Google Messages, battery optimisation off ([[Integration - SMS]] §6; Build Plan `T-08`).

**Fallback:** local-server mode on the venue Wi-Fi; then the logged mock. **Mock:** `DemoInboxChannel` (§1).

### 2.3 WhatsApp: Meta Cloud API

**Note:** [[Integration - WhatsApp]] · **Used by:** [[R08 Digital Nudges|R8]] · **Setup:** note §5 · **Limits that bite:** policy lists debt collection as prohibited (`OQ-11`, [[Compliance Rules Register#CR-12 WhatsApp debt-collection ban|CR-12]]), so the per-lender switch is **off by default**; about 5 verified test recipients.

| Our operation | Provider call | Our side |
|---|---|---|
| Send | `POST /{WHATSAPP_PHONE_NUMBER_ID}/messages`, bearer token, `type: template` with the approved `UTILITY` template. Its name is the template key in small letters, and its variables are numbered in the sequence of our text. `biz_opaque_callback_data` carries our `E11` row ID | Only if `channel_switches.whatsapp` is on and `E6.whatsapp_opt_in_at` is set (Guard, [[R15 Audit and Compliance\|R15]]-BR5). Store the WAMID |
| Receive | `statuses[]` with `id` (WAMID) and `status`; incoming `messages[]` (`STOP` → opt-out; other text → `message.received`). Replies inside the 24-hour window still get templates only | [[API Contracts#5. Webhooks]] `O101`; verification `O103` |

| Provider result | `E11.status` |
|---|---|
| `sent` | `SENT` |
| `delivered` | `DELIVERED` |
| `read` | `READ` |
| `failed` (with `errors`) | `FAILED`; next channel |
| Template rejected, or the app restricted | Switch stays off; demo inbox + `wa.me` link |

**Fallback and mock:** demo inbox, and a `wa.me` click-to-chat link the agent sends by hand (note §7). **Webhook check:** `hub.verify_token` handshake on `O103`; `X-Hub-Signature-256` checked on `O101` ([[Integration - WhatsApp]] §6; the HMAC reading is confirmed by a real call under Build Plan `T-07`).

### 2.4 Email: Brevo

**Note:** [[Integration - Email]] · **Used by:** [[R08 Digital Nudges|R8]], [[R09 Payment Collection and Receipt|R9]] · **Setup:** note §5 (sender on the team's student domain) · **Limits that bite:** 300 a day, no roll-over; "Sent with Brevo" badge accepted (note §9).

| Our operation | Provider call | Our side |
|---|---|---|
| Send | `POST https://api.brevo.com/v3/smtp/email`, header `api-key` | `sender` = `BREVO_SENDER_EMAIL`; `to`, `subject`, `htmlContent`, `textContent` from the `E28` email template; `tags` carries our `E11` row ID. Every email carries our own signed unsubscribe link (`O102`). Store the returned `messageId` |
| Receive | Webhook events | [[API Contracts#5. Webhooks]] `O100` |

| Brevo `event` | Our effect |
|---|---|
| `request` | `SENT` |
| `delivered` | `DELIVERED` |
| `hard_bounce`, `invalid_email`, `blocked`, `error` | `FAILED`; next channel. A hard bounce marks the address bad and stops email to it (note §7) |
| `soft_bounce`, `deferred` | No change; wait for a later event |
| `unsubscribed` | Sets `E6.email_opt_out_at`; email stops at once ([[R08 Digital Nudges\|R8]]-BR6). The same happens through our own link `O102`, which does not depend on Brevo |
| `opened`, `click`, `spam` and the rest | Ignored in v1 |

**Fallback:** daily cap reached → queue until the next day, or switch the adapter to Resend (100 a day, 3,000 a month) (note §7). **Mock:** demo inbox.

### 2.5 Telephony: mock `TelephonyProvider`

**Note:** [[Integration - Telephony]] · **Used by:** [[R05 Agent Mobile App|R5]]-BR5, [[R15 Audit and Compliance|R15]]-BR5, [[R16 Security and Privacy|R16]], [[R12 Dashboards|R12]]-BR1 · **Setup:** none in the demo (note §5).

| Our operation | Mock behaviour (note §6) |
|---|---|
| `start_call(case_id, agent_id)` (`O29`) | Guard first (window, caps, `visitable_from`, `AGENT_CONDUCT`); a refusal writes no session. Otherwise return a session ID; the app shows the masked number and plays the recording notice. `E11` row with `kind = CALL`, `channel = BRIDGE`, `status = STARTED` |
| `end_call(session_id)` (`O55`) | Store the sample recording as `E27` with `retain_until` = call time + 6 months; `call_duration_s`; `E11.status = COMPLETED`; audit event |

**Production (not built):** the lender's `1600`-series click-to-call provider behind the same interface; its call-status callback becomes a new webhook (note §6, [[Compliance Rules Register#CR-22 TRAI 1600-series BFSI calling and UCC enforcement|CR-22]]).

### 2.6 Speech-to-text: IndicConformer and faster-whisper (AI worker)

**Note:** [[Integration - Speech-to-Text]] · **Used by:** [[R20 Borrower Note Capture|R20]] · **Setup:** note §5 (gated model; accept the conditions, read token on the worker only) · **Limits that bite:** CPU speed unmeasured (`OQ-02`, team task).

| Step | Our side |
|---|---|
| Job | The worker claims a `TRANSCRIBE` job (`O95`), downloads the audio (`O98`), converts it to 16,000 Hz mono |
| Model by language | `hi`, `mr`: IndicConformer 600M, `ctc` decoder first (faster on CPU, note §7). `en`: faster-whisper `small` int8 ([[R20 Borrower Note Capture\|R20]]-BR1). The language is the one the agent chose (R20-BR2) |
| Result | `O96` with the text, model name and version → `E38` version 1 (`source = AI`), note `TRANSCRIBED` |
| Failure | `O97`; up to 3 retries, then `FAILED` with "transcript failed"; the agent may type a summary (R20-BR6) |

**Fallback:** faster-whisper for every language if IndicConformer is too slow or access is refused (note §7). Not Sarvam (§1). **Mock for the demo:** a pre-made transcript for the recorded demo note, labelled ([[Architecture#7. Risks and fallbacks]]).

### 2.7 Sentiment: Cardiff XLM-RoBERTa (AI worker)

**Note:** [[Integration - Sentiment Model]] · **Used by:** [[R19 Sentiment View|R19]] · **Setup:** note §5; pin the model revision · **Limits that bite:** licence not stated on the card (credited as such, note §9); Marathi is zero-shot.

| Step | Our side |
|---|---|
| Job | Nightly `SENTIMENT_BATCH` on new signals only, never alongside STT ([[R19 Sentiment View\|R19]]-BR6); also "Run now" (`O78`) in demo mode |
| Input | Note text, transcripts and nudge replies, pseudonymised (§1) |
| Output | Label and score per text → `E37` with `value` −1/0/+1; a score below 0.6 counts as 0 (R19-BR1); `label_by = AI`, model version stored |
| Failure or model unavailable | Keyword rules score the text; `label_by = RULES`; the map says "rules" (R19-BR6) |

### 2.8 Risk model v2: LightGBM on Home Credit data (AI worker)

**Note:** [[Integration - Risk Model Training Data]] · **Used by:** [[R02 Risk Scoring and Ranked Queue|R2]], [[R14 Learning Loop|R14]].

- **Blocked:** the data-use terms are unread (`OQ-01`). Until they clear, nothing is trained on Home Credit and no backtest is claimed ([[R24 AI-Driven Approach|R24]]-BR3).
- **When cleared:** the dataset is downloaded with the Kaggle CLI to a laptop, kept out of the repository, and used offline for training and backtest. It never reaches the VM.
- **At run time:** a v2 model scores cases only after it is `APPROVED` ([[R02 Risk Scoring and Ranked Queue|R2]]-BR8) through `SCORE_V2` jobs. If the worker fails, the v1 scorecard in the API scores the case and it shows "scored by rules".

### 2.9 Maps and distance: PostGIS and OpenStreetMap tiles

**Note:** [[Integration - Maps and Distance]] · **Used by:** [[R04 Allocation|R4]], [[R06 Visit and Location Tracking|R6]], [[R12 Dashboards|R12]].

| Use | Call | Our side |
|---|---|---|
| Allocation distance | `ST_Distance(agent_home_centroid, case_centroid)` on `geography`, metres → km | [[R04 Allocation\|R4]]-BR4. A pin code with no centroid: rank by pin-code match only, flag it (note §7) |
| Visit far flag | `ST_Distance(visit.geog, pincode.centroid)` | `FAR` when distance − `accuracy_m` > `far_visit_km` ([[R06 Visit and Location Tracking\|R6]]-BR5) |
| Web map tiles | `https://tile.openstreetmap.org/{z}/{x}/{y}.png` loaded by the browser, which sends its own User-Agent and the Referer; visible "© OpenStreetMap contributors" | No pre-seeding, no offline tiles (note §4). The User-Agent rule in note §5 matters only if the server ever fetches tiles, which v1 does not |
| Agent app | No map; "Open in Maps" button when online (note §9) | — |

**Fallback:** tiles blocked → the map shows no tiles; lists still work. OSRM is not deployed in v1.

### 2.10 Offline sync: `expo-sqlite`, SQLCipher, own protocol

**Note:** [[Integration - Offline Sync]] · No outside service is called. Libraries and their setup: note §5. The protocol: [[Offline Sync Spec]]; the wire format: [[API Contracts#4. Sync endpoints]].

**Startup check:** the app runs `PRAGMA key`, then `PRAGMA cipher_version`; an empty answer means SQLCipher is missing and the app stores no case data ([[R07 Offline Capability|R7]]-BR4).

### 2.11 Seed data: Faker `en_IN` and the pin-code directory

**Note:** [[Integration - Seed Data]] · **Used by:** [[R01 Case Intake|R1]] and the whole demo · **Spec:** [[Seed Data Spec]].

- The generator runs in the API and writes through `O43` → the import path, so seeding exercises the same validation ([[R01 Case Intake|R1]]-BR9).
- Places come from the data.gov.in pin-code directory; Faker supplies only people and street text.
- `seed(<fixed number>)` makes it repeatable.
- `O43` refuses with `409` when real data is present ([[R23 Prototype and Pilot-to-Scale|R23]]-AC4).

### 2.12 Hosting: Azure VM, Docker Compose, Caddy

**Note:** [[Integration - Hosting]] · **Used by:** [[R22 Mobile-First Auditable Scalable|R22]] · **Setup:** note §5; deployment in [[Architecture#4. Deployment]].

- **Public URL:** `PUBLIC_BASE_URL` (the student domain via Caddy) is the base of every webhook URL registered with Razorpay, the SMS gateway, Brevo and Meta. No tunnel; local development replays saved payloads (note §7).
- **Region:** Central India, to be confirmed (`T-01`); if not allowed, stop and ask ([[Compliance Rules Register#CR-09 Data stored in India|CR-09]]).
- **VM down:** run the same Compose file on a laptop. Webhooks cannot reach it, so payments are shown with `MockGateway` or replayed payloads (note §7).
- **Web app:** served by Vercel from `web/` on `main` at `https://recover-iq-nine.vercel.app/`; it calls `PUBLIC_BASE_URL/api` across origins, allowed by `CORS_ALLOWED_ORIGINS` (note §3, [[Decision Log]] 2026-12-07). Plan terms and project settings: `T-15`.
- **Uptime for judging:** from 21 Dec until the results the VM runs without stopping, with a weekly check (`T-16`).

## 3. Configuration

Environment variable **names only** (**proposed**). Values live in the env file on the VM (or the worker laptop, marked *worker*), never in the repository or the vault ([[R16 Security and Privacy|R16]]-BR5).

| Variable | Used for |
|---|---|
| `APP_ENV` | `local` or `demo` |
| `PUBLIC_BASE_URL` | Base of webhook URLs, receipt links and payment-link callbacks |
| `CORS_ALLOWED_ORIGINS` | Origins allowed to call the API: the Vercel web origin, and `localhost` in `local` |
| `VITE_API_BASE_URL` | Set in the Vercel project, not on the VM: the API base the web build calls. Not a secret |
| `DATABASE_URL` | PostgreSQL connection of the API. Its login (`recoveriq_api`) is a member of `recoveriq_app`, which can only insert and read audit rows ([[R15 Audit and Compliance\|R15]]-BR4). The API refuses to start with a login that can change them |
| `MIGRATION_DATABASE_URL` | PostgreSQL connection of the table owner. Only the migrations and the seed use it ([[Decision Log]] 2026-12-09) |
| `APP_DB_PASSWORD` | Password of the `recoveriq_api` login. The database container uses it when the volume is new |
| `PII_ENC_KEY`, `PII_ENC_KEY_ID` | AES-256-GCM key for personal fields and the key ID stored with each value ([[R16 Security and Privacy\|R16]]-BR3). Each key is 32 random bytes in base64. The API refuses to start if a key is missing or wrong |
| `PII_ENC_KEY_PREVIOUS`, `PII_ENC_KEY_PREVIOUS_ID` | Optional. The key before a rotation, and its ID. The API uses it only to decrypt older values; new values always use `PII_ENC_KEY` ([[Decision Log]] 2026-12-09) |
| `PII_BIDX_KEY` | HMAC-SHA-256 blind-index key, separate from the encryption key |
| `TOKEN_SIGNING_KEY` | Signs access tokens ([[API Contracts#1. Conventions]]) |
| `WORKER_TOKEN` | The AI worker's service token (API and *worker*) |
| `RAZORPAY_MODE` | `live` (test-mode account) or `mock` (default, [[Decision Log]] 2026-12-16). In `live`, the API refuses to start without the three Razorpay secrets |
| `RAZORPAY_KEY_ID`, `RAZORPAY_KEY_SECRET` | Basic auth for the Razorpay API |
| `RAZORPAY_WEBHOOK_SECRET`, `RAZORPAY_WEBHOOK_SECRET_PREVIOUS` | Signature check; the previous secret is accepted during a rotation |
| `SMS_MODE` | `live` or `mock` (default). In `live`, the API refuses to start if a key of that service is missing. The same is true for `WHATSAPP_MODE` and `EMAIL_MODE` |
| `SMSGATE_BASE_URL` | Cloud relay or local-server address |
| `SMSGATE_USERNAME`, `SMSGATE_PASSWORD` | Basic auth to the gateway |
| `SMSGATE_WEBHOOK_SECRET` | `X-Signature` check |
| `WHATSAPP_MODE` | `live` or `mock`; the per-lender switch is separate and is data (`E40`) |
| `WHATSAPP_PHONE_NUMBER_ID`, `WHATSAPP_ACCESS_TOKEN` | Send API (system-user token) |
| `WHATSAPP_APP_SECRET`, `WHATSAPP_VERIFY_TOKEN` | Signature check of `O101`; handshake of `O103` |
| `EMAIL_MODE` | `live` or `mock` |
| `EMAIL_PROVIDER` | `brevo` or `resend` |
| `BREVO_API_KEY`, `BREVO_SENDER_EMAIL`, `BREVO_WEBHOOK_TOKEN` | Send API, sender (Resend uses it too), webhook bearer token |
| `RESEND_API_KEY` | Fallback email provider |
| `DEMO_ALLOW_LIST_PHONES`, `DEMO_ALLOW_LIST_EMAILS` | Team phones and inboxes that may receive live messages ([[R08 Digital Nudges\|R8]]-BR8) |
| `HF_TOKEN` | *worker*: Hugging Face read token for the gated speech model |
| `API_BASE_URL` | *worker*: where to claim jobs |

## 4. Open questions

- [x] **Q1 Timeouts and retries:** §1's numbers (10 s, one retry for link creation, no same-channel retry) are proposals; no note sets them. A channel call that times out may still have sent, so falling back can deliver one step on two channels, which R08-BR1 forbids. Owner to accept the risk or ask for a wait-for-status rule.
  - **Decided 2026-12-07:** 10 s timeout and one retry on link creation accepted. A timed-out send is `UNKNOWN` with no fallback until a status arrives or the next send-loop run; recorded in [[R08 Digital Nudges|R8]]-BR1.
- [x] **Q2 Variable names and the `*_MODE` switches (§3):** proposed here. Confirm when the code starts.
  - **Decided 2026-12-07:** moved to [[Build Plan]] §3 `T-13`, confirmed when the code starts.
- [x] **Q3 Sarvam:** [[Integration - Speech-to-Text]] lists Sarvam as a fallback, but [[R20 Borrower Note Capture|R20]]-BR5 (locked later) sends no audio outside in v1. This note follows R20. Update the integration note's snapshot through the change process in [[Conventions]] §4.
  - **Decided 2026-12-07:** struck from [[Integration - Speech-to-Text]] (not used in v1, R20-BR5).
- [x] **Q4 Inbound messages:** [[R08 Digital Nudges|R8]]-BR6 stops a channel on a `STOP` reply, and [[R19 Sentiment View|R19]]-BR1 scores nudge replies (`E41`). [[Integration - SMS]] covers only `sms:sent`, `sms:delivered` and `sms:failed`, and [[Integration - WhatsApp]] only `statuses[]`. Research gap: which event each provider sends for an incoming message, and its fields. It goes back into those two notes first; until then, opt-outs come only from email `unsubscribed` and replies are not a signal.
  - **Decided 2026-12-07:** researched 2026-12-07 and written into [[Integration - SMS]] (`sms:received`) and [[Integration - WhatsApp]] (`messages[]`). `STOP` opts out; other replies feed sentiment.
- [x] **Q5 WhatsApp webhook verification:** how Meta verifies the endpoint and signs status callbacks is not in [[Integration - WhatsApp]]. Research gap for that note. Blocks only switching WhatsApp on.
  - **Decided 2026-12-07:** written into [[Integration - WhatsApp]] §6: `hub.verify_token` handshake and `X-Hub-Signature-256`; HMAC reading confirmed under `T-07`.
- [x] **Q6 Brevo dedupe key:** [[Event Catalogue#3. Failure handling]] dedupes on `message-id` + `event` + `ts_epoch`; [[Integration - Email]] §9 (locked) says `message-id` + `event`, and names the time field `ts_event`. This note follows the integration note. Fix the Event Catalogue.
  - **Decided 2026-12-07:** [[Event Catalogue]] fixed to `message-id` + `event`, time field `ts_event`.
- [x] **Q7 Email unsubscribe link:** R08-BR6 relies on "the unsubscribe link in email". Whether Brevo adds one to transactional email, or we must add our own, is not in [[Integration - Email]]. Research gap.
  - **Decided 2026-12-07:** Brevo's own behaviour is not confirmed, so every email carries our own signed link (`O102`) and Brevo's `unsubscribed` event is also accepted ([[Integration - Email]] §6).
- [x] **Q8 OTP for device registration:** [[API Contracts#7. Open questions]] Q2 proposes sending it through the SMS adapter.
  - **Decided 2026-12-07:** by SMS through the SMS adapter; recorded in [[R17 Role Permissions|R17]]-BR6.

Vault-wide questions go in [[Open Questions]].
