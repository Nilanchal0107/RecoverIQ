---
type: requirement
id: R10
priority: must
status: stub
owner: 
updated: 2026-11-13
tags: [requirement]
---

# R10 Payment Confirmation

> **Status: stub. Do not build from this note yet.** Pre-filled on 2026-11-13 from the frozen [[Research Report]]. The "current plan" below is a draft until this note is `locked`. How to fill it in: [[Conventions]].

## 1. What the problem statement says

> "mark a case as paid only after confirmation from the payment gateway, preventing duplicate posting" (Core)

Source: [[Brief#Scope (confirmed by owner, 2026-11-09)|Brief › Scope]], verbatim text in [[Original-Problem-Statement]].

**Our reading:** _To research._

**Assumptions in force:** [[Assumptions#AS4 Live versus simulated channels|AS4]]

## 2. Users, trigger, inputs, outputs

_Who uses it, what starts it, what goes in, what comes out._

- Personas (from draft features): [[P2 Level-2 Manager|P2]] · [[P5 Borrower|P5]]

_To research._

## 3. Business rules

_Number each rule `R10-BR1`, `R10-BR2`, … One rule per line, with exact values._

_To research._

## 4. States and transitions

_The statuses this function owns and what moves a record between them. Write "Not applicable" if none._

_To research._

## 5. Edge cases and failures

_What can go wrong, and what the system does in each case._

_To research._

## 6. Compliance rules that apply

_Link each rule in the [[Compliance Rules Register]] and say how this function obeys it._

_To research._

## 7. How competitors do it

_Link notes in `03-competitors`. See [[Competitor Matrix]]._

_To research._

## 8. Options and chosen approach

_What we considered, what we chose, and why._

**Current plan (draft, from [[Research Report#7a. Requirements coverage (Prescribed mode)|Research Report §7a]]):**

Webhook-only state change: HMAC check → `processed_events` UNIQUE on event ID → [[G5 Paying Back#Ledger|ledger]] post in one transaction → receipt → nudges auto-stopped (D2) [[Research Report#^src-46|46]][[Research Report#^src-47|47]]. A reconciliation poller fetches the payment-link status every few minutes, because Razorpay disables a webhook after 24 h of failed retries [[Research Report#^src-83|83]]. Webhook health is checked before every demo

**In the demo:** Real (test mode)

**Differentiators involved:** [[Differentiator Register#D2 Payment Truth|D2]]

**External services:** [[Integration - Payments]]

**Options considered:** _To research._

**Decision:** not yet recorded in [[Decision Log]].

## 9. Dependencies

_What this needs from other requirements, and what needs this._

- Related requirements: [[R09 Payment Collection and Receipt|R9]] · [[R11 Promise-to-Pay and Escalation|R11]] · [[R21 Shared Case Record|R21]]
- Draft features that carry it:
  - F10 Gateway confirmation and [[G5 Paying Back#Ledger|ledger]] ([[01 Product Brief#Features|Product Brief › Features]])

## 10. Acceptance criteria

_What a judge can see that proves it works. Each line must be testable._

- Draft from F10: A duplicate webhook posts once · an invalid signature is rejected · PAID only via webhook or poller

_To research._

## 11. Open questions

_Anything unanswered. Tick when answered and move the answer into the section above._

- [ ] Which gateway events change case state, and what happens if the confirmation never arrives?
- [ ] How is a duplicate or out-of-order event detected?
- [ ] What does each role see while a payment is awaiting confirmation?

Vault-wide questions live in [[Open Questions]].

## Sources

- [[Research Report#7a. Requirements coverage (Prescribed mode)|Research Report §7a]]
- [[Brief#Scope (confirmed by owner, 2026-11-09)|Brief › Scope]]
