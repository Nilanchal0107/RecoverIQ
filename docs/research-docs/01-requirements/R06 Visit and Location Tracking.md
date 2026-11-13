---
type: requirement
id: R06
priority: must
status: stub
owner: 
updated: 2026-11-13
tags: [requirement]
---

# R06 Visit and Location Tracking

> **Status: stub. Do not build from this note yet.** Pre-filled on 2026-11-13 from the frozen [[Research Report]]. The "current plan" below is a draft until this note is `locked`. How to fill it in: [[Conventions]].

## 1. What the problem statement says

> "Each visit is stamped with time and GPS location at check-in" (Essentials)

Source: [[Brief#Scope (confirmed by owner, 2026-11-09)|Brief › Scope]], verbatim text in [[Original-Problem-Statement]].

**Our reading:** _To research._

## 2. Users, trigger, inputs, outputs

_Who uses it, what starts it, what goes in, what comes out._

- Personas (from draft features): [[P1 Field Recovery Agent|P1]] · [[P2 Level-2 Manager|P2]]

_To research._

## 3. Business rules

_Number each rule `R06-BR1`, `R06-BR2`, … One rule per line, with exact values._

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

`expo-location` fix + accuracy + timestamp at check-in; distance from the borrower's pin-code centroid flagged above a threshold (D9)

**In the demo:** Real

**Differentiators involved:** [[Differentiator Register#D9 Visit Authenticity Check|D9]]

**Options considered:** _To research._

**Decision:** not yet recorded in [[Decision Log]].

## 9. Dependencies

_What this needs from other requirements, and what needs this._

- Related requirements: [[R05 Agent Mobile App|R5]] · [[R07 Offline Capability|R7]] · [[R15 Audit and Compliance|R15]]
- Draft features that carry it:
  - F6 GPS visit check-in ([[01 Product Brief#Features|Product Brief › Features]])

## 10. Acceptance criteria

_What a judge can see that proves it works. Each line must be testable._

- Draft from F6: Check-in stores lat/long/accuracy/time · above the threshold → flagged on the manager view

_To research._

## 11. Open questions

_Anything unanswered. Tick when answered and move the answer into the section above._

- [ ] What GPS accuracy is acceptable, and what happens when no fix is available?
- [ ] How far from the borrower's location counts as suspicious when we only hold a pin code?
- [ ] What does a manager see in order to verify a visit?

Vault-wide questions live in [[Open Questions]].

## Sources

- [[Research Report#7a. Requirements coverage (Prescribed mode)|Research Report §7a]]
- [[Brief#Scope (confirmed by owner, 2026-11-09)|Brief › Scope]]
