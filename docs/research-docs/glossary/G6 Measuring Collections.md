---
type: glossary
chapter: 6
tags: [glossary, finance, metrics]
---

# G6 · Measuring Collections

← [[G5 Paying Back]] · [[Glossary]] · Next: [[G7 Rules That Protect Borrowers]]

> **Scene.** It's month end. The executive asks Mr Desai, "Are we getting better or worse?" "We collected a lot" isn't an answer. This chapter is the scoreboard.

**Root cause for the whole chapter:** collections has many moving parts: buckets, channels, agents and money. Without standard ratios, nobody can compare this month with last month, one branch with another, or one agent with another.

```mermaid
flowchart LR
  C[Current] -- roll rate --> B1[B1]
  B1 -- roll rate --> B2[B2]
  B2 -- roll rate --> B3[B3]
  B3 -- roll rate --> N[NPA]
  B1 -. cure rate .-> C
  B2 -. cure rate .-> C
  B3 -. cure rate .-> C
```

---

## Collection Efficiency
<!--seen: \bcollection efficiency\b|\bcollection rate\b|\bCE\b-->

**Plain meaning:** how much of what was due actually got collected. ICRA's formula: **(current collections + overdue collections) ÷ current billing**. If ₹100 was billed this month and ₹92 came in, collection efficiency is 92%. Because it includes overdue amounts that came in, it can go above 100%. The **collection rate** on a dashboard is the same idea.

