---
type: technical-doc
doc: 11
status: locked
owner: AI
updated: 2026-12-17
tags: [technical]
---

# Event Catalogue

> **Status: locked (written by AI on 2026-12-06; §5 settled 2026-12-07). Locked by the owner on 2026-12-07 ([[Decision Log]]).** Any remaining **proposed** marker was accepted at lock (lock grilling Q56). Rules: [[Conventions]]. [[State Machines]] is the source for every transition; each transition there has its event here (checked 2026-12-07). The envelope, transport, retry and dead-letter rules in §1 and §3 were decided on 2026-12-07 ([[Decision Log]]).

**What it settles:** Events the system emits and what reacts to each.

**Written from:** requirement notes §3 and §4 · [[R21 Shared Case Record]] (statuses) · [[R15 Audit and Compliance]] (audit) · [[Architecture]] · [[Offline Sync Spec]]

## 1. Conventions

### Two kinds of reaction

The difference matters for correctness.

1. **Same-transaction effects.** The effect commits with the change, or neither does. These are listed in the requirement rules, never deferred to a consumer, and are **not** events in this catalogue. Examples:
   - payment confirmed → ledger post, lower overdue amount, case `PAID`, promise update, receipt queued, nudges stopped, audit event ([[R10 Payment Confirmation|R10]]-BR1);
   - every change → its audit event ([[R15 Audit and Compliance|R15]]-BR3).
2. **After-commit events.** These are published only after the transaction commits, so no consumer ever sees an uncommitted state. Consumers react to them on their own time: sending a message, rescoring, pushing to a browser. This catalogue lists these.

### Naming

`<entity>.<past-tense verb>`, lower snake case, for example `case.status_changed`, `promise.broken`, `payment.confirmed`. One event type per fact. Consumers filter by type and never parse free text.

### Envelope

| Field | Meaning |
|---|---|
| `event_id` | UUID; consumers dedupe on it |
| `type` | The event name |
| `schema_version` | Integer; bumped on a breaking payload change |
| `lender_id` | Every event belongs to one lender ([[R22 Mobile-First Auditable Scalable\|R22]]-BR3) |
| `entity`, `entity_id` | What changed |
| `case_id`, `case_version` | Where relevant; the version after the change ([[R21 Shared Case Record\|R21]]-BR9) |
| `actor_id`, `actor_role` | User, `SYSTEM` or `AI_WORKER` |
| `real_time` | Server UTC |
| `simulated_time` | Demo mode only ([[R15 Audit and Compliance\|R15]]-BR2) |
| `audit_seq` | The `seq` of the audit event written with the change, linking the event to the chain |
| `payload` | IDs, codes and masked values only; **never raw personal data** (R15-BR2, [[R16 Security and Privacy\|R16]]-BR1) |

### Transport

