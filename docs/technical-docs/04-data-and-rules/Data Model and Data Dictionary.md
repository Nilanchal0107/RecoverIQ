---
type: technical-doc
doc: 6
status: locked
owner: AI
updated: 2026-12-17
tags: [technical]
---

# Data Model and Data Dictionary

> **Status: locked (written by AI on 2026-12-06 from the locked requirement notes; §6 settled 2026-12-07). Locked by the owner on 2026-12-07 ([[Decision Log]]).** Rules: [[Conventions]]. Every field cites the locked rule that needs it. The choices listed in §6 were decided by the owner on 2026-12-07; any remaining **proposed** marker was accepted at lock. Where this note and a locked note disagree, the locked note wins.

**What it settles:** Every entity and field, with type, meaning and who may see it.

**Written from:** requirement notes §2 and §3 · [[Compliance Rules Register]] (fields named under "Exact values to configure")

**Draft it replaces:** [[04 API & Data Brief]] (frozen). Entity IDs `E1`–`E28` are kept so [[Traceability Matrix]] still lines up; new entities start at `E29`. Changes from the draft:

| Gap | Draft | Now | Rule |
|---|---|---|---|
| `G17` | `E8`: one `OPEN` case per `E7` | One case per account for life (`UNIQUE(loan_account_id)`) | [[R21 Shared Case Record\|R21]]-BR6 |
| `G18` | `E2`/`E3`: portfolio in the org tree | Portfolio hangs off the loan; the tree is Lender → Region → Branch | [[R22 Mobile-First Auditable Scalable\|R22]]-BR2 |
| `G19` | `E4`: an `ADMIN` role | `SETUP`: one-time account per lender, then disabled | [[R17 Role Permissions\|R17]]-BR5 |
| `G20` | `E10`: an `OPTIMISER` method | Out of v1: `GREEDY` or `MANUAL` only | [[R04 Allocation\|R4]]-BR7 |
| — | `E8.channel` | Renamed `track` (`UNROUTED`, `DIGITAL`, `FIELD`) | [[R03 Channel Decision\|R3]] §4 |
| — | `E21 ComplianceRule` | `PortfolioRule`: also holds the track threshold | R03-BR2 |
| — | `E17 ProcessedWebhookEvent` | `InboundWebhookEvent`: one dedupe table for every provider | [[Event Catalogue#3. Failure handling]] |

**Related:** [[State Machines]] (state fields) · [[Business Rules Catalogue]] (values) · [[Permissions Matrix]] (who sees what) · [[Offline Sync Spec]] (what the phone holds)

## 1. Conventions

| Topic | Convention | Source |
|---|---|---|
| **IDs** | `uuid`. Rows created on the phone (visit, outcome, promise, dispute, cash payment, note, meeting, reminder) use the client UUID, which is also the idempotency key | [[R07 Offline Capability\|R7]]-BR5 |
| **Tenancy** | Every tenant row carries `lender_id`; every query filters on it; no row is ever matched across lenders | R22-BR3, [[R01 Case Intake\|R1]]-BR2 |
| **Timestamps** | `timestamptz`, stored UTC. Business dates (due dates, as-of dates, the contact window, the deadline at 23:59) are in **India time** (`Asia/Kolkata`) | R1-BR4, [[R11 Promise-to-Pay and Escalation\|R11]]-BR2 |
| **Phone times** | Phone-captured rows carry `device_time`, `gps_time` (if a fix), `uptime_ms` and server `received_at` | R07-BR5, [[R06 Visit and Location Tracking\|R6]]-BR1 |
| **Simulated time** | Demo mode only. Business rules read "now" from it when set; the audit stores both times | [[R15 Audit and Compliance\|R15]]-BR2, [[R23 Prototype and Pilot-to-Scale\|R23]]-AC3 |
| **Money** | `bigint` **paise** everywhere (the type `money` below). Exact; matches Razorpay's integer paise ([[Integration - Payments]] §6). Shown as ₹ with two decimals | §6 Q1 |
| **Personal data** | Borrower phone, email, address and loan account number: AES-256-GCM in the application. Each value is `bytea` with a `_key_id`; phone and loan account number also get an HMAC-SHA-256 `_bidx` with a separate key. Names stay plain. **Format:** a stored value is the 12-byte nonce, the ciphertext and the 16-byte tag; the associated data is `recoveriq:<lender_id>:<column>`, so a value copied to another column or lender does not decrypt. A blind index is the HMAC of `<lender_id>:<kind>:<normalised value>`, so the same phone gets a different index in each lender ([[Decision Log]] 2026-12-09) | [[R16 Security and Privacy\|R16]]-BR3 |
| **Versioning** | `E8.version` (`int`) is checked on every manager write; `409` if stale. System transitions bump it | R21-BR9, BR10 |
| **Config versions** | Rule and settings rows are never updated in place: a change inserts the next `version` and flips `active`. Each row stores who made it; each change is an audit event | R03-BR2, [[R18 Default Classification\|R18]]-BR4, [[R13 Agent Leaderboard\|R13]]-BR1 |
| **Soft delete** | No business row is deleted by users. Two kinds of deletion exist: **retention erasure**, which tombstones values (§5); and a **sync tombstone** `deleted_at` on tables the phone pulls | R16-BR2, §6 Q2 |
| **Sync change detection** | Every table the phone pulls has `updated_at`, set by trigger, plus `deleted_at`; the pull returns rows with `updated_at > cursor` | [[Offline Sync Spec#7. Open questions]], §6 Q2 |
| **Synthetic flag** | `is_synthetic` on lender, borrower, loan account, case and import batch | R01-BR9 |
| **Enums** | Stored as `text` with a `CHECK`, upper snake case | — |

**Visibility codes** (the **Seen by** column):
- `scope`: every role whose data scope covers the row ([[R17 Role Permissions|R17]]-BR3). Personal fields are masked per [[Permissions Matrix#3. Field masking]].
- `mgr`: L2, L1 and EXEC in scope, not the agent.
- `own+mgr`: the agent the row belongs to, plus managers in scope.
- `L1`, `L2`: that role only.
- `sys`: server only, never returned by the API.

## 2. Entity relationship diagram

```mermaid
erDiagram
  LENDER ||--o{ LENDER_SETTING : "E40 versioned"
  LENDER ||--o{ PORTFOLIO : E2
  LENDER ||--o{ ORG_UNIT : "E3 region, branch"
  ORG_UNIT ||--o{ ORG_UNIT : "region has branches"
  ORG_UNIT ||--o{ BRANCH_PINCODE : "E30 owns"
  PINCODE ||--o{ BRANCH_PINCODE : "E31 reference"
  LENDER ||--o{ AGENCY : E36
  LENDER ||--o{ USER : E4
  USER ||--o| AGENT_PROFILE : E5
  AGENCY ||--o{ AGENT_PROFILE : employs
  USER ||--o{ DEVICE : E32
  USER ||--o{ WEB_SESSION : E43
  PORTFOLIO ||--o{ PORTFOLIO_RULE : "E21 versioned"
  PORTFOLIO ||--o{ DEFAULT_RULE : "E24 versioned"
  PORTFOLIO ||--o{ MODEL_VERSION : "E25"
  LENDER ||--o{ IMPORT_BATCH : E29
  LENDER ||--o{ BORROWER : E6
  BORROWER ||--o{ LOAN_ACCOUNT : E7
  PORTFOLIO ||--o{ LOAN_ACCOUNT : "product"
  LOAN_ACCOUNT ||--|| CASE : "E8 one for life"
  CASE ||--o{ SCORE : E9
  SCORE ||--o| OUTCOME_LABEL : E39
  CASE ||--o{ ALLOCATION : E10
  USER ||--o{ ALLOCATION : agent
  CASE ||--o{ CONTACT_ATTEMPT : "E11 nudge, call"
  CONTACT_ATTEMPT ||--o| RECORDING : E27
  CASE ||--o{ VISIT : E12
  CASE ||--o{ CONTACT_OUTCOME : E33
  CASE ||--o{ NOTE : E13
  NOTE ||--o{ TRANSCRIPT_VERSION : E38
  CASE ||--o{ PROMISE : E14
  CASE ||--o{ AGENT_TASK : E34
  CASE ||--o{ PAYMENT_LINK : E15
  CASE ||--o{ PAYMENT : E16
  PAYMENT_LINK ||--o{ PAYMENT : pays
  PAYMENT ||--o{ RECEIPT : E18
  CASE ||--o{ DISPUTE : E19
  CASE ||--o{ ESCALATION : E20
  CASE ||--o{ MFI_MEETING : E35
  BORROWER ||--o{ INBOUND_MESSAGE : E41
  BORROWER ||--o{ SENTIMENT_SIGNAL : E37
  LENDER ||--o{ AUDIT_EVENT : "E22 one chain"
  DEVICE ||--o{ SYNC_CHANGE : E23
  LENDER ||--o{ MESSAGE_TEMPLATE : E28
```

Not drawn: `E17 InboundWebhookEvent` and `E26 SentimentAggregate` stand alone. `E42 EventOutbox` is defined in [[Event Catalogue#1. Conventions]]. The job queue is in [[Architecture#8. Open questions]].

## 3. Data dictionary

Columns: **Req** ✓ = not null. **PD** = personal data ([[R16 Security and Privacy|R16]]-BR1). Every tenant table also has `id`, `lender_id`, `created_at` and `updated_at`, which are not repeated.

### Organisation and configuration

#### E1 Lender

| Field | Type | Req | Validation | Meaning | PD | Seen by |
|---|---|---|---|---|---|---|
| `name` | text | ✓ | | Lender name | | scope |
| `type` | enum | ✓ | `BANK`, `NBFC`, `COOP` | Decides which rule variants apply (for example the cash limit, [[Compliance Rules Register#CR-19 Statutory cash-receipt limit\|CR-19]]) | | scope |
| `gro_name`, `gro_phone`, `gro_email`, `gro_address` | text | ✓ | | Grievance Redressal Officer, printed in every template footer and receipt | | scope |
| `default_language` | text | ✓ | `en`, `hi`, `mr` | Used when a row has no `preferred_language` | | scope |
| `demo_mode` | bool | ✓ | default `false` | Enables seeding, simulated time, demo inbox, "Run now" | | scope |
| `simulated_offset` | interval | | only when `demo_mode` | Simulated now = real now + offset, one offset per lender, so time keeps moving (§6 Q3) | | scope |
| `is_synthetic` | bool | ✓ | | Synthetic tenant | | scope |

[[Compliance Rules Register#CR-07 Grievance mechanism|CR-07]], [[R17 Role Permissions|R17]]-BR2, [[R23 Prototype and Pilot-to-Scale|R23]]-AC3.

#### E40 LenderSetting (new)

Versioned per-lender settings. One `active` row per key.

| Field | Type | Req | Validation | Meaning | Seen by |
|---|---|---|---|---|---|
| `key` | enum | ✓ | see list | Which setting | mgr |
| `version` | int | ✓ | UNIQUE with `lender_id`, `key` | | mgr |
| `value` | jsonb | ✓ | schema per key | | mgr |
| `active` | bool | ✓ | one true per key | | mgr |
| `created_by` | uuid → E4 | ✓ | | | mgr |

**Keys** (values in [[Business Rules Catalogue#6. Configurable values]]):
- `channel_switches`: SMS, email, WhatsApp ([[R08 Digital Nudges|R8]]-BR1).
- `unit_costs`: [[R12 Dashboards|R12]]-BR1.
- `dispute_owners`: per type, [[R11 Promise-to-Pay and Escalation|R11]]-BR8.
- `role_ranks`: R17-BR1.
- `fair_score_weights`: [[R13 Agent Leaderboard|R13]]-BR1.
- `far_visit_km`: [[R06 Visit and Location Tracking|R6]]-BR5.
- `cash_limit`: CR-19.
- `retention_overrides`: longer periods only, [[R16 Security and Privacy|R16]]-BR2. The value is `recording_months`, `voice_note_months` and `borrower_months`, in whole months.

#### E2 Portfolio

| Field | Type | Req | Validation | Meaning | Seen by |
|---|---|---|---|---|---|
| `code` | text | ✓ | UNIQUE with `lender_id` | Matches the import column `portfolio_code` | scope |
| `name` | text | ✓ | | | scope |
| `product` | enum | ✓ | `PL`, `TW`, `MFI`, `CC`, `OTHER` | `MFI` turns on the meeting gate ([[R15 Audit and Compliance\|R15]]-BR6) | scope |

Portfolio is not a tree level. Rules attach to it (R22-BR2).

#### E3 OrgUnit

| Field | Type | Req | Validation | Meaning | Seen by |
|---|---|---|---|---|---|
| `kind` | enum | ✓ | `REGION`, `BRANCH` | | scope |
| `parent_id` | uuid → E3 | branch ✓ | A branch's parent is a region; a region has none | Lender → Region → Branch | scope |
| `name` | text | ✓ | | | scope |
| `state`, `city` | text | | | Display | scope |

R17-BR3, R22-BR2.

#### E30 BranchPincode (new)

| Field | Type | Req | Validation | Meaning | Seen by |
|---|---|---|---|---|---|
| `branch_id` | uuid → E3 | ✓ | kind `BRANCH` | Owning branch | scope |
| `pincode` | char(6) → E31 | ✓ | UNIQUE with `lender_id` | One branch per pin code | scope |

Loaded from a CSV by the L1 manager. A case whose pin code is in no row goes to "Unmapped pin code" ([[R04 Allocation|R4]]-BR2; gap `G1`).

#### E31 Pincode (new, shared reference, no `lender_id`)

| Field | Type | Req | Validation | Meaning |
|---|---|---|---|---|
| `pincode` | char(6) PK | ✓ | 6 digits | |
| `district`, `state` | text | ✓ | | From the directory |
| `centroid` | geography(Point, 4326) | | | Mean of the directory's office coordinates for the pin code, ignoring rows without them (§6 Q4; checked when the directory is loaded, Build Plan `T-03`). Null if none |

Source: the data.gov.in pin-code directory (GODL) ([[Integration - Maps and Distance]], [[Integration - Seed Data]]).

#### E21 PortfolioRule (was ComplianceRule)

| Field | Type | Req | Validation | Meaning | Seen by |
|---|---|---|---|---|---|
| `portfolio_id` | uuid → E2 | ✓ | | | scope |
| `kind` | enum | ✓ | `CONTACT_WINDOW`, `CONTACT_CAPS`, `MFI_MEETING_GATE`, `TRACK_THRESHOLD` | | scope |
| `version` | int | ✓ | UNIQUE with `portfolio_id`, `kind` | | scope |
| `params` | jsonb | ✓ | schema per kind; values in [[Business Rules Catalogue#6. Configurable values]] | For example `{start: "08:00", end: "19:00"}` | scope |
| `rule_ids` | text[] | ✓ | `CR-xx` | Register rules this row carries; shown in a block | scope |
| `active` | bool | ✓ | one true per `portfolio_id`, `kind` | | scope |
| `created_by` | uuid → E4 | ✓ | | | mgr |

The phone pulls the active rows for its agent's portfolios ([[R07 Offline Capability|R7]]-BR10). Rules: [[R15 Audit and Compliance|R15]]-BR5, BR6; [[R03 Channel Decision|R3]]-BR2.

#### E24 DefaultRule

| Field | Type | Req | Validation | Meaning | Seen by |
|---|---|---|---|---|---|
| `portfolio_id` | uuid → E2 | ✓ | | | scope |
| `version` | int | ✓ | UNIQUE with `portfolio_id` | | scope |
| `params` | jsonb | ✓ | `missed_emis_gte`, `dpd_gt`, `overdue_amount_gte`, each `{on, value}` within its bounds, else `422` | Conditions ORed | scope |
| `preview` | jsonb | ✓ | | Counts set / cleared / moved to `FIELD`, shown before confirm | L1 |
| `active` | bool | ✓ | one per portfolio | | scope |
| `created_by` | uuid → E4 | ✓ | L1 | | mgr |

[[R18 Default Classification|R18]]-BR4.

#### E28 MessageTemplate

| Field | Type | Req | Validation | Meaning | Seen by |
|---|---|---|---|---|---|
| `key` | enum | ✓ | `OVERDUE_NOTICE`, `REMINDER`, `PTP_DUE`, `PAYMENT_RECEIVED`, `CASH_RECEIVED`, `AGENT_ASSIGNED` | | mgr |
| `channel` | enum | ✓ | `SMS`, `EMAIL`, `WHATSAPP` | | mgr |
| `language` | text | ✓ | `en`, `hi`, `mr` | | mgr |
| `body` | text | ✓ | Typed variables only; must contain the GRO footer; loan number only as last 4 | | mgr |
| `version`, `active` | int, bool | ✓ | UNIQUE (`lender_id`, `key`, `channel`, `language`, `version`) | | mgr |
| `wa_category` | enum | WhatsApp ✓ | `UTILITY` | Meta category | mgr |
| `dlt_template_id`, `dlt_header`, `dlt_category` | text | SMS ✓ | category `-S` or `-T`, never `-P` | DLT registration fields | mgr |

[[R08 Digital Nudges|R8]]-BR5, [[Compliance Rules Register#CR-11 SMS template registration|CR-11]], [[Compliance Rules Register#CR-12 WhatsApp debt-collection ban|CR-12]].

### People and access

#### E4 User

| Field | Type | Req | Validation | Meaning | PD | Seen by |
|---|---|---|---|---|---|---|
| `lender_id` | uuid | ✓ except `SETUP` | | | | |
| `role` | enum | ✓ | `AGENT`, `L2`, `L1`, `EXEC`, `SETUP` | Rank comes from `role_ranks` (E40) | | scope |
| `org_unit_id` | uuid → E3 | AGENT, L2, L1 ✓ | AGENT and L2 → branch; L1 → region; EXEC → none | Data scope | | scope |
| `name` | text | ✓ | | | ✓ | scope |
| `email` | text | web ✓ | UNIQUE | Web login | ✓ | mgr |
| `phone` | text | AGENT ✓ | E.164 | OTP at device registration; stored plain (R16-BR3 encrypts borrower fields only, §6 Q8) | ✓ | mgr |
| `password_hash` | text | web ✓ | | | | sys |
| `state` | enum | ✓ | `ACTIVE`, `DEACTIVATED` | | | scope |
| `created_by` | uuid → E4 | ✓ | Rank below the creator's | | | mgr |

R17-BR1, BR3, BR5, BR6. `SETUP` creates the lender's first `EXEC`, then is set `DEACTIVATED` (R17-BR5).

#### E5 AgentProfile

| Field | Type | Req | Validation | Meaning | PD | Seen by |
|---|---|---|---|---|---|---|
| `user_id` | uuid PK → E4 | ✓ | role `AGENT` | | | scope |
| `agency_id` | uuid → E36 | | | Employing agency | | mgr |
| `iibf_cert_no` | text | | | IIBF DRA certificate | | own+mgr |
| `iibf_valid_until` | date | | | | | own+mgr |
| `engaged_before_effective_date` | bool | ✓ | | Engaged before 2027-01-01, for the grace period | | mgr |
| `capacity` | int | ✓ | ≥ 0; default 25 | Most open field cases | | own+mgr |
| `home_pincode` | char(6) → E31 | ✓ | | Distance origin | | own+mgr |
| `skills` | text[] | ✓ | asset tags | Buckets this agent works | | mgr |
| `id_card_no` | text | ✓ | | Shown on M14 | | own+mgr |
| `auth_letter_ref` | text | ✓ | file reference | Authorisation letter, shown on M14 | | own+mgr |
| `authorised_from`, `authorised_until` | date | ✓ | from ≤ until | Validity of the authorisation letter, shown on M14 | | own+mgr |
| `photo_ref` | text | ✓ | file reference, stored like audio ([[Architecture]]) | ID card photo, shown on M14 | ✓ | own+mgr |

R04-BR3 – BR5; [[Compliance Rules Register#CR-04 Certified agents only|CR-04]]; [[Compliance Rules Register#CR-17 Agent ID, authorisation and customer confidentiality|CR-17]]; R05-BR4 (gap `G4`).

#### E32 Device (new)

| Field | Type | Req | Validation | Meaning | Seen by |
|---|---|---|---|---|---|
| `user_id` | uuid → E4 | ✓ | one `REGISTERED` per agent | | mgr |
| `device_uid` | text | ✓ | | Generated by the app at registration | mgr |
| `state` | enum | ✓ | `REGISTERED`, `REVOKED` | | mgr |
| `registered_at`, `revoked_at` | timestamptz | | | | mgr |
| `revoke_reason` | enum | | `LOST`, `NEW_DEVICE`, `DEACTIVATED` | | mgr |
| `last_contact_at` | timestamptz | | | | mgr |
| `unsent_rows_at_last_contact` | int | | | Drives the L2 warning on revoke | mgr |
| `refresh_token_hash`, `refresh_expires_at` | text, timestamptz | | 30 days | | sys |

R17-BR6, R07-BR4, R07-BR6 (gap `G6`). The device PIN is checked on the phone only, so unlock works offline; the server stores no PIN.

#### E43 WebSession (new)

| Field | Type | Req | Validation | Meaning | Seen by |
|---|---|---|---|---|---|
| `id` | uuid PK | ✓ | | The access token names it (`sid`) | sys |
| `user_id` | uuid → E4 | ✓ | a web role or `SETUP` | | sys |
| `refresh_token_hash` | text | ✓ | UNIQUE; SHA-256 of the token | The token itself is not kept | sys |
| `created_at`, `expires_at` | timestamptz | ✓ | `expires_at` = sign-in + 12 h; a refresh does not make it longer | | sys |
| `revoked_at`, `revoke_reason` | timestamptz, enum | | `LOGOUT`, `DEACTIVATED`; both set or both empty | | sys |

R17-BR6 ([[Decision Log]] 2026-12-09). One row for each web sign-in. A refresh (`O45`) gives a new refresh token and the old token stops working. Logout (`O46`) and deactivation (`O82`, `O89`) revoke the session, and its access token stops working at once.

#### E36 Agency (new)

| Field | Type | Req | Validation | Meaning | Seen by |
|---|---|---|---|---|---|
| `name` | text | ✓ | | | mgr |
| `type` | enum | ✓ | `CORPORATE`, `INDIVIDUAL` | | mgr |
| `correspondence_address` | text | ✓ | | | mgr |
| `engagement_start`, `engagement_end` | date | start ✓ | | Engagement period | mgr |
| `purpose` | text | ✓ | | | mgr |
| `changed_at` | timestamptz | ✓ | | Last change; the reminder fires when it is 7 days old | mgr |

[[Compliance Rules Register#CR-13 Published recovery agency list|CR-13]], R15-BR10 (gap `G12`).

### Borrower, account and case

#### E29 ImportBatch (new)

| Field | Type | Req | Validation | Meaning | Seen by |
|---|---|---|---|---|---|
| `uploaded_by` | uuid → E4 | ✓ | L2 or L1 | | mgr |
| `source` | enum | ✓ | `FILE`, `SEED` | Seed writes through the same path | mgr |
| `file_name`, `file_sha256`, `format` | text | ✓ | `CSV`, `JSON`; ≤ 10 MB, ≤ 50,000 rows | | mgr |
| `as_of_date` | date | ✓ | default: upload date, India time | DPD reference date | mgr |
| `state` | enum | ✓ | `UPLOADED`, `VALIDATING`, `COMPLETED`, `FAILED` | | mgr |
| `created_count`, `updated_count`, `unchanged_count`, `closed_count` | int | | | | mgr |
| `rejected` | jsonb | | `[{row, error}]`, no personal data | Per-row errors | mgr |
| `is_synthetic` | bool | ✓ | must be true in the prototype | | mgr |

[[R01 Case Intake|R1]]-BR5, BR7 – BR9.

#### E6 Borrower

| Field | Type | Req | Validation | Meaning | PD | Seen by |
|---|---|---|---|---|---|---|
| `name` | text | ✓ | UTF-8 | | ✓ | scope (masked for EXEC) |
| `phone_enc`, `phone_key_id` | bytea, text | ✓ | E.164 before encryption | | ✓ | mgr, masked; unmask with reason |
| `phone_bidx` | bytea | ✓ | UNIQUE with `lender_id` | One borrower per phone per lender | | sys |
| `email_enc`, `email_key_id` | bytea, text | | | | ✓ | scope, masked |
| `address_enc`, `address_key_id` | bytea, text | | | | ✓ | scope (EXEC: pin code only) |
| `pincode` | char(6) | ✓ | | Branch and distance | | scope |
| `city`, `state` | text | state ✓ | | `state` drives the CR-18 banner and the sentiment roll-up | | scope |
| `preferred_language` | text | ✓ | default `E1.default_language` | Templates, notes | | scope |
| `whatsapp_opt_in_at` | timestamptz | | | WhatsApp needs it | | mgr |
| `sms_opt_out_at`, `email_opt_out_at`, `whatsapp_opt_out_at` | timestamptz | | | Opt-outs stop that channel at once | | mgr |
| `email_bounced_at` | timestamptz | | | A hard bounce stops email until the lender sends a new address | | mgr |
| `sentiment_score`, `sentiment_band`, `sentiment_at` | numeric, enum, timestamptz | | −1…+1; `NEGATIVE`, `NEUTRAL`, `POSITIVE` | Person score, nightly | | scope |
| `erased_at` | timestamptz | | | Personal fields erased by retention | | mgr |
| `is_synthetic` | bool | ✓ | | | | scope |

R1-BR2, BR3; R16-BR1, BR3; R08-BR1, BR6; [[R19 Sentiment View|R19]]-BR2. When two loans of one borrower carry different contact details, the latest import wins (**proposed**).

#### E7 LoanAccount

| Field | Type | Req | Validation | Meaning | PD | Seen by |
|---|---|---|---|---|---|---|
| `portfolio_id` | uuid → E2 | ✓ | | | | scope |
| `borrower_id` | uuid → E6 | ✓ | | | | scope |
| `loan_account_no_enc`, `_key_id` | bytea, text | until erased | | | ✓ | mgr, masked; unmask with reason |
| `loan_account_no_bidx` | bytea | until erased | UNIQUE with `lender_id` | Account key | | sys |
| `loan_account_last4` | char(4) | ✓ | `XXXX` after the purge | **Proposed:** stored plain for masked display | | scope |
| `erased_at` | timestamptz | | | The purge erased the case of this account (§5) | | mgr |
| `emi_amount` | money | ✓ | > 0 | | | scope |
| `overdue_principal`, `overdue_interest` | money | ✓ | ≥ 0 | From the latest file | | scope |
| `penal_charges` | money | ✓ | ≥ 0; default 0 | Never added to principal or interest | | scope |
| `penal_reason` | text | | required if `penal_charges` > 0 (**proposed**) | | | scope |
| `outstanding_total` | money | | | | | scope |
| `oldest_unpaid_due_date` | date | ✓ | ≤ `as_of_date` | DPD base | | scope |
| `missed_emis` | int | | ≥ 0 | | | scope |
| `bounce_count` | int | | ≥ 0 | Bounces in the last 6 months ([[R01 Case Intake|R1]]-BR3, §6 Q6) | | scope |
| `as_of_date` | date | ✓ | | From the batch that last changed the row | | scope |
| `last_import_batch_id` | uuid → E29 | ✓ | | | | mgr |
| `is_synthetic` | bool | ✓ | | | | scope |

R1-BR1, BR3; [[Compliance Rules Register#CR-16 Penal charge transparency and no capitalisation|CR-16]].

#### E8 Case

The table is `collection_case`, because `case` is an SQL keyword ([[Decision Log]] 2026-12-09).

| Field | Type | Req | Validation | Meaning | Seen by |
|---|---|---|---|---|---|
| `loan_account_id` | uuid → E7 | ✓ | **UNIQUE** | One case per account for life | scope |
| `borrower_id`, `portfolio_id` | uuid | ✓ | copies of the account's | For caps and rules | scope |
| `branch_id` | uuid → E3 | | null = unmapped pin code | Owning branch | scope |
| `status` | enum | ✓ | [[State Machines#1. Case]] | | scope |
| `status_before_dispute` | enum | | | Restored on resolution | sys |
| `close_reason` | enum | when `CLOSED` | `CURED_PER_LENDER_FILE`, `SETTLED`, `WRITTEN_OFF` | | scope |
| `dpd` | int | ✓ | ≥ 0 | Days past due | scope |
| `asset_tag` | enum | ✓ | `STANDARD`, `SMA_0`, `SMA_1`, `SMA_2`, `NPA` | The bucket; NPA is sticky (§6 Q7) | scope |
| `default_flag` | bool | ✓ | | Lender default | scope |
| `default_rule_version_id` | uuid → E24 | | | Version that last set or cleared the flag | mgr |
| `track` | enum | ✓ | `UNROUTED`, `DIGITAL`, `FIELD` | | scope |
| `track_since` | timestamptz | ✓ | | For the 14-day self-cure check | mgr |
| `track_pinned_until`, `track_pin_reason`, `track_pin_text`, `track_pinned_by` | timestamptz, enum, text, uuid | | reason `HARDSHIP`, `RELATIONSHIP`, `WRONG_SCORE`, `OTHER` (text required) | Override | mgr |
| `overdue_amount` | money | ✓ | | Current overdue; see the note below | scope |
| `pending_amount` | money | ✓ | ≥ 0 | Provisional cash and unpaid links, shown apart | scope |
| `latest_score_id` | uuid → E9 | | | | scope |
| `holdout` | bool | ✓ | `hash(case_id) mod 100 < 5` | Learning hold-out; permanent | mgr |
| `legal_hold` | bool | ✓ | | Suspends retention deletes | mgr |
| `opened_at`, `paid_at`, `closed_at`, `reopened_at` | timestamptz | | | `paid_at` / `closed_at` start the 1-year clock | scope |
| `version` | int | ✓ | | Optimistic lock | scope |
| `is_synthetic` | bool | ✓ | | | scope |

**Overdue amount ([[R10 Payment Confirmation|R10]]-BR1, §6 Q5):** `overdue_amount = overdue_principal + overdue_interest + penal_charges` (latest file) − confirmed payments with `confirmed_at` after the end of that file's `as_of_date`, floored at 0. This avoids counting a payment twice once the lender's next file already reflects it.

Rules: R21-BR1 – BR6, R01-BR4, R01-BR6, R03-BR2 – BR4, R18-BR1 – BR5, [[R14 Learning Loop|R14]]-BR3, R16-BR2, [[R10 Payment Confirmation|R10]]-BR6.

#### E9 Score

| Field | Type | Req | Validation | Meaning | Seen by |
|---|---|---|---|---|---|
| `case_id` | uuid → E8 | ✓ | | | scope |
| `value` | smallint | ✓ | 0–100 | | scope |
| `band` | enum | ✓ | `HIGH`, `MEDIUM`, `LOW` | | scope |
| `reasons` | jsonb | ✓ | 1–3 items `{code, params}`; no place field | Rendered in the reader's language at display time | scope |
| `model_version_id` | uuid → E25 | ✓ | | | scope |
| `source` | enum | ✓ | `RULES`, `AI` | "scored by rules" / "scored by model v2" | scope |
| `trigger` | enum | ✓ | the R02-BR6 triggers | Why it was recomputed | mgr |
| `computed_at` | timestamptz | ✓ | | | scope |

[[R02 Risk Scoring and Ranked Queue|R2]]-BR4 – BR8, [[R24 AI-Driven Approach|R24]]-BR2. Rows are never updated; history is kept.

#### E39 OutcomeLabel (new)

| Field | Type | Req | Validation | Meaning | Seen by |
|---|---|---|---|---|---|
| `score_id` | uuid PK → E9 | ✓ | | Labelled 30 days after the score | L1 |
| `label` | enum | ✓ | `GOOD`, `BAD`, `EXCLUDED` (in a dispute) | | L1 |
| `labelled_at` | timestamptz | ✓ | | | L1 |

R14-BR1.

#### E25 ModelVersion / LearningProposal

| Field | Type | Req | Validation | Meaning | Seen by |
|---|---|---|---|---|---|
| `portfolio_id` | uuid → E2 | ✓ | | | mgr |
| `kind` | enum | ✓ | `SCORECARD`, `V2_MODEL`, `TRACK_THRESHOLD` | | mgr |
| `version` | int | ✓ | UNIQUE with `portfolio_id`, `kind` | | mgr |
| `params` | jsonb | ✓ | | Weights, model file reference, or threshold | mgr |
| `origin` | enum | ✓ | `LEARNING_JOB`, `HAND_DRAFT`, `SEED` | | mgr |
| `state` | enum | ✓ | [[State Machines#Model version or proposal (E25)]] | One `ACTIVE` per `portfolio_id`, `kind` | mgr |
| `metrics`, `change_sentences`, `impact`, `fairness` | jsonb | proposals ✓ | | Proposal screen content | L1, EXEC |
| `drafted_by`, `decided_by` | uuid → E4 | | `decided_by` ≠ `drafted_by` for `HAND_DRAFT` | Maker-checker | mgr |
| `decision_reason` | text | when decided | | | mgr |
| `expires_at` | timestamptz | proposals ✓ | created + 14 days | | mgr |

R2-BR2, BR8; R14-BR2, BR4, BR5. An approved `TRACK_THRESHOLD` also writes the next `E21` version, which is the value the track decision reads (R03-BR2).

### Field work and contact

#### E10 Allocation

| Field | Type | Req | Validation | Meaning | Seen by |
|---|---|---|---|---|---|
| `case_id` | uuid → E8 | ✓ | one `ACTIVE` per case | | scope |
| `agent_id` | uuid → E4 | ✓ | role `AGENT` | | scope |
| `run_id` | uuid | | | Groups one "Run allocation" | mgr |
| `method` | enum | ✓ | `GREEDY`, `MANUAL` | | mgr |
| `state` | enum | ✓ | `PROPOSED`, `ACTIVE`, `DISCARDED`, `ENDED` | | scope |
| `rank_score` | numeric | GREEDY ✓ | 0–1 | R04-BR4 result | mgr |
| `eligibility` | jsonb | ✓ | each filter → pass/fail | For the evidence pack | mgr |
| `reason` | text | MANUAL ✓ | | | mgr |
| `confirmed_by`, `confirmed_at` | uuid, timestamptz | ACTIVE ✓ | | | mgr |
| `notice_channel` | enum | ACTIVE ✓ | `SMS`, `EMAIL`, `POST` | | mgr |
| `notice_attempt_id` | uuid → E11 | | | The `AGENT_ASSIGNED` message | mgr |
| `notice_sent_at`, `posted_on` | timestamptz, date | one ✓ | `posted_on` entered by L2 | | mgr |
| `visitable_from` | timestamptz | ACTIVE ✓ | sent + 24 h, or posted + 3 days | No contact before it | own+mgr |
| `ended_at`, `end_reason` | timestamptz, enum | ENDED ✓ | `REASSIGNED`, `PAID`, `CLOSED`, `AGENT_DEACTIVATED`, `CERT_ENDED`, `CAPACITY_LOWERED` | | mgr |

R04-BR4, BR8 – BR13; [[Compliance Rules Register#CR-03 Pre-visit notice|CR-03]]; R15-BR8.

#### E11 ContactAttempt

| Field | Type | Req | Validation | Meaning | Seen by |
|---|---|---|---|---|---|
| `case_id`, `borrower_id` | uuid | ✓ | | Caps count per borrower | scope |
| `kind` | enum | ✓ | `NUDGE`, `CALL` | | scope |
| `channel` | enum | ✓ | `SMS`, `EMAIL`, `WHATSAPP`, `BRIDGE` | | scope |
| `template_key`, `language` | enum, text | NUDGE ✓ | | | scope |
| `cadence_step` | enum | | `DAY_0`, `DAY_3`, `DAY_7`, `DAY_14`, `PTP_DUE`, `EVENT` | | mgr |
| `cadence_since` | timestamptz | `DAY_*` ✓ | UNIQUE with `case_id`, `cadence_step`; a fallback is not counted | The start of the `DIGITAL` track that the step counts from | mgr |
| `promise_id` | uuid → E12 | `PTP_DUE` step ✓ | UNIQUE; a fallback is not counted | The promise of the step | mgr |
| `requested_by` | uuid → E4 | | null = system | Manual sends and calls | mgr |
| `status` | enum | ✓ | nudge: [[State Machines#Nudge (E11, kind NUDGE)]]; call: `STARTED`, `COMPLETED`, `FAILED`, `BLOCKED` (**proposed**) | | scope |
| `guard_result` | enum | ✓ | `ALLOW`, `BLOCK` | Compliance Guard decision | scope |
| `rule_ids` | text[] | BLOCK ✓ | `CR-xx`, `Rxx-BRn` | Why | scope |
| `send_after` | timestamptz | | | The send loop works on a waiting row from this time: the next window opening (`DEFERRED`), now (`SCHEDULED`), or one minute after the call (`UNKNOWN`) | mgr |
| `sent_at`, `delivered_at`, `read_at` | timestamptz | | | | scope |
| `fallback_of_id` | uuid → E11 | | UNIQUE | The failed attempt this replaces | mgr |
| `provider_message_id` | text | | UNIQUE with `channel` | SMS message ID, WAMID, Brevo message-id | sys |
| `template_id` | uuid → E28 | NUDGE, unless blocked for no template | | The template version used | mgr |
| `rendered_text` | text | | empty when `BLOCK` | The text as recorded; W18 shows it | mgr |
| `call_session_id`, `call_duration_s` | text, int | CALL | | Bridge session | mgr |

R8-BR1 – BR8, R15-BR5, [[Integration - Telephony]] §6.

#### E41 InboundMessage (new)

| Field | Type | Req | Validation | Meaning | PD | Seen by |
|---|---|---|---|---|---|---|
| `borrower_id` | uuid → E6 | ✓ | | | | mgr |
| `channel` | enum | ✓ | `SMS`, `WHATSAPP`, `EMAIL` | | | mgr |
| `text` | text | | | Reply text; a sentiment signal | ✓ | mgr |
| `is_opt_out` | bool | ✓ | `STOP` or unsubscribe | | | mgr |
| `received_at` | timestamptz | ✓ | | | | mgr |

R8-BR6 (opt-outs), R19-BR1 (replies). Not in the draft; needed because replies are a sentiment signal (`AS3`).

#### E27 Recording

| Field | Type | Req | Validation | Meaning | PD | Seen by |
|---|---|---|---|---|---|---|
| `contact_attempt_id` | uuid → E11 | ✓ | kind `CALL` | | | own+mgr |
| `storage_ref`, `sha256` | text | ✓ | | Stored file | ✓ | sys |
| `notice_played_at` | timestamptz | ✓ | | Recording notice | | mgr |
| `retain_until` | timestamptz | ✓ | call time + 6 months | | | mgr |
| `state` | enum | ✓ | `KEPT`, `HELD`, `PURGED` | | | mgr |

[[Compliance Rules Register#CR-02 Call recording and retention|CR-02]], R16-BR2. Playback: [[Permissions Matrix#3. Field masking]].

#### E12 Visit

| Field | Type | Req | Validation | Meaning | Seen by |
|---|---|---|---|---|---|
| `id` | uuid | ✓ | client UUID | | scope |
| `case_id`, `agent_id` | uuid | ✓ | | | scope |
| `lat`, `lng`, `geog` | numeric, geography | if a fix | | | scope |
| `accuracy_m` | numeric | if a fix | | 68 % radius | scope |
| `accuracy_band` | enum | ✓ | `GOOD`, `WEAK`, `POOR`, `NONE` | | scope |
| `fix_source` | enum | ✓ | `FRESH`, `LAST_KNOWN`, `NONE` | | scope |
| `mocked` | bool | ✓ | | Mock provider | scope |
| `gps_time`, `device_time`, `uptime_ms`, `received_at` | timestamptz, timestamptz, bigint, timestamptz | device ✓ | | Sync delay is `received_at − gps_time` | scope |
| `distance_m` | int | | | To the pin-code centroid, server-computed | scope |
| `flags` | text[] | ✓ | `FAR`, `MOCK_LOCATION`, `CLOCK_MISMATCH`, `NO_FIX` | | scope |
| `sync_result` | enum | ✓ | `APPLIED`, `FLAGGED_VIOLATION` | Guard re-check on sync | mgr |
| `rule_ids` | text[] | | | Broken rules, if flagged | mgr |
| `review_state` | enum | ✓ | `NOT_FLAGGED`, `FLAGGED`, `ACCEPTED`, `QUERIED` | | mgr |
| `reviewed_by`, `reviewed_at`, `review_note` | uuid, timestamptz, text | when reviewed | | L2 | mgr |

R06-BR1 – BR9 (gap `G5`), R15-BR5. Append-only except the review fields.

#### E33 ContactOutcome (new)

| Field | Type | Req | Validation | Meaning | Seen by |
|---|---|---|---|---|---|
| `id` | uuid | ✓ | client UUID | | scope |
| `case_id`, `agent_id` | uuid | ✓ | | | scope |
| `contact_attempt_id` / `visit_id` | uuid | one ✓ | | The call or visit | scope |
| `who_reached` | enum | ✓ | `BORROWER`, `GUARANTOR`, `OTHER_PERSON`, `NO_ANSWER`, `UNREACHABLE`, `WRONG_NUMBER`, `NOBODY_HOME`, `ADDRESS_NOT_FOUND`, `SHIFTED` | | scope |
| `result` | enum | only if borrower or guarantor | `PROMISED`, `PAID_NOW`, `CLAIMS_PAID`, `DISPUTE`, `CALLBACK`, `REFUSED`, `HARDSHIP` | | scope |
| `callback_at` | timestamptz | CALLBACK ✓ | inside the window | | scope |
| `note` | text | HARDSHIP ✓ | | | own+mgr |
| `device_time`, `gps_time`, `received_at` | timestamptz | | | | mgr |

[[R05 Agent Mobile App|R5]]-BR7.

#### E35 MfiMeeting (new)

| Field | Type | Req | Validation | Meaning | Seen by |
|---|---|---|---|---|---|
| `id` | uuid | ✓ | client UUID | | scope |
| `case_id`, `borrower_id`, `agent_id` | uuid | ✓ | portfolio `MFI` | | scope |
| `meeting_date` | date | ✓ | UNIQUE with `borrower_id` (**proposed**) | | scope |
| `attended` | bool | ✓ | | | scope |
| `device_time`, `gps_time` | timestamptz | | | | mgr |

R15-BR6, [[Compliance Rules Register#CR-14 Microfinance designated-place collection|CR-14]] (gap `G12`). In an `MFI` portfolio every check-in (`E12`) counts as a home or workplace visit, so the gate applies to every visit (§6 Q11).

#### E34 AgentTask (new)

| Field | Type | Req | Validation | Meaning | Seen by |
|---|---|---|---|---|---|
| `case_id`, `agent_id` | uuid | ✓ | | | own+mgr |
| `kind` | enum | ✓ | `FOLLOW_UP_CALL` (broken), `FOLLOW_UP_REST` (partly kept), `CALL_REMINDER` (agent's "call when online") | | own+mgr |
| `promise_id` | uuid → E14 | follow-ups ✓ | | | own+mgr |
| `due_at` | timestamptz | ✓ | follow-ups: created + 1 day | | own+mgr |
| `state` | enum | ✓ | `OPEN`, `DONE`, `ESCALATED` | | own+mgr |
| `done_by_outcome_id` | uuid → E33 | | | | mgr |

R11-BR5 (gap `G9`), R07-BR1. Done when any call or visit outcome is logged on the case after the task was created; one task covers "call, then visit if unreached" ([[State Machines#6. Open questions]] Q5).

### Promises, disputes, escalations

#### E14 PromiseToPay

| Field | Type | Req | Validation | Meaning | Seen by |
|---|---|---|---|---|---|
| `id` | uuid | ✓ | client UUID | | scope |
| `case_id` | uuid → E8 | ✓ | one `CREATED` per case | | scope |
| `amount` | money | ✓ | ₹1 ≤ amount ≤ overdue | | scope |
| `due_date` | date | ✓ | today … today + 30 days | | scope |
| `deadline_at` | timestamptz | ✓ | due date + 1 day, 23:59 India time | | scope |
| `borrower_words` | text | | | | own+mgr |
| `state` | enum | ✓ | [[State Machines#Promise (E14)]] | | scope |
| `created_by` | uuid → E4 | ✓ | agent or L2 | | scope |
| `replaced_by_id` | uuid → E14 | | | | mgr |
| `counted_amount` | money | ✓ | | Confirmed payments in the window | scope |
| `judged_at` | timestamptz | | | | scope |

R11-BR1 – BR4.

#### E19 Dispute

| Field | Type | Req | Validation | Meaning | Seen by |
|---|---|---|---|---|---|
| `id` | uuid | ✓ | client UUID | | scope |
| `case_id` | uuid → E8 | ✓ | | | scope |
| `type` | enum | ✓ | `PAID_CLAIM`, `AMOUNT_WRONG`, `NOT_MY_LOAN`, `AGENT_CONDUCT`, `OTHER` | | scope |
| `note` | text | `OTHER` ✓ | | | own+mgr |
| `raised_by` | uuid → E4 | ✓ | | | scope |
| `owner_user_id`, `level` | uuid, enum | ✓ | `L2`, `L1` | From `dispute_owners` (E40) | mgr |
| `state` | enum | ✓ | `OPEN`, `RESOLVED_FOR_BORROWER`, `RESOLVED_FOR_LENDER` | | scope |
| `due_at` | timestamptz | ✓ | opened + 7 days | | mgr |
| `resolution_note`, `resolved_by`, `resolved_at` | text, uuid, timestamptz | when resolved | | | mgr |

R11-BR7, BR8.

#### E20 Escalation

| Field | Type | Req | Validation | Meaning | Seen by |
|---|---|---|---|---|---|
| `case_id` | uuid → E8 | ✓ | | | mgr |
| `cause` | enum | ✓ | `PTP_BROKEN_REPEAT`, `TASK_OVERDUE`, `LATE_VIOLATION`, `FLAGGED_VISIT`, `DEPOSIT_OVERDUE`, `DEPOSIT_REJECTED`, `CURE_HELD` (**proposed**) | | mgr |
| `source_entity`, `source_id` | text, uuid | | | What triggered it | mgr |
| `owner_user_id`, `level` | uuid, enum | ✓ | `L2`, `L1` | | mgr |
| `next_action` | text | ✓ | | | mgr |
| `due_at` | timestamptz | ✓ | opened + 3 days | Then moves up | mgr |
| `state` | enum | ✓ | `OPEN`, `ACTIONED`, `CLOSED` | | mgr |

R11-BR5, BR6; R10-BR5; R15-BR5; R06-BR4; R01-BR6. The draft's `PTP_OVERDUE` is not used: a promise past its deadline is judged, not escalated.

### Money

#### E15 PaymentLink

| Field | Type | Req | Validation | Meaning | Seen by |
|---|---|---|---|---|---|
| `case_id` | uuid → E8 | ✓ | one `CREATED` per case | | scope |
| `reference_id` | text | ✓ | UNIQUE; ≤ 40 chars; case ID as 32 hex digits, `-`, `attempt_no` | | mgr |
| `attempt_no` | int | ✓ | | | mgr |
| `gateway_link_id` | text | ✓ | UNIQUE | `plink_…` | mgr |
| `amount` | money | ✓ | ₹1 … overdue | | scope |
| `short_url` | text | ✓ | | Also the QR payload | own+mgr |
| `purpose` | enum | ✓ | `QR`, `NUDGE`, `MANAGER` | Sets `expire_by` | mgr |
| `status` | enum | ✓ | `CREATED`, `PAID`, `CANCELLED`, `EXPIRED` | | scope |
| `expire_by` | timestamptz | ✓ | ≥ 15 min ahead | | mgr |
| `poll_until` | timestamptz | ✓ | `expire_by` + 1 day | Both are real time, never simulated time: the gateway knows only real time | sys |
| `created_by` | uuid → E4 | | null = nudge | | mgr |
| `credited_agent_id` | uuid → E4 | | | Agent with the `ACTIVE` allocation when the link was created | mgr |

[[R09 Payment Collection and Receipt|R9]]-BR2, R10-BR4, R13-BR2.

#### E16 Payment

| Field | Type | Req | Validation | Meaning | Seen by |
|---|---|---|---|---|---|
| `id` | uuid | ✓ | client UUID for cash | | scope |
| `case_id`, `borrower_id` | uuid | ✓ | | | scope |
| `source` | enum | ✓ | `WEBHOOK`, `POLL`, `CASH` | | scope |
| `amount` | money | ✓ | > 0; cash ≤ overdue | | scope |
| `state` | enum | ✓ | `PROVISIONAL`, `CONFIRMED`, `REJECTED` | | scope |
| `gateway_payment_id` | text | digital ✓ | UNIQUE | `pay_…`, the cross-path dedupe key | mgr |
| `payment_link_id` | uuid → E15 | digital ✓ | | | mgr |
| `credited_agent_id` | uuid → E4 | | | Leaderboard credit | mgr |
| `collected_at`, `gps_time`, `lat`, `lng`, `accuracy_m` | | cash ✓ (fix if any) | | Where and when cash was taken | mgr |
| `sync_result` | enum | cash ✓ | `APPLIED`, `FLAGGED_VIOLATION` | Over the limit by sync | mgr |
| `deposit_due_at` | timestamptz | cash ✓ | 12:00 next working day | | mgr |
| `bank_ref` | text | cash `CONFIRMED` ✓ | | | mgr |
| `decided_by`, `decided_at`, `reject_reason` | uuid, timestamptz, text | cash decided | | L2 | mgr |
| `confirmed_at` | timestamptz | `CONFIRMED` ✓ | | Ledger time | scope |
| `excess_amount` | money | ✓ | 0 to `amount` | The part above the overdue amount at confirmation ([[R21 Shared Case Record\|R21]]-BR5) | mgr |

R09-BR3, R10-BR1 – BR5, R13-BR2 (gap `G8`). A `CONFIRMED` row is the ledger entry; there is no separate ledger table (**proposed**).

#### E17 InboundWebhookEvent (was ProcessedWebhookEvent)

| Field | Type | Req | Validation | Meaning | Seen by |
|---|---|---|---|---|---|
| `provider` | enum | ✓ | `RAZORPAY`, `SMS_GATEWAY`, `BREVO`, `WHATSAPP` | | sys |
| `dedupe_key` | text | ✓ | UNIQUE with `provider` | Keys in [[Event Catalogue#3. Failure handling]] | sys |
| `event_type` | text | ✓ | | | sys |
| `state` | enum | ✓ | `RECEIVED`, `PROCESSED`, `UNMATCHED` | | mgr (pending list) |
| `gateway_link_id`, `gateway_payment_id` | text | | | | mgr |
| `payload` | jsonb | ✓ | personal fields removed (**proposed**) | | sys |

R10-BR2, BR3. `lender_id` and `case_id` stay empty until we know the case. The `reference_id` in the event gives the case, also when the link row is missing. The pending list shows an unmatched event only when its case is known, so one lender never sees an event of another.

#### E18 Receipt

| Field | Type | Req | Validation | Meaning | Seen by |
|---|---|---|---|---|---|
| `payment_id` | uuid → E16 | ✓ | | | scope |
| `number` | text | ✓ | UNIQUE with `lender_id` | `<portfolio code>-<yyyymm>-<6-digit sequence per lender>`; a provisional receipt made offline carries a number derived from its `client_uuid` ([[R09 Payment Collection and Receipt|R9]]-BR4, §6 Q9) | scope |
| `kind` | enum | ✓ | `PROVISIONAL`, `FINAL` | | scope |
| `language` | text | ✓ | | | scope |
| `content` | jsonb | ✓ | every R09-BR4 field | Frozen when issued | scope |
| `public_token` | text | ✓ | random, unguessable | Opens the receipt page B03 | sys |
| `sent_via`, `sent_at` | text[], timestamptz | | | | scope |
| `message_attempt_id` | uuid → E11 | | | The message of the receipt. It fills `sent_via` and `sent_at` when it goes out | mgr |

R09-BR4, BR5, [[Compliance Rules Register#CR-05 Prompt receipt|CR-05]]. A small table, `receipt_counter`, holds the last sequence number of each lender.

### Notes, sentiment and learning

#### E13 Note

| Field | Type | Req | Validation | Meaning | PD | Seen by |
|---|---|---|---|---|---|---|
| `id` | uuid | ✓ | client UUID | | | scope |
| `case_id`, `agent_id` | uuid | ✓ | | | | scope |
| `kind` | enum | ✓ | `TEXT`, `VOICE` | | | scope |
| `language` | text | ✓ | voice: `en`, `hi`, `mr` | Chosen by the agent | | scope |
| `text` | text | TEXT ✓ | UTF-8 | | ✓ | own+mgr |
| `consent_given` | bool | VOICE ✓ | must be true | Recording consent | | mgr |
| `audio_ref` | text | after upload | | | ✓ | sys |
| `audio_sha256` | text | VOICE ✓ | UNIQUE | Upload key | | sys |
| `audio_bytes`, `duration_s` | int | VOICE ✓ | ≤ 2 MB, ≤ 120 s | | | mgr |
| `state` | enum | ✓ | [[State Machines#Voice note and typed note (E13)]] | | | scope |
| `transcribe_attempts` | smallint | | ≤ 3 retries | | | sys |
| `captured_at`, `gps_time`, `uploaded_at` | timestamptz | `captured_at` ✓ | | | | scope |
| `retain_until`, `purged_at` | timestamptz | VOICE | captured + 6 months | | | mgr |

[[R20 Borrower Note Capture|R20]]-BR1 – BR8 (gap `G16`), R07-BR8.

#### E38 TranscriptVersion (new)

| Field | Type | Req | Validation | Meaning | PD | Seen by |
|---|---|---|---|---|---|---|
| `note_id` | uuid → E13 | ✓ | | | | own+mgr |
| `version` | int | ✓ | UNIQUE with `note_id`; 1 = machine | | | own+mgr |
| `text` | text | ✓ | | | ✓ | own+mgr (history: L2 and above) |
| `source` | enum | ✓ | `AI`, `AGENT` | | | own+mgr |
| `model_version` | text | AI ✓ | | | | own+mgr |
| `edited_by` | uuid → E4 | AGENT ✓ | the capturing agent, within 7 days | | | mgr |

R20-BR7.

#### E37 SentimentSignal (new)

| Field | Type | Req | Validation | Meaning | Seen by |
|---|---|---|---|---|---|
| `borrower_id`, `case_id` | uuid | ✓ | | | scope |
| `source_kind`, `source_id` | enum, uuid | ✓ | `NOTE`, `REPLY`, `OUTCOME`, `PROMISE`; UNIQUE pair | | scope |
| `value` | smallint | ✓ | −1, 0, +1 | | scope |
| `confidence` | numeric | model ✓ | < 0.6 counts as 0 | | scope |
| `label_by`, `model_version` | enum, text | ✓ | `AI`, `RULES` | | scope |
| `reason` | text | ✓ | ≤ 80 chars, personal data masked, or an outcome code | | scope |
| `occurred_at` | timestamptz | ✓ | | Recency weight | scope |

R19-BR1, R19-BR6, R24-BR2.

#### E26 SentimentAggregate

Nightly snapshot (**proposed**, so the watch-list can compare with 30 days earlier).

| Field | Type | Req | Validation | Meaning | Seen by |
|---|---|---|---|---|---|
| `level`, `key` | enum, text | ✓ | `CITY`, `STATE` | | per R19-BR5 |
| `as_of_date` | date | ✓ | UNIQUE with `lender_id`, `level`, `key` | | |
| `n` | int | ✓ | < 10 shown grey | Borrowers with a signal in 90 days | |
| `share_negative`, `share_neutral`, `share_positive`, `mean` | numeric | ✓ | | | |
| `top_reasons` | text[] | ✓ | outcome codes | | |

R19-BR3, BR4.

### Audit and sync

#### E22 AuditEvent

| Field | Type | Req | Validation | Meaning | Seen by |
|---|---|---|---|---|---|
| `lender_id`, `seq` | uuid, bigint | ✓ | PK (`lender_id`, `seq`); gap-free per lender | One chain per lender | L2, L1, EXEC |
| `real_time` | timestamptz | ✓ | | Server UTC | same |
| `device_time`, `gps_time` | timestamptz | mobile | | | same |
| `simulated_time` | timestamptz | demo | | | same |
| `actor_id`, `actor_role`, `device_id` | uuid, text, uuid | ✓ (device mobile) | role includes `SYSTEM`, `AI_WORKER` | | same |
| `action`, `entity`, `entity_id` | text, text, uuid | ✓ | | | same |
| `result` | enum | ✓ | `OK`, `BLOCKED`, `FLAGGED`, `REJECTED` | | same |
| `rule_ids` | text[] | | | | same |
| `reason` | text | | unmask and override reasons | | same |
| `payload` | jsonb | ✓ | IDs and masked values only, never raw personal data; tombstone after purge | | same |
| `branch_id`, `region_id` | uuid → E3 | | the org unit of the thing that changed; both empty for a lender-wide event | Who can read the event: L2 their branch, L1 their region and the lender-wide events, EXEC all (R17-BR4; [[Decision Log]] 2026-12-09) | same |
| `payload_hash`, `prev_hash`, `hash` | bytea | ✓ | `hash = SHA-256(prev_hash ‖ payload_hash ‖ seq)` | | same |

R15-BR1 – BR4. The application's database user has `INSERT` and `SELECT` only. One database function, `tombstone_case_audit`, can write the tombstones of one case. It refuses a case that is open, that has a `legal_hold`, or that was paid or closed less than 1 year ago.

**Hash encoding** ([[Decision Log]] 2026-12-09). `canonical(x)` is x as JSON with sorted keys, no spaces, UTF-8; times are UTC with microseconds. `payload_hash` = SHA-256 of `canonical` of all the fields of the event, `payload` included, but not the three hash fields. Thus a change to any field breaks the chain. `seq` is 8 bytes, big-endian, in the `hash` formula. The first event of a chain has `prev_hash` = 32 zero bytes. The code is `api/app/audit.py`. After a retention purge, the payload is a tombstone, so the check cannot calculate `payload_hash` again for that event. The check then uses the kept `payload_hash` for the links (R15-BR4). The `RETENTION_PURGED` event of the case holds the SHA-256 of each tombstoned record, by `seq`, and the check compares it. Thus a later edit of a tombstone, or a false tombstone, also breaks the chain ([[Decision Log]] 2026-12-17).

#### E23 SyncChange

| Field | Type | Req | Validation | Meaning | Seen by |
|---|---|---|---|---|---|
| `idempotency_key` | uuid PK | ✓ | the client UUID | | sys |
| `device_id`, `user_id` | uuid | ✓ | | | mgr |
| `action_type` | enum | ✓ | the [[Offline Sync Spec#Actions that can be queued]] list | | mgr |
| `case_id`, `entity_id` | uuid | | | What it created | mgr |
| `result` | enum | ✓ | `APPLIED`, `FLAGGED_VIOLATION`, `REJECTED_REASSIGNED`, `REJECTED_INVALID` | `DUPLICATE` is returned, not stored | own+mgr |
| `reason` | text | rejected ✓ | | | own+mgr |
| `received_at` | timestamptz | ✓ | | | mgr |

R07-BR5, R04-BR13. No payload is stored, so no personal data. Kept for as long as the case, longer than any retry (§6 Q2).

#### E42 EventOutbox

Defined in [[Event Catalogue#1. Conventions]] (proposed there). Not repeated here.

## 4. Constraints and indexes

### Uniqueness

| Constraint | Why | Rule |
|---|---|---|
| `E7 UNIQUE(lender_id, loan_account_no_bidx)` | One account per number | R1-BR1 |
| `E8 UNIQUE(loan_account_id)` | One case per account **for life** | R21-BR6 (`G17`) |
| `E6 UNIQUE(lender_id, phone_bidx)` | One borrower per phone per lender | R1-BR2 |
| `E30 UNIQUE(lender_id, pincode)` | One branch per pin code | R4-BR2 |
| `E10 UNIQUE(case_id) WHERE state = 'ACTIVE'` | One active allocation | R4 §4 |
| `E14 UNIQUE(case_id) WHERE state = 'CREATED'` | One open promise | R11-BR1 |
| `E15 UNIQUE(case_id) WHERE status = 'CREATED'` | One active link | R9-BR2 |
| `E15 UNIQUE(reference_id)`, `UNIQUE(gateway_link_id)` | Razorpay keys | R9-BR2 |
| `E16 UNIQUE(gateway_payment_id)` | Never post a payment twice | R10-BR3 |
| `E17 UNIQUE(provider, dedupe_key)` | Webhook dedupe | R10-BR2 |
| `E11 UNIQUE(channel, provider_message_id)` | Status callbacks | [[Event Catalogue#3. Failure handling]] |
| `E13 UNIQUE(audio_sha256)` | Audio upload idempotency | R7-BR8 |
| `E23 PRIMARY KEY(idempotency_key)` | Push idempotency | R7-BR5 |
| `E22 PRIMARY KEY(lender_id, seq)` | Audit chain | R15-BR3 |
| `E32 UNIQUE(user_id) WHERE state = 'REGISTERED'` | One active device | R17-BR6 |
| `E43 UNIQUE(refresh_token_hash)` | One session for each refresh token | R17-BR6 |
| `E4 UNIQUE(lower(email))` | Sign-in ignores the case of the email, so two accounts cannot differ only in case | R17-BR6 |
| One `active` row per key in `E21`, `E24`, `E25` (`ACTIVE`), `E28`, `E40` | Versioned config | R03-BR2, R18-BR4, R14 §4 |

### Checks

- `E9.value BETWEEN 0 AND 100`; `E9.reasons` holds 1 to 3 items.
- Amounts are positive; `E14.amount` and cash `E16.amount` are at most the case's overdue amount at write time. This is checked in the command, not by a constraint, because the overdue amount changes.
- `E8.close_reason` is set if and only if `status = 'CLOSED'`.
- `E3`: a `BRANCH` has a `REGION` parent.

### Indexes (beyond the keys above)

| Index | Serves | Rule |
|---|---|---|
| `E8 (lender_id, branch_id, status)` plus the latest score value, `dpd`, `overdue_amount`, partial on open statuses | Ranked queue under 2 s at p95 for 50,000 cases | R2-BR7, R22-BR1 |
| `E10 (agent_id) WHERE state = 'ACTIVE'` | Agent worklist and pull scope; open-case count for capacity | R17-BR3, R4-BR5 |
| `updated_at` on every pulled table | Sync pull | §1 |
| `E11 (borrower_id, sent_at)` | Per-borrower caps | R15-BR5 |
| `E11 (status, send_after)` | Nudge send loop | R8-BR3 |
| `E14 (state, deadline_at)` | Breach job | R11-BR4 |
| `E15 (status, poll_until)` | Poller | R10-BR4 |
| `E16 (state, deposit_due_at)` | Deposit deadline | R10-BR5 |
| `E20 (state, due_at)`, `E19 (state, due_at)` | Ageing jobs | R11-BR6, BR8 |
| GiST on `E31.centroid`, `E12.geog` | Distance | [[Integration - Maps and Distance]] |
| `E27 (state, retain_until)`, `E13 (retain_until)` | Retention purge | R16-BR2 |
| `E37 (borrower_id, occurred_at)` | Person score | R19-BR2 |

## 5. Retention

Periods live in [[R16 Security and Privacy|R16]]-BR2; the legal minimums are in [[Compliance Rules Register#CR-02 Call recording and retention|CR-02]] and [[Compliance Rules Register#CR-10 Masking, logs and breach reporting|CR-10]]. This table only says where each applies. A lender may set longer periods through `E40.retention_overrides`. `E8.legal_hold` suspends every deletion for the case.

| Data | Entity and fields | R16-BR2 row | What the daily purge does |
|---|---|---|---|
| Call recordings | `E27` file | Call recordings | Deletes the file; `state = PURGED`; audit tombstone |
| Voice notes and transcripts | `E13` audio, `E38.text` | Voice notes and transcripts | Deletes the audio; blanks the text; sets `purged_at` |
| Borrower personal fields | `E6` name, phone, email, address; `E7` loan number | Borrower personal fields (1 year after `PAID` or `CLOSED`) | Erases the values, sets `erased_at`; IDs, amounts and history stay. A reopened case stops the clock (R16-BR2) |
| Audit events | `E22.payload` | Audit events | Payload replaced by a tombstone; `payload_hash` kept ([[R15 Audit and Compliance\|R15]]-BR4) |
| Phone cache | phone database | Phone cache | [[Offline Sync Spec#1. Cached data]] |
| Free text: typed notes, outcome notes, promise words, replies, sentiment excerpts, webhook payloads | `E13.text`, `E33.note`, `E14.borrower_words`, `E41.text`, `E37.reason`, `E17.payload` | Free text (R16-BR2) | Erased with the borrower's personal fields (§6 Q10) |
| Message texts and receipts | `E11.rendered_text`; `E18.content` name and loan digits | Sent message texts … (R16-BR2) | Erased with the borrower's personal fields |
| Review notes and typed reasons | Notes of disputes, escalations and visit reviews; reasons of allocations, track pins and rejected cash; `E22.reason` | Sent message texts … (R16-BR2) | Erased with the borrower's personal fields |

**How a value is erased.** Encrypted values and blind indexes become null. Text becomes `[erased]`, so a screen shows why it is not there. A borrower with more than one case keeps the fields of `E6` and the replies (`E41`) until the last case is erased.

## 6. Open questions

- [x] **Q1 Money type:** no note decides it. Proposed: integer paise (`bigint`), as Razorpay uses. Owner to confirm.
  - **Decided 2026-12-07:** integer paise (`bigint`).
- [x] **Q2 Sync change detection and applied-key retention:** [[Offline Sync Spec#7. Open questions]] asks this document. Proposed: `updated_at` plus a `deleted_at` tombstone on every pulled table; `E23` rows kept as long as their case (they hold no personal data). Owner to confirm.
  - **Decided 2026-12-07:** `updated_at` plus `deleted_at` on every pulled table; `E23` rows kept as long as their case.
- [x] **Q3 Simulated time:** an offset on the lender (time keeps moving) or a fixed instant? The draft `O44` was scoped to one case; R23-AC3 does not say. Proposed: one offset per lender.
  - **Decided 2026-12-07:** one offset per lender; time keeps moving.
- [x] **Q4 Pin-code centroid:** the directory has one row per post office, not per pin code. Proposed: the mean of the office coordinates, ignoring rows without them. To check when the dataset is loaded (Build Plan task on the pin-code directory).
  - **Decided 2026-12-07:** mean of the office coordinates, ignoring rows without them; checked under Build Plan `T-03`.
- [x] **Q5 Overdue amount after a payment:** R10-BR1 lowers the overdue amount, and R1-BR5 overwrites the account fields on re-import. Without a cut-off, a payment the lender's next file already includes is subtracted twice. Proposal in §3 (E8). Owner to confirm, and record it in [[R10 Payment Confirmation]].
  - **Decided 2026-12-07:** accepted; recorded in [[R10 Payment Confirmation|R10]]-BR1.
- [x] **Q6 `bounce_count`:** the scorecard counts bounces "in the last 6 months" (R02-BR2), but the import has one total with no dates (R01-BR3). Proposed: define the column as "bounces in the last 6 months" in the import spec. Owner to confirm in [[R01 Case Intake]].
  - **Decided 2026-12-07:** defined as bounces in the last 6 months in [[R01 Case Intake|R1]]-BR3.
- [x] **Q7 Bucket and asset tag:** R01-BR4 derives the bucket from DPD; R18-BR3 keeps `NPA` until all arrears are paid. This model keeps **one** field (`asset_tag`, sticky NPA) and uses it wherever a rule says "bucket" (allocation skills R04-BR3, fair-score weights R13-BR1, ageing R12-BR1). Owner to confirm.
  - **Decided 2026-12-07:** one field, `asset_tag`, sticky NPA, used wherever a rule says "bucket".
- [x] **Q8 Agent personal data:** R16-BR1 lists agent name and phone as personal, but R16-BR3 encrypts only borrower fields. Proposed: agent phone plain, shown to managers only.
  - **Decided 2026-12-07:** agent phone stored plain, shown to managers only.
- [x] **Q9 Receipt number format:** R09-BR4 requires a number, but no format. Proposed: `<portfolio code>-<yyyymm>-<6-digit sequence per lender>`.
  - **Decided 2026-12-07:** accepted, with an offline provisional number from `client_uuid`; recorded in [[R09 Payment Collection and Receipt|R9]]-BR4.
- [x] **Q10 Free-text retention:** see §5. Owner to decide, then add the rows to [[R16 Security and Privacy]].
  - **Decided 2026-12-07:** erased with the borrower's personal fields; a reopened case stops the clock; recorded in [[R16 Security and Privacy|R16]]-BR2.
- [x] **Q11 Microfinance visit place:** R15-BR6 blocks a "home or workplace visit" until two missed meetings, but a visit (R06-BR1) records no place type. Proposed: in an `MFI` portfolio every check-in counts as a home or workplace visit; meetings are recorded on M11 (`E35`).
  - **Decided 2026-12-07:** in an `MFI` portfolio every check-in counts as a home or workplace visit; the gate blocks the visit, not the allocation ([[R04 Allocation|R4]]-BR3).
- [x] **Q12 Entity IDs:** add `E1`… to the ID table in [[Conventions]] §5, and update [[Traceability Matrix]] with `E29`–`E42` and gaps `G4`, `G5`, `G8`, `G9`, `G12`, `G16` – `G20` as filled by this note.
  - **Decided 2026-12-07:** `E1`… added to [[Conventions]] §5; the [[Traceability Matrix]] is updated in its own pass.

Vault-wide questions go in [[Open Questions]].
