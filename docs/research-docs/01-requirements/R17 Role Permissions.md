---
type: requirement
id: R17
priority: must
status: stub
owner: 
updated: 2026-11-13
tags: [requirement]
---

# R17 Role Permissions

> **Status: stub. Do not build from this note yet.** Pre-filled on 2026-11-13 from the frozen [[Research Report]]. The "current plan" below is a draft until this note is `locked`. How to fill it in: [[Conventions]].

## 1. What the problem statement says

> "Agent vs Level-2 Manager vs Level-1 Manager vs Executive" (Essentials)

Source: [[Brief#Scope (confirmed by owner, 2026-11-09)|Brief › Scope]], verbatim text in [[Original-Problem-Statement]].

**Our reading:** _To research._

**Assumptions in force:** [[Assumptions#AS2 Manager seniority|AS2]]

## 2. Users, trigger, inputs, outputs

_Who uses it, what starts it, what goes in, what comes out._

- Personas (from draft features): [[P2 Level-2 Manager|P2]] · [[P3 Level-1 Manager|P3]] · [[P4 Executive|P4]]

_To research._

## 3. Business rules

_Number each rule `R17-BR1`, `R17-BR2`, … One rule per line, with exact values._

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

Four roles, ordered as in AS2; the hierarchy is configurable

**In the demo:** Real

**Options considered:** _To research._

**Decision:** not yet recorded in [[Decision Log]].

## 9. Dependencies

_What this needs from other requirements, and what needs this._

- Related requirements: [[R12 Dashboards|R12]] · [[R16 Security and Privacy|R16]]
- Draft features that carry it:
  - F12 Role dashboards ([[01 Product Brief#Features|Product Brief › Features]])
  - F17 RBAC, masking, encryption, retention ([[01 Product Brief#Features|Product Brief › Features]])

## 10. Acceptance criteria

_What a judge can see that proves it works. Each line must be testable._

- Draft from F12: Each role sees only its scope · metrics match fixtures
- Draft from F17: An agent never receives a raw phone number · unmasking creates an audit event · retention jobs run

_To research._

## 11. Open questions

_Anything unanswered. Tick when answered and move the answer into the section above._

- [ ] What can each of the four roles see and do (the full matrix)?
- [ ] What data scope does each role have (own cases, branch, region, all)?
- [ ] Who creates users and changes roles?

Vault-wide questions live in [[Open Questions]].

## Sources

- [[Research Report#7a. Requirements coverage (Prescribed mode)|Research Report §7a]]
- [[Brief#Scope (confirmed by owner, 2026-11-09)|Brief › Scope]]
