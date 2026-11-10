---
type: glossary
chapter: 4
tags: [glossary, finance, collections]
---

# G4 · Collecting the Money

← [[G3 When Payments Stop]] · [[Glossary]] · Next: [[G5 Paying Back]]

> **Scene.** Ravi is now at 12 [[G3 When Payments Stop#DPD (Days Past Due)|DPD]]. Mr Desai has 2,000 accounts like his, 40 agents and a limited budget. Who should be contacted, how, by whom, and what counts as success? This chapter covers the vocabulary of the actual work.

---

## Collections and Recovery
<!--seen: \bcollections?\b(?! efficiency| rate| agenc)|\brecovery\b(?! agent| rate) | nolink-->

**Without a process:**
1. Every overdue account gets the same treatment, so money is wasted calling people who'd have paid anyway.
2. Hard cases are noticed too late, after they've crossed the [[G3 When Payments Stop#NPA (Non-Performing Asset)|NPA]] line.
3. Nobody can prove *how* borrowers were treated.

**Root cause:** overdue accounts differ widely, but lenders handle them as one undifferentiated pile in a spreadsheet.

❓ *So how do we solve this?*

**Concept:**
- **Collections** is the organised work of getting overdue EMIs paid while the loan is still alive, usually in the early buckets.
- **Recovery** is the later, heavier stage: getting money back from loans that have gone bad (NPA, legal, settlement).

The industry uses the words loosely, but the progression is: *reminder → collection → recovery → settlement or write-off*.

**Takeaway:** *Collections is about **keeping the customer**. Recovery is about **getting back what's left**.*

**Go deeper:** [[Loan Collections in India]] (primer)

**Seen in:** [[Brief]] · [[Brief#Scope (confirmed by owner, 2026-11-09)|Brief › Scope (confirmed by owner, 2026-11-09)]] · [[Brief#Flags|Brief › Flags]] · [[Research Report#TL;DR|Research Report › TL;DR]] · [[Research Report#1. Problem decoded|Research Report › 1. Problem decoded]] · [[Research Report#2. Domain in 60 seconds|Research Report › 2. Domain in 60 seconds]] · [[Research Report#The rules that bind RecoverIQ|Research Report › The rules that bind RecoverIQ]] · [[Research Report#4. Landscape and prior art|Research Report › 4. Landscape and prior art]] · *(+59 more sections)*

## Case
<!--seen: \bcases?\b(?= record|\s+per\b)|\bone case\b|\bcase record\b | nolink-->

**Plain meaning:** the single working record for one overdue account. It holds the history, calls, visits, promises, payments and current owner. The problem statement insists on **exactly one case per account**, shared by agents, managers and executives. Duplicate cases cause double calls (harassment) and double counting (wrong dashboards).

**Seen in:** [[Brief]] · [[Brief#Scope (confirmed by owner, 2026-11-09)|Brief › Scope (confirmed by owner, 2026-11-09)]] · [[Research Report#1. Problem decoded|Research Report › 1. Problem decoded]] · [[Research Report#Competitor table|Research Report › Competitor table]] · [[Research Report#7. MVP plan|Research Report › 7. MVP plan]] · [[Research Report#7a. Requirements coverage (Prescribed mode)|Research Report › 7a. Requirements coverage (Prescribed mode)]] · [[Research Report#7c. Architecture|Research Report › 7c. Architecture]] · [[Research Report#11. Go/No-Go and open questions|Research Report › 11. Go/No-Go and open questions]] · *(+9 more sections)*

## Self-Cure
<!--seen: \bself-?cur\w*|\bself-care\b-->

> **Scene.** Ravi's bounce happened because a customer paid him late. On the 8th he has the money.

**Root cause:** most early delinquency is [[G3 When Payments Stop#Bounce|technical]]. The borrower would pay if it were easy.

**Concept:** **self-cure** means the borrower pays without any human contact, usually after a reminder with a [[G5 Paying Back#Payment Link|payment link]]. The "digital self-cure track" is the route for low-risk cases.

**How it fixes it:** expensive agents are kept for the cases that actually need them. Borrowers who'd pay anyway aren't embarrassed by a visit.

**The catch:** if the system guesses wrong and a high-risk case sits in the digital track, the case ages quietly. So the [[#Risk Score and Scorecard|risk score]] and [[#Channel Decision]] have to be good, and they have to be watched. (The problem statement says "self-care", but it means self-cure.)

**Takeaway:** *Self-cure is **making paying easier than ignoring**.*

**Seen in:** [[Brief]] · [[Brief#Scope (confirmed by owner, 2026-11-09)|Brief › Scope (confirmed by owner, 2026-11-09)]] · [[Research Report#1. Problem decoded|Research Report › 1. Problem decoded]] · [[Research Report#6b. Differentiator candidates (impact × effort)|Research Report › 6b. Differentiator candidates (impact × effort)]] · [[Research Report#6c. Weighted scoring (top 6)|Research Report › 6c. Weighted scoring (top 6)]] · [[01 Domain and Regulation#1.3 Who does the collecting|01 Domain and Regulation › 1.3 Who does the collecting]] · [[01 Domain and Regulation#1.4 Glossary (plain definitions)|01 Domain and Regulation › 1.4 Glossary (plain definitions)]] · [[01 Domain and Regulation]] · *(+4 more sections)*

## Nudge
<!--seen: \bnudges?\b-->

**Plain meaning:** a short, polite reminder sent by SMS, WhatsApp, email or voice: "Your EMI of ₹9,170 is overdue. Pay here: link." Nudges are the main tool of self-cure. They're limited by [[G7 Rules That Protect Borrowers#Frequency Cap|frequency caps]], [[G7 Rules That Protect Borrowers#Contact Window|quiet hours]] and channel rules ([[G7 Rules That Protect Borrowers#DLT (Distributed Ledger Technology)|DLT]], [[G7 Rules That Protect Borrowers#WhatsApp Business Policy|WhatsApp]]).

**Seen in:** [[Brief]] · [[Brief#Scope (confirmed by owner, 2026-11-09)|Brief › Scope (confirmed by owner, 2026-11-09)]] · [[Brief#Working assumptions (delegated by owner)|Brief › Working assumptions (delegated by owner)]] · [[Research Report#1. Problem decoded|Research Report › 1. Problem decoded]] · [[Research Report#The rules that bind RecoverIQ|Research Report › The rules that bind RecoverIQ]] · [[Research Report#Past hackathon and open-source projects|Research Report › Past hackathon and open-source projects]] · [[Research Report#5. Data and APIs|Research Report › 5. Data and APIs]] · [[Research Report#6b. Differentiator candidates (impact × effort)|Research Report › 6b. Differentiator candidates (impact × effort)]] · *(+32 more sections)*

## Tele-Calling, IVR and Voice Bots
<!--seen: \btele-?call\w*|\bIVR\b|\bvoice bots?\b|\bcall cent(?:re|er)s?\b-->

**Plain meaning:**
- **Tele-calling:** a human calling borrowers from a call centre.
- **IVR (interactive voice response):** a recorded call where the borrower presses keys ("Press 1 to pay now").
- **Voice bot:** an AI that talks.

These sit between nudges and field visits in both cost and effort. From 1 Jan 2027, recovery calls must be recorded and kept for 6 months (see [[G7 Rules That Protect Borrowers#Call Recording Rule]]), and must come from 1600-series numbers (see [[G7 Rules That Protect Borrowers#1600 and 140 Number Series]]).

**Seen in:** [[Brief]] · [[Research Report#1. Problem decoded|Research Report › 1. Problem decoded]] · [[Research Report#4. Landscape and prior art|Research Report › 4. Landscape and prior art]] · [[Research Report#Past hackathon and open-source projects|Research Report › Past hackathon and open-source projects]] · [[01 Domain and Regulation#1.1 The delinquency lifecycle (plain language)|01 Domain and Regulation › 1.1 The delinquency lifecycle (plain language)]] · [[01 Domain and Regulation#1.3 Who does the collecting|01 Domain and Regulation › 1.3 Who does the collecting]] · [[01 Domain and Regulation#2.6 TRAI TCCCPR 2018 + DLT (SMS and voice)|01 Domain and Regulation › 2.6 TRAI TCCCPR 2018 + DLT (SMS and voice)]] · [[01 Domain and Regulation]] · *(+2 more sections)*

## Field Agent
<!--seen: \bfield agents?\b|\bfield collections?\b|\bfield visits?\b-->

> **Scene.** At 45 DPD, Ravi stops answering calls. Priya visits his shop.

**Root cause:** some borrowers can't be reached digitally, or need a conversation in person to agree a plan.

**Concept:** a **field agent** visits borrowers at home or at work to understand the situation, take a [[#PTP (Promise to Pay)|promise to pay]], or collect money (UPI, QR or cash, always with a [[G5 Paying Back#Receipt|receipt]]). Most field agents work for outside [[#Collection Agency and DRA|collection agencies]].

**The catch:**
- Field visits are the most expensive channel.
- They're the hardest to supervise: did the visit really happen?
- They carry the highest risk of harassment.

That's why the rules require prior notice, certification and fixed hours, and why RecoverIQ stamps each visit with time and GPS.

**Takeaway:** *Field agents are **the costliest, riskiest and most human** channel, so use them where they change the outcome.*

**Seen in:** [[Brief]] · [[Brief#Scope (confirmed by owner, 2026-11-09)|Brief › Scope (confirmed by owner, 2026-11-09)]] · [[Research Report#1. Problem decoded|Research Report › 1. Problem decoded]] · [[Research Report#2. Domain in 60 seconds|Research Report › 2. Domain in 60 seconds]] · [[Research Report#4. Landscape and prior art|Research Report › 4. Landscape and prior art]] · [[Research Report#Business-model snapshot|Research Report › Business-model snapshot]] · [[Research Report#SOM first (year 1, bottom-up)|Research Report › SOM first (year 1, bottom-up)]] · [[Research Report#Q&A by archetype (draft answers use only facts from this report)|Research Report › Q&A by archetype (draft answers use only facts from this report)]] · *(+15 more sections)*

## Collection Agency and DRA
<!--seen: \bcollection agenc\w*|\brecovery agen\w*|\bDRAs?\b|\bdebt recovery agen\w*-->

**Plain meaning:** a **collection agency** (or DRA, debt recovery agency) is an outside firm a lender hires to collect overdue loans. It's often a small regional business, paid a percentage of what it collects or a fee per resolved case. A **recovery agent** is the individual person doing the collecting.

**Key rule:** the lender stays legally responsible for what its agents do (see [[G7 Rules That Protect Borrowers#Outsourcing Rules]]), and every agent must hold an [[G7 Rules That Protect Borrowers#IIBF Certificate|IIBF certificate]].

**Seen in:** [[Research Report#1. Problem decoded|Research Report › 1. Problem decoded]] · [[Research Report#Unit economics and ROI|Research Report › Unit economics and ROI]] · [[01 Domain and Regulation#1.1 The delinquency lifecycle (plain language)|01 Domain and Regulation › 1.1 The delinquency lifecycle (plain language)]] · [[01 Domain and Regulation#1.3 Who does the collecting|01 Domain and Regulation › 1.3 Who does the collecting]] · [[01 Domain and Regulation#1.4 Glossary (plain definitions)|01 Domain and Regulation › 1.4 Glossary (plain definitions)]] · [[01 Domain and Regulation#2.0 Map of instruments (as of 9 Nov 2026)|01 Domain and Regulation › 2.0 Map of instruments (as of 9 Nov 2026)]] · [[01 Domain and Regulation#2.1 RBI recovery-agent directions 2026 (final; effective 1 Jan 2027). THE core rulebook|01 Domain and Regulation › 2.1 RBI recovery-agent directions 2026 (final; effective 1 Jan 2027). THE core rulebook]] · [[01 Domain and Regulation#2.3 RBI Digital Lending Directions, 2025|01 Domain and Regulation › 2.3 RBI Digital Lending Directions, 2025]] · *(+7 more sections)*

## Empanelment
<!--seen: \bempanel\w*-->

**Plain meaning:** being officially approved and listed by a lender as one of its agencies. From 2027, lenders must publish an up-to-date list of empanelled agencies on their website (see [[G7 Rules That Protect Borrowers#Published Agency List]]).

**Seen in:** [[01 Domain and Regulation#2.1 RBI recovery-agent directions 2026 (final; effective 1 Jan 2027). THE core rulebook|01 Domain and Regulation › 2.1 RBI recovery-agent directions 2026 (final; effective 1 Jan 2027). THE core rulebook]] · [[02 Landscape and Prior Art]]

## Allocation
<!--seen: \ballocat\w*|\breassign\w*-->

**Plain meaning:** deciding *which agent or agency gets which case*. Traditionally this is done in Excel by bucket, product and pin code. The problem statement asks for allocation by pin code and DPD bucket, plus proximity, performance and risk, with reassignment and workload balancing.

**Rule link:** allocation must skip uncertified agents and trigger the pre-visit notice.

**Seen in:** [[Brief]] · [[Brief#Scope (confirmed by owner, 2026-11-09)|Brief › Scope (confirmed by owner, 2026-11-09)]] · [[Brief#Working assumptions (delegated by owner)|Brief › Working assumptions (delegated by owner)]] · [[Brief#Flags|Brief › Flags]] · [[Research Report#1. Problem decoded|Research Report › 1. Problem decoded]] · [[Research Report#The rules that bind RecoverIQ|Research Report › The rules that bind RecoverIQ]] · [[Research Report#4. Landscape and prior art|Research Report › 4. Landscape and prior art]] · [[Research Report#Competitor table|Research Report › Competitor table]] · *(+37 more sections)*

## Risk Score and Scorecard
<!--seen: \brisk scor\w*|\bscorecards?\b|\bprobability of default\b|\bpropensity\b-->

> **Scene.** Two borrowers are both at 20 DPD. One has bounced once in two years. The other has bounced six times and broken two promises.

**Root cause:** [[G3 When Payments Stop#DPD (Days Past Due)|DPD]] says *how late*, not *how likely to pay*.

❓ *So how do we solve this?*

**Concept:**
- A **risk score** is a number estimating how likely a case is to stay unpaid, or how much effort it needs.
- A **scorecard** is the simplest kind of score: a table of points. For example: +20 for each bounce in 6 months, +30 for a broken PTP, −15 if the borrower answered the last call. Add them up, and a higher total means higher risk.
- A machine-learning model does the same job with more data. It still needs to give **reasons** ("why is this high?").

Banks call the likelihood of not repaying the **probability of default (PD)**. In collections, the more useful question is the **propensity to pay** once already late.

**How it fixes it:** the work queue gets ranked, so agents do the most valuable cases first, and each score can be explained to a manager or a regulator.

**The catch:** a score predicts *who* won't pay. It doesn't tell you *whom contacting will help*. That's what [[#Uplift and Hold-Out Group|uplift]] addresses.

**Takeaway:** *A risk score turns 2,000 cases into **a ranked to-do list with reasons**.*

**Seen in:** [[Brief]] · [[Brief#Scope (confirmed by owner, 2026-11-09)|Brief › Scope (confirmed by owner, 2026-11-09)]] · [[Research Report#Research papers|Research Report › Research papers]] · [[Research Report#6. Ideas and scoring|Research Report › 6. Ideas and scoring]] · [[Research Report#6a. Implementation options for the open decisions|Research Report › 6a. Implementation options for the open decisions]] · [[Research Report#7a. Requirements coverage (Prescribed mode)|Research Report › 7a. Requirements coverage (Prescribed mode)]] · [[Research Report#7e. Build order (owner plan, everything working before Round 1)|Research Report › 7e. Build order (owner plan, everything working before Round 1)]] · [[Research Report#7g. Cut list (depth only, no must is cut)|Research Report › 7g. Cut list (depth only, no must is cut)]] · *(+12 more sections)*

## Channel Decision
<!--seen: \bchannel decision\b|\bchannel\b(?= rout)-->

**Plain meaning:** the rule that sends each case down a route. High risk goes to a field agent. Low risk goes to the digital self-cure track. The middle often goes to tele-calling. It's the risk score turned into action.

**Seen in:** [[Brief]] · [[Brief#Scope (confirmed by owner, 2026-11-09)|Brief › Scope (confirmed by owner, 2026-11-09)]] · [[Research Report#7e. Build order (owner plan, everything working before Round 1)|Research Report › 7e. Build order (owner plan, everything working before Round 1)]] · [[01 Product Brief#Requirements (locked, verbatim from the Brief)|01 Product Brief › Requirements (locked, verbatim from the Brief)]] · [[01 Product Brief#Features|01 Product Brief › Features]] · [[Original-Problem-Statement]]

## PTP (Promise to Pay)
<!--seen: \bPTPs?\b|promise[sd]? to pay|broken promises?-->

> **Scene.** Priya meets Ravi. He says, "Diwali sales start next week. I'll pay ₹9,170 on the 15th."

**Root cause:** a verbal promise is easily forgotten by both sides, and nobody follows up on the 16th.

**Concept:** a **PTP** is a recorded commitment: *amount X by date Y*, captured by an agent or by the borrower themselves. Each PTP ends up in one of these states:

```mermaid
stateDiagram-v2
  [*] --> Promised
  Promised --> Kept: paid in full by date
  Promised --> Partial: paid less
  Promised --> Broken: date passed, unpaid
  Broken --> Escalated: next action / manager
```

A **broken PTP** triggers [[#Escalation]]. **PTP kept rate** (kept ÷ total) tells you which agents' promises are real (see [[G6 Measuring Collections#PTP Kept Rate]]).

**The catch:** agents may log fake PTPs to look busy. Tracking the kept rate exposes that.

**Takeaway:** *A PTP turns "I'll pay soon" into **a date the system remembers**.*

**Go deeper:** [[Promise to Pay]] (primer)

**Seen in:** [[Brief]] · [[Brief#Scope (confirmed by owner, 2026-11-09)|Brief › Scope (confirmed by owner, 2026-11-09)]] · [[Brief#Working assumptions (delegated by owner)|Brief › Working assumptions (delegated by owner)]] · [[Research Report#Codes used in this report|Research Report › Codes used in this report]] · [[Research Report#1. Problem decoded|Research Report › 1. Problem decoded]] · [[Research Report#2. Domain in 60 seconds|Research Report › 2. Domain in 60 seconds]] · [[Research Report#4. Landscape and prior art|Research Report › 4. Landscape and prior art]] · [[Research Report#Low-star review themes (field-agent apps)|Research Report › Low-star review themes (field-agent apps)]] · *(+31 more sections)*

## Escalation
<!--seen: \bescalat\w*-->

**Plain meaning:** moving a case up a level when the normal path fails: to a senior agent, the manager, or a harder channel. It's typically triggered by a broken PTP or a dispute. Escalation must never become harassment (see [[G7 Rules That Protect Borrowers#Harsh Methods]]).

**Seen in:** [[Brief]] · [[Brief#Scope (confirmed by owner, 2026-11-09)|Brief › Scope (confirmed by owner, 2026-11-09)]] · [[Brief#Working assumptions (delegated by owner)|Brief › Working assumptions (delegated by owner)]] · [[Research Report#4. Landscape and prior art|Research Report › 4. Landscape and prior art]] · [[Research Report#7a. Requirements coverage (Prescribed mode)|Research Report › 7a. Requirements coverage (Prescribed mode)]] · [[Research Report#7b. Golden path (J1, about 5 minutes, first aha within 60 s)|Research Report › 7b. Golden path (J1, about 5 minutes, first aha within 60 s)]] · [[01 Domain and Regulation#1.4 Glossary (plain definitions)|01 Domain and Regulation › 1.4 Glossary (plain definitions)]] · [[01 Domain and Regulation]] · *(+16 more sections)*

## Dispute
<!--seen: \bdisputes?\b|\bdisputed\b-->

**Plain meaning:** the borrower says the demand itself is wrong ("I already paid", "that charge is wrong", "this isn't my loan"). A dispute should go to the right owner and pause pressure until it's checked. Recordings in disputed cases may need to be kept longer (legal hold).

**Seen in:** [[Brief]] · [[Brief#Scope (confirmed by owner, 2026-11-09)|Brief › Scope (confirmed by owner, 2026-11-09)]] · [[Brief#Working assumptions (delegated by owner)|Brief › Working assumptions (delegated by owner)]] · [[Research Report#The rules that bind RecoverIQ|Research Report › The rules that bind RecoverIQ]] · [[Research Report#Low-star review themes (field-agent apps)|Research Report › Low-star review themes (field-agent apps)]] · [[Research Report#6b. Differentiator candidates (impact × effort)|Research Report › 6b. Differentiator candidates (impact × effort)]] · [[Research Report#7a. Requirements coverage (Prescribed mode)|Research Report › 7a. Requirements coverage (Prescribed mode)]] · [[01 Domain and Regulation#2.1 RBI recovery-agent directions 2026 (final; effective 1 Jan 2027). THE core rulebook|01 Domain and Regulation › 2.1 RBI recovery-agent directions 2026 (final; effective 1 Jan 2027). THE core rulebook]] · *(+14 more sections)*

## Next-Best Action
<!--seen: \bnext-?best[- ]actions?\b-->

**Plain meaning:** the system's suggestion of what to do next on a case: wait, nudge, call, visit, escalate or offer a settlement. Your learning loop updates these suggestions from outcomes, with the manager's approval.

**Seen in:** [[Brief]] · [[Brief#Scope (confirmed by owner, 2026-11-09)|Brief › Scope (confirmed by owner, 2026-11-09)]] · [[Research Report#Research papers|Research Report › Research papers]] · [[Research Report#7a. Requirements coverage (Prescribed mode)|Research Report › 7a. Requirements coverage (Prescribed mode)]] · [[02 Landscape and Prior Art#4. Research papers|02 Landscape and Prior Art › 4. Research papers]] · [[01 Product Brief#Requirements (locked, verbatim from the Brief)|01 Product Brief › Requirements (locked, verbatim from the Brief)]] · [[Original-Problem-Statement]]

## Uplift and Hold-Out Group
<!--seen: \buplift\b|\bhold-?outs?\b|\bpersuadab\w*-->

> **Scene.** Priya calls the 100 highest-risk borrowers. 30 pay. Was it the call, or would they have paid anyway?

**Root cause:** a risk score finds *likely non-payers*, but some of them won't pay whatever you do, and others would have paid without a call. Calls spent on either group are wasted.

**Concept:**
- **Uplift** is the *extra* chance of payment caused by contacting someone. Target the "persuadable" people, whose behaviour the contact actually changes.
- A **hold-out group** is a small, random set of cases (5% in your plan) that *doesn't* get the treatment. Comparing them with everyone else shows what the treatment really adds.

**Real world (from your notes):** Tala found that calling the top 10% by uplift captured over half the extra revenue, and they kept a 5% hold-out permanently.

**Takeaway:** *Don't ask "who won't pay?" Ask **"whose mind will this call change?"***

**Go deeper:** [[Uplift Modelling]] (primer)

**Seen in:** [[Research Report#1. Problem decoded|Research Report › 1. Problem decoded]] · [[Research Report#4. Landscape and prior art|Research Report › 4. Landscape and prior art]] · [[Research Report#Past hackathon and open-source projects|Research Report › Past hackathon and open-source projects]] · [[Research Report#Research papers|Research Report › Research papers]] · [[Research Report#6b. Differentiator candidates (impact × effort)|Research Report › 6b. Differentiator candidates (impact × effort)]] · [[Research Report#6c. Weighted scoring (top 6)|Research Report › 6c. Weighted scoring (top 6)]] · [[Research Report#7a. Requirements coverage (Prescribed mode)|Research Report › 7a. Requirements coverage (Prescribed mode)]] · [[Research Report#7e. Build order (owner plan, everything working before Round 1)|Research Report › 7e. Build order (owner plan, everything working before Round 1)]] · *(+15 more sections)*

## OTS (One-Time Settlement)
<!--seen: \bOTS\b|\bsettlements?\b(?! to)|\bcompromise\b|\bcooling period\b-->

> **Scene.** One of Asha Finance's borrowers, Suresh, closed his business. He owes ₹80,000 and can manage ₹45,000.

**Root cause:** sometimes chasing the full amount yields nothing, while a partial amount is actually achievable.

**Concept:** an **OTS** (or **compromise settlement**) means the lender accepts *less than the full dues* as final payment and closes the loan. RBI's 2023 framework allows it under board-approved policy. Non-farm borrowers then face a **cooling period** of at least 12 months before getting fresh loans from that lender.

**The catch:** the bureau records the loan as "settled", not "closed". That hurts the borrower's [[G2 Who Lends and Who Sets the Rules#Credit Bureau and Credit Score|credit score]] for years. And "settlement" also means something different in payments (see [[G5 Paying Back#Payment Gateway]]), so check the context.

**Takeaway:** *A settlement means **some money now beats all the money never**.*

**Seen in:** [[01 Domain and Regulation#1.1 The delinquency lifecycle (plain language)|01 Domain and Regulation › 1.1 The delinquency lifecycle (plain language)]] · [[01 Domain and Regulation#1.4 Glossary (plain definitions)|01 Domain and Regulation › 1.4 Glossary (plain definitions)]] · [[02 Landscape and Prior Art]] · [[02 Landscape and Prior Art#2a. India|02 Landscape and Prior Art › 2a. India]]

## Repossession
<!--seen: \brepossess\w*-->

**Plain meaning:** taking back the [[G1 Money and Loans#Collateral|collateral]] (for example a vehicle) when a secured loan isn't paid. RBI requires notice before possession and a final chance to repay before sale. Your notes record a 2022 repossession death that led RBI to ban one NBFC's use of third-party agents.

**Seen in:** [[01 Domain and Regulation#2.10 Enforcement precedents (RBI)|01 Domain and Regulation › 2.10 Enforcement precedents (RBI)]] · [[02 Landscape and Prior Art#2a. India|02 Landscape and Prior Art › 2a. India]] · [[02 Landscape and Prior Art#2b. Global|02 Landscape and Prior Art › 2b. Global]]

## SARFAESI Act
<!--seen: \bSARFAESI\b-->

**Plain meaning:** a 2002 law that lets **secured** lenders take and sell pledged property *without going to court first*, after giving notice. It only works for secured loans, so it's no help for Ravi's unsecured shop loan.

**Seen in:** [[Research Report#Past hackathon and open-source projects|Research Report › Past hackathon and open-source projects]] · [[01 Domain and Regulation#1.1 The delinquency lifecycle (plain language)|01 Domain and Regulation › 1.1 The delinquency lifecycle (plain language)]] · [[01 Domain and Regulation#1.4 Glossary (plain definitions)|01 Domain and Regulation › 1.4 Glossary (plain definitions)]] · [[02 Landscape and Prior Art]]

## Lok Adalat
<!--seen: \bLok Adalat\b-->

**Plain meaning:** a "people's court" where lender and borrower settle a dispute by mutual agreement, quickly and cheaply. Once both sides agree, the settlement is final, like a court decree.

**Seen in:** [[01 Domain and Regulation#1.1 The delinquency lifecycle (plain language)|01 Domain and Regulation › 1.1 The delinquency lifecycle (plain language)]]

## Arbitration
<!--seen: \barbitration\b-->

**Plain meaning:** a private judge (the arbitrator), named in the loan agreement, decides the dispute outside regular courts. It's usually faster than a civil suit.

**Seen in:** [[01 Domain and Regulation#1.1 The delinquency lifecycle (plain language)|01 Domain and Regulation › 1.1 The delinquency lifecycle (plain language)]]

## Legal Notice
<!--seen: \blegal notices?\b|\blegal\b(?= (?:route|step|recovery)) | nolink-->

**Plain meaning:** a formal letter, usually from a lawyer, demanding payment by a date before legal action starts. It's often the first step of the "legal" stage in late recovery.

**Seen in:** [[01 Domain and Regulation#1.1 The delinquency lifecycle (plain language)|01 Domain and Regulation › 1.1 The delinquency lifecycle (plain language)]] · [[02 Landscape and Prior Art]]

## Device Lock
<!--seen: \bdevice lock\w*|\bfinanced phones?\b-->

**Plain meaning:** for phones bought on a loan, the lender restricts the phone's features after missed payments. The 2026 RBI rules allow restrictions only after 30 DPD with notices, full restriction only after 60 DPD, and unlocking within 1 hour of payment. It's out of scope for RecoverIQ but worth knowing.

**Seen in:** [[01 Domain and Regulation#2.1 RBI recovery-agent directions 2026 (final; effective 1 Jan 2027). THE core rulebook|01 Domain and Regulation › 2.1 RBI recovery-agent directions 2026 (final; effective 1 Jan 2027). THE core rulebook]]
