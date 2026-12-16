---
type: technical-doc
doc: 7
status: locked
owner: AI
updated: 2026-12-16
tags: [technical]
---

# State Machines

> **Status: locked (written by AI on 2026-12-06 from the locked requirement notes; §6 settled 2026-12-07). Locked by the owner on 2026-12-07 ([[Decision Log]]).** Rules: [[Conventions]]. Every transition below cites the locked rule that allows it. The transitions in §6 were decided by the owner on 2026-12-07 and recorded in the requirement notes; any remaining **proposed** marker was accepted at lock. Where this note and a locked note disagree, the locked note wins.

**What it settles:** The lifecycle of a case, a payment and a promise to pay.

**Written from:** requirement notes §4 · [[R21 Shared Case Record]] (case statuses) · [[R10 Payment Confirmation]] · [[R11 Promise-to-Pay and Escalation]]

**Related:** [[Event Catalogue]] (the **Event** column below uses its names) · [[Offline Sync Spec]] · [[Data Model and Data Dictionary]] · [[Business Rules Catalogue]]

**Reading the tables:**
- **Who:** `SYS` is the server (a command, a webhook or a timed job); `AGENT (sync)` is an action captured on the phone and applied when the outbox is pushed.
- **Every transition** writes its audit event in the same transaction ([[R15 Audit and Compliance|R15]]-BR1, BR3) and, for a case, bumps `case.version` ([[R21 Shared Case Record|R21]]-BR10). These two side effects are not repeated in each row.

## 1. Case

The case status is `E8.status`. Statuses: `OPEN`, `IN_PROGRESS`, `PTP`, `DISPUTED`, `PAID`, `CLOSED` (R21-BR1). **Open statuses** are the first four. Status changes only by server command; no screen edits it directly (R21-BR1).

```mermaid
stateDiagram-v2
  [*] --> OPEN: intake creates case
  OPEN --> IN_PROGRESS: first delivered nudge,<br/>answered call or logged visit
  OPEN --> PTP: promise recorded
  IN_PROGRESS --> PTP: promise recorded
  PTP --> IN_PROGRESS: promise judged or cancelled,<br/>case not paid
  OPEN --> DISPUTED: dispute raised
  IN_PROGRESS --> DISPUTED: dispute raised
  PTP --> DISPUTED: dispute raised
  DISPUTED --> IN_PROGRESS: resolved (status before)
  DISPUTED --> OPEN: resolved (status before)
  DISPUTED --> PTP: resolved (status before)
  OPEN --> PAID: confirmed payments cover overdue
  IN_PROGRESS --> PAID
  PTP --> PAID
  DISPUTED --> PAID
  OPEN --> CLOSED: cured per lender file,<br/>settled, written off
  IN_PROGRESS --> CLOSED
  PTP --> CLOSED
  DISPUTED --> CLOSED: settled, written off
  PAID --> OPEN: re-import shows overdue again
  CLOSED --> OPEN: re-import shows overdue again
```