1. **Write:** the change, its audit event and its domain event rows go in the **same transaction**. The domain event rows go into an `event_outbox` table.
2. **Wake:** after commit, PostgreSQL `NOTIFY` wakes the dispatcher. `NOTIFY` is delivered only after commit, and a payload must stay under 8000 bytes, so the notification carries IDs only ([[R21 Shared Case Record|R21]] §5, [[Sources#^src-205|205]]).
3. **Deliver:** the dispatcher delivers to each consumer. Live browser updates go out over SSE `O10` ([[R21 Shared Case Record|R21]]-BR7).

### Ordering

- **Per case:** events for one case are delivered in `audit_seq` order.
- **Across cases:** no order is promised. A consumer that needs the current state reads it, rather than trusting event order.

## 2. Events

The **Req** column gives the requirement IDs. Consumers marked **SSE** push to open web sessions (target: visible within 2 s of commit, R21-BR7). "Sync" means the change reaches phones on their next pull ([[Offline Sync Spec#3. Pull and push]]); phones do not subscribe to events.

### Intake, scoring and routing

| Event | Emitted when | Payload (beyond the envelope) | Producer | Consumers | Req |
|---|---|---|---|---|---|
| `import.completed` | Batch reaches `COMPLETED` | counts created / updated / closed / rejected | Intake | Scoring (rescore touched cases); W15 | R1 |
| `import.failed` | Whole file rejected | reason | Intake | W15 | R1 |
| `case.created` | New case from intake | bucket, DPD | Intake | Scoring | R1, R21 |
| `case.reopened` | `PAID`/`CLOSED` account overdue again | previous status | Intake | Scoring; Track; SSE | R21-BR6 |
| `case.status_changed` | Any R21-BR2 transition | from, to, cause | Any owner of a transition | SSE; nudge orchestrator (re-check stops); dashboards; sync | R21 |
| `case.asset_tag_changed` | DPD ageing moves SMA/NPA | from, to | DPD ageing job | Scoring; default-rule job | R18-BR1 – BR3 |
| `score.calculated` | A new score row is written (R02-BR6 triggers) | score, band, reasons[], `model_version_id`, `source` (AI/rules) | Scoring v1 (API) or AI worker | Track decision; SSE (queue); learning labels | R2, R24 |
| `case.default_flag_changed` | Rule job sets or clears the flag | rule version, set/cleared | Default-rule job | Track decision; SSE | R18-BR4, BR5 |
| `case.track_changed` | `UNROUTED/DIGITAL → FIELD`, or override | from, to, cause (auto / override / opt-out / day 14 / 2nd broken promise) | Track decision | Nudge orchestrator (start or stop the cadence); allocation (case enters or leaves the pool); SSE | R3-BR2, BR3 |
| `track.override_set` / `track.override_cleared` | L2/L1 pins or unpins a track | reason code, pinned until | Track | SSE | R3-BR4 |
| `default_rule.changed` | L1 confirms a new rule version | version | W11 | Default-rule job (re-evaluate the portfolio) | R18-BR4 |

### Allocation

| Event | Emitted when | Payload | Producer | Consumers | Req |
|---|---|---|---|---|---|
| `allocation.proposed` | "Run allocation" finishes | count, needs-attention count | Allocation | W05 | R4-BR8 |
| `allocation.confirmed` | L2 confirms (`PROPOSED → ACTIVE`) | agent, `visitable_from` | Allocation | Nudge orchestrator (`AGENT_ASSIGNED` notice); sync (case reaches the phone); SSE | R4-BR8, BR9, R8-BR5 |
| `allocation.ended` | `ACTIVE → ENDED` (reassigned, paid, closed, agent deactivated) | reason | Allocation | Sync (phone copy read-only, then removed); SSE | R4-BR11 – BR13 |
| `allocation.reassign_suggested` | No field activity for 7 days | case, agent | Daily job | W05 ("Needs attention") | R4-BR11 |

### Contact, Guard and nudges

| Event | Emitted when | Payload | Producer | Consumers | Req |
|---|---|---|---|---|---|
| `guard.blocked` | Compliance Guard refuses an action | rule_ids[], action | Guard | SSE (block banner); counted in dashboards | R15-BR5 |
| `guard.flagged_violation` | Offline action breaks a hard block on sync | rule_ids[] | Sync | Escalation (open, cause `LATE_VIOLATION`); W07 | R15-BR5 |
| `contact.scheduled` / `contact.deferred` | Cadence step created / moved to the next window opening | template key, channel, send_after | Nudge orchestrator | Send loop | R8-BR3, BR4 |
| `contact.sent` / `contact.delivered` / `contact.read` | Channel reports | channel, message ID | Channel adapters | Case status (`OPEN → IN_PROGRESS` on first delivery); timeline (SSE) | R8, R21-BR2 |
| `contact.failed` | Channel reports failure | channel, error | Channel adapters | Nudge orchestrator (fallback: a new attempt on the next allowed channel) | R8-BR1 |
| `contact.unknown` | A send call timed out, so it may still have sent | channel | Channel adapters | Nudge orchestrator: **no fallback** until a status callback arrives or the next send-loop run, so one step never goes out on two channels ([[Integration Specs#Timeouts and retries]]) | R8-BR1 |
| `contact.cancelled` | Stop condition met at send time | rule_ids[] | Nudge orchestrator | Timeline | R8-BR6 |
| `contact.simulated` | Demo send to a number off the allow-list | | Nudge orchestrator | W18 demo inbox | R8-BR8 |
| `optout.received` | `STOP` reply (SMS `sms:received`, WhatsApp `messages[]`) or email unsubscribe (our own signed link, or Brevo `unsubscribed`) | channel | Channel adapters; unsubscribe endpoint | Nudge orchestrator (nothing more on that channel; required notices go on the next channel not opted out); Track (all enabled channels opted out → `FIELD`) | R8-BR6, R3-BR3 |
| `message.received` | Any other borrower reply by SMS or WhatsApp | channel, message ID | Channel adapters | Sentiment (`E41`, [[R19 Sentiment View\|R19]]-BR1); timeline | R19-BR1 |
| `call.completed` | Bridged call ends (mock in v1) | duration, recording ID, `retain_until` | Telephony adapter | Timeline; outcome form (M06); dashboards (call minutes) | R15-BR5, [[Integration - Telephony]] |

### Field work

| Event | Emitted when | Payload | Producer | Consumers | Req |
|---|---|---|---|---|---|
| `visit.recorded` | A check-in is applied from sync | accuracy band, flags[], `fix_source` | Sync | Case status (`IN_PROGRESS`); Scoring; SSE (live map within 5 s, R12-AC3) | R6, R2-BR6 |
| `visit.flagged` | Visit has `FAR` / `MOCK_LOCATION` / `CLOCK_MISMATCH` / no fix | flags[] | Sync | W09 review queue | R6-BR4 – BR6 |
| `visit.reviewed` | L2 marks `ACCEPTED` or `QUERIED` | result, note | W09 | Timeline | R6-BR9 |
| `outcome.logged` | Call or visit outcome applied | who reached, result code | Sync | Scoring; case status; forms for promise, payment or dispute already applied by their own rows | R5-BR7, R2-BR6 |
| `mfi_meeting.recorded` | Attendance applied | attended | Sync | Guard (microfinance gate counter) | R15-BR6 |

### Promises, escalations, disputes

| Event | Emitted when | Payload | Producer | Consumers | Req |
|---|---|---|---|---|---|
| `promise.created` | Promise recorded (phone or L2) | amount, due date, replaced promise | Sync / W04 | Case status (`PTP`); nudge orchestrator (pause; schedule `PTP_DUE`); Scoring | R11-BR1, R8-BR6 |
| `promise.kept` / `promise.partially_kept` / `promise.broken` / `promise.cancelled` | Judged by payment or by the hourly breach job | confirmed total | Payments / breach job | Scoring; case status (`PTP → IN_PROGRESS` when broken); escalation (2nd broken in 60 days); agent follow-up task (gap `G9`); nudge orchestrator (resume); SSE | R11-BR3 – BR5 |
| `escalation.opened` | Broken-promise repeat, overdue task, late violation, flagged visit, rejected deposit, deposit overdue, cure held | cause, owner, due | Various | W07 badge; SSE | R11-BR5, R10-BR5, R15-BR5 |
| `escalation.moved_up` | Not actioned in 3 days | new owner | Escalation ageing job | W07 | R11-BR6 |
| `escalation.actioned` | Owner records the next action | next action | W07 | Timeline | R11-BR6 |
| `escalation.closed` | Owner closes it once the case has left the state that raised it, or the case becomes `PAID` or `CLOSED` | closed by | W07 / case status | Timeline; W07 badge | R11 §4 |
| `task.created` | Promise broken or partly kept | kind, due | Breach job | Agent worklist (sync); SSE | R11-BR5 |
| `task.done` | A call or visit outcome is logged on the case after the task was created | outcome ID | Sync | Timeline | R11-BR5 |
| `task.escalated` | Task still open at its due time | | Breach job | Escalation (open, cause `TASK_OVERDUE`) | R11-BR5 |
| `dispute.opened` | Dispute recorded | type, owner | Sync / W04 | Case status (`DISPUTED`); nudge orchestrator (stop all); contact block for the agent on `AGENT_CONDUCT`; retention (`legal_hold` where applicable) | R11-BR7, BR8 |
| `dispute.moved_up` | Open more than 7 days | new owner | Dispute ageing job | W07 | R11-BR8 |
| `dispute.resolved` | Owner resolves | outcome | W07 | Case status (`PTP` if a promise made during the dispute is still open, otherwise the earlier status); `legal_hold.changed` (cleared unless another dispute is open); nudge orchestrator (resume if allowed) | R11-BR8, R21-BR2 |

### Money

| Event | Emitted when | Payload | Producer | Consumers | Req |
|---|---|---|---|---|---|
| `payment_link.created` / `.expired` / `.cancelled` | Link lifecycle | `reference_id`, amount | Payments | Timeline; poller list | R9-BR2 |
| `payment.provisional_recorded` | Cash applied from sync | amount, deposit due time | Sync | Nudge orchestrator (pause); W08 list; deposit-deadline timer | R9-BR5, R8-BR6 |
| `payment.confirmed` | Webhook, poller (`POLL`) or L2 deposit confirm. Ledger, status, promise, nudge stop and audit are **same-transaction** | amount, source, partial / full | Payments | Receipt sender (FINAL receipt; `PAYMENT_RECEIVED`); Scoring; SSE (`PAID` within 5 s end to end); leaderboard and dashboards | R10-BR1, R21-BR7 |
| `payment.rejected` | L2 rejects a cash deposit | amount (the reason is free text, so it stays on the payment and the audit event) | W08 | Nudge orchestrator (resume); escalation to L1 | R10-BR5 |
| `deposit.overdue` | Cash not confirmed by 12:00 next working day | | Deposit-deadline job | Escalation to L2 | R10-BR5 |
| `webhook.unmatched` | Event for a link not yet committed | gateway IDs | Payments | Poller (matches it later) | R10-BR2 |

### Notes, sentiment, learning

| Event | Emitted when | Payload | Producer | Consumers | Req |
|---|---|---|---|---|---|
| `note.captured` | Text note or voice-note JSON applied | language, consent flag | Sync | Timeline; sentiment input (text) | R20 |
| `note.audio_uploaded` | Audio received and hash confirmed | SHA-256 | Sync | STT job queue (AI worker); phone deletes audio on the next pull | R20-BR5, R7-BR8 |
| `note.transcribed` / `note.transcription_failed` | STT job ends (3 retries) | language, model version | AI worker | Timeline; SSE; sentiment input | R20-BR6 |
| `note.corrected` | Agent edits within 7 days (online only, `O59`) | version | API | Timeline | R20-BR7 |
| `sentiment.batch_completed` | Nightly or "Run now" batch ends | count, model or rules | AI worker | Sentiment views; watch-list check | R19-BR6, BR4 |
| `learning.labels_written` | Nightly label job | count | AI worker | Weekly proposal trigger (≥ 200 new labels) | R14-BR1, BR2 |
| `learning.proposal_created` | Weekly job or "Run now" | kind, summary | AI worker | W11 | R14-BR2, BR4 |
| `learning.proposal_decided` | Approved, rejected or expired (14 days) | decision, approver | W11 / expiry job | On approval: Scoring (rescore all open cases with the new version) | R14-BR5 |

### Access, rules and retention

| Event | Emitted when | Payload | Producer | Consumers | Req |
|---|---|---|---|---|---|
| `device.registered` / `device.revoked` | Registration or revoke | device ID | Auth / W16 | Sync (revoked device wipes on next contact); L2 warning if unsent rows | R17-BR6, R7-BR4 |
| `user.changed` | Create, edit, deactivate | role, change | W16 | Allocation (deactivated agent's cases return to unassigned) | R17-BR5, R4-BR11 |
| `rule.changed` | Compliance rule, channel switch, cap, threshold or weights version saved | rule, old → new version | W10 / W11 / W13 | Phones (rule table on next pull); nudge orchestrator; Guard cache | R15, R3-BR2, R13-BR1 |
| `retention.purged` | Daily purge tombstones a record | type, count | Retention job | Dashboards (counts only) | R16-BR2, R15-BR4 |
| `legal_hold.changed` | Hold set or cleared | case | Disputes / W04 | Retention job | R16-BR2 |
| `simulated_time.set` | L1 sets simulated time (demo mode) | new value | W15 | Every timed job; banner (SSE) | R23-AC3 |
| `export.created` | Evidence pack, audit or CSV export | kind | W04 / W14 / W17 / W19 | — (audit only) | R15-BR9 |

### Timed jobs that emit the events above

| Job | Interval | Emits | Req |
|---|---|---|---|
| Payment poller | every 5 min | `payment.confirmed` (source `POLL`) | R10-BR4 |
| Promise breach job | every hour | `promise.*` | R11-BR4 |
| Escalation ageing | hourly | `escalation.moved_up` | R11-BR6 |
| Dispute ageing | hourly | `dispute.moved_up` | R11-BR8 |
| Deposit deadline | hourly | `deposit.overdue` | R10-BR5 |
| Nudge send loop | every minute | `contact.*` | R8-BR3, BR4 |
| DPD ageing and rescore | nightly | `case.asset_tag_changed`, `score.calculated` | R2-BR6, R18 |
| Default-rule job | nightly and on rule change | `case.default_flag_changed` | R18-BR4 |
| No-activity check | daily | `allocation.reassign_suggested` | R4-BR11 |
| Retention purge | hourly, with the jobs above; also when `O44` moves the demo clock | `retention.purged` | R16-BR2 |
| Sentiment batch | nightly (never alongside STT) | `sentiment.batch_completed` | R19-BR6 |
| Learning labels / proposal | nightly / weekly (Sunday night) | `learning.*` | R14-BR2 |
| Agency list reminder | daily | (W17 reminder) | R15-BR10 |

## 3. Failure handling

**Inbound events from outside services.** Each has its own deduplication key, enforced by a UNIQUE constraint:

| Source | Dedupe key | Order | If we were down |
|---|---|---|---|
| Razorpay webhook | `x-razorpay-event-id`; plus `gateway_payment_id` across webhook and poller | Link status only moves forward; `paid` is final | Razorpay retries for 24 h, then disables the webhook; the poller covers the gap ([[R10 Payment Confirmation\|R10]]-BR2 – BR4) |
| SMS gateway webhook | `messageId` + event | Later status wins only if it moves forward (`sent → delivered`) | Status stays `SENT` ([[Integration - SMS]]) |
| Brevo webhook | `message-id` + `event` ([[Integration - Email]] §9; time field `ts_event`; Brevo sends no unique event ID, [[Sources#^src-230\|230]]) | Same | Status stays `SENT` |
| WhatsApp Cloud API status | WAMID + `status` ([[Sources#^src-229\|229]]) | Same | Status stays `SENT` |
| Incoming SMS or WhatsApp message | SMS `messageId`; WhatsApp message `id` (WAMID) | Arrival order | SMS: lost while the gateway cannot reach us; WhatsApp: Meta retries (keys kept 7 days) |
| Agent app push | `client_uuid` | Capture order per device | Phone retries ([[Offline Sync Spec#2. Outbox queue]]) |

**Signatures:** inbound webhooks are verified before parsing. Razorpay sends an HMAC over the raw body, and the SMS gateway sends HMAC-SHA256 over body + timestamp ([[Sources#^src-228|228]]). Meta sends `X-Hub-Signature-256: sha256=…`, an HMAC-SHA256 of the raw body keyed with the app secret, and its endpoint answers the `hub.verify_token` / `hub.challenge` handshake ([[Integration - WhatsApp]]). Webhook dedupe keys are kept at least **7 days**, the longer of Meta's two stated retry periods. A bad signature returns `400` and changes nothing.

**Internal after-commit events:**
- **At least once:** delivery is retried. Each consumer records the `event_id`s it has processed, so a redelivered event is a no-op.
- **Retries:** a failing consumer is retried with backoff (1 min, 5 min, 30 min, then hourly) up to 24 h.
- **Dead letter:** after that the event is marked `DEAD` for that consumer and shown in an admin list. Other consumers are not affected.
- **No lost events:** they stay in `event_outbox` until every consumer has processed them or marked them dead. Restarting the API loses nothing.
- **Event payloads never carry raw personal data,** so a dead event never leaks it (R15-BR2).

**Live updates:** if a browser misses SSE messages, it resumes with `Last-Event-ID` ([[Sources#^src-207|207]]). If the gap is too old, it reloads the case. The version check (`409`) stops stale edits either way.

## 4. Audit

**The audit trail is not built from these events.** The audit event is written **in the same transaction** as the change, into the per-lender hash chain ([[R15 Audit and Compliance|R15]]-BR3). So the trail cannot miss a change even if event delivery fails. The domain event points to its audit row through `audit_seq`.

| R15-BR1 logged action | Audit row written by | Matching domain event |
|---|---|---|
| Every state-changing command, including each applied sync row and each job's changes | The command's transaction | The relevant event in §2 |
| Login, failed login, logout, device registration and revoke | Auth | `device.*` (no event for logins) |
| Every Compliance Guard decision on an outbound contact, `ALLOW` and `BLOCK` | Guard | `guard.blocked` (no event for `ALLOW`) |
| Every unmask, with its reason | Masking service | none (audit only) |
| Every evidence-pack or audit export | Export | `export.created` |
| Every rule, role or channel change | Config commands | `rule.changed`, `user.changed` |
| Retention purge | Retention job (tombstone keeps `payload_hash`, R15-BR4) | `retention.purged` |

Plain reads of masked data are not audited (R15-BR1). Out-of-scope `403`s are not audited, except unmask or export attempts ([[R17 Role Permissions|R17]]-BR4).

## 5. Open questions

- [x] **Envelope, transport and retry policy:** §1 and §3 propose a transactional `event_outbox` table, `NOTIFY` and a dispatcher with per-consumer dedupe, a 24-hour retry window and a dead-letter list. No note decides these. Owner to confirm, and record the decision in [[Decision Log]] with the live-update transport question in [[Architecture#8. Open questions]].
  - **Decided 2026-12-07:** accepted as written in §1 and §3; recorded in [[Decision Log]] with the live-update transport.
- [x] **Unsourced intervals:** the escalation-ageing, dispute-ageing, deposit-deadline and send-loop intervals in §2 are proposals; the rules give only the deadlines.
  - **Decided 2026-12-07:** accepted: escalation ageing hourly, dispute ageing daily, deposit deadline hourly, send loop every minute.
- [x] **Match State Machines:** when [[State Machines]] is written, check every transition there has an event here, and remove events it does not support.
  - **Decided 2026-12-07:** checked 2026-12-07. Added `task.created`, `task.done`, `task.escalated`; split `escalation.actioned` and `escalation.closed`; `dispute.resolved` now drives `legal_hold.changed` (no separate hold-cleared event). Events not used by [[State Machines]] feed other consumers and stay.

Vault-wide questions go in [[Open Questions]].
