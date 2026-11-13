---
type: glossary
chapter: 3
tags: [glossary, finance, delinquency]
---

# G3 · When Payments Stop

← [[G2 Who Lends and Who Sets the Rules]] · [[Glossary]] · Next: [[G4 Collecting the Money]]

> **Scene.** It's the 5th of March. Ravi's repair shop had a slow February, and his account holds ₹6,000. His EMI is ₹9,170. The auto-debit tries to take the EMI, and it fails. Everything in this chapter starts from this moment.

The whole chapter on one line:

```mermaid
flowchart LR
  A["Current<br/>0 DPD"] -->|EMI bounces| B["SMA-0<br/>1–30 DPD<br/>Bucket 1 · soft"]
  B -->|still unpaid| C["SMA-1<br/>31–60 DPD<br/>Bucket 2"]
  C --> D["SMA-2<br/>61–90 DPD<br/>Bucket 3 · hard"]
  D -->|day 91| E["NPA<br/>90+ DPD<br/>provisioning"]
  E --> F["Settlement / write-off<br/>/ legal recovery"]
  B -.->|pays| A
  C -.->|pays| A
  D -.->|pays| A
```

---

## Due Date and Overdue
<!--seen: \bdue dates?\b|\boverdue\b|\barrears\b-->

**Plain meaning:** the **due date** is the day an [[G1 Money and Loans#EMI (Equated Monthly Instalment)|EMI]] must be paid (the 5th for Ravi). From the next day, the unpaid amount is **overdue**. The total overdue amount is the **arrears**.

**Why it matters here:** RecoverIQ's first job (Case Intake) is to load overdue accounts *with how long each has been overdue*. That "how long" is [[#DPD (Days Past Due)|DPD]].

**Seen in:** [[Brief]] · [[Brief#Scope (confirmed by owner, 2026-11-09)|Brief › Scope (confirmed by owner, 2026-11-09)]] · [[Brief#Working assumptions (delegated by owner)|Brief › Working assumptions (delegated by owner)]] · [[Research Report#1. Problem decoded|Research Report › 1. Problem decoded]] · [[Research Report#2. Domain in 60 seconds|Research Report › 2. Domain in 60 seconds]] · [[Research Report#6b. Differentiator candidates (impact × effort)|Research Report › 6b. Differentiator candidates (impact × effort)]] · [[Research Report#7a. Requirements coverage (Prescribed mode)|Research Report › 7a. Requirements coverage (Prescribed mode)]] · [[Research Report#7b. Golden path (J1, about 5 minutes, first aha within 60 s)|Research Report › 7b. Golden path (J1, about 5 minutes, first aha within 60 s)]] · *(+16 more sections)*

## Bounce
<!--seen: \bbounce[sd]?\b|\bbouncing\b-->

> **Scene.** At 6 am on the 5th, Asha Finance's auto-debit request reaches Ravi's bank. There isn't enough money, so the bank rejects it.

**Concept:** a **bounce** is a failed auto-debit of an EMI through a [[G5 Paying Back#Auto-Debit and Mandate|mandate]] (NACH or UPI AutoPay). Usually both the bank and the lender charge a bounce fee.

**Why it matters:** in India, a big share of early delinquency is *technical*. The borrower *can* pay, but the money wasn't in the account on the exact day. Many bounces fix themselves within days. Your notes found NACH bounce rates of about 35% by volume in FY22, though that data is old.

**So what?** A bounce on its own doesn't mean someone is a bad borrower. Treating every bounce like a defaulter is wasteful and unfair. This is the reason [[G4 Collecting the Money#Self-Cure|self-cure]] exists.

**Takeaway:** *A bounce is often **bad timing**, not bad intent.*

**Seen in:** [[Research Report#2. Domain in 60 seconds|Research Report › 2. Domain in 60 seconds]] · [[Research Report#6a. Implementation options for the open decisions|Research Report › 6a. Implementation options for the open decisions]] · [[Research Report#7a. Requirements coverage (Prescribed mode)|Research Report › 7a. Requirements coverage (Prescribed mode)]] · [[Research Report#7b. Golden path (J1, about 5 minutes, first aha within 60 s)|Research Report › 7b. Golden path (J1, about 5 minutes, first aha within 60 s)]] · [[01 Domain and Regulation#1.1 The delinquency lifecycle (plain language)|01 Domain and Regulation › 1.1 The delinquency lifecycle (plain language)]] · [[01 Domain and Regulation#1.4 Glossary (plain definitions)|01 Domain and Regulation › 1.4 Glossary (plain definitions)]] · [[01 Domain and Regulation#3. Market size and pain numbers|01 Domain and Regulation › 3. Market size and pain numbers]] · [[01 Domain and Regulation#6. Could not verify / open items|01 Domain and Regulation › 6. Could not verify / open items]] · *(+4 more sections)*

## Delinquency
<!--seen: \bdelinquen\w*-->

**Plain meaning:** being behind on payments. A **delinquent account** is any loan with at least one overdue instalment. It's a broader, softer word than [[#Default and Default Classification|default]]. Ravi became delinquent on 6 March.

**Seen in:** [[Brief]] · [[01 Domain and Regulation#1.1 The delinquency lifecycle (plain language)|01 Domain and Regulation › 1.1 The delinquency lifecycle (plain language)]] · [[01 Domain and Regulation#1.4 Glossary (plain definitions)|01 Domain and Regulation › 1.4 Glossary (plain definitions)]] · [[01 Domain and Regulation#3. Market size and pain numbers|01 Domain and Regulation › 3. Market size and pain numbers]] · [[01 Domain and Regulation#6. Could not verify / open items|01 Domain and Regulation › 6. Could not verify / open items]] · [[02 Landscape and Prior Art#4. Research papers|02 Landscape and Prior Art › 4. Research papers]] · [[04 Stress Test#Stress test|04 Stress Test › Stress test]] · [[Original-Problem-Statement]]

## DPD (Days Past Due)
<!--seen: \bDPD\d*\b|days past due-->

> **Scene.** Mr Desai has 2,000 overdue accounts. Ravi missed one EMI 3 days ago. Another borrower missed three EMIs. A third paid half.

**Without it:**
1. "He's late" tells you nothing. Late by a day or by a year?
2. Counting *missed EMIs* breaks down for partial payments and for loans with different EMI dates.
3. Two lenders describing "late" in different ways can't be compared, and RBI can't supervise them.

**Root cause:** "lateness" has no single, objective number.

❓ *So how do we solve this?*

**Concept:** **DPD** is the number of days the **oldest unpaid instalment** has been overdue. It's calculated in the bank's end-of-day run. On 6 March Ravi is at 1 DPD, on 4 April he's at 30 DPD, and so on. If he pays the oldest EMI but not the newer one, DPD resets to count from the newer one.

**How it fixes it:** one number, counted in days, works for every loan and every lender. Every other idea in this chapter ([[#Bucket|buckets]], [[#SMA (Special Mention Account)|SMA]], [[#NPA (Non-Performing Asset)|NPA]]) is just a range of DPD.

**The catch:** DPD measures *how late*, not *how likely to pay*. Two borrowers at 45 DPD can be completely different. One lost a job, the other forgot. That's why we also need a [[G4 Collecting the Money#Risk Score and Scorecard|risk score]].

**In your build:** RBI counts by days, not by EMIs. So the "default classification" rule should map DPD → SMA/NPA by default and stay configurable (see [[01 Domain and Regulation#1.2 SMA / NPA classification (RBI, regulatory)]]).

**Takeaway:** *DPD is the **thermometer** of collections. Everything else is a reading on it.*

**Go deeper:** [[Days Past Due and Delinquency Buckets]] (primer)

**Seen in:** [[Brief]] · [[Brief#Scope (confirmed by owner, 2026-11-09)|Brief › Scope (confirmed by owner, 2026-11-09)]] · [[Brief#Working assumptions (delegated by owner)|Brief › Working assumptions (delegated by owner)]] · [[Brief#Flags|Brief › Flags]] · [[Research Report#Codes used in this report|Research Report › Codes used in this report]] · [[Research Report#1. Problem decoded|Research Report › 1. Problem decoded]] · [[Research Report#2. Domain in 60 seconds|Research Report › 2. Domain in 60 seconds]] · [[Research Report#5. Data and APIs|Research Report › 5. Data and APIs]] · *(+24 more sections)*

## Bucket
<!--seen: \bbuckets?\b|\bX bucket\b|\bB[123]\b-->

> **Scene.** Mr Desai can't plan 2,000 different strategies, one for each DPD value.

**Root cause:** each account having a different DPD is too fine-grained to manage people and budgets against.

**Concept:** a **bucket** is a DPD band that groups accounts so the same treatment applies to the whole group. A common scheme:

| Bucket | DPD | Usual treatment |
|---|---|---|
| Current / pre-due | 0 | reminders before the due date |
| "X bucket" (meaning varies) | bounced this cycle, < 30 | quick digital nudge |
| B1 | 1–30 | SMS, WhatsApp, calls |
| B2 | 31–60 | heavier calls, first field visits |
| B3 | 61–90 | field visits, PTP tracking |
| NPA / 90+ | > 90 | recovery, legal, settlement |

**Important:** bucket names are lender jargon, *not* RBI rules. The RBI version is [[#SMA (Special Mention Account)|SMA]]. Lenders differ, especially on "X bucket", so keep buckets configurable.

**The catch:** a bucket can hide differences between the accounts inside it. That's why buckets get combined with a risk score.

**Takeaway:** *Buckets turn a number into **a lane with a playbook**.*

**Go deeper:** [[Days Past Due and Delinquency Buckets]] (primer)

**Seen in:** [[Brief]] · [[Brief#Scope (confirmed by owner, 2026-11-09)|Brief › Scope (confirmed by owner, 2026-11-09)]] · [[Brief#Working assumptions (delegated by owner)|Brief › Working assumptions (delegated by owner)]] · [[Brief#Flags|Brief › Flags]] · [[Research Report#1. Problem decoded|Research Report › 1. Problem decoded]] · [[Research Report#2. Domain in 60 seconds|Research Report › 2. Domain in 60 seconds]] · [[Research Report#6a. Implementation options for the open decisions|Research Report › 6a. Implementation options for the open decisions]] · [[Research Report#7a. Requirements coverage (Prescribed mode)|Research Report › 7a. Requirements coverage (Prescribed mode)]] · *(+10 more sections)*

## Soft Bucket and Hard Bucket
<!--seen: \bsoft bucket\b|\bhard bucket\b|\bearly (?:vs\.? )?(?:late )?collections?\b|\blate collections?\b-->

**Plain meaning:** **soft** buckets (early, roughly up to 30–60 DPD) are worked cheaply through messages and calls. **Hard** buckets (later) need field visits, legal steps or settlement. Soft is cheap and has a high cure rate. Hard is expensive and has a lower one. The same split is also called **early vs late collections**.

**Seen in:** [[01 Domain and Regulation#1.1 The delinquency lifecycle (plain language)|01 Domain and Regulation › 1.1 The delinquency lifecycle (plain language)]] · [[01 Domain and Regulation#1.4 Glossary (plain definitions)|01 Domain and Regulation › 1.4 Glossary (plain definitions)]]

## Pre-Delinquency
<!--seen: \bpre-?delinquency\b|\bBDD\b|\bpre-?due\b-->

**Plain meaning:** the time *before* the due date, while the account is still current. Lenders send "your EMI is due on the 5th" reminders now (also called **BDD**, before due date), because preventing a bounce is cheaper than fixing one.

**Seen in:** [[Research Report#6b. Differentiator candidates (impact × effort)|Research Report › 6b. Differentiator candidates (impact × effort)]] · [[01 Domain and Regulation#1.1 The delinquency lifecycle (plain language)|01 Domain and Regulation › 1.1 The delinquency lifecycle (plain language)]] · [[01 Domain and Regulation#1.4 Glossary (plain definitions)|01 Domain and Regulation › 1.4 Glossary (plain definitions)]] · [[02 Landscape and Prior Art#2a. India|02 Landscape and Prior Art › 2a. India]] · [[01 Product Brief#Out of scope (Won't, this hackathon)|01 Product Brief › Out of scope (Won't, this hackathon)]]

## SMA (Special Mention Account)
<!--seen: \bSMA(?:-?[012])?\b|special mention-->

> **Scene.** RBI wants to spot trouble *before* a loan goes fully bad, and it wants every lender to use the same alarm levels.

**Root cause:** lender bucket names differ, so the regulator needs a single, standard early-warning scale.

**Concept:** RBI's official early-warning tags for overdue loans:

| Tag | Principal or interest overdue for |
|---|---|
| SMA-0 | up to 30 days |
| SMA-1 | 31–60 days |
| SMA-2 | 61–90 days |
| (then) [[#NPA (Non-Performing Asset)\|NPA]] | more than 90 days |

The tag applies to the **borrower** (not just one loan) and is calculated in the day-end run. Revolving accounts (see [[G1 Money and Loans#Credit Card and Revolving Credit|CC/OD]]) use "balance over the limit" for the same day bands.

**How it fixes it:** one alarm scale across all lenders. A borrower's SMA status is shared with RBI's central large-credit database for bigger loans, so lenders see stress early.

**Takeaway:** *SMA is **RBI's version of buckets**, and it's the label a domain judge will expect you to know.*

**Source in your notes:** [[01 Domain and Regulation#1.2 SMA / NPA classification (RBI, regulatory)]]

**Go deeper:** [[Days Past Due and Delinquency Buckets]] (primer)

**Seen in:** [[Research Report#Codes used in this report|Research Report › Codes used in this report]] · [[Research Report#1. Problem decoded|Research Report › 1. Problem decoded]] · [[Research Report#2. Domain in 60 seconds|Research Report › 2. Domain in 60 seconds]] · [[Research Report#Competitor table|Research Report › Competitor table]] · [[Research Report#7b. Golden path (J1, about 5 minutes, first aha within 60 s)|Research Report › 7b. Golden path (J1, about 5 minutes, first aha within 60 s)]] · [[Research Report#Q&A by archetype (draft answers use only facts from this report)|Research Report › Q&A by archetype (draft answers use only facts from this report)]] · [[01 Domain and Regulation#1.1 The delinquency lifecycle (plain language)|01 Domain and Regulation › 1.1 The delinquency lifecycle (plain language)]] · [[01 Domain and Regulation#1.2 SMA / NPA classification (RBI, regulatory)|01 Domain and Regulation › 1.2 SMA / NPA classification (RBI, regulatory)]] · *(+7 more sections)*

## NPA (Non-Performing Asset)
<!--seen: \bNPAs?\b|non-performing-->

> **Scene.** It's 4 June, day 91. Ravi still hasn't paid March's EMI.

**Without it:** a lender could keep showing a dead loan as a healthy asset on its [[G1 Money and Loans#Balance Sheet and Assets|balance sheet]], look profitable, and then suddenly collapse.

**Root cause:** a loan that has stopped paying is no longer really worth what the books say.

❓ *So how do we solve this?*

**Concept:** an **NPA** is a loan overdue for **more than 90 days**. The asset has stopped "performing" (earning). Once a loan is an NPA, the lender must:
- stop counting unpaid interest as income;
- set money aside against it ([[#Provisioning]]).

To get *back* to standard, **all** arrears must be cleared, not just one EMI. These rules are the [[#IRAC Norms]].

**How it fixes it:** the bad loan becomes visible and costs the lender money right away, so lenders try hard to prevent it.

**The catch:** this gives the lender a hard deadline. A lot of collection effort is aimed at *keeping accounts below day 91*. When that turns into pressure on borrowers, it becomes harassment, which is why the rules in [[G7 Rules That Protect Borrowers]] exist.

**Takeaway:** *Day 91 is **the cliff**: the loan goes from "late" to "bad" on the books.*

**Seen in:** [[Research Report#Codes used in this report|Research Report › Codes used in this report]] · [[Research Report#1. Problem decoded|Research Report › 1. Problem decoded]] · [[Research Report#2. Domain in 60 seconds|Research Report › 2. Domain in 60 seconds]] · [[Research Report#Competitor table|Research Report › Competitor table]] · [[Research Report#Past hackathon and open-source projects|Research Report › Past hackathon and open-source projects]] · [[Research Report#Q&A by archetype (draft answers use only facts from this report)|Research Report › Q&A by archetype (draft answers use only facts from this report)]] · [[01 Domain and Regulation#1.1 The delinquency lifecycle (plain language)|01 Domain and Regulation › 1.1 The delinquency lifecycle (plain language)]] · [[01 Domain and Regulation#1.2 SMA / NPA classification (RBI, regulatory)|01 Domain and Regulation › 1.2 SMA / NPA classification (RBI, regulatory)]] · *(+8 more sections)*

## IRAC Norms
<!--seen: \bIRAC(?:P)?\b-->

**Plain meaning:** "Income Recognition, Asset Classification and Provisioning", RBI's rulebook for when a loan becomes an [[#NPA (Non-Performing Asset)|NPA]], when interest can be counted as income, and how much money to set aside. NBFCs moved to the bank-style 90-day norm from Oct 2022.

**Seen in:** [[01 Domain and Regulation#1.1 The delinquency lifecycle (plain language)|01 Domain and Regulation › 1.1 The delinquency lifecycle (plain language)]] · [[01 Domain and Regulation#1.2 SMA / NPA classification (RBI, regulatory)|01 Domain and Regulation › 1.2 SMA / NPA classification (RBI, regulatory)]] · [[01 Domain and Regulation#1.4 Glossary (plain definitions)|01 Domain and Regulation › 1.4 Glossary (plain definitions)]]

## Default and Default Classification
<!--seen: \bdefault classification\b|\bdefault(?:ed|er|ers)\b|\bdefault rule\b|\bloan default\b|\bdefault on\b|\bwill default\b|\bdefault prediction\b-->

**Plain meaning:** **default** means failing to repay as promised. In everyday talk it's used loosely for any missed payment. In a strict sense it means the loan is seriously and persistently unpaid (often 90+ DPD). **Default classification** is the lender's rule for when to *label* an account as defaulted.

**In your build:** the problem statement says "flag as default by missed EMIs, configurable". Your notes recommend counting by DPD and mapping to SMA/NPA by default, with the threshold editable by the manager.

**Seen in:** [[Brief#Scope (confirmed by owner, 2026-11-09)|Brief › Scope (confirmed by owner, 2026-11-09)]] · [[Research Report#2. Domain in 60 seconds|Research Report › 2. Domain in 60 seconds]] · [[Research Report#5. Data and APIs|Research Report › 5. Data and APIs]] · [[Research Report#7a. Requirements coverage (Prescribed mode)|Research Report › 7a. Requirements coverage (Prescribed mode)]] · [[Research Report#7e. Build order (owner plan, everything working before Round 1)|Research Report › 7e. Build order (owner plan, everything working before Round 1)]] · [[01 Domain and Regulation#1.2 SMA / NPA classification (RBI, regulatory)|01 Domain and Regulation › 1.2 SMA / NPA classification (RBI, regulatory)]] · [[01 Domain and Regulation#2.5 DPDP Act 2023 + DPDP Rules 2025|01 Domain and Regulation › 2.5 DPDP Act 2023 + DPDP Rules 2025]] · [[01 Domain and Regulation]] · *(+9 more sections)*

## Ageing
<!--seen: \bageing\b|\baging\b-->

**Plain meaning:** a view of overdue money grouped by how old it is: how much is 0–30 days late, 31–60, and so on. It's basically a bucket report in money. A dashboard showing "ageing" answers "is our overdue book getting older (worse) or younger (better)?"

**Seen in:** [[Brief]] · [[Brief#Scope (confirmed by owner, 2026-11-09)|Brief › Scope (confirmed by owner, 2026-11-09)]] · [[Research Report#2. Domain in 60 seconds|Research Report › 2. Domain in 60 seconds]] · [[Research Report#7a. Requirements coverage (Prescribed mode)|Research Report › 7a. Requirements coverage (Prescribed mode)]] · [[Research Report#7b. Golden path (J1, about 5 minutes, first aha within 60 s)|Research Report › 7b. Golden path (J1, about 5 minutes, first aha within 60 s)]] · [[01 Product Brief#Personas|01 Product Brief › Personas]] · [[01 Product Brief#Requirements (locked, verbatim from the Brief)|01 Product Brief › Requirements (locked, verbatim from the Brief)]] · [[01 Product Brief#Features|01 Product Brief › Features]] · *(+3 more sections)*

## Provisioning
<!--seen: \bprovision(?:ing|s)?\b(?! coverage)-->

> **Scene.** Asha Finance knows some of its NPAs will never come back.

**Root cause:** expected losses have to be admitted *before* they're final, or the profits shown are fake.

**Concept:** **provisioning** means setting aside part of the lender's own profit as a cushion against loans that may not be repaid. The older and riskier the bad loan, the more has to be set aside.

**Why collectors care:** every rupee recovered on an NPA lets the lender *release* some provision back into profit. That's why lenders keep chasing even very old loans.

**Takeaway:** *A provision is **money kept aside for loans you might not get back**.*

**Seen in:** [[Research Report#Q&A by archetype (draft answers use only facts from this report)|Research Report › Q&A by archetype (draft answers use only facts from this report)]] · [[01 Domain and Regulation#1.1 The delinquency lifecycle (plain language)|01 Domain and Regulation › 1.1 The delinquency lifecycle (plain language)]] · [[01 Domain and Regulation#1.4 Glossary (plain definitions)|01 Domain and Regulation › 1.4 Glossary (plain definitions)]]

## Provision Coverage Ratio (PCR)
<!--seen: \bPCR\b|provision coverage-->

**Plain meaning:** provisions ÷ gross NPAs. A PCR of 75.6% (Indian banks, Mar 2026) means banks have set aside ₹75.6 for every ₹100 of bad loans. Higher is safer.

**Seen in:** [[01 Domain and Regulation#3. Market size and pain numbers|01 Domain and Regulation › 3. Market size and pain numbers]]

## GNPA and NNPA
<!--seen: \bGNPA\b|\bNNPA\b|gross NPA-->

**Plain meaning:**
- **GNPA (gross NPA) ratio:** NPAs ÷ total loans, before provisions.
- **NNPA (net NPA):** NPAs minus provisions.

Indian banks' GNPA was 1.8% in Mar 2026, a multi-decade low. NBFCs were at 2.4%. These are the headline "how bad is the bad-loan problem" numbers.

**Seen in:** [[01 Domain and Regulation#3. Market size and pain numbers|01 Domain and Regulation › 3. Market size and pain numbers]] · [[01 Domain and Regulation]]

## Slippage Ratio
<!--seen: \bslippage\b-->

**Plain meaning:** the share of healthy loans that turned into *new* NPAs during the year (1.2% for banks in 2025-26). GNPA is the stock of bad loans. Slippage is the flow of new ones into it.

**Seen in:** [[01 Domain and Regulation#3. Market size and pain numbers|01 Domain and Regulation › 3. Market size and pain numbers]]

## Write-Off
<!--seen: \bwrite-?offs?\b|\bwritten off\b|technical write-->

> **Scene.** Two years later, an old NPA still hasn't paid anything.

**Concept:** a **write-off** removes the loan from the lender's books as an asset, because it's no longer expected to come back. A **technical write-off** removes it from the books *but keeps the legal claim*, and recovery continues.

**Common confusion:** a write-off is *not* a waiver. The borrower still owes the money. Waiving part of the debt is a [[G4 Collecting the Money#OTS (One-Time Settlement)|settlement]].

**Takeaway:** *A write-off is the lender **giving up on the books**, not giving up on the debt.*

**Source in your notes:** RBI's 2023 framework on compromise settlements and technical write-offs, in the [[01 Domain and Regulation#1.4 Glossary (plain definitions)]] table.

**Seen in:** [[01 Domain and Regulation#1.1 The delinquency lifecycle (plain language)|01 Domain and Regulation › 1.1 The delinquency lifecycle (plain language)]] · [[01 Domain and Regulation#1.4 Glossary (plain definitions)|01 Domain and Regulation › 1.4 Glossary (plain definitions)]] · [[01 Domain and Regulation#3. Market size and pain numbers|01 Domain and Regulation › 3. Market size and pain numbers]]
