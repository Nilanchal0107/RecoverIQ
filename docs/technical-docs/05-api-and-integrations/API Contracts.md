---
type: technical-doc
doc: 10
status: locked
owner: AI
updated: 2026-12-18
tags: [technical]
---

# API Contracts

> **Status: locked (relocked by the owner on 2026-12-07 after the web-hosting change in [[Decision Log]]; first lock: written by AI on 2026-12-07 from documents 6, 7 and 9 and the locked requirement notes; §7 settled 2026-12-07). Locked by the owner on 2026-12-07 ([[Decision Log]]).** Any remaining **proposed** marker was accepted at lock (lock grilling Q56). Rules: [[Conventions]]. Every endpoint cites the locked rule that needs it. Wire-level choices that no note decides (error body, pagination, token format, naming, the worker endpoints) are marked **proposed** and listed in §7. Where this note and a locked note disagree, the locked note wins. Documents 6, 7 and 9 are themselves `researching`; when they change, this note follows them.

**What it settles:** Exact requests, responses and errors, as OpenAPI.

**Written from:** [[Data Model and Data Dictionary]] (fields, types) · [[State Machines]] (transitions, forbidden moves) · [[Permissions Matrix]] (who may call what, masking) · [[Offline Sync Spec]] (sync protocol) · [[Event Catalogue]] (live updates, webhook dedupe) · [[Architecture#5. Cross-cutting concerns]] (status codes)

**Draft it replaces:** [[04 API & Data Brief#Operations]] and [[04 API & Data Brief#Suggested endpoints (draft)]] (frozen). Operation IDs `O1`–`O44` keep their numbers so [[Permissions Matrix]] and [[Traceability Matrix]] still line up, except `O34`–`O38` (scheduled jobs, now in [[Event Catalogue#Timed jobs that emit the events above]]) and `O39`–`O41` (replaced, see below); new operations start at `O45`. Changes from the draft:

| Draft | Now | Rule |
|---|---|---|
| `O5` channel override | Track override, `track` not `channel` | [[R03 Channel Decision\|R3]]-BR4 |
| `O9` `/borrowers/{id}/unmask` | `/cases/{id}/unmask`: the loan number belongs to the account, and the case carries the scope check | [[R16 Security and Privacy\|R16]]-BR1, [[R17 Role Permissions\|R17]]-BR3 |
| `O11` run returns assignments | Run only proposes; `O60` confirms (gap `G2`) | [[R04 Allocation\|R4]]-BR8 |
| `O17` `/compliance-rules/{id}` | Versioned rule rows per portfolio and kind | [[R03 Channel Decision\|R3]]-BR2, [[R15 Audit and Compliance\|R15]]-BR5 |
| `O18` toggle channel | One versioned-settings endpoint for every per-lender key (channels, unit costs, dispute owners, fair-score weights …) | `E40` in [[Data Model and Data Dictionary]] |
| `O27` device login with PIN | Device registration with OTP; the PIN is checked on the phone only, the server stores none | [[R17 Role Permissions\|R17]]-BR6, `E32` |
| `O39`–`O41` AI service endpoints `/ai/*` | The AI worker calls the API, not the other way round ([[Architecture]] AD-13, §3.13) | [[Architecture#2. Components]] |
| `O44` simulated time for one case | One offset per lender ([[Data Model and Data Dictionary#6. Open questions]] Q3) | [[R23 Prototype and Pilot-to-Scale\|R23]]-AC3 |
| `O1` `423 locked` | Dropped: no locked note sets a lockout (§7 Q3) | — |

**Related:** [[Integration Specs]] (outbound calls to providers) · [[User Flows and Screen Inventory#2. Screen inventory]] (screen IDs `W`, `M`, `B`) · [[Business Rules Catalogue]] (values the endpoints check)

## 1. Conventions

| Topic | Convention | Source |
|---|---|---|
| **Base URL** | `https://<host>/api`. Caddy on the VM proxies `/api` to the API; the web app is served separately by Vercel ([[Decision Log]] 2026-12-07). HTTPS only, TLS 1.2+; plain HTTP redirects | [[R16 Security and Privacy\|R16]]-BR4, [[Architecture#4. Deployment]] |
| **CORS** | Allowed origins: the Vercel web origin and `localhost` for development, from `CORS_ALLOWED_ORIGINS` ([[Integration Specs#3. Configuration]]). Allowed headers include `Authorization` and `Last-Event-ID`. No cookies, so no credentialed requests | [[Architecture#4. Deployment]] AD-16 |
| **Versioning** | No version in the path for v1; there is one client of each kind and both ship from this repository. The phone sends `schema_version` on every pull; a mismatch returns `410` and a full resync | [[R07 Offline Capability\|R7]]-BR7 |
| **Format** | JSON, UTF-8. Field names in `snake_case`, the same names as [[Data Model and Data Dictionary]]. Enums upper snake case, as stored | Data Model §1 |
| **Authentication** | `Authorization: Bearer <access token>`. Three token kinds: web user, agent device, AI worker. Lifetimes in [[Permissions Matrix#Sessions]]. Signed JWTs carrying `user_id`, `lender_id`, `role`, `device_id` (agents) and expiry; refresh tokens are opaque and stored hashed (`E32.refresh_token_hash` for devices) | [[R17 Role Permissions\|R17]]-BR6 |
| **Authorisation** | Every endpoint declares one named permission; the permission is named by the operation ID (`O7`, …). The shared check runs token → user `ACTIVE` → device `REGISTERED` (agents) → permission at the configured rank → target in lender and scope. Out of scope → `403` | [[Permissions Matrix#4. Enforcement]], R17-BR1, BR4 |
| **Masking** | Every response is masked by the reader's role ([[Permissions Matrix#3. Field masking]]). Masked values arrive as display strings (`98XXXXXX21`); no response carries a raw phone number to an agent, ever | R16-BR1, R17-BR2 |
| **Timestamps** | RFC 3339 in UTC with `Z` (`2026-12-07T09:30:00Z`) | Data Model §1 |
| **Business dates and times** | Dates as `YYYY-MM-DD` and times of day as `HH:MM`, both in India time (`Asia/Kolkata`): due dates, as-of dates, contact window, `posted_on` | [[R01 Case Intake\|R1]]-BR4, [[R11 Promise-to-Pay and Escalation\|R11]]-BR2 |
| **Money** | Integers in **paise**, under the field names of the data model (`amount`, `overdue_amount`). Never floats. This follows the money type decided in [[Data Model and Data Dictionary#6. Open questions]] Q1, and Razorpay's own integer paise ([[Integration - Payments]] §6) | Data Model Q1 |
| **Language** | `Accept-Language: en`, `hi` or `mr`. Score reasons, outcome labels and receipt text are rendered in it at response time; default English | [[R02 Risk Scoring and Ranked Queue\|R2]]-BR5, [[R05 Agent Mobile App\|R5]]-BR8 |
| **Lists** | Keyset pagination. Request `limit` (default 50, max 200) and `cursor` (opaque). Response `{ "items": [...], "next_cursor": "…" \| null }`. Keyset rather than offset, so the 50,000-case queue stays under 2 s at p95 | [[Non-Functional Requirements#1. Performance]] NFR-P1 |
| **Case writes** | Every manager command that changes a case carries the case `version` in the body. A stale version returns `409 STALE_VERSION`; a system transition in between also bumps it, so the manager gets `409` | [[R21 Shared Case Record\|R21]]-BR9, BR10 |
| **Idempotency** | Each source has its own natural key, enforced by a UNIQUE constraint ([[Architecture#5. Cross-cutting concerns]]): sync rows by `client_uuid`; voice-note audio by SHA-256; webhooks by provider event key (§5); payment links by `reference_id`. **Proposed:** no generic `Idempotency-Key` header on web commands; a double-submitted web command is caught by the `version` check or by the one-active-row constraints in [[Data Model and Data Dictionary#4. Constraints and indexes]] | [[R07 Offline Capability\|R7]]-BR5, [[R10 Payment Confirmation\|R10]]-BR2 |
| **Synthetic and demo** | Rows carry `is_synthetic`. `GET /api/me` (`O47`) returns the lender's `demo_mode` and the current simulated time, so every screen can show the banners | [[R01 Case Intake\|R1]]-BR9, [[R23 Prototype and Pilot-to-Scale\|R23]]-AC3 |
| **Status codes** | `200` read or command done · `201` created · `202` accepted for background work · `204` no body · `400` bad input or bad signature · `401` no valid token, or device revoked · `403` not permitted or out of scope · `404` not found inside the caller's scope · `409` stale version or already done · `410` sync cursor too old · `413` too large · `422` a rule refused it, naming the rule · `503` an outside service is down | [[Architecture#5. Cross-cutting concerns]], [[State Machines#5. Forbidden transitions]] |

**IDs of other lenders:** a request for a row of another lender returns `403`, the same as any out-of-scope row, so a caller cannot tell whether the row exists ([[R17 Role Permissions|R17]]-BR4, [[R22 Mobile-First Auditable Scalable|R22]]-AC3).

## 2. Error format

One body for every error status, `Content-Type: application/json`.

```json
{
  "code": "RULE_BLOCKED",
  "message": "Outside the contact window (08:00–19:00 India time).",
  "rule_ids": ["CR-01", "R15-BR5"],
  "errors": [{ "field": "amount", "code": "OUT_OF_RANGE", "message": "…" }],
  "request_id": "6f1c…"
}
```

- `code` is from the list below; clients branch on it, never on `message`.
- `message` is in the request's language and safe to show.
- `rule_ids` is present on every `422` and names the register or business rule; the screen shows it in the block banner ([[R15 Audit and Compliance|R15]]-BR5, [[Design System#1. Principles]]).
- `errors` lists per-field or per-row problems (validation, import rows).
- No error body ever carries personal data ([[R15 Audit and Compliance|R15]]-BR2).

| Code | Status | When | Rule |
|---|---|---|---|
| `VALIDATION_FAILED` | 400 | Body or query fails its schema | — |
| `MISSING_HEADER` | 400 | Import file lacks a required column; whole file rejected | [[R01 Case Intake\|R1]]-BR8 |
| `BAD_SIGNATURE` | 400 | Webhook signature or token check failed; nothing stored | [[R10 Payment Confirmation\|R10]]-BR2 |
| `UNAUTHENTICATED` | 401 | Missing, invalid or expired token | [[R17 Role Permissions\|R17]]-BR6 |
| `BAD_CREDENTIALS` | 401 | Wrong email and password, or wrong OTP; audited as a failed login | [[R15 Audit and Compliance\|R15]]-BR1 |
| `DEVICE_REVOKED` | 401 | Any call from a revoked device. The app deletes its database and key on this code | [[R07 Offline Capability\|R7]]-BR4 |
| `FORBIDDEN` | 403 | Role lacks the permission, or the target is out of scope | R17-BR4 |
| `NOT_OWNER` | 403 | Escalation or dispute acted on by someone who is not its owner | [[R11 Promise-to-Pay and Escalation\|R11]]-BR6, BR8 |
| `MAKER_CHECKER` | 403 | Approving one's own hand-drafted weights | [[R14 Learning Loop\|R14]]-BR5 |
| `RANK_TOO_HIGH` | 403 | Granting a role ranked at or above one's own | R17-BR5 |
| `DEMO_MODE_ONLY` | 403 | A demo endpoint called when the lender is not in demo mode | R17-BR2 |
| `CORRECTION_WINDOW_CLOSED` | 403 | Transcript correction after 7 days or by another agent | [[R20 Borrower Note Capture\|R20]]-BR7 |
| `NOT_FOUND` | 404 | No such row inside the caller's scope | — |
| `STALE_VERSION` | 409 | Case `version` does not match | [[R21 Shared Case Record\|R21]]-BR9, BR10 |
| `ALREADY_DONE` | 409 | Second deposit confirmation; acting on a rejected payment; deciding an already decided proposal | [[R10 Payment Confirmation\|R10]]-BR5, [[State Machines#2. Payment]] |
| `PROPOSAL_EXPIRED` | 409 | Deciding a proposal after 14 days | R14-BR5 |
| `REAL_DATA_PRESENT` | 409 | Seeding when real data exists | [[R23 Prototype and Pilot-to-Scale\|R23]]-AC4 |
| `CURSOR_EXPIRED` | 410 | Pull cursor older than 30 days, or schema changed | [[R07 Offline Capability\|R7]]-BR7 |
| `TOO_LARGE` | 413 | Import over 10 MB or 50,000 rows; audio over 2 MB; push over 50 rows | R1-BR8, R20-BR3, R7-BR5 |
| `RULE_BLOCKED` | 422 | The Compliance Guard refused it; `rule_ids` names the rule | R15-BR5 |
| `INELIGIBLE_AGENT` | 422 | Allocation or reassignment to an agent who fails a hard filter; `errors` names the filter | [[R04 Allocation\|R4]]-BR3, BR10 |
| `OUT_OF_RANGE` | 422 | Amount, date or rule value outside its bounds | R11-BR1, [[R09 Payment Collection and Receipt\|R9]]-BR2, [[R18 Default Classification\|R18]]-BR4 |
| `STATUS_LOCKED` | 422 | A user action that would leave `PAID` or `CLOSED`; `rule_ids: ["R21-BR5"]` | R21-BR5 |
| `NOT_APPROVED` | 422 | Activating a model version that was never approved | [[R02 Risk Scoring and Ranked Queue\|R2]]-BR8 |
| `PROVIDER_UNAVAILABLE` | 503 | Razorpay or a channel provider failed or timed out ([[Integration Specs#1. Common rules]]) | R8-BR1 |

## 3. Endpoints

**Reading the tables:** paths are under `/api`. **Roles:** `A` agent, `L2`, `L1`, `E` executive, `S` setup account; "own" means the agent's own allocated cases; `(p)` marks a cell [[Permissions Matrix]] proposes and `⚠` a cell where locked rules disagree (see that note's §5). **Errors** lists only the codes beyond `400 VALIDATION_FAILED`, `401` and `403 FORBIDDEN`, which every authenticated endpoint can return. **Screen** uses the IDs of [[User Flows and Screen Inventory]].

### 3.1 Session and identity

| Op | Method and path | Roles | Request | Response | Errors | Screen | Req |
|---|---|---|---|---|---|---|---|
| `O1` | `POST /auth/login` | L2, L1, E, S | `{ email, password }` | `200 { access_token, expires_in, refresh_token, user }` | `401 BAD_CREDENTIALS` | W01 | R17-BR6, R15-BR1 |
| `O45` | `POST /auth/refresh` | all | `{ refresh_token }` | `200` new token pair; the old refresh token stops working. Web: the session (`E43`) keeps its 12 h end | `401`, `401 DEVICE_REVOKED` | — | R17-BR6 |
| `O46` | `POST /auth/logout` | all | — | `204`; the session and its refresh token are revoked, and the access token stops working at once; audited | — | W01, M15 | R15-BR1 |
| `O48` | `POST /auth/device/otp` | (none) | `{ phone }` | `202`; an OTP is sent if the phone belongs to an `ACTIVE` agent. Same answer either way, so the endpoint does not reveal who is an agent | — | M01 | R17-BR6: the OTP goes by SMS through the SMS adapter; in the demo, team phones are on the allow-list and any other OTP shows in the demo inbox (W18) |
| `O27` | `POST /auth/device/register` | (none) | `{ phone, otp, device_uid }` | `201 { access_token, refresh_token, device_id, user }`. Revokes the agent's previous device in the same transaction; if it had unsent rows at last contact, L2 is warned | `401 BAD_CREDENTIALS` | M01 | R17-BR6, [[R07 Offline Capability\|R7]]-BR6 |
| `O47` | `GET /me` | all | — | `200 { user, role, rank, permissions[], user_roles: { manage[], edit[] }, scope, lender: { id, name, demo_mode, simulated_now, is_synthetic, gro } }`. `user_roles` lists the roles that the caller can create and deactivate (`manage`) and edit (`edit`), for W16 ([[Decision Log]] 2026-12-09) | — | all | R17-BR1, R17-BR5, R23-AC3 |

`user` is `{ id, name, role, org_unit_id }`. `gro` is the Grievance Redressal Officer block of `E1`, shown in footers ([[Compliance Rules Register#CR-07 Grievance mechanism|CR-07]]). The device PIN never reaches the server (`E32`).

### 3.2 Cases

| Op | Method and path | Roles | Request | Response | Errors | Screen | Req |
|---|---|---|---|---|---|---|---|
| `O3` | `GET /cases` | L2, L1, E | Filters: `status`, `track`, `band`, `asset_tag`, `default_flag`, `branch_id`, `region_id`, `portfolio_id`, `agent_id`, `q` (borrower name), `unmapped=true` (L1: cases with no branch); `limit`, `cursor`. Order is always the queue order | `200` page of `CaseSummary` | — | W03, W06 | R2-BR7, R17-BR3, R4-BR2 |
| `O4` | `GET /cases/{id}` | L2, L1, E | — | `200 CaseDetail` | `404` | W04 | R5-BR4, R21 |
| `O10` | `GET /cases/{id}/events` | L2, L1, E | `Last-Event-ID` header to resume | `200 text/event-stream`; one message per [[Event Catalogue]] event on the case, `id` = `event_id` | `404` | W04 | R21-BR7 |
| `O5` | `POST /cases/{id}/track-override` | L2 (own branch), L1 | `{ version, track, reason_code, reason_text? }`; `reason_text` required for `OTHER` | `200 CaseDetail`; pinned 30 days | `409 STALE_VERSION` | W04 | R3-BR4 |
| `O50` | `POST /cases/{id}/track-override/clear` | L2 (own branch), L1 | `{ version }` | `200 CaseDetail` | `409` | W04 | R3-BR4 |
| `O51` | `POST /cases/{id}/close` | L1 | `{ version, close_reason: SETTLED \| WRITTEN_OFF, reason }` | `200 CaseDetail` | `409`, `422 STATUS_LOCKED` | W04 | R21-BR2 (`C13`) |
| `O9` | `POST /cases/{id}/unmask` | L2, L1 | `{ field: PHONE \| EMAIL \| LOAN_ACCOUNT_NO, reason }` | `200 { field, value }`; audited with the reason. Not cached by the client | — | W04 | R16-BR1, R15-BR1 |
| `O8` | `GET /cases/{id}/evidence-pack?format=pdf\|json` | L2 (branch), L1 (region), E (lender) | — | `200 application/pdf` or `application/json`; always masked; audited as an export | `404` | W04 | R15-BR8, BR9 |

**`CaseSummary`** (one queue row; fields from `E8`, `E9`, `E6`, `E7`):

```json
{
  "id": "…", "version": 7, "status": "IN_PROGRESS", "track": "FIELD",
  "borrower": { "name": "…", "pincode": "411001", "state": "Maharashtra" },
  "loan_account_last4": "4821", "portfolio_code": "PL",
  "dpd": 67, "asset_tag": "SMA_2", "default_flag": false,
  "overdue_amount": 1250000, "pending_amount": 0,
  "score": { "value": 82, "band": "HIGH", "source": "RULES", "first_reason": "67 days overdue" },
  "agent": { "id": "…", "name": "…" }, "visitable_from": "2026-12-08T04:30:00Z",
  "open_promise_due": null, "sentiment_band": "NEUTRAL", "is_synthetic": true
}
```

**`CaseDetail`** adds: the masked borrower block ([[Permissions Matrix#3. Field masking]]); `preferred_language`; amounts split into `overdue_principal`, `overdue_interest`, `penal_charges` and `penal_reason` ([[Compliance Rules Register#CR-16 Penal charge transparency and no capitalisation|CR-16]]); the score with all 1–3 reasons, model version and `source`; the track pin (`track_pinned_until`, reason, by); the active allocation; the open promise and open disputes; the CR-18 state banner flag ([[R15 Audit and Compliance|R15]]-BR7); and `timeline`, every event on the case newest first ([[R05 Agent Mobile App|R5]]-BR4). Each timeline item is `{ kind, id, at, actor, summary, rule_ids?, flags? }`, with `kind` one of `CONTACT_ATTEMPT`, `CALL`, `VISIT`, `OUTCOME`, `NOTE`, `PROMISE`, `PAYMENT`, `RECEIPT`, `DISPUTE`, `ESCALATION`, `ALLOCATION`, `TRACK`, `STATUS`.

### 3.3 Contact and field work

| Op | Method and path | Roles | Request | Response | Errors | Screen | Req |
|---|---|---|---|---|---|---|---|
| `O6` | `POST /cases/{id}/nudges` | L2, L1 | `{ template_key, channel? }`; without `channel`, the lender's channel order picks one | `201 ContactAttempt` (`SENT`; `UNKNOWN` if the provider did not answer in time; or `SIMULATED` in the demo). After a fallback, it is the attempt on the channel that took the message | `422 RULE_BLOCKED` (the `BLOCKED` attempt is still stored; its ID is in `errors`); `503` only if every allowed channel failed | W04 | R8-BR1, BR3, BR8, R15-BR5 |
| `O29` | `POST /calls` | A (own) | `{ case_id }` | `201 { call_session_id, contact_attempt_id, masked_number, recording_notice: true }`. The number itself is never returned | `422 RULE_BLOCKED` (window, cap, `visitable_from`, `AGENT_CONDUCT` dispute); `503` | M05 | R5-BR5, R15-BR5, [[Integration - Telephony]] §6 |
| `O55` | `POST /calls/{id}/end` | A (own) | — | `200 { call_duration_s, recording_id, retain_until }`. The mock stores its sample recording here (shape for the mock only; a production provider reports call end by its own callback, which would be a new webhook, §7 Q11) | `404` | M05 | [[Integration - Telephony]] §6 |
| `O56` | `GET /recordings/{id}/audio` | A (own), L2, L1 | — | `200 audio/*`; each playback audited | `404` | W04, M03 | R16-BR1 |
| `O57` | `GET /notes/{id}/audio` | A (own), L2, L1 | — | `200 audio/aac`; audited | `404` | W04, M03 | R16-BR1, R20-BR5 |
| `O58` | `GET /notes/{id}/transcript-versions` | L2, L1, E | — | `200 [{ version, text, source, model_version, edited_by, created_at }]` | `404` | W04 | R20-BR7 |
| `O59` | `POST /notes/{id}/transcript-versions` | A (own note) | `{ text }` | `201` the new version | `403 CORRECTION_WINDOW_CLOSED` | M07 | R20-BR7; online only (§7 Q6) |
| `O52` | `POST /cases/{id}/promises` | L2; not L1 `(p)` | `{ version, amount, due_date, borrower_words? }` | `201 Promise`; an open promise becomes `CANCELLED` ("replaced") | `409`, `422 OUT_OF_RANGE` (`R11-BR1`), `422 STATUS_LOCKED` | W04 | R11-BR1, R21-BR2 |
| `O53` | `POST /promises/{id}/cancel` | L2 | `{ version, reason }` | `200 Promise` | `409`, `422 STATUS_LOCKED` | W04 | R21-BR2 (`T8`) |
| `O54` | `POST /cases/{id}/disputes` | L2 | `{ version, type, note? }`; `note` required for `OTHER` | `201 Dispute`; owner set from `dispute_owners` | `409`, `422 STATUS_LOCKED` | W04 | R11-BR7, BR8 |
| `O69` | `GET /visits` | L2 | `review_state` (default `FLAGGED`), `agent_id`, `from`, `to`; paged | `200` page of `Visit` with `distance_m`, `flags`, `accuracy_band`, `fix_source`, `gps_time`, `received_at` | — | W09 | R6-BR9 |
| `O70` | `POST /visits/{id}/review` | L2 | `{ result: ACCEPTED \| QUERIED, note }` | `200 Visit` | `409 ALREADY_DONE` | W09 | R6-BR9 |

Agents record visits, outcomes, promises, disputes, cash, notes, meetings and call reminders **only through sync** (§4), never through these web endpoints, so the same idempotency and Guard re-check apply whether the phone was online or not ([[R07 Offline Capability|R7]]-BR1, BR5).

### 3.4 Payments

| Op | Method and path | Roles | Request | Response | Errors | Screen | Req |
|---|---|---|---|---|---|---|---|
| `O7` | `POST /cases/{id}/payment-links` | A (own, online), L2, L1 | `{ amount?, purpose: QR \| MANAGER }`; `amount` defaults to the overdue amount | `201 { id, short_url, amount, expire_by, status }`. The previous `CREATED` link is cancelled first. `short_url` is also the QR payload. An agent makes only `QR` links | `422 OUT_OF_RANGE` (₹1 to overdue), `422 STATUS_LOCKED`, `503` | M08, W04 | R9-BR2 |
| `O66` | `GET /payments/pending` | L2, L1 (view), E (totals only) | `branch_id` | `200 { links_unpaid[], cash_awaiting_deposit[], unmatched_webhook_events[], paid_too_much[] }`, oldest first, overdue deposits first; `{ totals }` only for E | — | W08 | R10-BR6 |
| `O32` | `POST /payments/{id}/deposit-confirmation` | L2 (own branch); `L1 ⚠` | `{ bank_ref }` | `200 { payment, receipt }`: payment `CONFIRMED`, FINAL receipt issued, case updated in the same transaction | `409 ALREADY_DONE` | W08 | R10-BR1, BR5 (`P3`) |
| `O67` | `POST /payments/{id}/deposit-rejection` | L2 (own branch) | `{ reason }` | `200 Payment` (`REJECTED`); nudges resume; escalation to L1 | `409 ALREADY_DONE` | W08 | R10-BR5 (`P4`) |
| `O68` | `GET /receipts/{public_token}` | (public) | — | `200 text/html` receipt page in the borrower's language, all R09-BR4 fields, "SYNTHETIC DEMO DATA" in the demo. `public_token` is the random token of `E18` (**proposed** there) | `404` | B03 | R9-BR4, BR5 |
| `O105` | `GET /mock-pay/{gateway_link_id}` | (public) | — | `200 text/html` "Simulated payment" page of the mock gateway, with one [Pay] button. It stands in for B02 | `404` when `RAZORPAY_MODE` is not `mock`, or for an unknown link | — | R10-BR1 ([[Integration Specs#2.1 Payments: Razorpay test mode]]) |
| `O107` | `POST /cases/{id}/cash-check` | A (own, online) | `{ amount }` | `200 { allowed: true }`. It records no money. The phone calls it before the agent takes the cash | `422 RULE_BLOCKED` (`CR-19`, in the audit chain as `BLOCKED`); `422 OUT_OF_RANGE`; `422 STATUS_LOCKED` on a `PAID` or `CLOSED` case. The answer does not show the cash of other agents | M08 | R9-BR3 |
| `O108` | `GET /demo/accounts` | (public) | — | `200 { accounts: [{ role, email, password }], judge_agent_phone }` for W01's demo panel: the L2, L1 and Executive of the `demo` lender, with `SEED_PASSWORD` from the VM's env file, and AG-11's phone. `{ accounts: [], judge_agent_phone: null }` when that lender is not in demo mode or the password is not set | — | W01 | [[Seed Data Spec#Demo accounts for judges]], R17-BR6 |
| `O106` | `POST /mock-pay/{gateway_link_id}` | (public) | — | `200 text/html`. The server makes a `payment_link.paid` payload, signs it, and sends it through the `O33` code | `404` as `O105`; `409 ALREADY_DONE` when the link is not active | — | R10-BR1, BR2 |
| `O102` | `GET /unsubscribe/{token}` | (public) | — | `200 text/html` confirmation in the borrower's language (English until `OQ-12` closes); records an email opt-out (`optout.received`). The token is signed and names one borrower and channel | `404` on a bad or forged token | — | [[R08 Digital Nudges\|R8]]-BR6 (§7 Q9) |

No endpoint marks a case paid. A payment reaches `CONFIRMED` only through `O32`, the webhook (`O33`, §5) or the poller (a timed job, not an endpoint) ([[R10 Payment Confirmation|R10]]-BR1, [[State Machines#5. Forbidden transitions]]).

### 3.5 Allocation

| Op | Method and path | Roles | Request | Response | Errors | Screen | Req |
|---|---|---|---|---|---|---|---|
| `O11` | `POST /allocations/run` | L2, L1 | `{ branch_id }` | `201 { run_id, proposed: [{ allocation_id, case_id, agent_id, rank_score, eligibility }], needs_attention: [{ case_id, failed_filter }] }`. Earlier `PROPOSED` rows of the branch become `DISCARDED` | — | W05 | R4-BR3, BR4, BR8, BR10 |
| `O60` | `POST /allocations/confirm` | L2, L1 | `{ items: [{ allocation_id, case_version, notice_channel: SMS \| EMAIL \| POST }] }` (bulk) | `200 { confirmed[], failed: [{ allocation_id, code }] }`. Each confirmed row is `ACTIVE`, `AGENT_ASSIGNED` is sent, `visitable_from` set. Per-item results, so one stale case does not undo the others | per item: `STALE_VERSION`, `INELIGIBLE_AGENT` | W05 | R4-BR8, BR9, BR14 (gap `G2`) |
| `O61` | `POST /allocations/discard` | L2, L1 | `{ allocation_ids[] }` | `200` | — | W05 | [[State Machines#Allocation (E10)]] |
| `O12` | `POST /allocations/reassign` | L2, L1 | `{ case_id, version, agent_id, reason, notice_channel }` | `201 Allocation`, `ACTIVE` at once ([[R04 Allocation|R4]]-BR8); old allocation `ENDED`; fresh notice | `409`, `422 INELIGIBLE_AGENT` | W05 | R4-BR10 – BR12 |
| `O62` | `POST /allocations/{id}/posted-on` | L2 | `{ posted_on }` (date) | `200 Allocation`; `visitable_from = posted_on + 3 days` | `409 ALREADY_DONE` if a notice was already sent | W05 | R4-BR9 |
| `O64` | `GET /allocations/needs-attention` | L2, L1 | `branch_id` | `200 [{ case_id, reason: NO_ELIGIBLE_AGENT \| NO_ACTIVITY_7_DAYS \| CAPACITY_LOWERED \| AGENT_ENDED, failed_filter? }]` | — | W05 | R4-BR10, BR11 |
| `O13` | `GET /agents` | L2, L1 | `branch_id` | `200 [{ id, name, branch_id, open_cases, capacity, skills, cert_valid_until, grace_ends, eligible, performance }]` | — | W05 | R4-BR3, BR5, BR6 |
| `O63` | `PATCH /agents/{id}` | L2 | `{ capacity }` | `200`; lowering below load proposes the newest cases for re-allocation | `422 OUT_OF_RANGE` (< 0) | W05 | R4-BR5, BR11 |
| `O65` | `PUT /org-units/{branch_id}/pincodes` | L1 | `multipart/form-data`: CSV with one column `pincode` (§7 Q7); replaces the branch's list | `200 { added, removed, rejected: [{ row, error }] }` | `400 MISSING_HEADER`, `413` | W06 | R4-BR2 (gap `G1`) |
| `O42` | `GET /org-units` | L2, L1, E | — | `200` tree: lender → regions → branches, plus portfolios, limited to scope | — | W02, W03 | R22-BR2 |

### 3.6 Escalations and disputes

| Op | Method and path | Roles | Request | Response | Errors | Screen | Req |
|---|---|---|---|---|---|---|---|
| `O14` | `GET /escalations` | L2, L1 | `state`, `owner=me`, `cause`; paged, overdue first | `200` page of `Escalation` | — | W07 | R11-BR5, BR6 |
| `O15` | `POST /escalations/{id}/actions` | owner (L2, L1) | `{ next_action }` | `200` (`ACTIONED`) | `403 NOT_OWNER`, `409` | W07 | R11-BR6 |
| `O72` | `POST /escalations/{id}/close` | owner | `{ note? }` | `200` (`CLOSED`) | `403 NOT_OWNER`, `409`, `422 RULE_BLOCKED` (no next action yet, or the cause remains: [[State Machines#Escalation (E20)]]) | W07 | [[State Machines#6. Open questions]] Q6 |
| `O71` | `GET /disputes` | L2, L1 | `state`, `owner=me`, `type`; paged | `200` page of `Dispute` | — | W07 | R11-BR8 |
| `O16` | `POST /disputes/{id}/resolve` | owner (L2, L1) | `{ outcome: RESOLVED_FOR_BORROWER \| RESOLVED_FOR_LENDER, resolution_note }` | `200 Dispute`; the case returns to its earlier status | `403 NOT_OWNER`, `409 ALREADY_DONE` | W07 | R11-BR8 (`C8`) |

### 3.7 Rules, settings and templates

All configuration is versioned: a write inserts the next `version` and flips `active`; it never edits a row in place ([[Data Model and Data Dictionary#1. Conventions]]). Each write returns the new version and is audited.

| Op | Method and path | Roles | Request | Response | Errors | Screen | Req |
|---|---|---|---|---|---|---|---|
| `O104` | `POST /portfolios` | L1 | `{ code, name, product }`; `code` matches the import column `portfolio_code` (`A–Z`, `0–9`, `_`, `-`, at most 20); `product` = `PL`, `TW`, `MFI`, `CC` or `OTHER` | `201 Portfolio`, with its v1 rule rows, default rule and scorecard. Audited | `409 ALREADY_DONE` (code taken) | W10 | R22-AC2, R22-BR2 |
| `O94` | `GET /portfolios/{id}/rules` | L2, L1, E | — | `200 { rules: [PortfolioRule], default_rule: DefaultRule }`, active versions with `rule_ids` | — | W10, W11 | R15-BR5, R3-BR2 |
| `O17` | `PUT /portfolios/{id}/rules/{kind}` | L1 | `kind` = `CONTACT_WINDOW`, `CONTACT_CAPS`, `MFI_MEETING_GATE` or `TRACK_THRESHOLD`; body `{ params }` per kind ([[Business Rules Catalogue#6. Configurable values]]) | `200 PortfolioRule` (new version). Phones receive it on their next pull | `422 OUT_OF_RANGE` | W10, W11 | R15-BR5, R3-BR2, R22-AC2 |
| `O73` | `POST /portfolios/{id}/default-rule/preview` | L1 | `{ params }` (`missed_emis_gte`, `dpd_gt`, `overdue_amount_gte`, each `{ on, value }`) | `200 { preview_id, would_set, would_clear, would_move_to_field }` | `422 OUT_OF_RANGE` | W11 | R18-BR4 |
| `O21` | `PUT /portfolios/{id}/default-rule` | L1 | `{ params, preview_id }` | `202 DefaultRule` (new version); the re-evaluation job starts and reports counts on `W11` | `422 OUT_OF_RANGE`; `409` if the preview is older than the active rule | W11 | R18-BR4 |
| `O93` | `GET /settings` | L2, L1, E | — | `200` active `E40` rows by key | — | W19 | `E40` |
| `O18` | `PUT /settings/{key}` | L1 `(p)` | `key` = `channel_switches`, `unit_costs`, `dispute_owners`, `role_ranks`, `fair_score_weights`, `far_visit_km`, `cash_limit`, `retention_overrides`; body `{ value }`. Switching WhatsApp on returns the CR-12 warning in `warnings[]` | `200` new version | `422 OUT_OF_RANGE` (for example a retention period shorter than R16-BR2) | W10, W13, W19 | R8-BR1, R12-BR1, R13-BR1, R16-BR2, R17-BR1 |
| `O74` | `GET /templates` | L2, L1 | `key`, `channel`, `language` | `200` active `E28` rows | — | W10 | R8-BR5 |
| `O75` | `PUT /templates/{key}/{channel}/{language}` | L1 `(p)` | `{ body, wa_category?, dlt_template_id?, dlt_header?, dlt_category? }` | `200` new version | `422 RULE_BLOCKED` (no GRO footer, untyped variable, DLT category `-P`) | W10 | R8-BR5, CR-11, CR-12 |

`O18` and `O75` belong to any L1 manager; every change is an audit event ([[R17 Role Permissions|R17]]-BR2).

### 3.8 Scoring and learning

| Op | Method and path | Roles | Request | Response | Errors | Screen | Req |
|---|---|---|---|---|---|---|---|
| `O19` | `GET /learning/proposals` | L1, E | `state`, `portfolio_id` | `200 [Proposal]` with current and proposed values, sentences, validation, impact and fairness | — | W11 | R14-BR4 |
| `O76` | `POST /learning/proposals` | L1 | `{ portfolio_id, kind: SCORECARD \| TRACK_THRESHOLD, params }` (hand draft, `origin = HAND_DRAFT`) | `201 Proposal` | `422 OUT_OF_RANGE` | W11 | R14-BR5 (gap `G11`) |
| `O20` | `POST /learning/proposals/{id}/decision` | L1; `E ⚠` for hand drafts | `{ decision: APPROVE \| REJECT, reason }` | `200 Proposal`; on approval the next scoring run uses it | `403 MAKER_CHECKER`, `409 PROPOSAL_EXPIRED`, `409 ALREADY_DONE` | W11 | R14-BR5 |
| `O77` | `POST /learning/run` | L1 `(p)`, demo mode | — | `202`; the learning job runs now | `403 DEMO_MODE_ONLY` | W11 | R14-BR6 (gap `G11`) |

### 3.9 Insight

| Op | Method and path | Roles | Request | Response | Errors | Screen | Req |
|---|---|---|---|---|---|---|---|
| `O2` | `GET /dashboards/summary` | L2, L1, E | `from`, `to` (default month to date), `org_unit_id`, `portfolio_id` | `200 { as_of, collection_rate, resolution_rate, ageing[], roll_rate, cost_per_recovery \| null, agent_performance[], today }`. `cost_per_recovery` is `null` with `missing: "UNIT_COSTS"` until unit costs are set. Each metric carries a `drilldown` (the `O3` or `O24` query behind it) | — | W02 | R12-BR1 – BR4 |
| `O49` | `GET /dashboards/live` | L2, L1, E | `org_unit_id` | `200 text/event-stream` of `visit.recorded`, `payment.confirmed` and call events in scope. Pins for L2 and L1; counts per branch only for E | — | W02 | R12-BR2, BR3 |
| `O22` | `GET /sentiment` | L2, L1, E | `level: STATE \| CITY`, `org_unit_id` | `200 { areas: [{ key, n, share_negative, share_neutral, share_positive, mean, top_reasons, too_few }], watch_list[] }`; `too_few` when `n` < 10 | — | W12 | R19-BR3 – BR5 |
| `O78` | `POST /sentiment/run` | L1 `(p)`, demo mode | — | `202` | `403 DEMO_MODE_ONLY` | W12 | R19-BR6 |
| `O23` | `GET /leaderboard` | A, L2, L1, E | `period: CURRENT \| LAST_MONTH`, `branch_id` or `region_id` | `200 { weights_version, rows[] }`. For an agent: own score, rank ("4 of 9"), weekly trend and the spread, **no other names**. Managers get names; unranked agents marked | — | M13, W13 | R13-BR3 – BR6 |
| `O79` | `GET /leaderboard/agents/{id}/events` | A (self), L2, L1, E | `period` | `200` payments and penalties behind the score, each with its audit `hash` | — | M13, W13 | R13-BR5 |

### 3.10 Audit

| Op | Method and path | Roles | Request | Response | Errors | Screen | Req |
|---|---|---|---|---|---|---|---|
| `O24` | `GET /audit-events` | L2, L1, E | `entity`, `entity_id`, `actor_id`, `action`, `result`, `from`, `to`, `format=json \| csv`; paged | `200` page of `AuditEvent` (payload IDs and masked values only), newest first, in the caller's scope (`E22.branch_id`, `region_id`). `csv` is an export and is audited | — | W14 | R15-BR1, BR2, BR9 |
| `O25` | `POST /audit-events/verify` | L2, L1, E | `{ from_seq?, to_seq? }` | `200 { ok, checked, first_broken_seq \| null }` for the caller's lender's chain | — | W14 | R15-BR3 |

### 3.11 Users, devices, agencies and exports

| Op | Method and path | Roles | Request | Response | Errors | Screen | Req |
|---|---|---|---|---|---|---|---|
| `O80` | `GET /users` | L1, E | `role`, `org_unit_id`, `state` | `200 [User]`, agent profile included for agents | — | W16 | R17-BR5 |
| `O81` | `POST /users` | L1 (agents, L2 in region); `E ⚠` (L1 users) | `{ role, org_unit_id, name, email?, phone?, agent_profile? }`; `agent_profile` per `E5`. `role: AGENT` returns `400` until `OQ-20` closes | `201 User` with `initial_password`: a one-time password, shown in this response only ([[Decision Log]] 2026-12-09) | `403 RANK_TOO_HIGH` | W16 | R17-BR5 |
| `O82` | `PATCH /users/{id}` | as `O81`; the Executive only deactivates (R17-AC6) | `name`, `email`, `phone`, `org_unit_id`; `{ state: DEACTIVATED }` deactivates; for an agent, their cases return to unassigned. `role` does not change: deactivate the user and create a new one ([[Decision Log]] 2026-12-09) | `200 User` | `403 RANK_TOO_HIGH`, `409 ALREADY_DONE` | W16 | R17-BR5, R4-BR11 |
| `O83` | `GET /devices` | L1 `(p)` | `user_id` | `200 [{ id, user_id, state, registered_at, last_contact_at, unsent_rows_at_last_contact }]` | — | W16 | R7-BR6 |
| `O84` | `POST /devices/{id}/revoke` | L1 `(p)` | `{ reason: LOST \| NEW_DEVICE \| DEACTIVATED }` | `200`; the response warns when the device had unsent rows | `409 ALREADY_DONE` | W16 | R7-BR4, R17-BR6 (gap `G6`) |
| `O85` | `GET /agencies` | L1 `(p)` | — | `200 [Agency]` with `reminder_due` when a change is 7 days old | — | W17 | R15-BR10 |
| `O86` | `POST /agencies` | L1 `(p)` | `E36` fields | `201 Agency` | — | W17 | CR-13 |
| `O87` | `PATCH /agencies/{id}` | L1 `(p)` | `E36` fields | `200 Agency` | — | W17 | CR-13 |
| `O88` | `GET /agencies/export.csv` | L1 `(p)` | — | `200 text/csv`; audited | — | W17 | R15-BR10 |
| `O92` | `GET /exports/{kind}` | L1 `(p)` | `kind` = `due-diligence` (a PDF). `exit` is not built: its contents are `OQ-30` | `200` file; masked; audited | — | W19 | R16-BR6, CR-24 (gap `G13`) |
| `O89` | `POST /setup/first-exec` | S | `{ name, email }` | `201 User` (`EXEC`) with `initial_password`, as `O81`; the setup account is then `DEACTIVATED` | `409 ALREADY_DONE` | W01 | R17-BR5 |

### 3.12 Import and demo

| Op | Method and path | Roles | Request | Response | Errors | Screen | Req |
|---|---|---|---|---|---|---|---|
| `O26` | `POST /imports` | L2, L1 | `multipart/form-data`: `file` (CSV or JSON, UTF-8, BOM allowed), `as_of_date?` (default upload date, India time), `is_synthetic` (must be `true` in the prototype) | `202 ImportBatch` (`UPLOADED`) | `400 MISSING_HEADER` (whole file), `413 TOO_LARGE`, `422 RULE_BLOCKED` (`R01-BR9`, not synthetic) | W15 | R1-BR3, BR7 – BR9 |
| `O90` | `GET /imports/{id}` | L2, L1 | — | `200 ImportBatch { state, created_count, updated_count, unchanged_count, closed_count, rejected: [{ row, error }] }`; `rejected[].error` uses codes such as `DUPLICATE_KEY_IN_FILE`, never personal data | `404` | W15 | R1-BR5 – BR8 |
| `O43` | `POST /demo/seed` | L1, demo mode | `{ seed }` | `202 ImportBatch` (`source = SEED`); writes through the import path | `403 DEMO_MODE_ONLY`, `409 REAL_DATA_PRESENT` | W15 | R23-AC4, R1-BR9 |
| `O44` | `PUT /demo/simulated-time` | L1, demo mode | `{ simulated_now }`, or `{ simulated_now: null }` to clear | `200 { simulated_now, offset }`; every timed job and the banner use it; logged next to real time | `403 DEMO_MODE_ONLY` | W15 | R23-AC3, R15-BR2 |
| `O91` | `GET /demo/inbox` | L2, L1 `(p)`, demo mode | `channel`, `case_id`; paged | `200` messages that did not go out, with `status` (`SIMULATED` or `FAILED`), `at` (the send time, or the time the row was made if it was not sent) and rendered text | `403 DEMO_MODE_ONLY` | W18 | R8-BR8 (gap `G7`) |

### 3.13 AI worker

The AI worker runs on a team laptop and **pulls** jobs from the API with its own token ([[Architecture#2. Components]], AD-13). It cannot reach the VM's database. These endpoints replace the draft's `O39`–`O41`, which assumed the API called an AI server. **Proposed** until the job-queue question in Architecture §8 is decided.

| Op | Method and path | Roles | Request | Response | Errors | Req |
|---|---|---|---|---|---|---|
| `O95` | `POST /worker/jobs/claim` | worker | `{ kinds: [SCORE_V2, TRANSCRIBE, SENTIMENT_BATCH, LEARNING_LABELS, LEARNING_PROPOSAL] }` | `200 { job_id, kind, input, lease_until }` or `204` when none. `input` is pseudonymised: IDs and features, never names or phone numbers | — | R24-BR1, R16-BR1 |
| `O98` | `GET /worker/jobs/{id}/audio` | worker | — | `200 audio/aac` for a `TRANSCRIBE` job only | `404` | R20-BR6 |
| `O96` | `POST /worker/jobs/{id}/result` | worker | `{ output, model_name, model_version }` | `204`; the API writes the score, transcript, signals or proposal with `source = AI` | `409` lease lost | R24-BR2 |
| `O97` | `POST /worker/jobs/{id}/failure` | worker | `{ error }` | `204`; retried up to the job's limit (three for transcription), then the rule fallback applies | — | R20-BR6, R24-BR1 |

Score v1 never goes through the worker: it runs inside the API, so scoring never waits on a laptop ([[R02 Risk Scoring and Ranked Queue|R2]]-BR8).

## 4. Sync endpoints

The protocol is owned by [[Offline Sync Spec]]; this section fixes the wire format. All three endpoints need an agent device token.

### `O30` `POST /sync/push`

```json
{
  "rows": [
    {
      "client_uuid": "0d6f…",
      "action_type": "PROMISE",
      "case_id": "…",
      "device_time": "2026-12-07T08:41:10Z",
      "gps_time": "2026-12-07T08:41:07Z",
      "uptime_ms": 81234567,
      "payload": { "amount": 500000, "due_date": "2026-12-15", "borrower_words": "…" }
    }
  ]
}
```

- **Batch:** at most 50 rows, in capture order; more returns `413` ([[R07 Offline Capability|R7]]-BR5).
- **Response:** always `200` when the request itself is valid, with one result per row in the same order: `{ "results": [{ "client_uuid", "result", "entity_id"?, "reason"?, "rule_ids"? }] }`. `result` is `APPLIED`, `DUPLICATE`, `FLAGGED_VIOLATION`, `REJECTED_REASSIGNED` or `REJECTED_INVALID` (R7-BR5).
- **Never all-or-nothing:** each row is applied in its own transaction, as [[Offline Sync Spec#Server side of a push]] describes. A `5xx` means nothing after the failing row is known to be applied; the phone resends the same rows and gets `DUPLICATE` for those already applied.
- **Revoked device:** `401 DEVICE_REVOKED`, nothing applied (R7-BR4).

**Payload per action type** (fields from [[Data Model and Data Dictionary#3. Data dictionary]]; row-level `device_time`, `gps_time`, `uptime_ms` are not repeated):

| `action_type` | `payload` | Creates | Server adds | Req |
|---|---|---|---|---|
| `VISIT_CHECKIN` | `lat?`, `lng?`, `accuracy_m?`, `fix_source`, `mocked` | `E12` Visit | `accuracy_band`, `distance_m`, `flags`, `received_at`, Guard re-check | R6-BR1 – BR6 |
| `OUTCOME` | `contact_attempt_id` or `visit_id`, `who_reached`, `result?`, `callback_at?`, `note?` | `E33` | — | R5-BR7 |
| `PROMISE` | `amount`, `due_date`, `borrower_words?` | `E14` | `deadline_at`; case → `PTP` if still allowed | R11-BR1, R21-BR11 |
| `DISPUTE` | `type`, `note?` | `E19` | owner, `due_at`; case → `DISPUTED` | R11-BR7, BR8 |
| `CASH` | `amount`, `collected_at`, `lat?`, `lng?`, `accuracy_m?` | `E16` (`PROVISIONAL`), `E18` provisional receipt | `deposit_due_at`; cash-limit check (`FLAGGED_VIOLATION` if over) | R9-BR3, BR5 |
| `NOTE_TEXT` | `language`, `text`, `captured_at` | `E13` (`TEXT`) | — | R20-BR8 |
| `NOTE_VOICE` | `language`, `consent_given` (must be `true`), `audio_sha256`, `audio_bytes`, `duration_s`, `captured_at` | `E13` (`VOICE`, `CAPTURED`) | waits for `O31` | R20-BR3, BR4 |
| `MFI_MEETING` | `meeting_date`, `attended` | `E35` | — | R15-BR6 |
| `CALL_REMINDER` | `due_at` | `E34` (`CALL_REMINDER`) | — | R7-BR1 |

A row whose payload fails its schema gets `REJECTED_INVALID` with `reason` and stays under **Failed** on M12 (R7-BR5).

### `O28` `GET /sync/pull`

- **Request:** `?last_pulled_at=<server timestamp>&schema_version=<int>`. Empty `last_pulled_at` = first sync. These are the WatermelonDB `lastPulledAt` and `schemaVersion` of [[Offline Sync Spec#3. Pull and push]], written in this note's `snake_case`.
- **Response `200`:**

```json
{
  "changes": {
    "cases":         { "created": [], "updated": [], "deleted": ["…"] },
    "borrowers":     { "created": [], "updated": [], "deleted": [] },
    "visits":        { "created": [], "updated": [], "deleted": [] }
  },
  "read_only_case_ids": ["…"],
  "timestamp": "2026-12-07T09:30:00Z"
}
```

- **Tables:** `cases`, `borrowers` (masked for the agent role, no phone), `loan_accounts`, `scores`, `allocations` (own), `contact_attempts`, `visits`, `contact_outcomes`, `notes`, `transcript_versions`, `promises`, `disputes`, `payments`, `receipts`, `payment_links`, `mfi_meetings`, `agent_tasks`, `portfolio_rules`, `message_templates`, `agent_profile` (own ID card and letter). Scope is the agent's `ACTIVE` allocations, each case with its full timeline ([[Offline Sync Spec#1. Cached data]]).
- **Deletes:** a case leaving scope arrives in `deleted`, unless the phone still has unresolved outbox rows for it; then it is in `read_only_case_ids` until they resolve ([[R04 Allocation|R4]]-BR13, R7-BR3).
- **`timestamp`** is the next `last_pulled_at`.
- **Errors:** `410 CURSOR_EXPIRED` when the cursor is older than 30 days or `schema_version` differs; the app pushes its outbox, then pulls with an empty cursor (R7-BR7). `401 DEVICE_REVOKED`.
- **Push first:** the app always pushes before it pulls ([[Offline Sync Spec#3. Pull and push]]).

### `O31` `PUT /notes/{id}/audio`

- **Request:** `Content-Type: audio/aac`; header `X-Content-SHA256: <hex>`; body the file.
- **Order:** the note's `NOTE_VOICE` row must already be applied; otherwise `404`, and the phone retries after its next push (R7-BR8).
- **Response:** `200 { audio_sha256, uploaded_at }`. The phone deletes the file only when the returned hash matches ([[R20 Borrower Note Capture|R20]]-BR5). Uploading the same hash again returns the same `200` and stores nothing new (UNIQUE on `audio_sha256`).
- **Errors:** `400` hash mismatch; `413 TOO_LARGE` over 2 MB (R20-BR3).

## 5. Webhooks

Incoming calls from providers. Each is public, has no bearer token, and is checked **before** its body is parsed ([[Non-Functional Requirements#2. Security and privacy]] NFR-S8). Provider details, setup and secrets: [[Integration Specs#2. Services]].

| Op | Path | Provider | Check | Dedupe key | Answer | Req |
|---|---|---|---|---|---|---|
| `O33` | `POST /webhooks/razorpay` | Razorpay | `X-Razorpay-Signature` = HMAC-SHA256 of the **raw body** with the webhook secret | `x-razorpay-event-id`; plus UNIQUE `gateway_payment_id` across webhook and poller | `2xx` within 5 s, including duplicates and unmatched events; `400 BAD_SIGNATURE` | R10-BR2, BR3 |
| `O99` | `POST /webhooks/sms` | SMS Gateway for Android | `X-Signature` = hex HMAC-SHA256 of the raw body followed by `X-Timestamp`, keyed with the webhook secret | `messageId` + event. Also takes `sms:received`: `STOP` → opt-out, any other text → `message.received` | `2xx` within 30 s; `400 BAD_SIGNATURE` | [[Integration - SMS]] §6, §9 |
| `O100` | `POST /webhooks/brevo` | Brevo | Bearer token configured in Brevo's webhook `auth` object; Brevo signs nothing | `message-id` + `event` | `2xx`; `400 BAD_SIGNATURE` on a wrong token | [[Integration - Email]] §9 |
| `O101` | `POST /webhooks/whatsapp` | Meta Cloud API | `X-Hub-Signature-256: sha256=<hex>` = HMAC-SHA256 of the **raw body** keyed with the app secret (HMAC reading to be confirmed by a real call under Build Plan `T-07`) | WAMID + `status`; incoming `messages[]` by message `id` (`STOP` → opt-out, other text → `message.received`) | `200`; `400 BAD_SIGNATURE` | [[Integration - WhatsApp]] §6 |
| `O103` | `GET /webhooks/whatsapp` | Meta Cloud API | Verification handshake: `hub.mode = subscribe` and `hub.verify_token` equal to our token | — | `200` with the `hub.challenge` value as the body; `403` otherwise | [[Integration - WhatsApp]] |

**Processing** (one transaction per event, [[Event Catalogue#3. Failure handling]]):

1. Verify the signature or token on the raw bytes. Fail → `400`, nothing stored. The bad attempt is logged without its body.
2. Insert `(provider, dedupe_key)` into `E17 InboundWebhookEvent` (UNIQUE). Conflict → duplicate: answer `2xx`, change nothing.
3. Match the event to our row (`gateway_link_id`, `provider_message_id`). No match yet → `state = UNMATCHED`, answer `2xx`; the poller matches Razorpay events later (R10-BR2).
4. Apply the effect: for Razorpay, the same-transaction payment confirmation of [[State Machines#2. Payment]] (`P6`); for channels, the status change of [[State Machines#Nudge (E11, kind NUDGE)]], moving forward only.
5. Commit, then publish the after-commit events.

**Replays and order:**
- **Same event again:** step 2 makes it a no-op. Razorpay delivers at least once and may reorder; status only moves forward, and `paid` is final (R10-BR3).
- **Old events after a secret rotation:** Razorpay retries older events with the old secret ([[Integration - Payments]] §6). **Proposed:** during a rotation the endpoint accepts the current and the previous secret.
- **Webhook down:** Razorpay retries for 24 h, then disables the webhook; the 5-minute poller posts the same payment with `source = POLL`, deduped by `gateway_payment_id` (R10-BR4).
- **SMS timestamp age:** the vendor example does not check it, and neither do we; dedupe absorbs replays ([[Integration - SMS]] §9).
- **Local development and VM failure:** saved payloads are replayed against the endpoint, signed with a development secret; no tunnel is used ([[Integration - Hosting]] §7).
- **Mock gateway:** sends the same signed payload through `O33`, labelled simulated ([[Integration - Payments]] §7).

## 6. OpenAPI file

- **Where:** **proposed:** FastAPI generates the OpenAPI document from the code. It is exported to `openapi.json` at the root of the API package and committed beside the code, outside `docs/` (the repository layout is not decided yet, §7 Q12). It is not copied into the vault ([[Conventions]] §1).
- **Which wins:** this note is the agreed contract until the code exists. Once it does, the generated file is the exact contract, and a change to an endpoint's shape changes this note in the same pull request.
- **What the file must carry from this note:** the error body of §2 as a shared schema; the role list of each operation in its description; the operation ID (`O7` …) as `operationId`, so tests, [[Traceability Matrix]] and [[Permissions Matrix]] use one name.
- **Tests:** [[R17 Role Permissions|R17]]-AC1 generates one test per cell of [[Permissions Matrix#2. Action matrix]]; the operation IDs above are the rows ([[Test Plan]]).

## 7. Open questions

- [x] **Q1 Wire choices:** the error body (§2), keyset pagination, no path version, JWT access tokens, `snake_case` names and permission-named-by-operation are proposed here; no note decides them. Owner to confirm and record in [[Decision Log]].
  - **Decided 2026-12-07:** accepted; recorded in [[Decision Log]] 2026-12-07.
- [x] **Q2 OTP delivery:** [[R17 Role Permissions|R17]]-BR6 requires an OTP at device registration but no note says how it is sent. Proposed: through the SMS adapter to the agent's `E4.phone`; in the demo, team phones are on the allow-list, and otherwise the OTP shows in the demo inbox. Owner to decide in R17.
  - **Decided 2026-12-07:** by SMS through the SMS adapter; team phones on the allow-list, otherwise the OTP shows in the demo inbox. Recorded in [[R17 Role Permissions|R17]]-BR6.
- [x] **Q3 Login lockout:** the draft's `423 locked` has no locked rule behind it. Not built unless the owner adds a rule to R17.
  - **Decided 2026-12-07:** not built; no rule asks for it.
- [x] **Q4 Worker endpoints (§3.13):** depend on the job-queue question in [[Architecture#8. Open questions]].
  - **Decided 2026-12-07:** the job-queue question is settled ([[Architecture]] AD-13); §3.13 stands.
- [x] **Q5 Provisional receipt number offline:** a cash receipt is shown on the phone at once, offline ([[R09 Payment Collection and Receipt|R9]]-BR5), and must carry a receipt number (R09-BR4). The number format proposed in [[Data Model and Data Dictionary#6. Open questions]] Q9 uses a per-lender sequence the phone cannot know offline. Proposed: the provisional receipt shows a number derived from the `client_uuid`; the server keeps it as the provisional receipt's number; the FINAL receipt gets a sequence number. Owner to decide in R9.
  - **Decided 2026-12-07:** accepted; recorded in [[R09 Payment Collection and Receipt|R9]]-BR4.
- [x] **Q6 Transcript correction path:** [[Event Catalogue]] names Sync as the producer of `note.corrected`, but [[Offline Sync Spec#Actions that can be queued]] has no correction action and R07-BR1 does not list it. This note makes it online (`O59`). One of the three must change.
  - **Decided 2026-12-07:** online only (`O59`); [[Event Catalogue]] now names the API as the producer.
- [x] **Q7 Branch pin-code CSV:** R04-BR2 says L1 loads the list from a CSV, without its columns. Proposed: one CSV per branch, single column `pincode`, replacing the branch's list (`O65`).
  - **Decided 2026-12-07:** one column `pincode`, replacing the branch's list.
- [x] **Q8 Receipt link:** `O68` relies on the `public_token` field that [[Data Model and Data Dictionary]] proposes for `E18`. Confirm with that note.
  - **Decided 2026-12-07:** confirmed: `E18.public_token` ([[Data Model and Data Dictionary]]).
- [x] **Q9 Inbound replies and opt-outs:** see [[Integration Specs#4. Open questions]] Q4. Without an inbound-message event, the `STOP` opt-out (R08-BR6) and reply sentiment (R19-BR1) have no source for SMS and WhatsApp, and `O99`/`O101` carry status only.
  - **Decided 2026-12-07:** SMS `sms:received` and WhatsApp `messages[]` feed `STOP` opt-outs and `message.received`; email opt-out through our own signed link `O102` plus Brevo `unsubscribed` ([[Integration Specs#4. Open questions]] Q4, Q7).
- [x] **Q10 WhatsApp webhook check:** [[Integration - WhatsApp]] gives the status payload but not how Meta signs or verifies the webhook. Research gap, recorded in [[Integration Specs#4. Open questions]] Q5. The switch is off by default (R08-BR1), so this blocks only turning WhatsApp on.
  - **Decided 2026-12-07:** `O103` handshake and `X-Hub-Signature-256` on `O101`; the HMAC reading is confirmed by a real call under Build Plan `T-07`.
- [x] **Q11 Call end:** `O55` is a proposed shape for the mock. A production provider reports call end by its own callback ([[Integration - Telephony]] §6), which would become another webhook.
  - **Decided 2026-12-07:** `O55` is the mock's shape only; a production provider's callback would be a new webhook.
- [x] **Q12 OpenAPI location:** the repository layout for application code is not decided; §6 proposes the API package root.
  - **Decided 2026-12-07:** moved to [[Build Plan]] §3 as `T-13` (repository layout).
- [x] **Q13 Traceability:** add the new operations to [[Traceability Matrix]]. Gaps `G2` (`O60`), `G6` (`O83`, `O84`), `G11` (`O76`, `O77`) and `G13` (`O92`) now have operations; `G1` (`O65`) and `G7` (`O91`) gain one.
  - **Decided 2026-12-07:** moved to the [[Traceability Matrix]] pass, which locks last.

Vault-wide questions go in [[Open Questions]].
