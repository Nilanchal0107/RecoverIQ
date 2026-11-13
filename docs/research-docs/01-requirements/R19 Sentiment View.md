---
type: requirement
id: R19
priority: must
status: stub
owner: 
updated: 2026-11-13
tags: [requirement]
---

# R19 Sentiment View

> **Status: stub. Do not build from this note yet.** Pre-filled on 2026-11-13 from the frozen [[Research Report]]. The "current plan" below is a draft until this note is `locked`. How to fill it in: [[Conventions]].

## 1. What the problem statement says

> "Sentiment is aggregated by city and by state as well the individual person" (Essentials)

Source: [[Brief#Scope (confirmed by owner, 2026-11-09)|Brief › Scope]], verbatim text in [[Original-Problem-Statement]].

**Our reading:** _To research._

**Assumptions in force:** [[Assumptions#AS3 Sentiment source|AS3]]

## 2. Users, trigger, inputs, outputs

_Who uses it, what starts it, what goes in, what comes out._

- Personas (from draft features): [[P3 Level-1 Manager|P3]] · [[P4 Executive|P4]]

_To research._

## 3. Business rules

_Number each rule `R19-BR1`, `R19-BR2`, … One rule per line, with exact values._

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

Every borrower note, call outcome and nudge reply is labelled −1 / 0 / +1 by the local LLM in a batch job (not alongside speech-to-text, to fit in VRAM) → aggregated per person, city and state → shown on a choropleth map with the reasons behind each label (AS3). The synthetic data generator is seeded from cited state stress figures (e.g. [[G2 Who Lends and Who Sets the Rules#Credit Bureau and Credit Score|CRIF]] [[Research Report#^src-6|6]]), so the map is not a self-portrait of random noise; it is labelled as a demo

**In the demo:** Real pipeline; synthetic notes (stated)

**External services:** [[Integration - Sentiment Model]]

**Options considered:** _To research._

**Decision:** not yet recorded in [[Decision Log]].

## 9. Dependencies

_What this needs from other requirements, and what needs this._

- Related requirements: [[R12 Dashboards|R12]] · [[R20 Borrower Note Capture|R20]]
- Draft features that carry it:
  - F19 Sentiment pipeline + map ([[01 Product Brief#Features|Product Brief › Features]])

## 10. Acceptance criteria

_What a judge can see that proves it works. Each line must be testable._

- Draft from F19: Each label has a reason · aggregates recompute on schedule · the map is labelled "demo data"

_To research._

## 11. Open questions

_Anything unanswered. Tick when answered and move the answer into the section above._

- [ ] Which inputs produce sentiment, and on what scale?
- [ ] How are person scores rolled up to city and state (minimum sample size)?
- [ ] What does a manager or executive do with the view?

Vault-wide questions live in [[Open Questions]].

## Sources

- [[Research Report#7a. Requirements coverage (Prescribed mode)|Research Report §7a]]
- [[Brief#Scope (confirmed by owner, 2026-11-09)|Brief › Scope]]
