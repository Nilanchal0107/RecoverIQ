---
type: register
updated: 2026-11-13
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

## Adding an assumption

Use the next free number (`AS7`, …) with the same six fields.
