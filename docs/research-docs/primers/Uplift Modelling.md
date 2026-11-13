---
type: concept
tags: [machine-learning, fintech, causal-inference]
created: 2026-11-09
updated: 2026-11-09
status: seed
---

# Uplift Modelling

> Don't ask "who will pay?" Ask "who will pay *because* we contacted them?" That's uplift: the extra effect of an action.

## The problem
A normal risk model ranks borrowers by how likely they are to pay. But the borrowers most likely to pay would often pay anyway, so calling them wastes money and annoys them. The borrowers least likely to pay may not respond to any call at all.

## The root cause
Prediction is not cause. "Will pay" mixes two groups: people who pay on their own (contacting them adds nothing) and people who pay *only if* nudged (contacting them helps).

## The idea
Estimate two probabilities for each borrower, and contact the ones with the biggest gap:

```
uplift = P(pay | contacted) − P(pay | not contacted)
```

| Group | P(pay\|contact) | P(pay\|no contact) | Uplift | Action |
|---|---|---|---|---|
| Sure things | high | high | ≈ 0 | Leave alone (a digital reminder at most) |
| Persuadables | high | low | **big** | Contact first |
| Lost causes | low | low | ≈ 0 | Field visit, legal action or settlement |
| Do-not-disturbs | low | higher | negative | Don't contact |

- To learn the second probability, you need a **hold-out group**: a small random set you deliberately don't contact. Tala kept 5% in production and found that calling the top 10% by uplift captured over half of the extra revenue (a practitioner write-up, 2021, not peer-reviewed).
- Simplest method: train two models (a "two-model" or T-learner), one on contacted borrowers and one on the hold-out, and subtract their predictions.

Analogy: an umbrella seller. Selling to people already holding umbrellas is pointless. Sell to the ones who'll get wet without one.

## Where it shows up
- [[Loan Collections in India]]: the learning loop and channel decision (RecoverIQ R3, R14)

## Related
[[Collections Metrics]]

## Where I learned this
[[02 Landscape and Prior Art|Landscape and prior-art research notes]]
