---
type: requirement
id: R08
priority: must
status: stub
owner: 
updated: 2026-11-13
tags: [requirement]
---

# R08 Digital Nudges

> **Status: stub. Do not build from this note yet.** Pre-filled on 2026-11-13 from the frozen [[Research Report]]. The "current plan" below is a draft until this note is `locked`. How to fill it in: [[Conventions]].

## 1. What the problem statement says

> "SMS, WhatsApp, and email nudges with secure payment links while enforcing frequency caps and quiet hours" (Core)

Source: [[Brief#Scope (confirmed by owner, 2026-11-09)|Brief › Scope]], verbatim text in [[Original-Problem-Statement]].

**Our reading:** _To research._

**Assumptions in force:** [[Assumptions#AS4 Live versus simulated channels|AS4]]

## 2. Users, trigger, inputs, outputs

_Who uses it, what starts it, what goes in, what comes out._

- Personas (from draft features): [[P2 Level-2 Manager|P2]] · [[P3 Level-1 Manager|P3]] · [[P5 Borrower|P5]]

_To research._

## 3. Business rules

_Number each rule `R08-BR1`, `R08-BR2`, … One rule per line, with exact values._

_To research._

## 4. States and transitions

_The statuses this function owns and what moves a record between them. Write "Not applicable" if none._

_To research._

## 5. Edge cases and failures

_What can go wrong, and what the system does in each case._

_To research._

## 6. Compliance rules that apply

_Link each rule in the [[Compliance Rules Register]] and say how this function obeys it._

- [[Compliance Rules Register#CR-01 Contact window|CR-01]]: _To research._
- [[Compliance Rules Register#CR-06 No harsh methods|CR-06]]: _To research._
- [[Compliance Rules Register#CR-11 SMS template registration|CR-11]]: _To research._
- [[Compliance Rules Register#CR-12 WhatsApp debt-collection ban|CR-12]]: _To research._

## 7. How competitors do it

_Link notes in `03-competitors`. See [[Competitor Matrix]]._

_To research._

## 8. Options and chosen approach

_What we considered, what we chose, and why._

**Current plan (draft, from [[Research Report#7a. Requirements coverage (Prescribed mode)|Research Report §7a]]):**

Nudge orchestrator → channel adapters: Brevo email [[Research Report#^src-54|54]], Android SMS gateway [[Research Report#^src-52|52]] (sends only to an allow-list of team phones), WhatsApp Cloud API test number [[Research Report#^src-50|50]] (template submitted in week 1). Caps counted **per borrower**, not per loan, and quiet hours enforced by the Compliance Guard. Per-channel kill switch

**In the demo:** Real sends; WhatsApp to 5 test numbers; SMS not DLT-registered (stated)

**Differentiators involved:** [[Differentiator Register#D1 Compliance Guard|D1]]

**External services:** [[Integration - WhatsApp]] · [[Integration - SMS]] · [[Integration - Email]]

**Options considered:** _To research._

**Decision:** not yet recorded in [[Decision Log]].

## 9. Dependencies

_What this needs from other requirements, and what needs this._

- Related requirements: [[R03 Channel Decision|R3]] · [[R09 Payment Collection and Receipt|R9]] · [[R15 Audit and Compliance|R15]]
- Draft features that carry it:
  - F8 Nudge orchestrator ([[01 Product Brief#Features|Product Brief › Features]])
  - F15 Compliance Guard + evidence pack (D1) ([[01 Product Brief#Features|Product Brief › Features]])

## 10. Acceptance criteria

_What a judge can see that proves it works. Each line must be testable._

- Draft from F8: A cap or window breach is blocked with a reason · each channel can be toggled · [[G7 Rules That Protect Borrowers#Grievance Redressal and GRO|grievance]] footer present
- Draft from F15: An out-of-window action is blocked online and flagged on sync if done offline · the evidence pack lists every contact with its check result

_To research._

## 11. Open questions

_Anything unanswered. Tick when answered and move the answer into the section above._

- [ ] What are the exact frequency caps and quiet hours, and what is the source for each number?
- [ ] Which templates exist per channel and language, and what triggers each?
- [ ] What stops nudges (payment, promise to pay, dispute, opt-out)?

Vault-wide questions live in [[Open Questions]].

## Sources

- [[Research Report#7a. Requirements coverage (Prescribed mode)|Research Report §7a]]
- [[Brief#Scope (confirmed by owner, 2026-11-09)|Brief › Scope]]
