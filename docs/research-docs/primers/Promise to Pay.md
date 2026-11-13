---
type: concept
tags: [fintech, collections]
created: 2026-11-09
updated: 2026-11-09
status: seed
---

# Promise to Pay

> A PTP is the borrower's commitment to pay a set amount by a set date. Tracking whether each promise was kept is the backbone of collections follow-up.

## The problem
An agent hears "I'll pay on the 15th" twenty times a day. Without a record, nobody checks on the 16th, and the borrower learns that promises cost nothing.

## The root cause
A spoken promise lives in one person's memory, so it gets lost when the agent changes, the case is reassigned, or the manager simply never sees it.

## The idea
Turn the promise into data with a state:

```
CREATED (amount, due date, channel, borrower's own words)
   ├─ payment confirmed by gateway ≥ amount, on time  → KEPT
   ├─ partial payment                                  → PARTIALLY_KEPT
   └─ due date + grace passes, no confirmed payment    → BROKEN → next action or manager escalation
```

- "Kept" is decided **only** by a confirmed payment, never by an agent ticking a box. See [[Idempotency and Webhooks]].
- **Dispute** is a separate path. "I already paid" or "this isn't my loan" goes to whoever owns disputes, and collection pressure pauses meanwhile (good practice).
- The **PTP kept rate** is a strong signal for the risk score and the agent leaderboard. See [[Collections Metrics]].

Analogy: an IOU note stuck on the fridge with a date on it. Everyone in the house can see it, and on that date somebody checks.

## Where it shows up
- [[Loan Collections in India]] · Quasar RecoverIQ requirement R11

## Related
[[Days Past Due and Delinquency Buckets]]

## Where I learned this
[[01 Domain and Regulation|Domain and regulation research notes]]