**Real world (your notes):** ICRA-rated unsecured pools fell to 88% (Dec 2024) from 92%. Secured SME loans stayed above 95%. This is why [[G1 Money and Loans#Secured and Unsecured Loans|unsecured]] loans need stronger collections.

**Takeaway:** *Collection efficiency is **"of every ₹100 billed, how much came home?"***

**Go deeper:** [[Collections Metrics]] (primer)

**Seen in:** [[Brief]] · [[Brief#Scope (confirmed by owner, 2026-11-09)|Brief › Scope (confirmed by owner, 2026-11-09)]] · [[Research Report#1. Problem decoded|Research Report › 1. Problem decoded]] · [[Research Report#2. Domain in 60 seconds|Research Report › 2. Domain in 60 seconds]] · [[Research Report#7a. Requirements coverage (Prescribed mode)|Research Report › 7a. Requirements coverage (Prescribed mode)]] · [[Research Report#7b. Golden path (J1, about 5 minutes, first aha within 60 s)|Research Report › 7b. Golden path (J1, about 5 minutes, first aha within 60 s)]] · [[01 Domain and Regulation#1.4 Glossary (plain definitions)|01 Domain and Regulation › 1.4 Glossary (plain definitions)]] · [[01 Domain and Regulation#3. Market size and pain numbers|01 Domain and Regulation › 3. Market size and pain numbers]] · *(+6 more sections)*

## Roll Rate
<!--seen: \broll(?:-forward)? rates?\b|\broll-forward\b|\brolls? (?:forward|into)\b-->

> **Scene.** In March, 200 of Mr Desai's accounts were in B1. In April, 50 of them had slid into B2.

**Concept:** **roll rate** = the share of accounts (or balance) in bucket N this month that move to bucket N+1 next month. Here it's 50 ÷ 200 = **25%**.

**Why it matters:** it's an early warning. Rising roll rates in the early buckets mean more NPAs a couple of months later, before the NPA numbers themselves move.

**Takeaway:** *Roll rate measures **how fast things get worse**.*

**Go deeper:** [[Collections Metrics]] (primer)

**Seen in:** [[Research Report#2. Domain in 60 seconds|Research Report › 2. Domain in 60 seconds]] · [[01 Domain and Regulation#1.4 Glossary (plain definitions)|01 Domain and Regulation › 1.4 Glossary (plain definitions)]]

## Flow Rate
<!--seen: \bflow rates?\b-->

**Plain meaning:** roll rates chained across buckets. For example: "of everything current in January, what % reached 90+ by April?" Multiply the roll rates along the way to get it. It shows the end-to-end leak from healthy to bad.

**Seen in:** [[01 Domain and Regulation#1.4 Glossary (plain definitions)|01 Domain and Regulation › 1.4 Glossary (plain definitions)]]

## Cure Rate
<!--seen: \bcure rates?\b|\broll-?back\b|\bcured\b-->

**Plain meaning:** the share of delinquent accounts that return to current (or to a lower bucket) in a period. If 120 of 200 B1 accounts pay up and become current, the cure rate is 60%. It's the opposite of roll rate, and it's the number self-cure and nudges are meant to raise.

**Go deeper:** [[Collections Metrics]] (primer)

**Seen in:** [[Research Report#2. Domain in 60 seconds|Research Report › 2. Domain in 60 seconds]] · [[Research Report#Unit economics and ROI|Research Report › Unit economics and ROI]] · [[Research Report#Pilot-to-scale path (R22, R23)|Research Report › Pilot-to-scale path (R22, R23)]] · [[01 Domain and Regulation#1.4 Glossary (plain definitions)|01 Domain and Regulation › 1.4 Glossary (plain definitions)]] · [[02 Landscape and Prior Art#4. Research papers|02 Landscape and Prior Art › 4. Research papers]] · [[01 Product Brief#Success metrics|01 Product Brief › Success metrics]]

## Normalisation
<!--seen: \bnormali[sz]\w*-->

**Plain meaning:** industry slang for an account fully cured back to 0 DPD, with all arrears cleared. A partial payment that only lowers the bucket isn't normalisation.

**Seen in:** [[01 Domain and Regulation#1.4 Glossary (plain definitions)|01 Domain and Regulation › 1.4 Glossary (plain definitions)]]

## Resolution Rate
<!--seen: \bresolution rate\b|\bresolved\b-->

**Plain meaning:** the share of allocated cases that got *resolved* in the period, whether cured, normalised, settled or rolled back. It's used to judge agencies and agents on their allocation.

**Seen in:** [[Decision Log]] · [[01 Domain and Regulation#1.3 Who does the collecting|01 Domain and Regulation › 1.3 Who does the collecting]] · [[01 Domain and Regulation#1.4 Glossary (plain definitions)|01 Domain and Regulation › 1.4 Glossary (plain definitions)]]

## Recovery Rate
<!--seen: \brecovery rates?\b|\brecovery success\b-->

**Plain meaning:** of the money owed on bad loans, the share actually recovered. Your notes quote one anecdotal figure of "15–16 per cent" for bad loans. That's a single source, so treat it with care.

**Seen in:** [[01 Domain and Regulation#3. Market size and pain numbers|01 Domain and Regulation › 3. Market size and pain numbers]] · [[02 Landscape and Prior Art#5. Differentiator candidates (each tied to a gap found)|02 Landscape and Prior Art › 5. Differentiator candidates (each tied to a gap found)]]

## Cost-to-Collect
<!--seen: \bcost[- ]to[- ]collect\b|\bcost per recovery\b-->

> **Scene.** Priya's visit to Ravi cost ₹400 in travel and time to collect a ₹9,170 EMI. An SMS would have cost under a rupee, if it had worked.

**Concept:** **cost-to-collect** = total collection cost (agency fees, calls, SMS, travel) ÷ amount recovered, or per account. A **cost per recovery** tile on the dashboard shows the same thing.

**Why it matters:** it's the reason for the whole [[G4 Collecting the Money#Channel Decision|channel decision]]. Cheap channels go first, and expensive field visits only where they pay off. Your notes found **no authoritative Indian benchmark** for it, so don't quote one.

**Takeaway:** *Cost-to-collect measures **what each rupee recovered costs to get back**.*

**Go deeper:** [[Collections Metrics]] (primer)

**Seen in:** [[Brief]] · [[Brief#Scope (confirmed by owner, 2026-11-09)|Brief › Scope (confirmed by owner, 2026-11-09)]] · [[Research Report#2. Domain in 60 seconds|Research Report › 2. Domain in 60 seconds]] · [[Research Report#7a. Requirements coverage (Prescribed mode)|Research Report › 7a. Requirements coverage (Prescribed mode)]] · [[01 Domain and Regulation#1.4 Glossary (plain definitions)|01 Domain and Regulation › 1.4 Glossary (plain definitions)]] · [[01 Domain and Regulation#3. Market size and pain numbers|01 Domain and Regulation › 3. Market size and pain numbers]] · [[01 Domain and Regulation#6. Could not verify / open items|01 Domain and Regulation › 6. Could not verify / open items]] · [[01 Product Brief#Personas|01 Product Brief › Personas]] · *(+6 more sections)*

## PTP Kept Rate
<!--seen: \bPTP kept(?: rate)?\b|\bkept rate\b-->

**Plain meaning:** kept promises ÷ all promises made (see [[G4 Collecting the Money#PTP (Promise to Pay)|PTP]]). An agent with 40 PTPs and a 20% kept rate is logging hopeful promises. One with 15 PTPs and a 70% kept rate is getting real commitments. It's a more honest agent metric than the raw PTP count.

**Seen in:** [[Brief#Working assumptions (delegated by owner)|Brief › Working assumptions (delegated by owner)]] · [[Research Report#2. Domain in 60 seconds|Research Report › 2. Domain in 60 seconds]] · [[Research Report#Pilot-to-scale path (R22, R23)|Research Report › Pilot-to-scale path (R22, R23)]] · [[01 Product Brief#Success metrics|01 Product Brief › Success metrics]]

## PAR (Portfolio at Risk)
<!--seen: \bPAR(?: ?\d+(?:[-–]\d+)?\+?)?\b-->

**Plain meaning:** the microfinance favourite. **PAR 31–180** = the share of the loan portfolio that's 31–180 days overdue. PAR 180+ covers older loans. Your notes: microfinance PAR 31–180 tripled from 2.1% to 6.4% between Mar and Dec 2024, then eased to 1.6% by Sep 2026.

**Seen in:** [[01 Domain and Regulation#1.4 Glossary (plain definitions)|01 Domain and Regulation › 1.4 Glossary (plain definitions)]] · [[01 Domain and Regulation#3. Market size and pain numbers|01 Domain and Regulation › 3. Market size and pain numbers]] · [[01 Domain and Regulation]] · [[04 API & Data Brief#Seed / demo data|04 API & Data Brief › Seed / demo data]]

## Agent Performance and Fair Leaderboards
<!--seen: \bleaderboards?\b|\bagent performance\b-->

**Plain meaning:** ranking agents motivates them, but raw "amount collected" is unfair. An agent handling B3 cases in a poor district will always collect less than one handling B1 cases in a city. A **fair leaderboard** compares agents on like-for-like cases, using real numbers only ("no fabricated rankings", as the problem statement says).

**Go deeper:** [[Collections Metrics]] (primer)

**Seen in:** [[Brief]] · [[Brief#Scope (confirmed by owner, 2026-11-09)|Brief › Scope (confirmed by owner, 2026-11-09)]] · [[Research Report#2. Domain in 60 seconds|Research Report › 2. Domain in 60 seconds]] · [[Research Report#6b. Differentiator candidates (impact × effort)|Research Report › 6b. Differentiator candidates (impact × effort)]] · [[Research Report#6c. Weighted scoring (top 6)|Research Report › 6c. Weighted scoring (top 6)]] · [[Research Report#7a. Requirements coverage (Prescribed mode)|Research Report › 7a. Requirements coverage (Prescribed mode)]] · [[Research Report#7b. Golden path (J1, about 5 minutes, first aha within 60 s)|Research Report › 7b. Golden path (J1, about 5 minutes, first aha within 60 s)]] · [[Research Report#7c. Architecture|Research Report › 7c. Architecture]] · *(+10 more sections)*
