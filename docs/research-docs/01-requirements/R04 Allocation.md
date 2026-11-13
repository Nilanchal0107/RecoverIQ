---
type: requirement
id: R04
priority: must
status: stub
owner: 
updated: 2026-11-13
tags: [requirement]
---

# R04 Allocation

> **Status: stub. Do not build from this note yet.** Pre-filled on 2026-11-13 from the frozen [[Research Report]]. The "current plan" below is a draft until this note is `locked`. How to fill it in: [[Conventions]].

## 1. What the problem statement says

> "assign cases to agents based on agent proximity, performance, and risk, with support for reassignment and workload balancing" (Core) + "allocated to agents by pin code and DPD (days past due) bucket" (Essentials)

Source: [[Brief#Scope (confirmed by owner, 2026-11-09)|Brief › Scope]], verbatim text in [[Original-Problem-Statement]].

**Our reading:** _To research._

**Assumptions in force:** [[Assumptions#AS1 Allocation basis|AS1]]

## 2. Users, trigger, inputs, outputs

_Who uses it, what starts it, what goes in, what comes out._

- Personas (from draft features): [[P2 Level-2 Manager|P2]] · [[P3 Level-1 Manager|P3]]

_To research._

## 3. Business rules

_Number each rule `R04-BR1`, `R04-BR2`, … One rule per line, with exact values._

_To research._

## 4. States and transitions

_The statuses this function owns and what moves a record between them. Write "Not applicable" if none._

_To research._

## 5. Edge cases and failures

_What can go wrong, and what the system does in each case._

_To research._

## 6. Compliance rules that apply

_Link each rule in the [[Compliance Rules Register]] and say how this function obeys it._

- [[Compliance Rules Register#CR-03 Pre-visit notice|CR-03]]: _To research._
- [[Compliance Rules Register#CR-04 Certified agents only|CR-04]]: _To research._

## 7. How competitors do it

_Link notes in `03-competitors`. See [[Competitor Matrix]]._

_To research._

## 8. Options and chosen approach

_What we considered, what we chose, and why._

**Current plan (draft, from [[Research Report#7a. Requirements coverage (Prescribed mode)|Research Report §7a]]):**

Hard filters (pin-code cluster, DPD bucket, IIBF-certified, capacity) → greedy rank → OR-Tools min-cost assignment with capacity (AS1). Bulk reassignment screen

**In the demo:** Real

**External services:** [[Integration - Maps and Distance]]

**Options considered:** _To research._

**Decision:** not yet recorded in [[Decision Log]].

## 9. Dependencies

_What this needs from other requirements, and what needs this._

- Related requirements: [[R02 Risk Scoring and Ranked Queue|R2]] · [[R03 Channel Decision|R3]] · [[R05 Agent Mobile App|R5]] · [[R17 Role Permissions|R17]]
- Draft features that carry it:
  - F4 Allocation and reassignment ([[01 Product Brief#Features|Product Brief › Features]])
  - F15 Compliance Guard + evidence pack (D1) ([[01 Product Brief#Features|Product Brief › Features]])

## 10. Acceptance criteria

_What a judge can see that proves it works. Each line must be testable._

- Draft from F4: No case goes to an uncertified or over-capacity agent · reassignment moves open work and notifies both agents · per-agent load stays within capacity
- Draft from F15: An out-of-window action is blocked online and flagged on sync if done offline · the evidence pack lists every contact with its check result

_To research._

## 11. Open questions

_Anything unanswered. Tick when answered and move the answer into the section above._

- [ ] How do pin codes map to agents and branches?
- [ ] What is an agent's capacity, and how is "performance" measured for allocation?
- [ ] What triggers reassignment, and what does the agent losing the case see?

Vault-wide questions live in [[Open Questions]].

## Sources

- [[Research Report#7a. Requirements coverage (Prescribed mode)|Research Report §7a]]
- [[Brief#Scope (confirmed by owner, 2026-11-09)|Brief › Scope]]
