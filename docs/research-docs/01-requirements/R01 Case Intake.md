---
type: requirement
id: R01
priority: must
status: stub
owner: 
updated: 2026-11-13
tags: [requirement]
---

# R01 Case Intake

> **Status: stub. Do not build from this note yet.** Pre-filled on 2026-11-13 from the frozen [[Research Report]]. The "current plan" below is a draft until this note is `locked`. How to fill it in: [[Conventions]].

## 1. What the problem statement says

> "load overdue accounts, including how long each has been overdue … create exactly one case per account without duplicates" (Core)

Source: [[Brief#Scope (confirmed by owner, 2026-11-09)|Brief › Scope]], verbatim text in [[Original-Problem-Statement]].

**Our reading:** _To research._

**Assumptions in force:** [[Assumptions#AS6 Data|AS6]]

## 2. Users, trigger, inputs, outputs

_Who uses it, what starts it, what goes in, what comes out._

- Personas (from draft features): [[P2 Level-2 Manager|P2]]

_To research._

## 3. Business rules

_Number each rule `R01-BR1`, `R01-BR2`, … One rule per line, with exact values._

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

CSV/JSON import → upsert on `UNIQUE(lender_id, loan_account_no)`; DPD computed from the oldest unpaid due date. Re-importing the same file creates 0 new cases (shown live)

**In the demo:** Real (synthetic data)

**External services:** [[Integration - Seed Data]]

**Options considered:** _To research._

**Decision:** not yet recorded in [[Decision Log]].

## 9. Dependencies

_What this needs from other requirements, and what needs this._

- Related requirements: [[R02 Risk Scoring and Ranked Queue|R2]] · [[R18 Default Classification|R18]] · [[R21 Shared Case Record|R21]]
- Draft features that carry it:
  - F1 Case intake ([[01 Product Brief#Features|Product Brief › Features]])

## 10. Acceptance criteria

_What a judge can see that proves it works. Each line must be testable._

- Draft from F1: Re-importing the same file creates 0 new cases · DPD correct against fixtures · rejected rows reported

_To research._

## 11. Open questions

_Anything unanswered. Tick when answered and move the answer into the section above._

- [ ] Which columns must an intake file contain, and which are optional?
- [ ] What uniquely identifies an account when one borrower has several loans, or two lenders upload?
- [ ] What happens to an existing case when a re-import shows the account is no longer overdue?

Vault-wide questions live in [[Open Questions]].

## Sources

- [[Research Report#7a. Requirements coverage (Prescribed mode)|Research Report §7a]]
- [[Brief#Scope (confirmed by owner, 2026-11-09)|Brief › Scope]]
