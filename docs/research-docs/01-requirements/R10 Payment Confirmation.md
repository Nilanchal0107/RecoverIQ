---
type: requirement
id: R10
priority: must
status: locked
owner: AI
updated: 2026-12-16
tags: [requirement]
---

# R10 Payment Confirmation

> **Status: researching (drafted by AI, pending teammate review).** Pre-filled on 2026-11-13 from the frozen [[Research Report]]. The "current plan" below is a draft until this note is `locked`. How to fill it in: [[Conventions]].

## 1. What the problem statement says

> "mark a case as paid only after confirmation from the payment gateway, preventing duplicate posting" (Core)

Source: [[Brief#Scope (confirmed by owner, 2026-11-09)|Brief › Scope]], verbatim text in [[Original-Problem-Statement]].

**Our reading:** A case becomes "paid" only when the [[G5 Paying Back#Payment Gateway|payment gateway]] confirms the money arrived, never because an agent tapped a button, and the same payment is never recorded twice [[Original-Problem-Statement]]. See [[G5 Paying Back#Payment Confirmation|payment confirmation]] and [[G5 Paying Back#Double Posting and Idempotency|double posting]]. **Why it matters:** the statement repeats this rule in its shared-record section, "never shown as paid or closed until the payment system confirms" [[Original-Problem-Statement]], and the research flags it as a misreading risk [[Research Report#1. Problem decoded|Research Report §1]]. A wrong "paid" stops chasing a debtor; a missing "paid" keeps harassing someone who paid. Stale payment status is a recurring agent complaint [[Research Report#Low-star review themes (field-agent apps)|Research Report §4 review themes]]. Gateways resend confirmations, so duplicates are normal and must be ignored [[Research Report#^src-46|46]][[Research Report#^src-47|47]]; see [[Idempotency and Webhooks]]. **Not settled here:** which events change state, missing confirmations, and the pending view (section 11).

**Assumptions in force:** [[Assumptions#AS4 Live versus simulated channels|AS4]]

## 2. Users, trigger, inputs, outputs

_Who uses it, what starts it, what goes in, what comes out._

- **Personas:** [[P5 Borrower|P5]] receives live payment confirmation, a final receipt, and immediate reminder stop ([[Differentiator Register#D2 Payment Truth|D2]]); [[P2 Level-2 Manager|P2]] views confirmed ledger status on `S4` and records cash deposit confirmations (`O32`); [[P1 Field Recovery Agent|P1]] sees updated paid balances after sync ([[R21 Shared Case Record|R21]]); [[P6 Lender as Buyer|P6]] relies on gateway-verified settlement truth.
- **Trigger:** Inbound Razorpay webhook (`O33` — `payment_link.paid`, `payment_link.partially_paid`, `cancelled`, `expired`), scheduled reconciliation poller (`O34`), or manager cash deposit confirmation (`O32` in [[04 API & Data Brief#Operations|04 API & Data Brief]]).
- **Inputs:** Raw webhook JSON body, `X-Razorpay-Signature` HMAC-SHA256 header, and unique `x-razorpay-event-id` [[Research Report#^src-46|46]][[Research Report#^src-47|47]], or cash deposit reference (`payment_id`, `bank_ref`) (`O32`).
- **Outputs:** Deduplicated `ProcessedWebhookEvent` (`E17`), transactional `Payment` (`CONFIRMED`, `E16`) and ledger post, updated `Case` state (`PAID` or open balance on partial, `E8`), `PromiseToPay` update (`KEPT` / `PARTIALLY_KEPT`, `E14`), final `Receipt` (`E18`), automatic nudge cancellation ([[R08 Digital Nudges|R8]]), and `AuditEvent` (`E22`) ([[Feature Catalogue|F10]], [[04 API & Data Brief#Operations|04 API & Data Brief › O32–O34]]).

## 3. Business rules

_Number each rule `R10-BR1`, `R10-BR2`, … One rule per line, with exact values._

> **Decided by the owner on 2026-12-05 (wave 3 grilling sitting, [[Decision Log]]).** Every rule below was accepted as written. Numbers marked "a starting point, not sourced" are now decisions; field interviews (`OQ-06`) may revise them through the change process in [[Conventions]] §4.

1. **R10-BR1 What changes state.** Only three things: the Razorpay webhook `payment_link.paid` (or `payment_link.partially_paid`, handled the same way though R09-BR2 avoids it); the reconciliation poller finding a payment the webhook missed (R10-BR4); an L2 manager's cash deposit confirmation (R10-BR5). Each creates one `CONFIRMED` payment and, in the same transaction: ledger post, lower overdue amount (the latest file's overdue amount less payments confirmed after that file's `as_of_date`, floored at 0, so a payment the next file already reflects is not subtracted twice; decided 2026-12-07), case status per [[R21 Shared Case Record|R21]]-BR2/BR3, promise update ([[R11 Promise-to-Pay and Escalation|R11]]-BR3), final receipt queued ([[R09 Payment Collection and Receipt|R9]]-BR5), nudges stopped ([[R08 Digital Nudges|R8]], [[Differentiator Register#D2 Payment Truth|D2]]), audit event ([[R15 Audit and Compliance|R15]]-BR1). `payment_link.expired` and `payment_link.cancelled` ([[Sources#^src-213|213]]) change only the link. No button marks a case paid.
2. **R10-BR2 Webhook handling.** Verify `X-Razorpay-Signature` over the raw body before parsing; a bad signature returns `400` with no effect ([[Research Report#^src-47|47]]). Insert `x-razorpay-event-id` into a table with a UNIQUE key and post the payment in the same transaction ([[Sources#^src-179|179]]). Answer `2xx` within 5 s ([[Sources#^src-179|179]]). An event for a link we cannot find yet (it raced the link's own commit) is stored as `UNMATCHED`, answered `2xx`, and matched by the poller.
3. **R10-BR3 Duplicates and order.** A repeated event ID is a no-op that still answers `2xx`. A payment ID already posted is never posted again (UNIQUE on `gateway_payment_id`), whichever path (webhook or poller) saw it first. Link status only moves forward: once `paid`, a later `expired` or `cancelled` is stored and ignored ([[Sources#^src-179|179]]).
4. **R10-BR4 Missing confirmation.** Every **5 min** a poller fetches each link still `created` with `GET /v1/payment_links/:id` ([[Sources#^src-210|210]]) until a day past its `expire_by`; a payment in its `payments` array not yet posted is posted with source `POLL` (a starting point, not sourced for the interval). Webhook health is checked before every demo. A borrower who says they paid but has no matching payment gets a `PAID_CLAIM` dispute ([[R11 Promise-to-Pay and Escalation|R11]]-BR8).
5. **R10-BR5 Cash deposits.** The agent deposits cash in the lender's bank account by **12:00 the next working day** (a starting point, not sourced). The L2 manager of the branch enters the bank reference, which confirms the payment. If amounts differ, the manager rejects it: payment `REJECTED`, nudges resume, escalation to L1, audit event. A deposit not confirmed in time escalates to the L2 manager. A second confirmation of the same payment returns `409` (§5). A `REJECTED` deposit is final; the agent records a new cash entry (decided 2026-12-07). The FINAL receipt shows the time when the agent took the cash.
6. **R10-BR6 Pending view.**
   - *Agent:* "Payment pending" on the case and in the row, with the amount and, for cash, the provisional receipt.
   - *L2 and L1:* a pending list: links not yet paid with age, cash awaiting deposit with age (overdue ones first), unmatched webhook events. The case shows the pending amount apart from the overdue amount.
   - *EXEC:* totals only.
   - *Borrower:* the provisional receipt for cash; nudges paused while cash is pending ([[R21 Shared Case Record|R21]]-BR4).
7. **R10-BR7 Refunds.** Out of v1 (decided 2026-12-05). The app has no refund state and does not subscribe to refund events, because no refund event is among the payment-link webhooks we subscribe to ([[Sources#^src-213|213]]) and [[R21 Shared Case Record|R21]]-BR5 lets no manager action leave `PAID`. A refund is handled in the lender's own books; a borrower who disputes it raises an `AMOUNT_WRONG` dispute ([[R11 Promise-to-Pay and Escalation|R11]]-BR8). Refunds are a Phase 1 item on the scale slide.

## 4. States and transitions

_The statuses this function owns and what moves a record between them. Write "Not applicable" if none._

Proposed (see the banner in §3). Payment: `PROVISIONAL → CONFIRMED | REJECTED` (cash), `CONFIRMED` on creation (digital). Webhook event record: `RECEIVED → PROCESSED | DUPLICATE | UNMATCHED → PROCESSED`. Case status changes are [[R21 Shared Case Record|R21]]-BR2.

## 5. Edge cases and failures

_What can go wrong, and what the system does in each case._

1. **Duplicate / replayed webhooks double-posting payments:** Razorpay docs state *"Your endpoint might receive the same webhook event multiple times"* [[Research Report#^src-47|47]]; without `UNIQUE(event_id)` and `UNIQUE(gateway_payment_id)` inside the ledger transaction, retries double-credit the loan ([[03 Data and APIs#1. Payment gateways (test or sandbox mode)|03 Data and APIs §1]]).
2. **Webhook auto-disablement after 24 h of delivery failures:** Razorpay disables webhooks after 24 h of failed retries until manually re-enabled [[Research Report#^src-83|83]], so a VM/tunnel outage silently breaks confirmation unless a reconciliation poller fetches link status by `reference_id` ([[04 Stress Test]] #15).
3. **Stale payment status and post-payment harassment:** `Collections PWR` reviews cite *"payment status not updating live"* [[Sources#^src-127|127]], `IDFC SmartCollect` reviews complain collected amounts fail to auto-zero [[Research Report#^src-26|26]], and `CF Collections` shows calls continuing after auto-debit cleared [[Sources#^src-128|128]] ([[Field App Review Themes]]).
4. **Partial payments, refunds, bad signatures, and out-of-order commits:** Partial payments must move PTPs to `PARTIALLY_KEPT` and leave the case open, refunds after `PAID` must be handled explicitly, invalid HMAC signatures must fail with `400` and zero ledger effect, and webhooks racing link DB commits must be handled safely ([[04 Stress Test]] Edge cases; [[04 API & Data Brief#Edge cases|04 API & Data Brief]]).
5. **Webhook URL blacklisting (`localhost` / `ngrok`):** Razorpay rejects `localhost`, `ngrok.io`, and `webhook.site` URLs [[Research Report#^src-47|47]], requiring a public HTTPS host (Azure VM + Caddy, or a zrok tunnel).
6. **Concurrent cash deposit confirmation race:** Two managers confirming the same provisional cash deposit (`O32`) simultaneously require locking/state check returning `409 already confirmed` ([[04 API & Data Brief#Operations|04 API & Data Brief › O32]]).

## 6. Compliance rules that apply

_Link each rule in the [[Compliance Rules Register]] and say how this function obeys it._

- [[Compliance Rules Register#CR-05 Prompt receipt|CR-05]]: Confirmed payment or branch deposit triggers immediate issuance of the borrower's final acknowledgement/receipt [[Research Report#^src-1|1]].
- [[Compliance Rules Register#CR-08 Repayment direct to the lender|CR-08]]: Transitions to `PAID` trust only verified gateway webhooks or RE bank-deposit confirmations originating on the lender's own account [[Research Report#^src-8|8]].
- [[Compliance Rules Register#CR-23 Hackathon originality, IP and third-party attribution|CR-23]]: Enforces the explicit rulebook requirement that `PAID` status is set solely on gateway confirmation (test mode disclosed honestly) [[Original-Problem-Statement]][[Rules]].

## 7. How competitors do it

_Link notes in `03-competitors`. See [[Competitor Matrix]]._

- [[Manual Spreadsheets and WhatsApp]]: **no** — Manual EOD spreadsheet matching causes stale status, cash leakage, and post-payment harassment.
- [[Credgenics]]: **unknown** — Payment links/integrations exist [[Sources#^src-104|104]], but strict webhook-only "paid" transitions and double-posting guards are undocumented.
- [[Mobicule mCollect]]: **unknown** — Syncs payments to LOS/CBS [[Sources#^src-122|122]], but webhook-only "paid" transitions and double-posting guards are undocumented.
- [[Bank In-House Apps]]: **no** — `Collections PWR` review flags "payment status not updating live" and disputed ₹39,000 cash attribution; `IDFC` review wants collected balance to auto-zero on pay [[Research Report#^src-26|26]][[Sources#^src-127|127]].
- [[DPDzero]]: **unknown** — Measures recovery outcomes [[Sources#^src-108|108]], but gateway webhook-only truth and idempotency rules are undocumented.
- [[Vymo CollectIQ]]: **unknown** — Closes transactions back to LMS [[Sources#^src-116|116]], but strict webhook-only confirmation and idempotency guards are undocumented.
- [[Spocto X]]: **unknown** — Webhook-only "paid" state machine and idempotent double-posting prevention are undocumented.
- [[Channel Vendors]]: **partly** — Tracks link payment status in session, but does not own the lender's loan-ledger state machine.
- [[Enterprise Collections Suites]]: **unknown** — Integrates with LMS/gateways [[Sources#^src-136|136]], but strict webhook-only "paid" state transitions without double posting are not publicly documented.

See [[Competitor Matrix]].

## 8. Options and chosen approach

_What we considered, what we chose, and why._

**Current plan (draft, from [[Research Report#7a. Requirements coverage (Prescribed mode)|Research Report §7a]]):**

Webhook-only state change: HMAC check → `processed_events` UNIQUE on event ID → [[G5 Paying Back#Ledger|ledger]] post in one transaction → receipt → nudges auto-stopped (D2) [[Research Report#^src-46|46]][[Research Report#^src-47|47]]. A reconciliation poller fetches the payment-link status every few minutes, because Razorpay disables a webhook after 24 h of failed retries [[Research Report#^src-83|83]]. Webhook health is checked before every demo

**In the demo:** Real (test mode)

**Differentiators involved:** [[Differentiator Register#D2 Payment Truth|D2]]

**External services:** [[Integration - Payments]]

**Options considered:**

1. **HMAC-SHA256 webhook + transactional `processed_events` dedupe + scheduled reconciliation poller (`D2`):**
   - *Pros:* Guarantees gateway-only `PAID` transitions (`R10`), handles duplicate webhook deliveries atomically via DB `UNIQUE` keys [[Research Report#^src-46|46]][[Research Report#^src-47|47]], and recovers missed events after Razorpay's 24 h webhook auto-disablement [[Research Report#^src-83|83]][[04 Stress Test]].
   - *Cons:* Requires a public HTTPS host (`ngrok`/`localhost` rejected [[Research Report#^src-47|47]]) and careful handling of early webhooks vs link commits.
2. **Redirect `callback_url` + periodic polling only (no webhooks):**
   - *Pros:* Avoids public webhook URL configuration behind firewalls.
   - *Cons:* Breaks if the borrower closes checkout before redirect, and polling-only delays instant receipts (`CR-05`) and nudge auto-stop (`D2`) [[03 Data and APIs#1. Payment gateways (test or sandbox mode)|03 Data and APIs §1]].
3. **Agent-tapped "Mark Paid" button in app/dashboard:**
   - *Pros:* Works offline with zero gateway wiring.
   - *Cons:* Violates `R10` ("only after confirmation from the payment gateway") [[Original-Problem-Statement]] and causes the disputed cash/status bugs reported in `Collections PWR` [[Sources#^src-127|127]].

Sources: [[Research Report#7a. Requirements coverage (Prescribed mode)|Research Report §7a]], [[Research Report#^src-46|46]][[Research Report#^src-47|47]][[Research Report#^src-83|83]], [[03 Data and APIs#1. Payment gateways (test or sandbox mode)|03 Data and APIs §1]], [[04 Stress Test]] #15, [[Differentiator Register#D2 Payment Truth|D2]].

**Decision:** not yet recorded in [[Decision Log]].

## 9. Dependencies

_What this needs from other requirements, and what needs this._

- Related requirements: [[R09 Payment Collection and Receipt|R9]] · [[R11 Promise-to-Pay and Escalation|R11]] · [[R21 Shared Case Record|R21]]
- Draft features that carry it:
  - F10 Gateway confirmation and [[G5 Paying Back#Ledger|ledger]] ([[01 Product Brief#Features|Product Brief › Features]])

## 10. Acceptance criteria

_What a judge can see that proves it works. Each line must be testable._

> **Derived by AI on 2026-12-05 from the decided rules; accepted when the note was locked on 2026-12-05.** Each line checks the proposed rules in §3 and changes when they change. The ID (`R10-AC1` …) is proposed as the test ID in [[Test Plan]] and [[Traceability Matrix]]. **Live**: shown in the demo; **Test**: automated test; **Slide**: shown as evidence, not run. These replace the draft lines copied from [[01 Product Brief]].

1. **R10-AC1** (Live) A Razorpay test payment produces, through the webhook and in one transaction: a `CONFIRMED` payment, case `PAID`, a FINAL receipt queued, nudges stopped and an audit event; `PAID` shows on the web within 5 s (R10-BR1, [[R21 Shared Case Record|R21]]-BR7).
2. **R10-AC2** (Test) A webhook with a bad signature returns `400` and changes nothing (R10-BR2).
3. **R10-AC3** (Test) The same event delivered twice, or the same payment seen by both webhook and poller, is posted once (R10-BR3).
4. **R10-AC4** (Test) With the webhook disabled, the poller posts the missed payment within one 5-minute cycle with source `POLL` (R10-BR4).
5. **R10-AC5** (Test) No endpoint or screen other than the three paths in R10-BR1 can set `PAID` (R10-BR1).
6. **R10-AC6** (Live) The L2 manager confirms a cash deposit with a bank reference: the payment becomes `CONFIRMED` and a FINAL receipt is sent; a second confirmation returns `409`; a rejection sets `REJECTED`, resumes nudges and escalates to L1 (R10-BR5).
7. **R10-AC7** (Test) A link already `paid` ignores a later `expired` or `cancelled`; each role sees the pending view R10-BR6 gives it (R10-BR3, R10-BR6).

## 11. Open questions

_Anything unanswered. Tick when answered and move the answer into the section above._

- [x] Which gateway events change case state, and what happens if the confirmation never arrives?
  - **Decided 2026-12-05:** accepted as proposed: R10-BR1, R10-BR4.
- [x] How is a duplicate or out-of-order event detected?
  - **Decided 2026-12-05:** accepted as proposed: R10-BR2, R10-BR3.
- [x] What does each role see while a payment is awaiting confirmation?
  - **Decided 2026-12-05:** accepted as proposed: R10-BR6.
- [x] How is a refund or reversal after `PAID` recorded and verified (Razorpay refund events or API), and who may trigger it?
  - **Decided 2026-12-05:** out of v1, see R10-BR7.

Vault-wide questions live in [[Open Questions]].

## Sources

- [[Research Report#7a. Requirements coverage (Prescribed mode)|Research Report §7a]]
- [[Brief#Scope (confirmed by owner, 2026-11-09)|Brief › Scope]]
