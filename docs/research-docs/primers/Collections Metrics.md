---
type: concept
tags: [fintech, collections, metrics]
created: 2026-11-09
updated: 2026-11-09
status: seed
---

# Collections Metrics

> Collections teams use five numbers to tell whether they're winning: roll rate, cure rate, collection efficiency, resolution rate and cost-to-collect.

## The problem
"We recovered ₹2 crore this month" sounds great until you learn ₹10 crore was due. A raw total hides whether things are getting better or worse.

## The root cause
Collections is a flow. Loans move between buckets every month, so you have to measure how they move, not just how much money came in.

## The idea
| Metric | Formula (plain words) | Good direction |
|---|---|---|
| **Roll rate / flow rate** | Share of accounts that move to a *worse* bucket this month | ↓ |
| **Cure rate / roll-back** | Share of overdue accounts that come back to current or a better bucket | ↑ |
| **Collection efficiency** | (current collections + overdue collections) ÷ current billing (ICRA's definition) | ↑ |
| **Resolution rate** | Share of allocated cases cured, settled or rolled back in the period | ↑ |
| **Cost-to-collect** | Total collection cost ÷ amount recovered (or ÷ accounts) | ↓ |
| **Ageing** | How the amount owed splits across DPD buckets | Shift toward early buckets |

Analogy: a leaking bucket. Water poured in (collections) only matters next to how fast it leaks out (roll rate).

**Honest leaderboards:** ranking agents by rupees recovered alone rewards grabbing easy cases and pushing too hard. A fairer score divides by case difficulty and counts complaints and harsh actions. Research found deep RL policies cut "harsh" actions by 49–60% while still optimising recovery (Yang et al. 2023, SSRN 4488673).

Context (single sources): collection efficiency on unsecured loan pools fell to about 88% in Dec 2024 (ICRA, via the press). One vendor CEO said lenders spend about ₹42,000 crore a year on collections (⚠ a vendor claim).

## Where it shows up
- [[Loan Collections in India]] · Quasar RecoverIQ requirements R12, R13

## Related
[[Days Past Due and Delinquency Buckets]] · [[Promise to Pay]] · [[Uplift Modelling]]

## Where I learned this
[[01 Domain and Regulation|Domain and regulation research notes]]
