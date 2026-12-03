---
type: pitch
status: draft
owner:
updated: 2026-12-04
tags: [pitch, deck]
---

# Deck Outline

> **Superseded 2026-12-04.** The official template allows exactly 5 content slides plus Slide 0, so this 13-slide plan no longer fits. Slide content now lives in [[PP Content Index]]. Keep this note for its criterion mapping only.

Round 1 idea deck, on the official template. Due 30 Dec 2026 ([[Rules]]). This note decides what each slide says and where its facts come from. It holds no facts of its own: every claim links to the research or technical note that owns it.

Status is `draft` because most sources are not yet locked (see the last column). A slide may go into the deck only when its sources are `locked` or the slide is marked as draft.

## Spine: the six judging criteria

Weights are not published ([[Open Questions]] Q2), so the fallback is equal weights ([[Judge Lens]] §2). Each slide is tagged with the criterion it serves.

| # | Slide | Criterion | Source (owner note) | Source status |
|---|---|---|---|---|
| 1 | Title and one-line restatement | Presentation | [[Brief]] | ready |
| 2 | The problem: overdue loans, spreadsheets, blind field work | Problem understanding | [[Research Report#1. Problem decoded\|Research Report §1]], [[Brief]] | frozen |
| 3 | Why now: RBI recovery-conduct rules from 1 Jan 2027 | Problem understanding | [[Rulebook - RBI Recovery Agent Directions 2026]], [[Compliance Rules Register]] | researching |
| 4 | Who uses it: field agent, managers, executive, borrower | Problem understanding | [[Customers Index]] (P1 to P6) | researching |
| 5 | The solution: one case per overdue account, scored and routed | Implementation | [[R01 Case Intake]], [[R02 Risk Scoring and Ranked Queue]] | researching |
| 6 | What is new: the differentiators | Innovation | [[USP Statement]], [[Differentiator Register]], [[Competitor Matrix]] | researching |
| 7 | Live demo, five minutes: aha in 60 seconds | Presentation, Implementation | [[Research Report#7b. Golden path (J1, about 5 minutes, first aha within 60 s)\|Research Report §7b]], [[Demo Script]] | frozen / stub |
| 8 | All 23 must-haves covered | Implementation | [[Research Report#7a. Requirements coverage (Prescribed mode)\|Research Report §7a]], [[Traceability Matrix]] | frozen / stub |
| 9 | Architecture on one page | Technical feasibility | [[Architecture]], [[Research Report#7c. Architecture\|Research Report §7c]] | stub / frozen |
| 10 | Works with no signal, and where AI fits | Technical feasibility | [[R07 Offline Capability]], [[Offline Sync Spec]], [[R24 AI-Driven Approach]], [[Research Report#7d. AI 20/80 split\|Research Report §7d]] | researching / stub |
| 11 | Risks found and how each is handled | Technical feasibility | [[04 Stress Test]], [[Integration Specs]] | raw / stub |
| 12 | Impact and the path from pilot to scale | Potential impact | [[Research Report#9. Business and impact case\|Research Report §9]], [[R23 Prototype and Pilot-to-Scale]], [[P6 Lender as Buyer]] | frozen / researching |
| 13 | Next 30 days and the ask | Potential impact, Presentation | [[Research Report#10. Judge prep\|Research Report §10]], [[Build Plan]] | frozen / stub |

## Appendix (not shown unless asked)

- Judge questions and answers: [[Research Report#10. Judge prep|Research Report §10]], by panel type ([[Judge Lens]] §3).
- Security and audit detail: [[R15 Audit and Compliance]], [[R16 Security and Privacy]], [[Non-Functional Requirements]].
- Data and API detail: [[Data Model and Data Dictionary]], [[API Contracts]].
- Compliance detail behind slide 3: [[Compliance Rules Register]].

## Open items before the deck is final

- Judging weights and finals format: [[Open Questions]] Q2.
- Whether the event is offline or online: [[Open Questions]] Q7.
- Whether the pre-built prototype is allowed. The owner plan builds before Round 1, and organisers have not confirmed it ([[Brief]] flags).
- Which sources are still not locked. Slides 3, 4, 9, 10, 11 and 12 depend on notes that are `researching`, `stub` or `raw`. Lock them, or mark those slides draft in the deck.
