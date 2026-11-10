---
type: glossary
chapter: 1
tags: [glossary, finance]
---

# G1 · Money and Loans

← Back to [[Glossary]] · Next: [[G2 Who Lends and Who Sets the Rules]]

> **Our running story.** Ravi runs a small mobile-repair shop in Thane. He wants a second workbench and a stock of spare parts, which cost ₹1,00,000. He doesn't have that much cash, so he borrows it from **Asha Finance** (a made-up lender). Priya is a field agent who works for Asha Finance. Mr Desai is her branch manager. All of them appear again in every chapter.

This chapter covers the basic vocabulary of borrowing. Every later chapter is built on it.

---

## Loan
<!--seen: \bloans?\b | nolink-->

> **Scene.** Ravi needs ₹1,00,000 today and expects his shop to earn it back over the next year.

**Without it:**
1. Ravi waits a year, saving bit by bit. By then, the customers he could have served have gone to another shop.
2. People who have spare money (savers) earn nothing on it while it sits idle.

**Root cause:** the person who *has* money today and the person who can *use* money today are different people.

❓ *So how do we solve this?*

**Concept:** a **loan** is money given now on the promise that it'll be paid back later, with an extra charge for the wait. The extra charge is [[#Interest]].

**How it fixes it:** Ravi gets the workbench today and pays it back from the shop's future earnings. The lender earns interest on money that would otherwise sit idle.

**The catch:** a promise to repay can be broken. The whole subject of *collections* exists because some loans aren't repaid on time. That's what chapters [[G3 When Payments Stop]] and [[G4 Collecting the Money]] are about.

**Takeaway:** *A loan moves **money from the future to today**, and the **promise** is the fragile part.*

