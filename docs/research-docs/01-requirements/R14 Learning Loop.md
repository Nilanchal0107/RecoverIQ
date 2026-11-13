---
type: requirement
id: R14
priority: must
status: stub
owner: 
updated: 2026-11-13
tags: [requirement]
---

# R14 Learning Loop

> **Status: stub. Do not build from this note yet.** Pre-filled on 2026-11-13 from the frozen [[Research Report]]. The "current plan" below is a draft until this note is `locked`. How to fill it in: [[Conventions]].

## 1. What the problem statement says

> "feed outcomes back into risk scores and next-best actions while remaining explainable and subject to manager review" (Core)

Source: [[Brief#Scope (confirmed by owner, 2026-11-09)|Brief › Scope]], verbatim text in [[Original-Problem-Statement]].

**Our reading:** _To research._

## 2. Users, trigger, inputs, outputs

_Who uses it, what starts it, what goes in, what comes out._

- Personas (from draft features): [[P3 Level-1 Manager|P3]]

_To research._

## 3. Business rules

_Number each rule `R14-BR1`, `R14-BR2`, … One rule per line, with exact values._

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

Nightly job compares predicted and actual outcomes → proposes new scorecard weights / retrained model → **manager approves before activation**; a 5% random hold-out is the lift-measurement design [[Research Report#^src-43|43]]. Demo shows the **mechanism only**; no lift number is claimed from simulated data. Backtest the score on Home Credit's real instalment-payment history [[Research Report#^src-70|70]]

**In the demo:** Real mechanism; outcomes simulated (stated)

**External services:** [[Integration - Risk Model Training Data]]

**Options considered:** _To research._

**Decision:** not yet recorded in [[Decision Log]].

## 9. Dependencies

_What this needs from other requirements, and what needs this._

- Related requirements: [[R02 Risk Scoring and Ranked Queue|R2]] · [[R24 AI-Driven Approach|R24]]
- Draft features that carry it:
  - F14 Learning loop ([[01 Product Brief#Features|Product Brief › Features]])

## 10. Acceptance criteria

_What a judge can see that proves it works. Each line must be testable._

- Draft from F14: No model or weight change goes live without approval · the hold-out is excluded from treatment · the proposal shows its reasons

_To research._

## 11. Open questions

_Anything unanswered. Tick when answered and move the answer into the section above._

- [ ] Which outcomes feed back into scoring, and how often?
- [ ] What exactly does a manager review and approve?
- [ ] How do we show the loop working without real outcome data?

Vault-wide questions live in [[Open Questions]].

## Sources

- [[Research Report#7a. Requirements coverage (Prescribed mode)|Research Report §7a]]
- [[Brief#Scope (confirmed by owner, 2026-11-09)|Brief › Scope]]
