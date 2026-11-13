---
type: quality-requirement
id: R21
priority: must
status: stub
owner: 
updated: 2026-11-13
tags: [requirement]
---

# R21 Shared Case Record

> **Status: stub. Do not build from this note yet.** Pre-filled on 2026-11-13 from the frozen [[Research Report]]. The "current plan" below is a draft until this note is `locked`. How to fill it in: [[Conventions]].

## 1. What the problem statement says

> "single shared case record that both agents and managers can retrieve from separate sessions, with consistent status" (Streamlined Recovery)

Source: [[Brief#Scope (confirmed by owner, 2026-11-09)|Brief › Scope]], verbatim text in [[Original-Problem-Statement]].

**Our reading:** _To research._

## 2. What it means in practice

_Turn the wording into something measurable or checkable._

_To research._

## 3. Which functions carry it

_The requirements and features that together deliver this quality._

- Related requirements: [[R05 Agent Mobile App|R5]] · [[R07 Offline Capability|R7]] · [[R10 Payment Confirmation|R10]]
- Draft features that carry it:
  - F5 Agent worklist and case timeline ([[01 Product Brief#Features|Product Brief › Features]])
  - F7 Offline outbox sync (D5) ([[01 Product Brief#Features|Product Brief › Features]])

## 4. How we prove it to judges

_What is shown live, what is shown on a slide._

- Draft from F5: Same status in the app and on the web within one sync · timeline shows calls, visits, nudges, payments, PTPs
- Draft from F7: Airplane-mode actions sync with no duplicates after reconnect · retrying a push doesn't duplicate · a reassigned case becomes read-only

_To research._

## 5. Approach

_What we plan to do and why._

**Current plan (draft, from [[Research Report#7a. Requirements coverage (Prescribed mode)|Research Report §7a]]):**

One `case` row is the truth; status changes only through server commands; app and web subscribe to updates (polling or SSE)

**In the demo:** Real

**Options considered:** _To research._

**Decision:** not yet recorded in [[Decision Log]].

## 6. Open questions

_Anything unanswered. Tick when answered and move the answer into the section above._

- [ ] What are the case statuses, and who or what may change each?
- [ ] How quickly must a change appear in other sessions?
- [ ] What happens when two people act on the same case at once?

Vault-wide questions live in [[Open Questions]].

## Sources

- [[Research Report#7a. Requirements coverage (Prescribed mode)|Research Report §7a]]
- [[Brief#Scope (confirmed by owner, 2026-11-09)|Brief › Scope]]
