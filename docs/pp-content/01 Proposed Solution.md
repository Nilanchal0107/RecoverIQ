---
type: pitch-slide
slide: 1
status: draft
owner:
updated: 2026-12-04
tags: [pitch, deck, slide]
---

# 01 Proposed Solution

Template asks: (a) analysis and understanding of the problem, (b) the idea and how it works, (c) key features and unique aspects.

## Slide headline

**From 1 January 2027, every lender in India must prove how it recovers loans. RecoverIQ makes that proof automatic.**

## On the slide

### Left column: the problem we found

- **Bleeding point:** an NBFC branch manager on Monday morning has about 2,000 overdue accounts in Excel, field updates on WhatsApp, and no idea which promises to pay broke over the weekend. ([[Research Report#1. Problem decoded|RR §1]])
- **Root cause:** case data, field visits, digital contact and payment confirmation sit in separate systems. Nobody can prioritise, prove conduct, or trust the status. ([[Research Report#1. Problem decoded|RR §1]])
- **Why now:** RBI's recovery-conduct directions (6 Aug 2026) take effect **1 Jan 2027**. They cover contact only between 08:00 and 19:00, recorded calls kept 6 months, notice a day before the first visit, IIBF-certified agents only, and prompt receipts. [[Research Report#^src-1|1]][[Research Report#^src-2|2]][[Research Report#^src-3|3]] (re-verified on rbi.org.in 2026-12-04; see [[PP Content Index]] verification log)
- **Field reality:** existing collection apps get low Play Store ratings for sync failures, logout loops and battery drain on cheap phones (CG Collect 4.1★, mCollect 4.2★/4.0★, Canara 2.3★). [[Research Report#^src-22|22]][[Research Report#^src-24|24]][[Research Report#^src-26|26]]

### Right column: how RecoverIQ works

Flow (draw as 5 boxes left to right):

1. **Intake:** each overdue loan becomes one case (no duplicates on re-import). R1
2. **Score:** risk score with the top 3 reasons in plain words. R2
3. **Route:** high risk → field agent (allocated by pin code, DPD, certification, workload); low risk → digital self-cure (SMS, email, WhatsApp with a payment link). R3, R4, R8
4. **Act:** agent app works offline; visit stamped with GPS and time; voice note in Hindi or Marathi turned into text. R5–R7, R20
5. **Confirm:** case is PAID only when the payment gateway confirms; receipt sent; reminders stop everywhere. R9, R10

Every step passes through the **Compliance Guard** and lands in one **tamper-evident audit trail**. R15, D1

### Bottom strip: what is unique

| Unique aspect | Why it matters |
|---|---|
| **Compliance Guard (D1):** RBI rules enforced before any call, message, visit or allocation; one-click evidence pack per case | Rules are enforced as the action happens, not checked in a report afterwards |
| **Field-proof app (D5):** works in airplane mode, visible sync queue, no OTP logout loops | Fixes the exact complaints in real app reviews |
| **Payment truth:** "paid" only from a signed gateway webhook, never an agent's tap | No double posting; no calls after the borrower has paid |
| **Explainable AI:** every score shows its reasons; model changes need a manager's approval | Managers can trust it and auditors can check it |

Tagline: *One case. One trail. Full visibility.* ([[Original-Problem-Statement]])

## Visual

- The 5-box flow with the Compliance Guard drawn as a gate under all five.
- Optional small inset: a phone screen showing "Blocked: outside permitted contact window (RBI para 100Y(4))".

## Speaker notes

- Open with the date: "1 January 2027". It is the strongest verified fact we have ([[Research Report#10. Judge prep|RR §10]]).
- Say what the obvious build is (a Kaggle model, a dashboard and SMS) and that it misses field allocation, offline sync, gateway-confirmed payment and enforced conduct rules ([[Research Report#4. Landscape and prior art|RR §4]]).
- GPS stamping is not legally required by the RBI text. Present it as our way of proving conduct, not as a legal duty ([[Research Report#2. Domain in 60 seconds|RR §2]]).

## Sources

- Problem, root cause, why now: [[Research Report#1. Problem decoded|RR §1]]
- Rule-to-feature mapping: [[Research Report#The rules that bind RecoverIQ|RR §2 rules table]], [[Compliance Rules Register]]
- Review evidence: [[Field App Review Themes]], [[Competitor Matrix]]
- Differentiators: [[USP Statement]], [[Differentiator Register]], [[Decision Log]] (D1 + D5 chosen 2026-11-09)

## Before final

- [ ] [[Compliance Rules Register]] and [[USP Statement]] are `researching`; lock or accept them.
- [ ] Check that the 2,000-account figure is labelled as an illustrative scenario, not data from a real lender.
