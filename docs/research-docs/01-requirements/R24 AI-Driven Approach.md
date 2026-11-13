---
type: quality-requirement
id: R24
priority: bonus
status: stub
owner: 
updated: 2026-11-13
tags: [requirement]
---

# R24 AI-Driven Approach

> **Status: stub. Do not build from this note yet.** Pre-filled on 2026-11-13 from the frozen [[Research Report]]. The "current plan" below is a draft until this note is `locked`. How to fill it in: [[Conventions]].

## 1. What the problem statement says

> "An AI-driven approach is encouraged, but rule-based logic is equally acceptable" (Business Req.)

Source: [[Brief#Scope (confirmed by owner, 2026-11-09)|Brief › Scope]], verbatim text in [[Original-Problem-Statement]].

**Our reading:** _To research._

## 2. What it means in practice

_Turn the wording into something measurable or checkable._

_To research._

## 3. Which functions carry it

_The requirements and features that together deliver this quality._

- Related requirements: [[R02 Risk Scoring and Ranked Queue|R2]] · [[R14 Learning Loop|R14]] · [[R19 Sentiment View|R19]] · [[R20 Borrower Note Capture|R20]]
- Draft features that carry it:
  - F2 Risk scoring with reasons ([[01 Product Brief#Features|Product Brief › Features]])
  - F14 Learning loop ([[01 Product Brief#Features|Product Brief › Features]])

## 4. How we prove it to judges

_What is shown live, what is shown on a slide._

- Draft from F2: Every case has a score + ≥ 1 reason · the queue is sorted by score · the score updates on case events
- Draft from F14: No model or weight change goes live without approval · the hold-out is excluded from treatment · the proposal shows its reasons

_To research._

## 5. Approach

_What we plan to do and why._

**Current plan (draft, from [[Research Report#7a. Requirements coverage (Prescribed mode)|Research Report §7a]]):**

ML score v2 + SHAP, STT, LLM sentiment, learning loop

**In the demo:** Real

**Options considered:** _To research._

**Decision:** not yet recorded in [[Decision Log]].

## 6. Open questions

_Anything unanswered. Tick when answered and move the answer into the section above._

- [ ] Where is AI used, and what is the rule-based fallback for each use?
- [ ] How is each AI output explained to its user?
- [ ] What do we claim about accuracy, and what evidence backs each claim?

Vault-wide questions live in [[Open Questions]].

## Sources

- [[Research Report#7a. Requirements coverage (Prescribed mode)|Research Report §7a]]
- [[Brief#Scope (confirmed by owner, 2026-11-09)|Brief › Scope]]
