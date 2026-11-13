---
type: quality-requirement
id: R22
priority: must
status: stub
owner: 
updated: 2026-11-13
tags: [requirement]
---

# R22 Mobile-First Auditable Scalable

> **Status: stub. Do not build from this note yet.** Pre-filled on 2026-11-13 from the frozen [[Research Report]]. The "current plan" below is a draft until this note is `locked`. How to fill it in: [[Conventions]].

## 1. What the problem statement says

> "mobile-first, auditable, compliance-aware, and scalable from a branch pilot to a multi-region, multi-portfolio rollout" (Business Req.)

Source: [[Brief#Scope (confirmed by owner, 2026-11-09)|Brief › Scope]], verbatim text in [[Original-Problem-Statement]].

**Our reading:** _To research._

## 2. What it means in practice

_Turn the wording into something measurable or checkable._

_To research._

## 3. Which functions carry it

_The requirements and features that together deliver this quality._

- Related requirements: [[R15 Audit and Compliance|R15]] · [[R23 Prototype and Pilot-to-Scale|R23]]
- Draft features that carry it:
  - F1 Case intake ([[01 Product Brief#Features|Product Brief › Features]])
  - F15 Compliance Guard + evidence pack (D1) ([[01 Product Brief#Features|Product Brief › Features]])
  - F16 Hash-chained audit log ([[01 Product Brief#Features|Product Brief › Features]])
  - F22 Multi-tenant hierarchy + deployment ([[01 Product Brief#Features|Product Brief › Features]])

## 4. How we prove it to judges

_What is shown live, what is shown on a slide._

- Draft from F1: Re-importing the same file creates 0 new cases · DPD correct against fixtures · rejected rows reported
- Draft from F15: An out-of-window action is blocked online and flagged on sync if done offline · the evidence pack lists every contact with its check result
- Draft from F16: Tampering with a row breaks verification · a purge keeps the chain valid
- Draft from F22: A second portfolio is added by configuration only

_To research._

## 5. Approach

_What we plan to do and why._

**Current plan (draft, from [[Research Report#7a. Requirements coverage (Prescribed mode)|Research Report §7a]]):**

Lender → portfolio → region → branch hierarchy in the data model from day 1; stateless Spring service; scale path in [[Research Report#9. Business and impact case|§9]]

**In the demo:** Real (model) + slide (scale)

**External services:** [[Integration - Hosting]]

**Options considered:** _To research._

**Decision:** not yet recorded in [[Decision Log]].

## 6. Open questions

_Anything unanswered. Tick when answered and move the answer into the section above._

- [ ] What does "scale" mean in numbers (cases, agents, lenders, regions)?
- [ ] What is the organisation hierarchy a lender is modelled with?
- [ ] Which parts are built, and which are shown as a plan?

Vault-wide questions live in [[Open Questions]].

## Sources

- [[Research Report#7a. Requirements coverage (Prescribed mode)|Research Report §7a]]
- [[Brief#Scope (confirmed by owner, 2026-11-09)|Brief › Scope]]
