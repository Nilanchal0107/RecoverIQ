---
type: concept
tags: [fintech, lending, collections]
created: 2026-11-09
updated: 2026-11-09
source: https://rbi.org.in/scripts/PublicationReportDetails.aspx?ID=1325
status: seed
---

# Days Past Due and Delinquency Buckets

> DPD counts how many days the oldest unpaid instalment is late. Buckets group loans by DPD so each group gets the right treatment.

## The problem
A lender with a million overdue loans can't treat them all the same. A loan that's 3 days late usually means a salary came in late. A loan that's 120 days late usually means real trouble.

## The root cause
How late a loan is predicts whether it will be paid back. The chance of recovery drops steeply as DPD rises. So lateness has to be measured, and the measurement has to drive the action.

## The idea
**DPD (days past due)** = today − the due date of the oldest unpaid EMI (EMI = equated monthly instalment, the fixed monthly loan payment).

| Bucket | DPD | RBI tag | Typical treatment |
|---|---|---|---|
| X / Bucket 0 | 1–30, often "bounced this cycle" (⚠ the meaning varies by lender) | **SMA-0** | Digital nudges, self-cure |
| Bucket 1 | 31–60 | **SMA-1** | Tele-calling |
| Bucket 2 | 61–90 | **SMA-2** | Field visit |
| NPA | 90+ | **NPA** (non-performing asset) | Field, legal action, settlement |

- **SMA** = Special Mention Account, the RBI's early-warning tag.
- **NPA:** once a loan passes 90 DPD, the lender must set money aside against it (**provisioning**). That's why lenders fight hard to stop loans "rolling" across the 90-day line.
- **Soft vs hard bucket:** soft buckets are worked by calls and messages; hard buckets need people on the ground.
- **Default classification** (for example "3 missed EMIs = default") is a **configurable rule**. Each lender sets its own threshold.

Analogy: a fever thermometer. 37.5 °C means rest and fluids, 39 °C means a doctor, 41 °C means hospital. Same patient, different action, decided by one number.

```java
long dpd = ChronoUnit.DAYS.between(oldestUnpaidDueDate, LocalDate.now());
String bucket = dpd <= 30 ? "SMA-0" : dpd <= 60 ? "SMA-1" : dpd <= 90 ? "SMA-2" : "NPA";
```

Context (RBI FSR June 2026): banks' gross NPA ratio was about 1.8% in March 2026, a multi-decade low.

## Where it shows up
- [[Loan Collections in India]]: the first input to case intake and risk scoring
- Quasar RecoverIQ requirements R1, R4, R18

## Related
[[Collections Metrics]] · [[Promise to Pay]]

## Where I learned this
[[01 Domain and Regulation|Domain and regulation research notes]]