**Seen in:** [[Brief]] · [[Research Report#1. Problem decoded|Research Report › 1. Problem decoded]] · [[Research Report#2. Domain in 60 seconds|Research Report › 2. Domain in 60 seconds]] · [[Research Report#4. Landscape and prior art|Research Report › 4. Landscape and prior art]] · [[Research Report#5. Data and APIs|Research Report › 5. Data and APIs]] · [[Research Report#7a. Requirements coverage (Prescribed mode)|Research Report › 7a. Requirements coverage (Prescribed mode)]] · [[Research Report#Findings and what we did|Research Report › Findings and what we did]] · [[Research Report#Unit economics and ROI|Research Report › Unit economics and ROI]] · *(+33 more sections)*

## Lender and Borrower
<!--seen: \blenders?\b|\bborrowers?\b | nolink-->

**Plain meaning:** the **lender** gives the money (Asha Finance, a bank, an NBFC). The **borrower** takes it and owes it back (Ravi).

**Why the words matter here:** RecoverIQ is software *for lenders*, but almost every rule in [[G7 Rules That Protect Borrowers]] exists to protect *borrowers* from lenders and their agents.

**Seen in:** [[Brief]] · [[Brief#Scope (confirmed by owner, 2026-11-09)|Brief › Scope (confirmed by owner, 2026-11-09)]] · [[Brief#Working assumptions (delegated by owner)|Brief › Working assumptions (delegated by owner)]] · [[Research Report#TL;DR|Research Report › TL;DR]] · [[Research Report#1. Problem decoded|Research Report › 1. Problem decoded]] · [[Research Report#2. Domain in 60 seconds|Research Report › 2. Domain in 60 seconds]] · [[Research Report#The rules that bind RecoverIQ|Research Report › The rules that bind RecoverIQ]] · [[Research Report#4. Landscape and prior art|Research Report › 4. Landscape and prior art]] · *(+68 more sections)*

## Principal
<!--seen: \bprincipal\b(?! entit)-->

**Plain meaning:** the original amount borrowed, without any interest. Ravi's principal is ₹1,00,000.

**Why it exists as a separate word:** each repayment is split into two parts, "paying back the principal" and "paying the interest". The lender has to track them separately, because RBI's overdue rules count "principal/interest overdue" (see [[G3 When Payments Stop#SMA (Special Mention Account)|SMA]]).

**Seen in:** [[01 Domain and Regulation#1.2 SMA / NPA classification (RBI, regulatory)|01 Domain and Regulation › 1.2 SMA / NPA classification (RBI, regulatory)]] · [[01 Domain and Regulation#1.4 Glossary (plain definitions)|01 Domain and Regulation › 1.4 Glossary (plain definitions)]]

## Interest
<!--seen: \binterest\b(?:\s+rate)? | nolink-->

> **Scene.** Ravi's neighbour asks, "Why should Asha Finance give you ₹1 lakh for free?"

**Root cause:** money given away today can't be used by the lender for anything else, and some borrowers never pay back. Both of these have a cost.

**Concept:** **interest** is the price of borrowing money, usually stated as a percentage per year (for example 18% per year). It pays the lender for the wait and for the risk.

**Example:** at 18% a year over 12 months, Ravi pays back about ₹1,10,000 in total. ₹1,00,000 of that is [[#Principal]], and about ₹10,000 is interest.

**The catch:** a higher-risk borrower gets charged more interest. If they then struggle to pay, the debt grows even faster.

**Takeaway:** *Interest is the **rent on money**.*

**Seen in:** [[Brief#Team (this event)|Brief › Team (this event)]] · [[Research Report#3. Sponsor map|Research Report › 3. Sponsor map]] · [[01 Domain and Regulation#1.2 SMA / NPA classification (RBI, regulatory)|01 Domain and Regulation › 1.2 SMA / NPA classification (RBI, regulatory)]] · [[01 Domain and Regulation#2.2 Fair Practices Code (NBFC RBC Directions 2025; banks have an equivalent)|01 Domain and Regulation › 2.2 Fair Practices Code (NBFC RBC Directions 2025; banks have an equivalent)]]

## EMI (Equated Monthly Instalment)
<!--seen: \bEMIs?\b-->

> **Scene.** Ravi asks, "How much do I pay, and when?"

**Without it:**
1. If Ravi had to repay ₹1,10,000 in one go at the end of the year, he'd almost certainly fail.
2. If he paid "whatever he could, whenever", nobody could tell whether he was on track or behind.

**Root cause:** a big debt is hard to repay in one go, and an unclear schedule makes "late" impossible to define.

❓ *So how do we solve this?*

**Concept:** an **EMI** is a fixed amount paid every month on a fixed date. Each EMI contains some [[#Principal]] and some [[#Interest]]. It's "equated" because every month's amount is the same. Ravi's EMI is about **₹9,170 on the 5th of every month for 12 months**.

**How it fixes it:** the big debt becomes 12 small, predictable payments, and "late" now has a precise meaning: the 5th went by and the EMI wasn't paid.

**The catch:** a fixed date clashes with irregular income. Shopkeepers, farmers and daily-wage earners don't earn on the 5th. Many missed EMIs are "technical" (the money arrived on the 8th, not the 5th) and fix themselves within days. See [[G3 When Payments Stop#Bounce]].

**Real world:** almost every Indian retail loan works this way: personal loans, two-wheeler loans, home loans, and "No-cost EMI" on phones.

**Takeaway:** *The EMI turns one scary debt into **12 small promises with dates**, and the date is what makes "late" measurable.*

**Seen in:** [[Brief]] · [[Brief#Scope (confirmed by owner, 2026-11-09)|Brief › Scope (confirmed by owner, 2026-11-09)]] · [[Brief#Working assumptions (delegated by owner)|Brief › Working assumptions (delegated by owner)]] · [[Research Report#2. Domain in 60 seconds|Research Report › 2. Domain in 60 seconds]] · [[Research Report#5. Data and APIs|Research Report › 5. Data and APIs]] · [[Research Report#7a. Requirements coverage (Prescribed mode)|Research Report › 7a. Requirements coverage (Prescribed mode)]] · [[Research Report#7b. Golden path (J1, about 5 minutes, first aha within 60 s)|Research Report › 7b. Golden path (J1, about 5 minutes, first aha within 60 s)]] · [[Research Report#Business-model snapshot|Research Report › Business-model snapshot]] · *(+15 more sections)*

## Instalment
<!--seen: \binstal?lments?\b-->

**Plain meaning:** one scheduled repayment. An EMI is the monthly kind of instalment. Days overdue are counted from the **oldest unpaid instalment** (see [[G3 When Payments Stop#DPD (Days Past Due)|DPD]]).

**Seen in:** [[Research Report#7a. Requirements coverage (Prescribed mode)|Research Report › 7a. Requirements coverage (Prescribed mode)]] · [[Research Report#Findings and what we did|Research Report › Findings and what we did]] · [[Research Report#Q&A by archetype (draft answers use only facts from this report)|Research Report › Q&A by archetype (draft answers use only facts from this report)]] · [[01 Domain and Regulation#1.4 Glossary (plain definitions)|01 Domain and Regulation › 1.4 Glossary (plain definitions)]] · [[01 Domain and Regulation#2.7 Cash collection by agents|01 Domain and Regulation › 2.7 Cash collection by agents]] · [[02 Landscape and Prior Art#4. Research papers|02 Landscape and Prior Art › 4. Research papers]] · [[03 Data and APIs#9. Datasets and synthetic data|03 Data and APIs › 9. Datasets and synthetic data]] · [[04 Stress Test#Stress test|04 Stress Test › Stress test]] · *(+2 more sections)*

## Tenure
<!--seen: \btenure\b-->

**Plain meaning:** how long the loan lasts. Ravi's tenure is 12 months, so 12 EMIs. A longer tenure means a smaller EMI but more total interest.

**Seen in:** *only in this glossary*

## Sanction and Disbursal
<!--seen: \bsanction(?:ed)?\b|\bdisburs\w*-->

**Plain meaning:** **sanction** is the lender saying "yes, approved, up to this amount". **Disbursal** is the moment the money actually lands in the borrower's account.

**Why it matters here:** several rules attach to these moments. For example, the details of the recovery grievance mechanism must be given to the borrower at disbursal (see [[G7 Rules That Protect Borrowers#Fair Practices Code]]).

**Seen in:** [[01 Domain and Regulation#2.2 Fair Practices Code (NBFC RBC Directions 2025; banks have an equivalent)|01 Domain and Regulation › 2.2 Fair Practices Code (NBFC RBC Directions 2025; banks have an equivalent)]] · [[01 Domain and Regulation#2.3 RBI Digital Lending Directions, 2025|01 Domain and Regulation › 2.3 RBI Digital Lending Directions, 2025]]

## Secured and Unsecured Loans
<!--seen: \bsecured\b|\bunsecured\b-->

> **Scene.** Mr Desai asks Ravi, "If you can't pay, what can we fall back on?"

**Root cause:** the lender's biggest fear is lending money and getting nothing back.

**Concept:**
- A **secured loan** is backed by something valuable the lender can take and sell if the borrower stops paying (a house, a vehicle, gold). That thing is the [[#Collateral]].
- An **unsecured loan** is backed only by the borrower's promise and record. Examples: personal loans, credit cards, most microfinance loans, and Ravi's shop loan.

**How it matters in collections:** for a secured loan, the lender has a strong last step: [[G4 Collecting the Money#Repossession|repossession]] or [[G4 Collecting the Money#SARFAESI Act|SARFAESI]]. For an unsecured loan, the lender can only persuade, negotiate or go to court. That's why unsecured loans depend so much on good collections, and why their [[G6 Measuring Collections#Collection Efficiency|collection efficiency]] is lower in your notes (88% vs >95% for secured SME loans).

**Takeaway:** *Secured means **"there's something to take"**. Unsecured means **"there's only the promise"**.*

**Seen in:** [[01 Domain and Regulation#1.1 The delinquency lifecycle (plain language)|01 Domain and Regulation › 1.1 The delinquency lifecycle (plain language)]] · [[01 Domain and Regulation#1.4 Glossary (plain definitions)|01 Domain and Regulation › 1.4 Glossary (plain definitions)]] · [[01 Domain and Regulation#3. Market size and pain numbers|01 Domain and Regulation › 3. Market size and pain numbers]] · [[01 Domain and Regulation]] · [[02 Landscape and Prior Art]]

## Collateral
<!--seen: \bcollateral\b|\bsecurity interest\b-->

**Plain meaning:** the asset pledged against a [[#Secured and Unsecured Loans|secured loan]]. If Ravi had pledged his motorbike, the bike would be the collateral.

**Seen in:** *only in this glossary*

## LTV (Loan-to-Value)
<!--seen: \bLTV\b-->

**Plain meaning:** the loan amount as a share of the collateral's value. A ₹80,000 loan on a ₹1,00,000 bike has an LTV of 80%. A higher LTV means less cushion for the lender if the bike has to be sold, so it shows up as a feature in default-prediction datasets.

**Seen in:** [[03 Data and APIs#9. Datasets and synthetic data|03 Data and APIs › 9. Datasets and synthetic data]] · [[04 Stress Test#Stress test|04 Stress Test › Stress test]]

## Guarantor
<!--seen: \bguarantors?\b-->

**Plain meaning:** a second person who signs that they'll pay if the borrower doesn't. Say Ravi's brother signs as guarantor.

**Why it matters here:** RBI lets lenders and agents discuss the dues **only with the borrower or guarantor**. Talking about Ravi's debt to his neighbour, wife or employee counts as a harsh practice. See [[G7 Rules That Protect Borrowers#Harsh Methods]].

**Seen in:** [[Research Report#The rules that bind RecoverIQ|Research Report › The rules that bind RecoverIQ]] · [[01 Domain and Regulation#2.1 RBI recovery-agent directions 2026 (final; effective 1 Jan 2027). THE core rulebook|01 Domain and Regulation › 2.1 RBI recovery-agent directions 2026 (final; effective 1 Jan 2027). THE core rulebook]] · [[02 Landscape and Prior Art]]

## Penal Charges
<!--seen: \bpenal\b-->

**Plain meaning:** a fee for paying late or breaking loan terms. Since RBI's reforms it must be a flat **charge**. It isn't "penal *interest*" added to the rate, and its amount and reason must be clearly disclosed.

**Why it matters here:** a reminder message that shows the wrong charge, or calls it "interest", is misleading. See [[G7 Rules That Protect Borrowers#Fair Practices Code]].

**Seen in:** [[01 Domain and Regulation#2.2 Fair Practices Code (NBFC RBC Directions 2025; banks have an equivalent)|01 Domain and Regulation › 2.2 Fair Practices Code (NBFC RBC Directions 2025; banks have an equivalent)]]

## Credit Card and Revolving Credit
<!--seen: \bcredit cards?\b|\brevolving\b|CC/OD|\bdrawing power\b|\boverdraft\b-->

**Plain meaning:** with an EMI loan you borrow once and repay on a schedule. **Revolving credit** gives you a *limit* instead: you borrow, repay and borrow again, any time, up to that limit. Credit cards work this way, and so do business **cash credit (CC)** and **overdraft (OD)** accounts. **Drawing power** is how much of the limit you're currently allowed to use.

**Why it matters here:** "overdue" means something different for these accounts. A revolving account is overdue when the balance stays above the limit or drawing power, not when an EMI is missed. See [[G3 When Payments Stop#SMA (Special Mention Account)|SMA]].

**Seen in:** [[01 Domain and Regulation#1.2 SMA / NPA classification (RBI, regulatory)|01 Domain and Regulation › 1.2 SMA / NPA classification (RBI, regulatory)]] · [[01 Domain and Regulation#3. Market size and pain numbers|01 Domain and Regulation › 3. Market size and pain numbers]] · [[03 Data and APIs#10. Free hosting / DB for the demo|03 Data and APIs › 10. Free hosting / DB for the demo]]

## Loan Products
<!--seen: \bpersonal loans?\b|\btwo-wheeler\b|\bvehicle loans?\b|\bgold loans?\b|\bhome loans?\b|\bMSME\b|\bSME\b | nolink-->

**Plain meaning:** the "kinds" of loans a lender sells. Common ones are personal loans, two-wheeler and vehicle loans, gold loans, home loans, MSME/SME (small business) loans and [[G2 Who Lends and Who Sets the Rules#Microfinance|microfinance]].

**Why it matters here:** each product has different risk, collateral and rules. For example, microfinance has its own contact hours and collection place. That's why RecoverIQ keeps rules **per product** as configuration.

**Seen in:** [[Research Report#5. Data and APIs|Research Report › 5. Data and APIs]] · [[Research Report#Pilot-to-scale path (R22, R23)|Research Report › Pilot-to-scale path (R22, R23)]] · [[01 Domain and Regulation#2.2 Fair Practices Code (NBFC RBC Directions 2025; banks have an equivalent)|01 Domain and Regulation › 2.2 Fair Practices Code (NBFC RBC Directions 2025; banks have an equivalent)]] · [[01 Domain and Regulation#3. Market size and pain numbers|01 Domain and Regulation › 3. Market size and pain numbers]] · [[03 Data and APIs#9. Datasets and synthetic data|03 Data and APIs › 9. Datasets and synthetic data]]

## Portfolio
<!--seen: \bportfolios?\b-->

**Plain meaning:** the whole collection of loans a lender holds, often split by product ("the two-wheeler portfolio") or region. Collections teams measure themselves across a portfolio, not one loan at a time.

**Why it matters here:** the problem statement says "the case belongs to the portfolio, not to a device or an agent". The loan is the lender's property, and agents come and go.

**Seen in:** [[Brief]] · [[Research Report#1. Problem decoded|Research Report › 1. Problem decoded]] · [[Research Report#7a. Requirements coverage (Prescribed mode)|Research Report › 7a. Requirements coverage (Prescribed mode)]] · [[Research Report#9. Business and impact case|Research Report › 9. Business and impact case]] · [[Research Report#Pilot-to-scale path (R22, R23)|Research Report › Pilot-to-scale path (R22, R23)]] · [[01 Domain and Regulation#1.4 Glossary (plain definitions)|01 Domain and Regulation › 1.4 Glossary (plain definitions)]] · [[02 Landscape and Prior Art#2a. India|02 Landscape and Prior Art › 2a. India]] · [[02 Landscape and Prior Art]] · *(+10 more sections)*

## Balance Sheet and Assets
<!--seen: \bbalance sheets?\b|\basset quality\b-->

**Plain meaning:** a **balance sheet** lists what a company owns (**assets**) and what it owes. To us a loan feels like a debt, but to the *lender* it's an **asset**: money that's expected to come back. When that money stops coming back, the asset turns "non-performing" (see [[G3 When Payments Stop#NPA (Non-Performing Asset)|NPA]]). **Asset quality** is how healthy those loan-assets are.

**Seen in:** [[01 Domain and Regulation#1.1 The delinquency lifecycle (plain language)|01 Domain and Regulation › 1.1 The delinquency lifecycle (plain language)]]

## Lakh and Crore
<!--seen: \blakh\b|\bcrore\b | nolink-->

**Plain meaning:** Indian number words.

| Word | Number | Digits |
|---|---|---|
| 1 lakh | 1,00,000 | one hundred thousand |
| 10 lakh | 10,00,000 | one million |
| 1 crore | 1,00,00,000 | ten million |
| 1 lakh crore | 1,00,000 × 1,00,00,000 | one trillion |

Indian commas group the first three digits, then every two digits after that: ₹22,50,000 = ₹22.5 lakh.

**Seen in:** [[Research Report#4. Landscape and prior art|Research Report › 4. Landscape and prior art]] · [[Research Report#7a. Requirements coverage (Prescribed mode)|Research Report › 7a. Requirements coverage (Prescribed mode)]] · [[Research Report#Findings and what we did|Research Report › Findings and what we did]] · [[Research Report#SOM first (year 1, bottom-up)|Research Report › SOM first (year 1, bottom-up)]] · [[Research Report#Unit economics and ROI|Research Report › Unit economics and ROI]] · [[01 Domain and Regulation#2.0 Map of instruments (as of 9 Nov 2026)|01 Domain and Regulation › 2.0 Map of instruments (as of 9 Nov 2026)]] · [[01 Domain and Regulation#2.5 DPDP Act 2023 + DPDP Rules 2025|01 Domain and Regulation › 2.5 DPDP Act 2023 + DPDP Rules 2025]] · [[01 Domain and Regulation#2.6 TRAI TCCCPR 2018 + DLT (SMS and voice)|01 Domain and Regulation › 2.6 TRAI TCCCPR 2018 + DLT (SMS and voice)]] · *(+8 more sections)*
