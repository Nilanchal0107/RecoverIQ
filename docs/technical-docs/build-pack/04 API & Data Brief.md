---
type: build-pack
event: Quasar 5.0 2027
doc: 04 API & Data Brief
feeds: API contract
status: draft
created: 2026-11-09
tags: [hackathon, build-pack, api]
---

# 04 API & Data Brief: RecoverIQ

> 📖 New to a finance term? Linked words open the [[Glossary]].

> FastAPI REST API over PostgreSQL/PostGIS holds the single case record (R21). The React Native app syncs through `/sync/push` and `/sync/pull`. The [[G5 Paying Back#Payment Gateway|Razorpay]] [[G5 Paying Back#Payment Confirmation|webhook]] is the only path to PAID. An AI worker in the same Python codebase sits behind the core. Endpoints are **drafts** for the contract author. IDs are shared with docs 01–03.

## Entities (key fields)
Conventions: `id` UUID (client-generated for mobile-created rows) · `lender_id` on every tenant row · `created_at` / `updated_at` UTC · PII marked 🔒 (AES-GCM, plus a `_bidx` HMAC blind index where lookups are needed).

| E-id | Field | Type | Req | Validation | Example |
|---|---|---|---|---|---|
| E1 Lender | name, type | string, enum(BANK, [[G2 Who Lends and Who Sets the Rules#NBFC (Non-Banking Financial Company)\|NBFC]], COOP) | ✓ | | "Sahyadri Finance (synthetic)", NBFC |
| | grievance_officer_name, grievance_officer_contact | string | ✓ | shown in the E28 footer | |
| E2 [[G1 Money and Loans#Portfolio\|Portfolio]] | lender_id, product | uuid, enum(PL, TW, [[G2 Who Lends and Who Sets the Rules#Microfinance\|MFI]], CC, OTHER) | ✓ | | MFI |
| E3 OrgUnit | parent_id, kind, name, state, city | uuid?, enum(REGION, BRANCH) | ✓ | tree | BRANCH "Thane West" |
| E4 User | role, org_unit_id, email, device_id | enum(AGENT, L2, L1, EXEC, ADMIN) | ✓ | one active device per agent | AGENT |
| E5 AgentProfile | user_id, iibf_cert_no, iibf_valid_until, engaged_before_effective_date, capacity, home_pincode, skills[] | | ✓ | eligible if cert valid OR (engaged before [[G7 Rules That Protect Borrowers#RBI Recovery-Agent Directions 2026\|1 Jan 2027]] AND now < 1 Jan 2028) | capacity 25 |
| E6 Borrower | name 🔒, phone 🔒 (+ phone_bidx), email 🔒, address 🔒, pincode, city, state, preferred_language | | ✓ | E.164 phone | lang "mr" |
| E7 LoanAccount | lender_id, portfolio_id, account_no, borrower_id, emi_amount, outstanding, oldest_unpaid_due_date, missed_emis, bounce_count | | ✓ | UNIQUE(lender_id, account_no) | missed_emis 3 |
| E8 Case | loan_account_id, status, dpd, [[G3 When Payments Stop#Bucket\|bucket]], channel, owner_agent_id?, default_flag, score_id, version | enum status(OPEN, IN_PROGRESS, [[G4 Collecting the Money#PTP (Promise to Pay)\|PTP]], PAID, DISPUTED, CLOSED); enum channel(FIELD, DIGITAL) | ✓ | one OPEN case per E7 · `version` for optimistic locking | dpd 47, bucket [[G3 When Payments Stop#SMA (Special Mention Account)\|SMA-1]] |
| E9 Score | case_id, value, reasons[], model_version_id, computed_at | int 0–100, string[] | ✓ | ≥ 1 reason | 82, ["3 [[G3 When Payments Stop#Bounce\|bounced]] [[G1 Money and Loans#EMI (Equated Monthly Instalment)\|EMIs]]", …] |
| E10 [[G4 Collecting the Money#Allocation\|Allocation]] | case_id, agent_id, method, cost, reason, active | enum(GREEDY, OPTIMISER, MANUAL) | ✓ | | OPTIMISER |
| E11 ContactAttempt | case_id, kind, channel, template_id?, status, compliance_result, compliance_rule_ids[], occurred_at, gps_time? | enum kind(CALL, NUDGE); enum status(QUEUED, SENT, BLOCKED, FAILED, DELIVERED) | ✓ | BLOCKED rows must carry a rule id | BLOCKED, "WINDOW_100Y4" |
| E12 Visit | id (client), case_id, agent_id, lat, lng, accuracy_m, gps_time, device_time, distance_from_pincode_m, flagged | | ✓ | accuracy recorded even if poor | 19.07, 72.98, 18 m |
| E13 Note | id (client), case_id, text?, audio_ref?, language, transcript?, sentiment?, sentiment_reason?, captured_at | | ✓ text or audio | | lang "hi" |
| E14 PromiseToPay | id (client), case_id, amount, due_date, borrower_words, state | enum(CREATED, KEPT, PARTIALLY_KEPT, BROKEN, CANCELLED) | ✓ | due_date ≥ today | ₹5,000, 2026-12-15 |
| E15 PaymentLink | case_id, [[G5 Paying Back#UTR (Unique Transaction Reference)\|reference_id]], gateway_link_id, amount, status, short_url | | ✓ | UNIQUE(reference_id) | ref "inst-<uuid>" |
| E16 Payment | case_id, source, amount, gateway_payment_id?, state, posted_at | enum source(GATEWAY, CASH); enum state(PROVISIONAL, CONFIRMED) | ✓ | UNIQUE(gateway_payment_id); cash < ₹2,00,000 | GATEWAY, CONFIRMED |
| E17 ProcessedWebhookEvent | event_id, received_at | | ✓ | UNIQUE(event_id) | |
| E18 [[G5 Paying Back#Receipt\|Receipt]] | payment_id, number, provisional, sent_via[] | | ✓ | | |
| E19 [[G4 Collecting the Money#Dispute\|Dispute]] | case_id, reason, owner_user_id, state | enum(OPEN, RESOLVED) | ✓ | pauses [[G4 Collecting the Money#Nudge\|nudges]] while OPEN | |
| E20 [[G4 Collecting the Money#Escalation\|Escalation]] | case_id, cause, assigned_to, next_action, state | enum cause(PTP_BROKEN, PTP_OVERDUE, FLAGGED_VISIT, LATE_VIOLATION) | ✓ | | PTP_BROKEN |
| E21 ComplianceRule | portfolio_id, code, params(json), rbi_ref, active | | ✓ | | WINDOW {start:"08:00", end:"19:00"}, "100Y(4)" |
| E22 AuditEvent | seq, actor_id, action, entity, entity_id, payload_hash, prev_hash, hash, real_time, simulated_time? | | ✓ | hash = H(prev_hash‖payload_hash‖seq) | |
| E23 SyncChange | [[G5 Paying Back#Double Posting and Idempotency\|idempotency_key]], device_id, type, applied_at, result | | ✓ | UNIQUE(idempotency_key) | |
| E24 DefaultRule | portfolio_id, version, expression(json), active | | ✓ | | {missed_emis_gte:3, or_dpd_gt:90} |
| E25 ModelVersion / LearningProposal | kind, params, metrics, reasons, state, decided_by | enum state(PROPOSED, APPROVED, REJECTED, ACTIVE) | ✓ | ACTIVE only after APPROVED | |
| E26 SentimentAggregate | level, key, mean, n, top_reasons[] | view | | n shown | state "MH", −0.21, n 412 |
| E27 [[G7 Rules That Protect Borrowers#Call Recording Rule\|Recording]] | owner (E11/E12), storage_ref, [[G7 Rules That Protect Borrowers#Consent and Opt-In\|consent_at]], retain_until, legal_hold | | ✓ | retain_until = created + 6 months unless legal_hold | |
| E28 MessageTemplate | lender_id, channel, language, body, category | enum category(UTILITY) | ✓ | must include the [[G7 Rules That Protect Borrowers#Grievance Redressal and GRO\|grievance]] footer | |

## Operations
| Op | Name | Triggered from | Reads / writes | Input → output | Errors |
|---|---|---|---|---|---|
| O1 | Web login | S1 · F17 | E4 | email, password → token, role, scope | 401, 423 locked |
| O2 | Dashboard summary | S2 · F12 | E8, E12, E16, E26 | scope filters → KPIs, [[G3 When Payments Stop#Ageing\|ageing]], field map points | 403 out of scope |
| O3 | List case queue | S3 · F2, F3 | E8, E9 | filters, sort → page of [[G7 Rules That Protect Borrowers#Data Masking\|masked]] cases | 403 |
| O4 | Get case | S4, S15 · F5 | E8–E16, E19, E27 | id → case + timeline + compliance results | 404, 403 |
| O5 | Override channel | S4 · F3 | E8, E22 | channel, reason → case | 409 version conflict |
| O6 | Send nudge | S4 · F8, F15 | E11, E28, E21, E22 | channel, template → attempt (SENT/BLOCKED + rule) | 422 blocked, 503 channel off |
| O7 | Create [[G5 Paying Back#Payment Link\|payment link]] | S4, S19 · F9 | E15, E22 | amount → short_url, [[G5 Paying Back#QR Code Payment\|QR]] payload | 409 duplicate reference_id |
| O8 | [[G7 Rules That Protect Borrowers#Audit Trail and Evidence Pack\|Evidence pack]] | S4 · F15 | E11, E12, E16, E18, E22, E27 | id → PDF/JSON incl. chain verification | 404 |
| O9 | Unmask borrower field | S4 · F17 | E6, E22 | field, reason → value (L2+ only) | 403 |
| O10 | Case live updates | S4 · F5 | E8 | id → SSE stream of status events | — |
| O11 | Run allocation | S5 · F4, F15 | E5, E8, E10 | scope, method → proposed assignments | 422 infeasible |
| O12 | Reassign | S5 · F4 | E10, E8, E22 | case_ids, agent_id → allocations | 422 agent ineligible |
| O13 | List agents | S5 · F4 | E5 | scope → load, capacity, [[G7 Rules That Protect Borrowers#IIBF Certificate\|IIBF]] status | — |
| O14 | List escalations/disputes | S6 · F11 | E19, E20 | filters → items | — |
| O15 | Act on escalation | S6 · F11 | E20, E22 | next_action / assignee → escalation | 409 |
| O16 | Resolve dispute | S6 · F11 | E19, E22 | resolution → dispute | 409 |
| O17 | Get/update compliance rule | S7 · F15 | E21, E22 | params → rule | 422 invalid params |
| O18 | Toggle channel | S7 · F8 | config, E22 | channel, enabled → state | — |
| O19 | List learning proposals | S8 · F14 | E25 | → proposals with before/after | — |
| O20 | Decide proposal | S8 · F14 | E25, E22 | APPROVE/REJECT, note → proposal | 403 below L1 |
| O21 | Update [[G3 When Payments Stop#Default and Default Classification\|default rule]] | S8 · F18 | E24, E8, E22 | expression → new version + reclassified count | 422 |
| O22 | Sentiment aggregates | S9 · F19 | E26 | level, key → aggregates + reasons | — |
| O23 | [[G6 Measuring Collections#Agent Performance and Fair Leaderboards\|Leaderboard]] | S10, S22 · F13 | E5, E16, E11 | scope, period → ranks with event links | — |
| O24 | List audit events | S11 · F16 | E22 | filters → events | — |
| O25 | Verify chain | S11 · F16 | E22 | range → ok / first broken seq | — |
| O26 | Import accounts | S12 · F1 | E6, E7, E8, E9 | file → created, updated, rejected[] | 400 schema |
| O27 | Agent device login | S13 · F17 | E4 | OTP (first time) / device PIN → token | 401, 409 other device |
| O28 | Sync pull | S14, S21 · F7 | E8–E14, E21, E28 | cursor → changes + rule table + new cursor | 410 cursor expired → full resync |
| O29 | Start bridged call | S15, S17 · F21, F15 | E11, E27, E22 | case_id → call session (number never returned) | 422 window, 503 bridge |
| O30 | Push changes | S16, S17, S18, S19, S20, S21 (queued offline actions) · F7, F6, F11, F20, F9, F15 | E12, E13, E14, E11, E16, E23, E22 | [{idempotency_key, type, payload}] → per-change result (APPLIED, DUPLICATE, REJECTED_REASSIGNED, FLAGGED_VIOLATION) | partial results; never all-or-nothing across changes |
| O31 | Upload note audio | S18 · F20 | E13 | audio blob, note_id → stored; transcript later | 413 too large |
| O32 | Confirm cash deposit | S4 · F9, F10 | E16, E8, E18 | payment_id, bank_ref → CONFIRMED + receipt | 409 already confirmed |
| O33 | Razorpay webhook | X1 · F10 | E17, E16, E8, E14, E18, E11 | raw body + signature → 200 | 400 bad signature; 200 duplicate (no-op) |
| O34 | [[G5 Paying Back#Reconciliation\|Reconciliation]] poll (job) | scheduler · F10 | E15, E16 | → payments posted via the same path as O33 | — |
| O35 | PTP breach job | scheduler · F11 | E14, E20 | → BROKEN + escalations | — |
| O36 | Learning job (nightly) | scheduler · F14 | E9, E16, E25 | → proposals | — |
| O37 | [[G7 Rules That Protect Borrowers#Data Retention\|Retention]] job | scheduler · F17, F16 | E27, E22, E6 | → purges with tombstones | — |
| O38 | Sentiment batch | scheduler · F19 | E13, E11, E14, E26 | → labels + aggregates | — |
| O39 | AI score | core → AI · F2 | E9 | features → score, reasons | 503 → v1 [[G4 Collecting the Money#Risk Score and Scorecard\|scorecard]] |
| O40 | AI transcribe | core → AI · F20 | E13 | audio, language → transcript | 503 → fallback STT |
| O41 | AI sentiment | core → AI · F19 | — | texts[] → labels[] | 503 → retry later |
| O42 | List org units (scope tree) | S2 · F22 | E1, E2, E3 | → lender / portfolio / region / branch tree for filters | — |
| O43 | Generate synthetic portfolio | S12 · F23 | E6, E7, E8 | size, states, seed → counts (labelled synthetic) | 409 if real data present |
| O44 | Set scoped simulated time | S12 · F23 | E22 | case_id, simulated_now → banner state; logged next to real time | 403 outside demo mode |

## Suggested endpoints (draft)
| Op | Endpoint |
|---|---|
| O1 / O27 | `POST /api/auth/login` · `POST /api/auth/device-login` |
| O2 | `GET /api/dashboards/summary` |
| O3 / O4 / O10 | `GET /api/cases` · `GET /api/cases/{id}` · `GET /api/cases/{id}/events` (SSE) |
| O5 | `POST /api/cases/{id}/channel-override` |
| O6 | `POST /api/cases/{id}/nudges` |
| O7 | `POST /api/cases/{id}/payment-links` |
| O8 | `GET /api/cases/{id}/evidence-pack?format=pdf|json` |
| O9 | `POST /api/borrowers/{id}/unmask` |
| O11 / O12 / O13 | `POST /api/allocations/run` · `POST /api/allocations/reassign` · `GET /api/agents` |
| O14 / O15 / O16 | `GET /api/escalations` · `POST /api/escalations/{id}/actions` · `POST /api/disputes/{id}/resolve` |
| O17 / O18 | `GET|PUT /api/compliance-rules/{id}` · `PUT /api/channels/{channel}` |
| O19 / O20 / O21 | `GET /api/learning/proposals` · `POST /api/learning/proposals/{id}/decision` · `PUT /api/portfolios/{id}/default-rule` |
| O22 / O23 | `GET /api/sentiment?level=state|city|borrower` · `GET /api/leaderboard` |
| O24 / O25 | `GET /api/audit-events` · `POST /api/audit-events/verify` |
| O26 | `POST /api/imports` (multipart) |
| O28 / O30 | `GET /api/sync/pull?cursor=` · `POST /api/sync/push` |
| O42 | `GET /api/org-units` |
| O43 / O44 | `POST /api/demo/seed` · `PUT /api/demo/simulated-time` (demo mode only) |
| O29 | `POST /api/calls` |
| O31 | `PUT /api/notes/{id}/audio` |
| O32 | `POST /api/payments/{id}/deposit-confirmation` |
| O33 | `POST /api/webhooks/razorpay` |
| O39–O41 (AI service) | `POST /ai/score` · `POST /ai/transcribe` · `POST /ai/sentiment/batch` |

## External API calls
| X-id | Calls | Essentials | Auth / limits |
|---|---|---|---|
| X1 Razorpay | Create payment link (`POST /v1/payment_links`), fetch link status (poller); webhook events `payment_link.paid`, `payment_link.partially_paid`, `payment_link.expired`, `payment_link.cancelled` | `reference_id` unique (≤ 40 chars) = [[G1 Money and Loans#Instalment\|instalment]] id; verify HMAC-SHA256 of the raw body with the webhook secret; dedupe on `x-razorpay-event-id`; test [[G5 Paying Back#UPI (Unified Payments Interface)\|UPI]] `success@razorpay` | Basic auth with key id/secret; webhook disabled after 24 h of failures; no ngrok or localhost URLs (RR [44]–[48], [83]) |
| X3 WhatsApp Cloud API | `POST /{phone-number-id}/messages` with an approved [[G7 Rules That Protect Borrowers#WhatsApp Business Policy\|UTILITY template]] | Opt-in recipients only; 5 verified test numbers | Bearer token; per-message template pricing (RR [50][51]) |
| X4 SMS gateway | `POST /message` on the phone app's API | Allow-list of team numbers only | Basic auth (RR [52]) |
| X5 Brevo | `POST /v3/smtp/email` | Verified sender | API key; 300/day (RR [54]) |
| X6/X16 STT | Local FastAPI; Sarvam REST as a fallback | Language code per note | Local / API key, ₹100 credit (RR [59]) |

## Auth and roles
| Capability | AGENT | L2 | L1 | EXEC |
|---|---|---|---|---|
| Own worklist, act on own cases (O28–O31) | ✓ | — | — | — |
| View cases in scope (O3, O4) | own only | branch/team | region | all (read) |
| Send nudge, payment link, override channel (O5–O7) | — | ✓ | ✓ | — |
| Unmask a borrower field (O9) | ✗ | ✓ (logged) | ✓ (logged) | ✗ |
| Allocation and reassignment (O11–O13) | — | ✓ | ✓ | — |
| Escalations and disputes (O14–O16), cash deposit (O32) | — | ✓ | ✓ | — |
| Compliance rules, channels, default rule, model decisions (O17–O21) | — | — | ✓ | — |
| Dashboards (O2), sentiment (O22), leaderboard (O23) | own progress | ✓ | ✓ | ✓ |
| Audit log (O24, O25), evidence pack (O8) | — | ✓ | ✓ | ✓ |

Seniority order follows A2 (Agent < L2 < L1 < Exec) and is configurable. **Demo auth shortcut:** seeded users with fixed passwords, labelled as demo accounts.

## Edge cases
| Case | Expected behaviour |
|---|---|
| Same import file twice | 0 created; rows updated; [[G3 When Payments Stop#DPD (Days Past Due)\|DPD]] recomputed (O26) |
| Duplicate or replayed webhook | 200 no-op via the E17 unique key (O33) |
| Bad webhook signature | 400; audit event; nothing posted |
| Webhook endpoint down for hours | Poller posts through the same idempotent path (O34) |
| Same push retried after a timeout | `DUPLICATE` per change via the E23 unique key (O30) |
| Push for a case reassigned while offline | `REJECTED_REASSIGNED`; notes kept and routed to the new owner; local copy read-only |
| Offline action outside the [[G7 Rules That Protect Borrowers#Contact Window\|contact window]] | Blocked on the device; if it happened anyway, `FLAGGED_VIOLATION` on sync + E20 escalation |
| Phone clock changed | Compare GPS time and device time; a mismatch is flagged |
| First visit before 24 h notice | Blocked; "visitable from" shown (S14, S16) |
| Borrower with 3 loans | Caps count per E6 borrower, not per E7 loan |
| Cash payment | PROVISIONAL → nudges paused → O32 deposit confirmation → PAID; ≥ ₹2,00,000 rejected |
| [[G5 Paying Back#Partial Payment\|Partial payment]] | PTP → PARTIALLY_KEPT; case stays open with the remaining dues |
| Two managers edit the same case | Optimistic lock on `version` → 409, then reload |
| Empty, malformed or huge import | 400 schema with per-row errors; size limit (TBD — owner decision needed: max rows) |
| Non-Latin or mixed-script note text | Stored as UTF-8; sentiment handles code-mixed text; transcript keeps its language tag |
| No GPS fix indoors | Last-known fix with accuracy; flagged, never faked |
| Channel disabled (e.g. WhatsApp) | 503 for that channel; orchestrator falls back per the template channel order |

## Seed / demo data
| Data | Source | Notes |
|---|---|---|
| 1 lender, 2 portfolios (PL, MFI), 3 states, 6 branches | Hand-written seed | Labelled "synthetic" |
| 2,000 borrowers and loans | Faker `en_IN` (X9) + DPD/EMI generator | State stress seeded from cited figures (e.g. [[G2 Who Lends and Who Sets the Rules#Credit Bureau and Credit Score\|CRIF]] [[G6 Measuring Collections#PAR (Portfolio at Risk)\|PAR]] by state, RR [6]) |
| 10 agents (incl. 1 uncertified, 1 in the grace period) | Seed | Exercises the IIBF filter |
| Payment events | Razorpay [[G5 Paying Back#Test Mode and Sandbox\|test mode]] (X1) | Test UPI ids |
| ~50 voice notes (hi, mr, en) | Recorded by the team from friends and family, with consent | Used only for the WER measurement |
| Training data for score v2 | Home Credit (X8) | Licence ⚠ check |
| Pin-code centroids | data.gov.in directory (X15) | Coordinates ⚠ to verify |
