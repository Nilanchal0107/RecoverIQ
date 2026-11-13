---
type: requirement
id: R02
priority: must
status: stub
owner: 
updated: 2026-11-13
tags: [requirement]
---

# R02 Risk Scoring and Ranked Queue

> **Status: stub. Do not build from this note yet.** Pre-filled on 2026-11-13 from the frozen [[Research Report]]. The "current plan" below is a draft until this note is `locked`. How to fill it in: [[Conventions]].

## 1. What the problem statement says

> "calculate a dynamic score for every case, with reasons, using rulebased logic or AI, and rank the work queue by priority" (Core)

Source: [[Brief#Scope (confirmed by owner, 2026-11-09)|Brief › Scope]], verbatim text in [[Original-Problem-Statement]].

**Our reading:** _To research._

## 2. Users, trigger, inputs, outputs

_Who uses it, what starts it, what goes in, what comes out._

- Personas (from draft features): [[P1 Field Recovery Agent|P1]] · [[P2 Level-2 Manager|P2]]

_To research._

## 3. Business rules

_Number each rule `R02-BR1`, `R02-BR2`, … One rule per line, with exact values._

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

v1 points scorecard (DPD, bounces, PTP history, contactability) with reason strings → v2 LightGBM trained on Home Credit [[G1 Money and Loans#Instalment|instalment]] behaviour [[Research Report#^src-70|70]] (L&T [[Research Report#^src-69|69]] is a first-EMI default dataset and doesn't match collections), SHAP top-3 reasons in plain words (D8). Pin code, city and other location features are **excluded** from the model (proxy-discrimination risk). Score recomputed on every case event

**In the demo:** Real (model trained on a proxy dataset; stated)

**Differentiators involved:** [[Differentiator Register#D8 Plain-Language Reason Codes|D8]]

**External services:** [[Integration - Risk Model Training Data]]

**Options considered:** _To research._

**Decision:** not yet recorded in [[Decision Log]].

## 9. Dependencies

_What this needs from other requirements, and what needs this._

- Related requirements: [[R01 Case Intake|R1]] · [[R03 Channel Decision|R3]] · [[R14 Learning Loop|R14]] · [[R24 AI-Driven Approach|R24]]
- Draft features that carry it:
  - F2 Risk scoring with reasons ([[01 Product Brief#Features|Product Brief › Features]])

## 10. Acceptance criteria

_What a judge can see that proves it works. Each line must be testable._

- Draft from F2: Every case has a score + ≥ 1 reason · the queue is sorted by score · the score updates on case events

_To research._

## 11. Open questions

_Anything unanswered. Tick when answered and move the answer into the section above._

- [ ] Which inputs feed the score, and what weight does each carry in the first version?
- [ ] What is the score scale, and what counts as high versus low?
- [ ] When is a score recalculated, and how is each reason worded for the user?

Vault-wide questions live in [[Open Questions]].

## Sources

- [[Research Report#7a. Requirements coverage (Prescribed mode)|Research Report §7a]]
- [[Brief#Scope (confirmed by owner, 2026-11-09)|Brief › Scope]]
