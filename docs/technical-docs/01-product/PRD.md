---
type: technical-doc
doc: 1
status: stub
owner: 
updated: 2026-12-05
tags: [technical]
---

# PRD

> **Status: stub. Do not build from this note yet.** Rules: [[Conventions]]. Write from `locked` research only; a missing fact goes back into the research note first.

**What it settles:** Features, priorities and acceptance criteria for each requirement.

**Written from:** [[Requirements Index]] · [[Customers Index]] · [[Feature Catalogue]]

**Draft to start from:** [[01 Product Brief]] (frozen, not a specification)

## 1. Product summary

_Cover: The problem, the product and what the demo must prove, linked to the source notes._

## 2. Users

_Cover: Each customer type (P1 to P6) and the job they need done._

## 3. Scope

_Cover: What is in and out. All must-have requirements are in; R24 is a bonus._

## 4. Features by requirement

_Cover: One subsection for each of R1 to R24: feature IDs, behaviour, priority._

## 5. Acceptance criteria

_Cover: Testable lines for each requirement, from section 10 of its note._

## 6. Differentiators

_Cover: Which items from [[Differentiator Register]] are built._

## 7. Dependencies and risks

_Cover: Order constraints between features and what could block them._

## 8. Open questions

_Anything unanswered. Vault-wide questions go in [[Open Questions]]._

Research for this document was finished on 2026-12-05 (see [[Technical Research Plan]], wave 5). Every section now has a source note, but none of them is `locked`, so the document stays a stub ([[Conventions]] §8). What blocks each section:

- [ ] **§1, §3, §6:** nothing to research. Scope is fixed (all 23 musts, R24 bonus); differentiators are in [[Differentiator Register]] and [[Decision Log]]. `S1` (finals plan, [[Open Questions]]) decides whether D6 joins the scope.
- [ ] **§2 Users:** the persona notes P1–P6 are `researching`, waiting for teammate review and field interviews ([[Customers Index#Cross-persona evidence gaps to close before locking]], `OQ-06`).
- [ ] **§4 Features:** every feature F1–F23 is Must ([[01 Product Brief]]). Behaviour comes from the proposed rules in each R-note's §3 (R21–R24: §5), waiting for the owner's decisions in waves 2–4.
- [ ] **§5 Acceptance criteria:** proposed as `R01-AC1` … in each R-note's §10 (R21–R24: §4). They change if the owner changes the rules they test. Owner to accept or change them along with those rules.
- [ ] **§5 blocked lines:** R12-AC1 (cost per recovery, `OQ-09`), R15-AC8 (bridge scope, `S2`), R16-AC7 (`OQ-10`), R20-AC7 (`OQ-02`), R23-AC5 (finals, `Q6`, `S1`).
- [ ] **§7 Dependencies:** each R-note's §9; no new research needed.
