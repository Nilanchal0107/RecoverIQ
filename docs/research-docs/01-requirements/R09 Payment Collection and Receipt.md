---
type: requirement
id: R09
priority: must
status: stub
owner: 
updated: 2026-11-13
tags: [requirement]
---

# R09 Payment Collection and Receipt

> **Status: stub. Do not build from this note yet.** Pre-filled on 2026-11-13 from the frozen [[Research Report]]. The "current plan" below is a draft until this note is `locked`. How to fill it in: [[Conventions]].

## 1. What the problem statement says

> "on-the-spot payment capture or payment links" (Core); "instant digital receipt to the borrower" (Essentials)

Source: [[Brief#Scope (confirmed by owner, 2026-11-09)|Brief › Scope]], verbatim text in [[Original-Problem-Statement]].

**Our reading:** _To research._

**Assumptions in force:** [[Assumptions#AS4 Live versus simulated channels|AS4]]

## 2. Users, trigger, inputs, outputs

_Who uses it, what starts it, what goes in, what comes out._

- Personas (from draft features): [[P1 Field Recovery Agent|P1]] · [[P5 Borrower|P5]]

_To research._

## 3. Business rules

_Number each rule `R09-BR1`, `R09-BR2`, … One rule per line, with exact values._

_To research._

## 4. States and transitions

_The statuses this function owns and what moves a record between them. Write "Not applicable" if none._

_To research._

## 5. Edge cases and failures

_What can go wrong, and what the system does in each case._

_To research._

## 6. Compliance rules that apply

_Link each rule in the [[Compliance Rules Register]] and say how this function obeys it._

- [[Compliance Rules Register#CR-05 Prompt receipt|CR-05]]: _To research._
- [[Compliance Rules Register#CR-08 Repayment direct to the lender|CR-08]]: _To research._

## 7. How competitors do it

_Link notes in `03-competitors`. See [[Competitor Matrix]]._

_To research._

## 8. Options and chosen approach

_What we considered, what we chose, and why._

**Current plan (draft, from [[Research Report#7a. Requirements coverage (Prescribed mode)|Research Report §7a]]):**

Razorpay test-mode payment link (`reference_id` = instalment ID) [[Research Report#^src-45|45]], shown as a [[G5 Paying Back#QR Code Payment|QR]] on the agent's phone for on-the-spot payment. **Cash path:** a provisional receipt is issued immediately → nudges paused → the agent's deposit is confirmed by the lender's bank → the case moves to paid. Cash of ₹2 lakh or more is **blocked** (section 269ST; ⚠ the section number may differ under the Income-tax Act 2025). Final receipt sent by SMS/email on confirmation

**In the demo:** Real (test mode)

**External services:** [[Integration - Payments]]

**Options considered:** _To research._

**Decision:** not yet recorded in [[Decision Log]].

## 9. Dependencies

_What this needs from other requirements, and what needs this._

- Related requirements: [[R08 Digital Nudges|R8]] · [[R10 Payment Confirmation|R10]]
- Draft features that carry it:
  - F9 Payment collection and receipts ([[01 Product Brief#Features|Product Brief › Features]])

## 10. Acceptance criteria

_What a judge can see that proves it works. Each line must be testable._

- Draft from F9: Receipt within seconds of confirmation · cash never makes a case PAID by itself · nudges pause on provisional cash

_To research._

## 11. Open questions

_Anything unanswered. Tick when answered and move the answer into the section above._

- [ ] Which payment modes are supported on the spot (QR, link, cash)?
- [ ] What does a receipt contain, and when is it provisional versus final?
- [ ] Are partial payments allowed, and how do they change the case?

Vault-wide questions live in [[Open Questions]].

## Sources

- [[Research Report#7a. Requirements coverage (Prescribed mode)|Research Report §7a]]
- [[Brief#Scope (confirmed by owner, 2026-11-09)|Brief › Scope]]
