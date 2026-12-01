---
type: draft
status: stub
updated: 2026-11-18
tags: [draft, planning, requirements]
---

# Research Split Draft

> **Status: draft proposal, not agreed.** Who does what is a team decision. Once the team agrees (or swaps notes), write each person into the `owner` field of their requirement notes. How to fill a note: [[Conventions]].

## Where the notes stand (checked 2026-11-18)

All 24 requirement notes are `stub` with no `owner`, and each has 3 unanswered open questions (72 in total).

| Notes | Template | Empty sections |
|---|---|---|
| R1–R20 (functions) | Requirement | 1–8 and 10. Only section 9 (dependencies) and the draft plan are filled |
| R21–R24 (qualities) | Quality requirement | 1 What the problem statement says · 2 What it means in practice · 4 How we prove it to judges · 5 Approach |

Quality notes are about half the work of a function note. The notes with the most compliance rules attached take the most effort: R8 (4 rules), R15 and R16 (3 each), R4 and R9 (2 each).

## Proposed split: 8 notes each

Based on the team table in [[Brief#Team (this event)|Brief › Team]]. Those skills were inferred from GitHub profiles and never confirmed; check them with the team.

| Person | Area | Notes, in research order |
|---|---|---|
| **Nilanchal**: full-stack, fintech | Case data and money | [[R01 Case Intake\|R1]] → [[R18 Default Classification\|R18]] → [[R11 Promise-to-Pay and Escalation\|R11]] → [[R09 Payment Collection and Receipt\|R9]] → [[R10 Payment Confirmation\|R10]] → [[R21 Shared Case Record\|R21]]\* → [[R17 Role Permissions\|R17]] → [[R12 Dashboards\|R12]] |
| **Jamil**: ML and data, n8n | Scoring, AI and messaging | [[R02 Risk Scoring and Ranked Queue\|R2]] → [[R03 Channel Decision\|R3]] → [[R08 Digital Nudges\|R8]] → [[R20 Borrower Note Capture\|R20]] → [[R19 Sentiment View\|R19]] → [[R13 Agent Leaderboard\|R13]] → [[R14 Learning Loop\|R14]] → [[R24 AI-Driven Approach\|R24]]\* (bonus) |
| **Mahipal**: Spring, microservices, Docker | Field app and platform | [[R04 Allocation\|R4]] → [[R05 Agent Mobile App\|R5]] → [[R06 Visit and Location Tracking\|R6]] → [[R07 Offline Capability\|R7]] → [[R16 Security and Privacy\|R16]] → [[R15 Audit and Compliance\|R15]] → [[R22 Mobile-First Auditable Scalable\|R22]]\* → [[R23 Prototype and Pilot-to-Scale\|R23]]\* |

\* Quality notes (lighter template). Mahipal has the most compliance-heavy notes (R15, R16) but also two light ones, so the load evens out.

## Order: three rounds, because the notes depend on each other

| Round | Nilanchal | Jamil | Mahipal | Why this order |
|---|---|---|---|---|
| 1 | R1, R18 | R2, R3 | R4, R5 | Everything else builds on these: R18 feeds R2, R2 feeds R4, R1 feeds all |
| 2 | R11, R9, R10 | R8, R20, R19 | R6, R7, R16 | Uses the round-1 results |
| 3 | R21, R17, R12 | R13, R14, R24 | R15, R22, R23 | Covers the whole system, so it is written last |

At the end of each round:

1. One person runs `/to-questionnaire` on that round's open questions.
2. The three of us hold a `/grill-with-docs` session together to make the decisions.
3. Each note goes to `reviewed` once a second teammate has read it, then to `locked` once the team agrees ([[Conventions]] §4).

## How each person fills a note

1. Set `status: researching` and `owner: <name>` in the note's front matter.
2. Run `/research` on the fact sections only:
   - Function notes: sections 1, 2, 5, 6, 7, plus "Options considered" in section 8.
   - Quality notes: sections 1, 2 and 3.
3. Leave the Decision, business-rule values, states and acceptance criteria for the group session. Add anything undecided to the note's open questions.

## Open questions

- [ ] Does the team agree with this split, or swap notes?
- [ ] Are the inferred skills in [[Brief#Team (this event)|Brief › Team]] correct?
