---
type: requirement
id: R11
priority: must
status: stub
owner: 
updated: 2026-11-13
tags: [requirement]
---

# R11 Promise-to-Pay and Escalation

> **Status: stub. Do not build from this note yet.** Pre-filled on 2026-11-13 from the frozen [[Research Report]]. The "current plan" below is a draft until this note is `locked`. How to fill it in: [[Conventions]].

## 1. What the problem statement says

> "track every promise to pay, automatically flag broken promises with the next action or manager escalation, and route disputes to the appropriate owner" (Core)

Source: [[Brief#Scope (confirmed by owner, 2026-11-09)|Brief › Scope]], verbatim text in [[Original-Problem-Statement]].

**Our reading:** _To research._

**Assumptions in force:** [[Assumptions#AS5 Promise-to-pay routing|AS5]]

## 2. Users, trigger, inputs, outputs

_Who uses it, what starts it, what goes in, what comes out._

- Personas (from draft features): [[P1 Field Recovery Agent|P1]] · [[P2 Level-2 Manager|P2]]

_To research._

## 3. Business rules

_Number each rule `R11-BR1`, `R11-BR2`, … One rule per line, with exact values._

_To research._

## 4. States and transitions

_The statuses this function owns and what moves a record between them. Write "Not applicable" if none._

_To research._

## 5. Edge cases and failures

_What can go wrong, and what the system does in each case._

_To research._

## 6. Compliance rules that apply

_Link each rule in the [[Compliance Rules Register]] and say how this function obeys it._

- [[Compliance Rules Register#CR-07 Grievance mechanism|CR-07]]: _To research._

## 7. How competitors do it

_Link notes in `03-competitors`. See [[Competitor Matrix]]._

_To research._

## 8. Options and chosen approach

_What we considered, what we chose, and why._

**Current plan (draft, from [[Research Report#7a. Requirements coverage (Prescribed mode)|Research Report §7a]]):**

PTP state machine (Created → Kept / Partially kept / Broken) set by confirmed payments; scheduler flags broken PTPs → next-best action or L2 escalation; disputes go to a dispute-owner queue (AS5)

**In the demo:** Real (demo clock to pass the due date)

**Options considered:** _To research._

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
