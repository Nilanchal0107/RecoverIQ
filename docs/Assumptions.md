---
type: register
updated: 2026-12-06
tags: [register, assumptions]
---

# Assumptions

The live list of things we are treating as true without confirmation. Any note or code that relies on one cites its ID. When an assumption is confirmed or overturned, change its status here, add a line to [[Decision Log]], and update every note listed under "Affects".

AS1–AS6 were copied from [[Brief#Working assumptions (delegated by owner)|the Brief]] on 2026-11-13. From now on this note is the one to edit; the Brief is a frozen snapshot.

## AS1 Allocation basis

- **Ambiguity:** Allocation basis
- **Assumption taken:** Both: pin code and DPD bucket are hard eligibility filters, then candidates are ranked by proximity, performance and risk, with reassignment and workload caps
- **Why:** Meets both the Core and Essentials wording
- **Status:** open
- **Affects:** [[R04 Allocation|R4]]
- **Asked of the organisers as:** Q8 in [[Open Questions]]

## AS2 Manager seniority

- **Ambiguity:** L1 vs L2 manager seniority
- **Assumption taken:** Seniority rises in the table's order: Agent < **L2 Manager** (branch/team, supervises agents) < **L1 Manager** (regional, escalation target) < Executive. Role hierarchy is configurable
- **Why:** Follows the problem statement's own ordering; configurability covers the opposite reading
- **Status:** open
- **Affects:** [[R17 Role Permissions|R17]]
- **Asked of the organisers as:** Q5 in [[Open Questions]]

## AS3 Sentiment source

- **Ambiguity:** Sentiment source
- **Assumption taken:** Every borrower signal: agent-captured borrower notes (R20, text/voice), call and visit outcomes, nudge replies, and [[G6 Measuring Collections#PTP Kept Rate|PTP kept]]/broken. Aggregated per person → city → state, with the drivers shown
- **Why:** Richer and explainable; ties R19 to R20 and R14
- **Status:** open
- **Affects:** [[R19 Sentiment View|R19]] · [[R20 Borrower Note Capture|R20]] · [[R14 Learning Loop|R14]]
- **Asked of the organisers as:** Q8 in [[Open Questions]]

## AS4 Live versus simulated channels

- **Ambiguity:** Live vs simulated channels and payments
- **Assumption taken:** **Live wherever a free tier exists**: payment gateway in test mode with real webhooks, real email, WhatsApp Cloud API test number, SMS via an Android phone used as a gateway, with a simulator fallback for each. All test/sandbox use is labelled honestly in the demo
- **Why:** A real end-to-end loop beats mocks; ₹0 budget kept
- **Status:** open
- **Affects:** [[R08 Digital Nudges|R8]] · [[R09 Payment Collection and Receipt|R9]] · [[R10 Payment Confirmation|R10]]
- **Asked of the organisers as:** Q4 in [[Open Questions]]

## AS5 Promise-to-pay routing

- **Ambiguity:** Promise-to-pay routing
- **Assumption taken:** Two flows: broken or overdue PTP → next action or escalation to the manager; dispute → routed to the dispute owner (configurable)
- **Why:** Covers both wordings
- **Status:** open
- **Affects:** [[R11 Promise-to-Pay and Escalation|R11]]
- **Asked of the organisers as:** not asked

## AS6 Data

- **Ambiguity:** Data
- **Assumption taken:** Synthetic but realistic overdue-account dataset (Indian pin codes, DPD buckets, EMIs), clearly labelled synthetic; no real customer data
- **Why:** Avoids privacy/IP issues (T&C 06)
- **Status:** open
- **Affects:** [[R01 Case Intake|R1]]
- **Asked of the organisers as:** not asked

## AS7 Field practice

- **Ambiguity:** Day-to-day field and branch practice (visit counts, handsets, span of control, approval workflows, multi-loan reminders, price) is unconfirmed by interviews
- **Assumption taken:** The decided numbers in the locked R-notes and personas stand (each marked "a starting point, not sourced") until interviews say otherwise
- **Why:** No interviews can happen before the 21 Dec build; the numbers are configuration, so a change is cheap
- **Status:** open
- **Affects:** [[P1 Field Recovery Agent|P1]] · [[P2 Level-2 Manager|P2]] · [[P3 Level-1 Manager|P3]] · [[P4 Executive|P4]] · [[P5 Borrower|P5]] · [[P6 Lender as Buyer|P6]]
- **Asked of the organisers as:** not asked; `OQ-06` in [[Open Questions]]

## AS8 Finals format

- **Ambiguity:** Whether the prototype may be brought to and extended at the 36-hour finals, and what the finals deliverable is
- **Assumption taken:** The demo path is built so it can be rebuilt at the finals from the vault ([[R23 Prototype and Pilot-to-Scale|R23]]-BR3); no finals-only scope is planned until the organisers answer
- **Why:** Safe under either answer
- **Status:** open
- **Affects:** [[R23 Prototype and Pilot-to-Scale|R23]] · [[Differentiator Register#D6 Borrower Self-Cure Page|D6]]
- **Asked of the organisers as:** Q6 and Q2 in [[Open Questions]]; `S1`

## AS9 Microfinance contact hours

- **Ambiguity:** Whether the microfinance calling window (09:00–18:00) survives beside the general 08:00–19:00 window in the 2026 directions
- **Assumption taken:** Microfinance portfolios use the stricter 09:00–18:00 window, configurable per portfolio
- **Why:** The stricter window is lawful under either reading
- **Status:** open
- **Affects:** [[Compliance Rules Register#CR-01 Contact window|CR-01]] · [[R08 Digital Nudges|R8]] · [[R15 Audit and Compliance|R15]]
- **Asked of the organisers as:** not asked; `OQ-07` in [[Open Questions]]

## Adding an assumption

Use the next free number (`AS7`, …) with the same six fields.