| # | From | Event | Guard | To | Side effects | Who | Event | Rule |
|---|---|---|---|---|---|---|---|---|
| C1 | (none) | Import row with a new `(lender_id, loan_account_no)` | Row valid | `OPEN` | `track = UNROUTED`; first score; hold-out flag set | SYS | `case.created` | [[R01 Case Intake\|R1]]-BR1, BR5; R21-BR2; [[R14 Learning Loop\|R14]]-BR3 |
| C2 | `OPEN` | First nudge `DELIVERED`, an answered call, or a visit logged | — | `IN_PROGRESS` | — | SYS | `case.status_changed` | R21-BR2 |
| C3 | `OPEN`, `IN_PROGRESS` | Promise recorded | Promise valid ([[R11 Promise-to-Pay and Escalation\|R11]]-BR1) | `PTP` | Cadence pauses; `PTP_DUE` scheduled | AGENT (sync), L2 | `promise.created` | R21-BR2, [[R08 Digital Nudges\|R8]]-BR6 |
| C4 | `PTP` | New promise recorded | Promise valid | `PTP` | Open promise → `CANCELLED` ("replaced") | AGENT (sync), L2 | `promise.cancelled`, `promise.created` | R11-BR1 |
| C5 | `PTP` | Open promise `BROKEN` or `CANCELLED` (not replaced) | Case not `PAID` | `IN_PROGRESS` | Follow-up task to the agent; second broken in 60 days → escalation | SYS (breach job), L2 | `promise.broken`, `case.status_changed` | R21-BR2, R11-BR5 |
| C6 | `PTP` | Open promise `KEPT` or `PARTIALLY_KEPT` and the case is not `PAID` | — | `IN_PROGRESS` (R21-BR2, §6 Q1) | Partially kept → follow-up task | SYS | `promise.kept` / `promise.partially_kept` | R11-BR3, BR5 |
| C7 | `OPEN`, `IN_PROGRESS`, `PTP` | Dispute raised | — | `DISPUTED` | `status_before_dispute` stored; all nudges stop; `AGENT_CONDUCT` blocks the case's agent from contact | AGENT (sync), L2 | `dispute.opened` | R21-BR2, R11-BR7 |
| C8 | `DISPUTED` | Last open dispute resolved | Resolver is the dispute owner | `PTP` if a promise recorded during the dispute is still open, otherwise `status_before_dispute` (R21-BR2, §6 Q8) | Nudges resume if allowed; `legal_hold` cleared unless another dispute is open | Dispute owner | `dispute.resolved` | R21-BR2, R11-BR8 |
| C9 | any open status | Confirmed payments bring `overdue_amount` to 0 or below | Payment confirmed by one of the three R10-BR1 paths | `PAID` | Same transaction: ledger, promise `KEPT`, nudges `CANCELLED`, FINAL receipt queued. Then the case leaves both tracks and its allocation ends | SYS only | `payment.confirmed`, `case.status_changed`, `allocation.ended` | R21-BR2, [[R10 Payment Confirmation\|R10]]-BR1, [[R03 Channel Decision\|R3]]-BR5, [[R04 Allocation\|R4]]-BR11 |
| C10 | any open status | Confirmed payment below the overdue amount | — | unchanged | `overdue_amount` lowered; promise per [[#3. Promise to pay]] | SYS | `payment.confirmed` | R21-BR3 |
| C11 | any open status | Import row with nothing overdue | No provisional cash pending **and** no open dispute | `CLOSED`, `close_reason = CURED_PER_LENDER_FILE` | Allocation ends; nudges cancelled | SYS | `case.status_changed` | R01-BR6 |
| C12 | any open status | Import row with nothing overdue | Provisional cash pending **or** open dispute | unchanged | Flagged to the L2 manager (as an escalation, cause `CURE_HELD`, **proposed**) | SYS | `escalation.opened` | R01-BR6 |
| C13 | any open status | L1 closes the case as settled or written off | Reason given | `CLOSED`, `close_reason = SETTLED` or `WRITTEN_OFF` | Allocation ends; nudges cancelled | L1 | `case.status_changed` | R21-BR2 |
| C14 | `PAID`, `CLOSED` | Import row shows the account overdue again | — | `OPEN` | New DPD and bucket; `track = UNROUTED` (R21-BR6); history kept; same case ID | SYS | `case.reopened` | R21-BR6 |
| C15 | any | Import row identical to the stored one | — | unchanged | None (counted as unchanged) | SYS | — | R01-BR5 |
| C16 | any | Import row for a known key with changed fields | Not C11–C14 | unchanged | Account fields updated; DPD and bucket recomputed; rescore | SYS | `score.calculated` | R01-BR5 |

**Offline actions that arrive late** ([[R21 Shared Case Record|R21]]-BR11): a promise, dispute or visit pushed after the case moved to a status that no longer allows its transition is **stored on the timeline and leaves the status alone**. It is not an error. Example: a promise captured offline arrives after the case became `PAID`; the promise row is kept and the case stays `PAID` (R21-AC7).

## 2. Payment

### Payment (E16)

```mermaid
stateDiagram-v2
  [*] --> PROVISIONAL: cash recorded (sync)
  [*] --> CONFIRMED: webhook or poller (digital)
  PROVISIONAL --> CONFIRMED: L2 enters bank reference
  PROVISIONAL --> REJECTED: L2 rejects (amounts differ)
  CONFIRMED --> [*]
  REJECTED --> [*]
```

| # | From | Event | Guard | To | Side effects | Who | Event | Rule |
|---|---|---|---|---|---|---|---|---|
| P1 | (none) | Cash recorded on the phone | Amount > 0 and ≤ overdue; below the cash limit (phone check) | `PROVISIONAL` | PROVISIONAL receipt on screen, then by SMS or email when online; cadence pauses; promise not judged while pending; deposit deadline set | AGENT (sync) | `payment.provisional_recorded` | [[R09 Payment Collection and Receipt\|R9]]-BR3, BR5; R8-BR6; R11-BR2 |
| P2 | (none) | Cash at or above the limit arrives by sync | — | `PROVISIONAL`, outbox result `FLAGGED_VIOLATION` | Kept (the money was taken); escalation to L2 | SYS | `guard.flagged_violation` | R09-BR3, R15-BR5 |
| P3 | `PROVISIONAL` | L2 enters the bank reference | Payment is in the L2's branch | `CONFIRMED` | Same transaction as C9/C10: ledger, case, promise, FINAL receipt, nudges, audit | L2 | `payment.confirmed` | R10-BR1, BR5 |
| P4 | `PROVISIONAL` | L2 rejects (amounts differ) | — | `REJECTED` | Nudges resume; escalation to L1 | L2 | `payment.rejected` | R10-BR5 |
| P5 | `PROVISIONAL` | Not confirmed by 12:00 the next working day | — | unchanged | Escalation to L2 | SYS (deadline job) | `deposit.overdue` | R10-BR5 |
| P6 | (none) | `payment_link.paid` webhook, or the poller finds a payment not yet posted | `gateway_payment_id` not already posted | `CONFIRMED` (`source = WEBHOOK` or `POLL`) | Same transaction as C9/C10 | SYS | `payment.confirmed` | R10-BR1 – BR4 |

### Payment link (E15)

Links move forward only. Once `PAID`, a later `expired` or `cancelled` event is stored and ignored (R10-BR3). Razorpay's `partially_paid` is avoided by `accept_partial = false` (R09-BR2); if one arrives it is handled like `paid` (R10-BR1).

```mermaid
stateDiagram-v2
  [*] --> CREATED: agent, manager or nudge needs a link
  CREATED --> PAID: webhook or poller
  CREATED --> CANCELLED: a new link for the case
  CREATED --> EXPIRED: expire_by passed
```

| From | Event | To | Rule |
|---|---|---|---|
| (none) | Link created on the lender's Razorpay account; `reference_id` = case ID + attempt number | `CREATED` | R09-BR2 |
| `CREATED` | A new link is created for the same case; the old one is cancelled first (only allowed while `created`) | `CANCELLED` | R09-BR2 |
| `CREATED` | `payment_link.paid` (or `partially_paid`) | `PAID` | R10-BR1 |
| `CREATED` | `payment_link.expired` | `EXPIRED` | R10-BR1 |
| `CANCELLED`, `EXPIRED` | `payment_link.paid`: the borrower paid at the last moment, and the gateway took the money | `PAID`; the payment is posted as usual | R10-BR1, BR3 |
| `PAID` | `expired` or `cancelled` arrives later | `PAID` (event stored, ignored) | R10-BR3 |

### Webhook event record (E17)

`RECEIVED → PROCESSED | DUPLICATE | UNMATCHED`, and `UNMATCHED → PROCESSED` when the poller matches it (R10 §4).

### Duplicate and late gateway confirmations

| Situation | What happens | Rule |
|---|---|---|
| Bad `X-Razorpay-Signature` | `400`; nothing stored or posted | R10-BR2 |
| Same `x-razorpay-event-id` again | UNIQUE insert fails → `DUPLICATE`; answer `2xx`; no effect | R10-BR3 |
| Webhook and poller both see the same payment | Posted once: UNIQUE on `gateway_payment_id`; the second path finds it posted and does nothing | R10-BR3 |
| Webhook arrives before the link's own row is committed | Stored as `UNMATCHED`, answered `2xx`; the poller matches it later | R10-BR2 |
| Webhook endpoint down; Razorpay disables it after 24 h | Poller (every 5 min) posts with `source = POLL`, until a day past the link's `expire_by` | R10-BR4 |
| `expired` / `cancelled` after `paid` | Stored; link stays `PAID` | R10-BR3 |
| Second deposit confirmation of the same cash payment | `409` | R10-BR5 |
| Confirmation of a cash payment already `REJECTED` | `409` (`REJECTED` is final, R10-BR5) | §6 Q4 |
| Payment confirmed on a case already `PAID` or `CLOSED` | Payment `CONFIRMED`, FINAL receipt sent, status unchanged, case flagged to L2 (R21-BR5) | §6 Q2 |
| Confirmed total above the overdue amount | `overdue_amount` floors at 0; the excess is shown on the case and flagged to L2 for a refund (R21-BR5) | §6 Q3 |
| Borrower says they paid, no matching payment | `PAID_CLAIM` dispute, owner L2 | R10-BR4, R11-BR8 |

## 3. Promise to pay

### Promise (E14)

```mermaid
stateDiagram-v2
  [*] --> CREATED: recorded (phone or L2)
  CREATED --> KEPT: confirmed payments reach 99 %,<br/>or case PAID
  CREATED --> PARTIALLY_KEPT: at deadline, some paid
  CREATED --> BROKEN: at deadline, nothing paid
  CREATED --> CANCELLED: replaced, or L2 cancels
```

| # | From | Event | Guard | To | Side effects | Who | Event | Rule |
|---|---|---|---|---|---|---|---|---|
| T1 | (none) | Promise recorded | ₹1 ≤ amount ≤ overdue; today ≤ due date ≤ today + 30 days | `CREATED` | Any open promise on the case → `CANCELLED` (replaced); case → `PTP` (C3) | AGENT (sync), L2 | `promise.created` | R11-BR1 |
| T2 | `CREATED` | Counted payments reach 99 % of the amount | At any time before the deadline | `KEPT` | Case per C6 or C9 | SYS | `promise.kept` | R11-BR3 |
| T3 | `CREATED` | Case becomes `PAID` | — | `KEPT` | — | SYS | `promise.kept` | R11-BR3 |
| T4 | `CREATED` | Deadline passed (breach job) | Some, but under 99 %, counted; no provisional cash pending | `PARTIALLY_KEPT` | Agent task: follow up on the rest; no escalation | SYS (hourly) | `promise.partially_kept` | R11-BR3, BR4, BR5 |
| T5 | `CREATED` | Deadline passed (breach job) | Nothing counted; no provisional cash pending | `BROKEN` | Case → `IN_PROGRESS`; agent task "call within 1 day, then visit if unreached"; second `BROKEN` on the case within 60 days → escalation to L2 | SYS (hourly) | `promise.broken` | R11-BR4, BR5 |
| T6 | `CREATED` | Deadline passed with provisional cash pending | — | `CREATED` (not judged) | Judged after the deposit is confirmed or rejected | SYS | — | R11-BR2 |
| T7 | `CREATED` | A new promise is recorded | — | `CANCELLED` ("replaced") | — | AGENT (sync), L2 | `promise.cancelled` | R11-BR1 |
| T8 | `CREATED` | L2 cancels | Reason given (**proposed**) | `CANCELLED` | Case → `IN_PROGRESS` (C5) | L2 | `promise.cancelled` | R21-BR2 |

- **Deadline** = 23:59 India time on the day after the due date (R11-BR2).
- **Counted payments** = `CONFIRMED` payments between the promise's creation and its deadline (R11-BR2).
- **Time:** the breach job uses `simulated_time` in demo mode and logs both times (R11-BR4, [[R15 Audit and Compliance|R15]]-BR2).

### Broken-promise escalation path

```mermaid
stateDiagram-v2
  [*] --> Broken
  Broken --> AgentTask: first broken
  AgentTask --> Done: call or visit logged within 1 day
  AgentTask --> EscalatedL2: not done in 1 day
  Broken --> EscalatedL2: second broken within 60 days
  EscalatedL2 --> EscalatedL1: not actioned in 3 days
```

### Agent task (proposed entity, gap G9)

`OPEN → DONE | ESCALATED`. Created by T4 or T5, due 1 day later (R11-BR5). Done means any call or visit outcome logged on the case after the task was created; "visit if unreached" is part of the same task (R11-BR5, §6 Q5). `OPEN` past its due time → `ESCALATED`, which opens an escalation to L2, cause `TASK_OVERDUE` (R11-BR5).

### Escalation (E20)

`OPEN → ACTIONED → CLOSED` (R11 §4).

| From | Event | To | Who | Rule |
|---|---|---|---|---|
| (none) | Opened by one of the causes in [[Business Rules Catalogue#5. Classification and escalation]] | `OPEN`, owner L2 of the branch (L1 for a rejected deposit) | SYS | R11-BR5, R10-BR5, R15-BR5 |
| `OPEN` | Not actioned within 3 days | `OPEN`, owner moved to the L1 of the region | SYS (ageing job) | R11-BR6 |
| `OPEN` | Owner records the next action | `ACTIONED` | Owner | R11-BR6 |
| `ACTIONED` | Owner closes it, once the case has left the state that raised it (see the table below) | `CLOSED` | Owner | R11 §4, §6 Q6 |
| `OPEN`, `ACTIONED` | Case becomes `PAID` or `CLOSED` | `CLOSED` | SYS | R11 §4, §6 Q6 |

The server refuses to close an escalation while its cause clearly remains ([[Decision Log]] 2026-12-16):

| Cause | The owner can close it when |
|---|---|
| `TASK_OVERDUE`, `PTP_BROKEN_REPEAT` | The case has a contact outcome, a promise or a dispute that is later than the escalation |
| `FLAGGED_VISIT` | The visit is reviewed (`O70`) |
| `DEPOSIT_OVERDUE` | The cash deposit is confirmed or rejected |
| `CURE_HELD` | The case has no provisional cash and no open dispute |
| `LATE_VIOLATION`, `DEPOSIT_REJECTED` | Always: the server has nothing to check, so the owner decides |

An escalation owned by L1 has no higher manager level, so ageing stops there. The Executive is read-only (R17-BR2).

### Dispute (E19)

`OPEN → RESOLVED_FOR_BORROWER | RESOLVED_FOR_LENDER` (R11 §4).

| From | Event | To | Who | Rule |
|---|---|---|---|---|
| (none) | Dispute raised, with type | `OPEN`; owner by type (per-lender setting); case → `DISPUTED` (C7) | AGENT (sync), L2 | R11-BR7, BR8 |
| `OPEN` | Open longer than 7 days | `OPEN`, owner moved up one level | SYS | R11-BR8 |
| `OPEN` | Owner resolves, with outcome and note | `RESOLVED_FOR_BORROWER` or `RESOLVED_FOR_LENDER`; case per C8 | Owner | R11-BR8 |

- **Legal hold:** an open dispute sets `legal_hold`, which suspends every deletion for the case ([[R16 Security and Privacy|R16]]-BR2).
- **Hold release:** the hold is cleared when the dispute is resolved, unless another dispute on the case is still open; paused retention clocks then resume (R11 §4, §6 Q7).
- **Leaderboard penalty:** an `AGENT_CONDUCT` dispute `RESOLVED_FOR_BORROWER` is a fair-score penalty ([[R13 Agent Leaderboard|R13]]-BR1).

## 4. Other lifecycles

### Track (E8.track)

| From | Event | Guard | To | Who | Rule |
|---|---|---|---|---|---|
| `UNROUTED` | First score | Split rule true (High band or `default_flag`) | `FIELD` | SYS | R03-BR2 |
| `UNROUTED` | First score | Split rule false | `DIGITAL` | SYS | R03-BR2 |
| `DIGITAL` | New score, or self-cure fails (14 days with no confirmed payment and no open promise; second broken promise; opted out of every enabled channel) | Not pinned | `FIELD` | SYS | R03-BR3 |
| `DIGITAL` ↔ `FIELD` | Manager override with reason code | Version matches | chosen track, pinned 30 days | L2 (own branch), L1 | R03-BR4 |
| pinned | 30 days pass, or a manager clears the pin | — | unpinned; automatic moves resume | SYS, L2, L1 | R03-BR4 |
| `DIGITAL`, `FIELD` | Case `PAID` or `CLOSED` | — | leaves both tracks (no cadence, no allocation) | SYS | R03-BR5 |

`FIELD → DIGITAL` never happens automatically (R03-BR3).

### RBI asset tag and default flag (E8.asset_tag, E8.default_flag)

- **Asset tag:** `STANDARD → SMA_0 → SMA_1 → SMA_2 → NPA`, set by DPD on intake and by the nightly ageing job. `NPA → STANDARD` only when the entire arrears of interest and principal are paid; a partial payment never lifts `NPA` ([[R18 Default Classification|R18]]-BR1 – BR3).
- **Default flag:** `false ↔ true`, moved only by the default-rule job (nightly and on rule change). Each move stores the rule version that made it (R18-BR4, BR5). Event: `case.default_flag_changed`.

### Allocation (E10)

`PROPOSED → ACTIVE | DISCARDED`, `ACTIVE → ENDED`. At most one `ACTIVE` allocation per case ([[R04 Allocation|R4]] §4).

| From | Event | To | Who | Rule |
|---|---|---|---|---|
| (none) | "Run allocation" proposes it, or a manager reassigns manually | `PROPOSED` (`GREEDY`) or `ACTIVE` (`MANUAL`: a manual reassignment is its own confirmation, R04-BR8) | L2, L1 | R04-BR4, BR8, BR11 |
| `PROPOSED` | Manager confirms (bulk allowed) | `ACTIVE`; `AGENT_ASSIGNED` sent; `visitable_from` set | L2, L1 | R04-BR8, BR9 |
| `PROPOSED` | Manager rejects, or a new run replaces it | `DISCARDED` | L2, L1, SYS | R4 §4 |
| `ACTIVE` | Reassigned; case `PAID` or `CLOSED`; agent deactivated or certificate ended | `ENDED` with reason | L2, L1, SYS | R04-BR11 |

### Visit review (E12.review_state)

A visit is append-only and has no status. Its review state is `NOT_FLAGGED`, or `FLAGGED → ACCEPTED | QUERIED` set by the L2 manager with a note ([[R06 Visit and Location Tracking|R6]]-BR9).

### Nudge (E11, kind NUDGE)

`SCHEDULED → SENT → DELIVERED → READ`; `SENT → FAILED` (fallback creates a new attempt on the next channel); `SCHEDULED → UNKNOWN` when the send call times out, then `UNKNOWN → SENT | DELIVERED | FAILED` by a later status, and no fallback until then or the next send-loop run ([[R08 Digital Nudges|R8]]-BR1, decided 2026-12-07); `SCHEDULED → DEFERRED → SCHEDULED` (outside the window); `SCHEDULED → BLOCKED` (Guard) or `CANCELLED` (stop condition); `SIMULATED` in the demo ([[R08 Digital Nudges|R8]] §4). The stop conditions are checked at send time (R08-BR6).

### Voice note and typed note (E13)

- **Voice:** `CAPTURED` (phone) `→ UPLOADED → TRANSCRIBING → TRANSCRIBED | FAILED`; `FAILED → TRANSCRIBING` on retry, at most 3 retries ([[R20 Borrower Note Capture|R20]]-BR6). A `TRANSCRIBED` note gains a version per correction, by its own agent within 7 days (R20-BR7).
- **Typed:** `CAPTURED → SYNCED`. Never edited (R20-BR7).

### Import batch (E29)

`UPLOADED → VALIDATING → COMPLETED` (counts created, updated, closed, rejected) or `→ FAILED` (whole-file error, nothing written) ([[R01 Case Intake|R1]] §4).

### Outbox row (phone)

Owned by [[Offline Sync Spec#2. Outbox queue]] ([[R07 Offline Capability|R7]] §4). Not repeated here.

### Device and user

- **Device (`E32`):** `REGISTERED → REVOKED` on a lost phone, a new device or deactivation ([[R17 Role Permissions|R17]] §4). A revoked device deletes its database and key on its next contact (R07-BR4).
- **User (`E4`):** `ACTIVE ↔ DEACTIVATED` by L1 or EXEC (R17-BR5).

### Model version or proposal (E25)

`PROPOSED → APPROVED → ACTIVE → RETIRED`; `PROPOSED → REJECTED | EXPIRED` (14 days undecided). One `ACTIVE` version per portfolio and kind ([[R14 Learning Loop|R14]] §4, BR5).

### Recording and audit payload

- **Recording (`E27`):** `KEPT → PURGED` when `retain_until` passes (tombstone); `KEPT → HELD` while `legal_hold` is set; back to `KEPT` when it is cleared ([[R15 Audit and Compliance|R15]] §4).
- **Audit payload (`E22`):** `STORED → TOMBSTONED`; the payload is replaced and the hash kept (R15-BR4).

## 5. Forbidden transitions

The error codes follow [[Architecture#5. Cross-cutting concerns]]: `403` out of scope or not permitted, `409` stale version or already done, `422` a rule refused it (the body names the rule ID).

| Attempt | Result | Rule |
|---|---|---|
| Set a case status directly, or "mark paid" | No such endpoint exists | R21-BR1, R10-BR1 |
| Any user action that would leave `PAID` or `CLOSED` | `422`, rule `R21-BR5` | R21-BR5 |
| Manager write with a stale case `version` | `409`; the screen reloads | R21-BR9 |
| Manager edit pending when a system transition commits | `409` (the system wins) | R21-BR10 |
| Automatic `FIELD → DIGITAL` | Not coded | R03-BR3 |
| Close as `SETTLED` / `WRITTEN_OFF` by anyone but L1 | `403` | R21-BR2 |
| Promise amount or due date out of range | `422`, rule `R11-BR1` | R11-BR1 |
| Second deposit confirmation of one payment | `409` | R10-BR5 |
| Confirm or reject a deposit outside the L2's branch | `403` | R10-BR5, R17-BR3 |
| Allocation confirm, or manual reassign, to an agent failing a hard filter | `422` naming the failed filter | R04-BR3, BR10 |
| A second `ACTIVE` allocation for a case | Refused by the partial unique index | R4 §4 |
| Push for a case reassigned since | Row result `REJECTED_REASSIGNED`; earlier notes and visits kept | R04-BR13 |
| First visit before `visitable_from`; contact outside the window | Online `422` naming the rule; on the phone refused; if it happened offline, applied as `FLAGGED_VIOLATION` with an escalation | R15-BR5, R06-BR7 |
| Nudge while a dispute is open | Guard `BLOCK`, rule `CR-07` | R15-BR5 |
| Cash at or above the limit | Phone and server refuse (`422`, rule `CR-19`); by sync, `FLAGGED_VIOLATION` | R09-BR3 |
| A model version `ACTIVE` without `APPROVED` | Refused (`422`) | R02-BR8, R14-BR5 |
| Approving one's own hand-drafted weights | `403` (maker-checker) | R14-BR5 |
| Deciding a proposal after it expired | `409` | R14-BR5 |
| Correcting a transcript after 7 days, or another agent's note | `403` | R20-BR7 |
| Editing a typed note | No such endpoint; a correction is a new note | R20-BR7 |
| Updating or deleting an audit row | Refused by database privileges | R15-BR4 |
| Default-rule value outside its bounds | `422` | R18-BR4 |
| Any request from a revoked device | Answer "revoked"; nothing applied | R07-BR4 |
| Seeding when real data is present | `409` | [[R23 Prototype and Pilot-to-Scale\|R23]]-AC4 |
| Setting simulated time outside demo mode, or below L1 | `403` | R17-BR2 |
| Resolving a dispute by someone who is not its owner | `403` | R11-BR8 |
| Granting a role ranked at or above one's own | `403` | R17-BR5 |

## 6. Open questions

- [x] **Q1 Case status after a kept or partly kept promise:** R21-BR2 lists `PTP → IN_PROGRESS` only for broken or cancelled promises. When a promise is `KEPT` or `PARTIALLY_KEPT` but the case is not `PAID`, the case has no open promise. C6 proposes `PTP → IN_PROGRESS`. Owner to confirm in [[R21 Shared Case Record]].
  - **Decided 2026-12-07:** `PTP → IN_PROGRESS`; recorded in [[R21 Shared Case Record|R21]]-BR2.
- [x] **Q2 Payment on a `PAID` or `CLOSED` case:** for example, a link paid after the lender's file cured the case. R10-BR1 posts it, but R21 does not say what the status does. Proposal in §2.
  - **Decided 2026-12-07:** payment `CONFIRMED`, FINAL receipt sent, status unchanged, case flagged to L2; recorded in R21-BR5.
- [x] **Q3 Overpayment:** a link plus cash can together exceed the overdue amount. Proposal in §2.
  - **Decided 2026-12-07:** full amount posted, `overdue_amount` floors at 0, excess flagged to L2 for a refund; recorded in R21-BR5.
- [x] **Q4 Rejected cash:** is `REJECTED` final, or can a corrected deposit be confirmed later? Proposed: final; the agent records a new cash entry.
  - **Decided 2026-12-07:** `REJECTED` is final; the agent records a new cash entry; recorded in [[R10 Payment Confirmation|R10]]-BR5.
- [x] **Q5 Agent task:** what completes the R11-BR5 task, and is "then visit if unreached" a second task? Proposed in §3. New entity for gap `G9`; [[Event Catalogue]] has no `task.*` events yet.
  - **Decided 2026-12-07:** done when any call or visit outcome is logged after the task was created; one task, not two; recorded in [[R11 Promise-to-Pay and Escalation|R11]]-BR5.
- [x] **Q6 Escalation closing:** who moves `ACTIONED → CLOSED`, and when?
  - **Decided 2026-12-07:** the owner closes it once the case has left the state that raised it; the system closes it when the case becomes `PAID` or `CLOSED`; recorded in R11 §4.
- [x] **Q7 Legal hold release:** when is `legal_hold` cleared after a dispute is resolved?
  - **Decided 2026-12-07:** cleared on resolution unless another dispute is open; retention clocks resume; recorded in R11 §4.
- [x] **Q8 Dispute and promise together:** C8 restores the status before the dispute. If a promise was recorded while `DISPUTED`, R21-BR2 has no `DISPUTED → PTP` path. Proposed: the promise is stored (R21-BR11), and on resolution the case returns to `PTP` if that promise is still open, otherwise to the earlier status.
  - **Decided 2026-12-07:** accepted; recorded in R21-BR2.
- [x] **Q9 Track on reopen:** C14 proposes `track = UNROUTED`, so the new score routes it again. No note says.
  - **Decided 2026-12-07:** `track = UNROUTED`; recorded in R21-BR6.
- [x] **Q10 Manual reassignment:** does a manual reassign need the confirm step of R04-BR8, or is it active at once? Proposed: at once, because the manager has chosen the agent.
  - **Decided 2026-12-07:** active at once; recorded in [[R04 Allocation|R4]]-BR8.
- [x] **Q11 Event Catalogue:** add `task.*` and `escalation.*` for `CURE_HELD` once Q5 and C12 are decided, and check every transition here has its event ([[Event Catalogue#5. Open questions]]).
  - **Decided 2026-12-07:** moved to [[Event Catalogue#5. Open questions]] ("Match State Machines"); the events to add were decided in the lock grilling (Q45).

Vault-wide questions go in [[Open Questions]].
