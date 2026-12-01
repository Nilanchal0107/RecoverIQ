---
type: requirement
id: R11
priority: must
status: researching
owner: AI
updated: 2026-12-01
tags: [requirement]
---

# R11 Promise-to-Pay and Escalation

> **Status: researching (drafted by AI, pending teammate review).** Pre-filled on 2026-11-13 from the frozen [[Research Report]]. The "current plan" below is a draft until this note is `locked`. How to fill it in: [[Conventions]].

## 1. What the problem statement says

> "track every promise to pay, automatically flag broken promises with the next action or manager escalation, and route disputes to the appropriate owner" (Core)

Source: [[Brief#Scope (confirmed by owner, 2026-11-09)|Brief › Scope]], verbatim text in [[Original-Problem-Statement]].

**Our reading:** Every [[G4 Collecting the Money#PTP (Promise to Pay)|promise to pay]] ("I'll pay ₹5,000 on the 15th") is recorded and watched. When one is broken, the system flags the next action or escalates to a manager, and [[G4 Collecting the Money#Dispute|disputes]] ("I already paid", "not my loan") go to whoever owns them [[Original-Problem-Statement]]. See [[Promise to Pay]]. **Why it matters:** a PTP is the most common outcome of reaching a borrower [[Research Report#2. Domain in 60 seconds|Research Report §2]], and the research's bleeding point is a manager who does not know which promises broke over the weekend [[Research Report#1. Problem decoded|Research Report §1]]. RBI requires a grievance route on recovery communication ([[Compliance Rules Register#CR-07 Grievance mechanism|CR-07]]). The statement's two wordings are read as two flows in [[Assumptions#AS5 Promise-to-pay routing|AS5]]. **Not settled here:** what counts as kept or broken, escalation rules, and dispute types (section 11).

**Assumptions in force:** [[Assumptions#AS5 Promise-to-pay routing|AS5]]

## 2. Users, trigger, inputs, outputs

_Who uses it, what starts it, what goes in, what comes out._

- **Personas:** [[P1 Field Recovery Agent|P1]] captures PTPs and borrower disputes during visits or calls (`S20`, `S15`); [[P2 Level-2 Manager|P2]] works the broken-PTP and dispute escalation queue (`S6`, `O14`–`O16`); [[P3 Level-1 Manager|P3]] handles escalated/GRO-risk complaints (`S6`); [[P5 Borrower|P5]] gives promises or raises disputes and expects nudges to stop during open disputes ([[Assumptions#AS5 Promise-to-pay routing|AS5]]).
- **Trigger:** Agent logs a PTP (`S20` / `O30`) or dispute, gateway webhook or deposit confirmation updates payment status ([[R10 Payment Confirmation|R10]] / `O33`), scheduled breach job passes PTP due date (`O35`), or manager acts on/resolves an item in `S6` (`O15`, `O16` in [[04 API & Data Brief#Operations|04 API & Data Brief]]).
- **Inputs:** `PromiseToPay` payload (`case_id`, `amount`, future `due_date`, `borrower_words`, `E14`), confirmed `Payment` events (`E16`), `Dispute` payload (`reason`, `owner_user_id`, `E19`), and current/simulated time (`O44`).
- **Outputs:** `PromiseToPay` state updates (`CREATED`, `KEPT`, `PARTIALLY_KEPT`, `BROKEN`, `CANCELLED`), `Escalation` items (`E20` with `next_action` and assignee), `Dispute` routing (`E19`) with outbound nudges paused while `OPEN`, and `AuditEvent` entries (`E22`) ([[Feature Catalogue|F11]], [[04 API & Data Brief#Entities (key fields)|04 API & Data Brief › E14, E19–E20]]).

## 3. Business rules

_Number each rule `R11-BR1`, `R11-BR2`, … One rule per line, with exact values._

_To research._

## 4. States and transitions

_The statuses this function owns and what moves a record between them. Write "Not applicable" if none._

_To research._

## 5. Edge cases and failures

_What can go wrong, and what the system does in each case._

1. **Stale disposition updates keeping cases out of PTP:** `Collections PWR` Play reviews report *"not moving into PTP after dispo. payment status not updating live"* [[Sources#^src-127|127]] ([[Field App Review Themes]]), leaving managers blind to promises and overdue follow-ups.
2. **Monday-morning weekend PTP blindness in manual flows:** Branch managers using spreadsheets and informal updates do not know which promises broke over the weekend until days later [[Research Report#1. Problem decoded|Research Report §1]][[Manual Spreadsheets and WhatsApp]].
3. **Partial payments falsely marked Broken or Kept:** Paying part of a promised EMI must transition the PTP to `PARTIALLY_KEPT` with remaining dues open rather than marking it `BROKEN` or closing the case ([[04 API & Data Brief#Edge cases|04 API & Data Brief]]).
4. **False broken-PTP escalations from unconfirmed payments:** Escalating a borrower whose payment confirmation lagged causes unfair escalation and borrower harm; PTP closure must track confirmed ledger events ([[R10 Payment Confirmation|R10]], [[04 Stress Test]] Quick checks).
5. **Demo time-advance polluting audit logs:** Using a global system clock jump to trigger past-due PTP breaches writes fake timestamps into the hash chain; a scoped `simulated_now` must be logged beside real time (`O44`) ([[04 Stress Test]] #10).
6. **Concurrent escalation/dispute edits (`409`):** Two managers resolving or reassigning the same escalation/dispute in separate tabs must trigger optimistic lock conflict `409` rather than silent overwrite ([[04 API & Data Brief#Operations|04 API & Data Brief › O15–O16]]).

## 6. Compliance rules that apply

_Link each rule in the [[Compliance Rules Register]] and say how this function obeys it._

- [[Compliance Rules Register#CR-07 Grievance mechanism|CR-07]]: Routes borrower disputes to their configured owner queue and pauses outbound nudges while a dispute stays `OPEN` (stricter safeguard beyond the final RBI text's omission of a blanket freeze) [[Sources#^src-172|172]][[Assumptions#AS5 Promise-to-pay routing|AS5]].

## 7. How competitors do it

_Link notes in `03-competitors`. See [[Competitor Matrix]]._

- [[Manual Spreadsheets and WhatsApp]]: **no** — PTP notes sit in spreadsheet cells with no automated broken-promise escalation or dispute routing.
- [[Credgenics]]: **partly** — `CG Collect` logs PTP dates and triggers follow-ups (vendor claim) [[Sources#^src-104|104]]; automated broken-PTP/dispute-owner routing rules are undocumented.
- [[Mobicule mCollect]]: **partly** — Logs visit dispositions and OTS/waiver maker-checker approvals (vendor claim) [[Sources#^src-121|121]]; automated broken-PTP escalation state machine is `unknown`.
- [[Bank In-House Apps]]: **partly** — Logs visit outcomes/dispositions, though `Collections PWR` reviews complain cases stay stuck (*"not moving into PTP after dispo"*) [[Sources#^src-127|127]]; dispute routing is `unknown`.
- [[DPDzero]]: **partly** — Voice AI captures PTPs and hands high-intent borrowers to advisors (vendor claim) [[Sources#^src-108|108]]; formal dispute-owner SLA routing is undocumented.
- [[Vymo CollectIQ]]: **partly** — Supports recovery and hardship/legal approval workflows (vendor claim) [[Sources#^src-117|117]]; automated broken-PTP escalation state machine is `unknown`.
- [[Spocto X]]: **partly** — Tracks visit updates and legal escalations (`Smart Legal`) (vendor claim) [[Sources#^src-111|111]]; automated broken-PTP and dispute-owner routing are undocumented.
- [[Channel Vendors]]: **partly** — Voicebots capture PTP intent and pass transcripts to CRM [[Research Report#^src-32|32]]; broken-PTP/dispute SLAs reside outside.
- [[Enterprise Collections Suites]]: **yes** — Tracks PTPs, OTS settlements, restructuring, repossession, and litigation escalations (vendor claim) [[Sources#^src-135|135]][[Sources#^src-136|136]].

See [[Competitor Matrix]].

## 8. Options and chosen approach

_What we considered, what we chose, and why._

**Current plan (draft, from [[Research Report#7a. Requirements coverage (Prescribed mode)|Research Report §7a]]):**

PTP state machine (Created → Kept / Partially kept / Broken) set by confirmed payments; scheduler flags broken PTPs → next-best action or L2 escalation; disputes go to a dispute-owner queue (AS5)

**In the demo:** Real (demo clock to pass the due date)

**Options considered:**

1. **Gateway-driven PTP state machine (`CREATED` → `KEPT`/`PARTIALLY_KEPT`/`BROKEN`) + scheduler breach escalations + separate Dispute workflow (`AS5`):**
   - *Pros:* Prevents false `KEPT` marks (tied strictly to `R10` confirmed events), automates broken-promise visibility on `S6`, and isolates borrower disputes with automatic nudge pause [[Research Report#7a. Requirements coverage (Prescribed mode)|Research Report §7a]][[Assumptions#AS5 Promise-to-pay routing|AS5]].
   - *Cons:* Requires defining tolerance windows/grace periods and configurable dispute owners (open in §11) plus a scoped `simulated_now` control for live demoing [[04 Stress Test]].
2. **Disposition-only PTP logging with manual manager spreadsheet follow-up:**
   - *Pros:* Faster initial CRUD build without scheduled breach jobs.
   - *Cons:* Fails the requirement to *"automatically flag broken promises with the next action or manager escalation"* [[Original-Problem-Statement]] and repeats Monday-morning blind spots [[Research Report#1. Problem decoded|Research Report §1]].
3. **Self-service borrower portal (`D6`) for PTP requests and dispute filing:**
   - *Pros:* Lets borrowers log PTPs or disputes directly in their own language [[Differentiator Register#D6 Borrower Self-Cure Page|D6]].
   - *Cons:* Deferred runner-up scope outside the chosen differentiators (`Decision Log`), requiring a multilingual public borrower web app [[Research Report#6c. Weighted scoring (top 6)|Research Report §6c]].

Sources: [[Research Report#7a. Requirements coverage (Prescribed mode)|Research Report §7a]], [[Assumptions#AS5 Promise-to-pay routing|AS5]], [[04 Stress Test]] #10, [[Differentiator Register#D6 Borrower Self-Cure Page|D6]], [[04 API & Data Brief#Edge cases|04 API & Data Brief]].

**Decision:** not yet recorded in [[Decision Log]].

## 9. Dependencies

_What this needs from other requirements, and what needs this._

- Related requirements: [[R10 Payment Confirmation|R10]] · [[R12 Dashboards|R12]] · [[R15 Audit and Compliance|R15]]
- Draft features that carry it:
  - F11 PTP, escalation and disputes ([[01 Product Brief#Features|Product Brief › Features]])

## 10. Acceptance criteria

_What a judge can see that proves it works. Each line must be testable._

- Draft from F11: A missed PTP becomes Broken and is escalated · a dispute is routed to its owner and pauses nudges

_To research._

## 11. Open questions

_Anything unanswered. Tick when answered and move the answer into the section above._

- [ ] What makes a promise kept, partially kept or broken (grace period, amount tolerance)?
- [ ] What is the next action after a broken promise, and when does it escalate, and to whom?
- [ ] Which dispute types exist, and who owns each?

Vault-wide questions live in [[Open Questions]].

## Sources

- [[Research Report#7a. Requirements coverage (Prescribed mode)|Research Report §7a]]
- [[Brief#Scope (confirmed by owner, 2026-11-09)|Brief › Scope]]
