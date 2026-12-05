---
type: pitch-slide
slide: 4
status: draft
owner:
updated: 2026-12-04
tags: [pitch, deck, slide]
---

# 04 Impact and Benefits

Template asks: (a) expected impact on the target audience, (b) social, economic and environmental benefits, (c) scalability and expected outcomes.

## Slide headline

**Fair recovery for borrowers, provable compliance for lenders, a working day for agents that survives bad signal.**

## On the slide

### Impact by audience (four cards)

| Who | Before | After RecoverIQ |
|---|---|---|
| **Borrower** ([[P5 Borrower]]) | Calls at odd hours, calls even after paying, English-only notices | Contact only 08:00–19:00, reminders stop the moment payment confirms, messages in their language, grievance officer on every message |
| **Field agent** ([[P1 Field Recovery Agent]]) | App fails in weak signal, logout loops, disputed cash attribution | Works offline, every visit GPS-stamped, every payment tied to a gateway record |
| **Managers** ([[P2 Level-2 Manager]], [[P3 Level-1 Manager]]) | Excel allocation, blind field work, broken promises found late | Ranked queue with reasons, live field map, broken promises escalated automatically |
| **Lender / executive** ([[P4 Executive]], [[P6 Lender as Buyer]]) | Can't prove conduct to the RBI; risk of fines and bans | One-click evidence pack per case; live KPIs |

### Why this matters (sourced numbers, pick 3)

- **13,34,244** complaints to the RBI Ombudsman in FY25; **29.25%** about loans and advances. [[Research Report#^src-13|13]]
- RBI fined Bajaj Finance **₹2.5 crore** (2021) over recovery-agent harassment [[Research Report#^src-81|81]] and RBL **₹2.27 crore** [[Research Report#^src-19|19]], and barred Mahindra Finance from using third-party agents (2022) [[Research Report#^src-16|16]].
- **61%** of instant-loan-app users report harassment or extortion. [[Sources#^src-162|162]]
- Microfinance loans 31–180 days overdue rose from **2.1% to 6.4%** of the portfolio between Mar and Dec 2024. [[Research Report#^src-6|6]]
- About **9,000 NBFCs** in India (656 middle layer); every one is bound by the 1 Jan 2027 rules. [[Research Report#^src-74|74]][[Research Report#^src-75|75]][[Research Report#^src-1|1]]

### Benefits

- **Social:** less harassment; fair, explainable decisions (location excluded from the model to avoid proxy discrimination, K20); borrower data masked and kept in India. ([[Research Report#7a. Requirements coverage (Prescribed mode)|RR §7a]] R2, R16)
- **Economic:** low-risk borrowers cure through cheap digital reminders instead of telecalling at ₹38–62 per contact [[Sources#^src-140|140]], so field visits go where they matter (agency payouts reach 40–60% in late buckets [[Sources#^src-139|139]]); fewer disputes; avoided penalties. ([[Research Report#9. Business and impact case|RR §9]])
- **Environmental:** fewer wasted field trips because allocation uses road distance and only high-risk cases go to the field; digital receipts instead of paper. *(Our inference from the design; no measured figure. Keep it to one line.)*

### Scalability: pilot to scale (timeline graphic)

| Phase | Scope | What changes |
|---|---|---|
| 0 · Pilot | 1 branch, ~10 agents, 4 weeks | Nothing: one stack in an Indian region |
| 1 · Lender | All branches | Region and branch levels already in the data model; DLT templates registered |
| 2 · Products | Personal, two-wheeler, microfinance | New contact rules are just rule rows (e.g. microfinance 09:00–18:00 [[Research Report#^src-17\|17]]) |
| 3 · Multi-lender | SaaS, one tenant per lender | Tenant isolation; stateless service scales out; AI on a GPU node |

Source: [[Research Report#9. Business and impact case|RR §9]] (R22, R23).

### Expected outcomes (measured in the pilot)

Promise-to-pay kept rate, cure rate and cost per recovery, measured against a 5% random hold-out group. [[Research Report#^src-43|43]] We will not claim a number before a pilot measures it.

## Visual

- Four audience cards with icons.
- A 4-step horizontal timeline for the pilot-to-scale path.

## Speaker notes

- Keep outcomes as "what we will measure", not promised percentages. This follows the claim policy (S4) and the stress-test finding K5.

## Sources

- Personas: [[Customers Index]]
- Business and impact case: [[Research Report#9. Business and impact case|RR §9]]
- Pain numbers: [[USP Statement]]

## Before final

- [ ] Persona notes P1–P6 are `researching`; lock or accept them.
- [ ] Decide whether to keep the environmental line; it is inferred, not sourced.
