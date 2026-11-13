---
type: glossary
chapter: 2
tags: [glossary, finance, regulation]
---

# G2 · Who Lends and Who Sets the Rules

← [[G1 Money and Loans]] · [[Glossary]] · Next: [[G3 When Payments Stop]]

> **Scene.** Ravi wonders, "Asha Finance isn't a bank, so who checks that they play fair?" This chapter introduces the players: the lenders, the referee and the shared infrastructure everyone uses.

---

## RBI (Reserve Bank of India)
<!--seen: \bRBI\b-->

> **Scene.** Suppose any shop could lend money and collect it however it liked.

**Without it:**
1. Lenders could hide fees, charge whatever they liked and send people to threaten borrowers at midnight.
2. A lender that made too many bad loans could collapse and take its savers' money down with it.
3. Every lender would follow different rules, so nobody could compare or trust them.

**Root cause:** lending involves other people's money and vulnerable borrowers, and nobody in the market is neutral.

❓ *So how do we solve this?*

**Concept:** the **RBI** is India's central bank and the regulator (rule-maker and referee) for banks and NBFCs. It licenses lenders, sets rules through [[#Circulars, Directions and Master Directions|directions]], inspects lenders and fines those who break the rules.

**How it fixes it:** one referee, one rulebook, and real penalties.

**The catch:** RBI rules tell lenders *what* to prove, but not *how* to prove it. Lenders still need systems that capture the evidence. RecoverIQ fills exactly this gap.

**Real world (from your notes):** RBI fined Bajaj Finance ₹2.5 crore in 2021 over recovery-agent harassment. In 2022 it barred Mahindra Finance from using third-party recovery agents (the ban was lifted in Jan 2023). See [[01 Domain and Regulation#2.10 Enforcement precedents (RBI)]].

**Takeaway:** *RBI is the **referee**. Our software helps lenders **show the referee the tape**.*

**Seen in:** [[Brief#Flags|Brief › Flags]] · [[Research Report#TL;DR|Research Report › TL;DR]] · [[Research Report#1. Problem decoded|Research Report › 1. Problem decoded]] · [[Research Report#2. Domain in 60 seconds|Research Report › 2. Domain in 60 seconds]] · [[Research Report#The rules that bind RecoverIQ|Research Report › The rules that bind RecoverIQ]] · [[Research Report#Past hackathon and open-source projects|Research Report › Past hackathon and open-source projects]] · [[Research Report#6b. Differentiator candidates (impact × effort)|Research Report › 6b. Differentiator candidates (impact × effort)]] · [[Research Report#7b. Golden path (J1, about 5 minutes, first aha within 60 s)|Research Report › 7b. Golden path (J1, about 5 minutes, first aha within 60 s)]] · *(+41 more sections)*

## Regulated Entity (RE)
<!--seen: \bREs?\b|\bregulated entit\w*-->

**Plain meaning:** RBI's word for any institution it regulates, such as banks, NBFCs and co-operative banks. When a rule says "the RE shall…", read it as "the lender shall…".

**Seen in:** [[Research Report#The rules that bind RecoverIQ|Research Report › The rules that bind RecoverIQ]] · [[01 Domain and Regulation#2.0 Map of instruments (as of 9 Nov 2026)|01 Domain and Regulation › 2.0 Map of instruments (as of 9 Nov 2026)]] · [[01 Domain and Regulation#2.1 RBI recovery-agent directions 2026 (final; effective 1 Jan 2027). THE core rulebook|01 Domain and Regulation › 2.1 RBI recovery-agent directions 2026 (final; effective 1 Jan 2027). THE core rulebook]] · [[01 Domain and Regulation#2.3 RBI Digital Lending Directions, 2025|01 Domain and Regulation › 2.3 RBI Digital Lending Directions, 2025]] · [[01 Domain and Regulation#2.4 Outsourcing rules|01 Domain and Regulation › 2.4 Outsourcing rules]] · [[01 Domain and Regulation]] · [[02 Landscape and Prior Art]]

## Scheduled Commercial Bank (SCB)
<!--seen: \bSCBs?\b|\bcommercial banks?\b-->

**Plain meaning:** a regular bank like SBI, HDFC Bank or ICICI Bank. It can take deposits, run current and savings accounts, issue cheques and lend. "Scheduled" means it's listed in a schedule of the RBI Act. RBI often reports figures for SCBs separately from NBFCs.

**Seen in:** [[01 Domain and Regulation#2.0 Map of instruments (as of 9 Nov 2026)|01 Domain and Regulation › 2.0 Map of instruments (as of 9 Nov 2026)]] · [[01 Domain and Regulation#2.1 RBI recovery-agent directions 2026 (final; effective 1 Jan 2027). THE core rulebook|01 Domain and Regulation › 2.1 RBI recovery-agent directions 2026 (final; effective 1 Jan 2027). THE core rulebook]] · [[01 Domain and Regulation#2.6 TRAI TCCCPR 2018 + DLT (SMS and voice)|01 Domain and Regulation › 2.6 TRAI TCCCPR 2018 + DLT (SMS and voice)]] · [[01 Domain and Regulation#3. Market size and pain numbers|01 Domain and Regulation › 3. Market size and pain numbers]] · [[01 Domain and Regulation]]

## NBFC (Non-Banking Financial Company)
<!--seen: \bNBFCs?\b-->

> **Scene.** Asha Finance lends money, but you can't open a savings account there.

**Root cause:** banks are heavily regulated and slow to reach small borrowers, such as small shops, two-wheeler buyers and rural families. Those borrowers still need loans.

**Concept:** an **NBFC** is a company registered with RBI that lends (and does other finance business) **but isn't a bank**. It can't take ordinary demand deposits like a savings account, and it isn't part of the cheque or payment system the way banks are. It raises money from banks, bonds and investors, then lends it out.

**Layers:** RBI regulates NBFCs by size and risk in layers: **base, middle, upper** (and top). Your notes count roughly 9,000 registered NBFCs, of which 656 are middle-layer and 15 are upper-layer (2025).

**Why it matters here:** NBFCs dominate small-ticket and field-heavy lending, which is exactly where spreadsheet collections still survive. That's RecoverIQ's target customer (see [[Research Report#9. Business and impact case]]).

**Real world:** Bajaj Finance, Mahindra Finance, Muthoot Finance and Shriram Finance are well-known NBFCs.

**Takeaway:** *An NBFC is **a lender without a bank's deposit counter**, and it's under the same RBI referee.*

**Seen in:** [[Brief]] · [[Research Report#Codes used in this report|Research Report › Codes used in this report]] · [[Research Report#1. Problem decoded|Research Report › 1. Problem decoded]] · [[Research Report#The rules that bind RecoverIQ|Research Report › The rules that bind RecoverIQ]] · [[Research Report#9. Business and impact case|Research Report › 9. Business and impact case]] · [[Research Report#Business-model snapshot|Research Report › Business-model snapshot]] · [[Research Report#SOM first (year 1, bottom-up)|Research Report › SOM first (year 1, bottom-up)]] · [[Research Report#Q&A by archetype (draft answers use only facts from this report)|Research Report › Q&A by archetype (draft answers use only facts from this report)]] · *(+20 more sections)*

## Other Lender Types
<!--seen: \bSFBs?\b|\bsmall finance banks?\b|\bRRBs?\b|\bUCBs?\b|\bco-?op(?:erative)? banks?\b|\bHFCs?\b|\bAIFIs?\b|\bpayments banks?\b|\bLABs?\b-->

**Plain meaning:** the short forms you'll meet in RBI documents.

| Short | Full name | One line |
|---|---|---|
| SFB | Small Finance Bank | A bank licensed to serve small borrowers and unbanked areas |
| RRB | Regional Rural Bank | A government-backed bank for rural areas |
| UCB | Urban Co-operative Bank | A member-owned bank in towns and cities |
| Co-op bank | Co-operative bank | Owned by its members; includes UCBs and rural co-ops |
| HFC | Housing Finance Company | An NBFC-like company that only does home loans |
| AIFI | All-India Financial Institution | Big development lenders like NABARD and SIDBI |
| Payments Bank | Payments Bank | Takes small deposits and makes payments, but can't lend |
| LAB | Local Area Bank | A small private bank for a few districts |

**Why it matters here:** RBI issued a *separate copy* of the 2026 recovery rules for each type, all effective 1 Jan 2027. See [[01 Domain and Regulation#2.0 Map of instruments (as of 9 Nov 2026)]].

**Seen in:** [[Research Report#9. Business and impact case|Research Report › 9. Business and impact case]] · [[Research Report#Business-model snapshot|Research Report › Business-model snapshot]] · [[Research Report#SOM first (year 1, bottom-up)|Research Report › SOM first (year 1, bottom-up)]] · [[Research Report#Q&A by archetype (draft answers use only facts from this report)|Research Report › Q&A by archetype (draft answers use only facts from this report)]] · [[01 Domain and Regulation#2.0 Map of instruments (as of 9 Nov 2026)|01 Domain and Regulation › 2.0 Map of instruments (as of 9 Nov 2026)]] · [[01 Domain and Regulation#2.1 RBI recovery-agent directions 2026 (final; effective 1 Jan 2027). THE core rulebook|01 Domain and Regulation › 2.1 RBI recovery-agent directions 2026 (final; effective 1 Jan 2027). THE core rulebook]] · [[01 Domain and Regulation#2.6 TRAI TCCCPR 2018 + DLT (SMS and voice)|01 Domain and Regulation › 2.6 TRAI TCCCPR 2018 + DLT (SMS and voice)]] · [[01 Domain and Regulation#2.7 Cash collection by agents|01 Domain and Regulation › 2.7 Cash collection by agents]] · *(+1 more sections)*

## Microfinance
<!--seen: \bmicro-?finance\b|\bMFIs?\b|\bGLP\b|\bjoint liability\b|\bdesignated place\b-->

> **Scene.** Ravi's aunt in a village borrows ₹30,000 to buy a goat. She has no salary slip, no collateral and no credit history.

**Root cause:** normal underwriting needs documents and collateral that poor households don't have.

**Concept:** **microfinance** means small, usually unsecured loans to low-income households, often to women in **groups**. Group members back each other (joint liability), and repayments happen at a regular **group meeting** at a fixed "designated place". An **MFI** is a microfinance institution. **GLP** (gross loan portfolio) is the total amount these lenders have lent out.

**Special rules (from your notes):**
- Collection happens at the mutually decided designated place. Home or work visits are allowed only after the borrower misses that place twice in a row.
- Calls before 9 am or after 6 pm count as harsh for microfinance loans (check whether the 2026 amendment changed this).

See [[01 Domain and Regulation#1.3 Who does the collecting]].

**The catch:** over-lending and pushy collection hurt the poorest borrowers most. In 2024 microfinance stress tripled (see [[G6 Measuring Collections#PAR (Portfolio at Risk)|PAR]]), and Karnataka and Tamil Nadu passed criminal laws against coercive recovery (see [[G7 Rules That Protect Borrowers#State Coercive-Recovery Laws]]).

**Takeaway:** *Microfinance runs on **trust inside a group**, so coercion breaks it fastest.*

**Seen in:** [[Research Report#1. Problem decoded|Research Report › 1. Problem decoded]] · [[Research Report#Past hackathon and open-source projects|Research Report › Past hackathon and open-source projects]] · [[Research Report#7c. Architecture|Research Report › 7c. Architecture]] · [[Research Report#Pilot-to-scale path (R22, R23)|Research Report › Pilot-to-scale path (R22, R23)]] · [[01 Domain and Regulation#1.3 Who does the collecting|01 Domain and Regulation › 1.3 Who does the collecting]] · [[01 Domain and Regulation#1.4 Glossary (plain definitions)|01 Domain and Regulation › 1.4 Glossary (plain definitions)]] · [[01 Domain and Regulation#2.0 Map of instruments (as of 9 Nov 2026)|01 Domain and Regulation › 2.0 Map of instruments (as of 9 Nov 2026)]] · [[01 Domain and Regulation#2.1 RBI recovery-agent directions 2026 (final; effective 1 Jan 2027). THE core rulebook|01 Domain and Regulation › 2.1 RBI recovery-agent directions 2026 (final; effective 1 Jan 2027). THE core rulebook]] · *(+8 more sections)*

## BFSI
<!--seen: \bBFSI\b-->

**Plain meaning:** "Banking, Financial Services and Insurance", the industry label. TRAI's calling rules use it for all banks, NBFCs and insurers.

**Seen in:** [[01 Domain and Regulation]]

## Digital Lending, LSP and DLA
<!--seen: \bdigital lending(?: directions)?\b|\bLSPs?\b|\bDLAs?\b-->

**Plain meaning:**
- **Digital lending:** loans applied for, approved and serviced through apps and websites.
- **LSP (Lending Service Provider):** a company that helps a lender with sourcing, servicing or recovery (for example, a fintech app).
- **DLA (Digital Lending App):** the app itself.

**Why it matters here:** RBI's Digital Lending Directions 2025 say repayments go **straight into the lender's own account** and data stays on servers in India. RecoverIQ is LSP-like software, so these rules bind its design. See [[G5 Paying Back#Pool Account|pool account]] and [[G7 Rules That Protect Borrowers#Data Localisation]].

**Seen in:** [[Research Report#1. Problem decoded|Research Report › 1. Problem decoded]] · [[Research Report#The rules that bind RecoverIQ|Research Report › The rules that bind RecoverIQ]] · [[Research Report#5. Data and APIs|Research Report › 5. Data and APIs]] · [[Research Report#Q&A by archetype (draft answers use only facts from this report)|Research Report › Q&A by archetype (draft answers use only facts from this report)]] · [[01 Domain and Regulation#1.4 Glossary (plain definitions)|01 Domain and Regulation › 1.4 Glossary (plain definitions)]] · [[01 Domain and Regulation#2.0 Map of instruments (as of 9 Nov 2026)|01 Domain and Regulation › 2.0 Map of instruments (as of 9 Nov 2026)]] · [[01 Domain and Regulation#2.3 RBI Digital Lending Directions, 2025|01 Domain and Regulation › 2.3 RBI Digital Lending Directions, 2025]] · [[01 Domain and Regulation]] · *(+6 more sections)*

## Credit Bureau and Credit Score
<!--seen: \bcredit bureaus?\b|\bbureau\b|\bCIBIL\b|\bCRIF\b|\bcredit scores?\b|\bTransUnion\b-->

> **Scene.** A new lender asks, "Ravi, have you repaid loans before?" Ravi says yes, but how can they check?

**Concept:** a **credit bureau** collects repayment records from every lender. **TransUnion CIBIL** and **CRIF High Mark** are two of India's credit bureaus. From that history, a bureau computes a **credit score** (CIBIL's runs from 300 to 900). A higher score means a more reliable borrower.

**Why it matters here:** missed EMIs reported to the bureau lower the score and make future loans harder or costlier. That gives borrowers a strong reason to "cure" early. Your notes also quote bureau reports for delinquency numbers (CRIF MicroLend, CIBIL CMI).

**Takeaway:** *The bureau is **everyone's shared memory** of how you repay.*

**Seen in:** [[Research Report#7a. Requirements coverage (Prescribed mode)|Research Report › 7a. Requirements coverage (Prescribed mode)]] · [[01 Domain and Regulation]] · [[01 Domain and Regulation#1.4 Glossary (plain definitions)|01 Domain and Regulation › 1.4 Glossary (plain definitions)]] · [[01 Domain and Regulation#3. Market size and pain numbers|01 Domain and Regulation › 3. Market size and pain numbers]] · [[01 Domain and Regulation#6. Could not verify / open items|01 Domain and Regulation › 6. Could not verify / open items]] · [[03 Data and APIs#9. Datasets and synthetic data|03 Data and APIs › 9. Datasets and synthetic data]] · [[04 Stress Test#Stress test|04 Stress Test › Stress test]] · [[04 API & Data Brief#Seed / demo data|04 API & Data Brief › Seed / demo data]]

## Account Aggregator (AA)
<!--seen: \baccount aggregators?\b|\bAAs?\b|\bFIUs?\b|\bSahamati\b-->

**Plain meaning:** an RBI-licensed "consent pipe". With your permission, it fetches your financial data (for example bank statements) from one institution and shares it with another. The institution that receives the data is an **FIU** (Financial Information User). **Sahamati** is the industry body of the AA network.

**Why it matters here:** it could make "income-aware" risk scoring possible in the future (your notes: over 500 million consents fulfilled by Sep 2026).

**Seen in:** [[01 Domain and Regulation#3. Market size and pain numbers|01 Domain and Regulation › 3. Market size and pain numbers]] · [[01 Domain and Regulation]]

## NPCI
<!--seen: \bNPCI\b-->

**Plain meaning:** National Payments Corporation of India. It runs India's shared payment "rails", including [[G5 Paying Back#UPI (Unified Payments Interface)|UPI]], [[G5 Paying Back#NACH and e-NACH|NACH]], RuPay and IMPS. Lenders don't build their own payment pipes. They plug into NPCI's.

**Seen in:** [[01 Domain and Regulation#1.4 Glossary (plain definitions)|01 Domain and Regulation › 1.4 Glossary (plain definitions)]] · [[01 Domain and Regulation#3. Market size and pain numbers|01 Domain and Regulation › 3. Market size and pain numbers]]

## Circulars, Directions and Master Directions
<!--seen: \bmaster directions?\b|\bcirculars?\b|\bRBC Directions\b|\bResponsible Business Conduct\b-->

**Plain meaning:** the forms RBI's rules take.
- **Circular:** one notice about one topic.
- **Directions:** binding rules on a subject.
- **Master Direction:** all the rules on a subject in one consolidated document.

In Nov 2025 RBI merged about 9,000 circulars into roughly 240 Master Directions. The **"Responsible Business Conduct (RBC) Directions"** are where the [[G7 Rules That Protect Borrowers#Fair Practices Code|Fair Practices Code]] and the 2026 recovery-agent rules now live.

**Reading tip:** a citation like "para 100Y(4) of RBI/2026-27/230" means paragraph 100Y, clause 4, of RBI notification number 230 of financial year 2026-27.

**Seen in:** [[01 Domain and Regulation#1.3 Who does the collecting|01 Domain and Regulation › 1.3 Who does the collecting]] · [[01 Domain and Regulation#2.0 Map of instruments (as of 9 Nov 2026)|01 Domain and Regulation › 2.0 Map of instruments (as of 9 Nov 2026)]] · [[01 Domain and Regulation#2.1 RBI recovery-agent directions 2026 (final; effective 1 Jan 2027). THE core rulebook|01 Domain and Regulation › 2.1 RBI recovery-agent directions 2026 (final; effective 1 Jan 2027). THE core rulebook]] · [[01 Domain and Regulation#2.2 Fair Practices Code (NBFC RBC Directions 2025; banks have an equivalent)|01 Domain and Regulation › 2.2 Fair Practices Code (NBFC RBC Directions 2025; banks have an equivalent)]] · [[01 Domain and Regulation#2.4 Outsourcing rules|01 Domain and Regulation › 2.4 Outsourcing rules]] · [[01 Domain and Regulation#6. Could not verify / open items|01 Domain and Regulation › 6. Could not verify / open items]] · [[02 Landscape and Prior Art]] · [[04 Stress Test#Stress test|04 Stress Test › Stress test]] · *(+1 more sections)*

## Financial Stability Report (FSR)
<!--seen: \bFSR\b|\bFinancial Stability Report\b|\badverse scenarios?\b-->

**Plain meaning:** RBI's twice-yearly health check of the financial system. It reports bad-loan levels ([[G3 When Payments Stop#GNPA and NNPA|GNPA]]) and runs **stress tests**, which are "what if the economy gets worse?" projections (a baseline scenario vs adverse scenarios).

**Why it matters here:** your "why now" quotes it. Bad loans are low today (1.8%), but they're projected to rise, up to 4.1% in adverse scenarios by Mar 2028.

**Seen in:** [[01 Domain and Regulation#1.2 SMA / NPA classification (RBI, regulatory)|01 Domain and Regulation › 1.2 SMA / NPA classification (RBI, regulatory)]] · [[01 Domain and Regulation#1.4 Glossary (plain definitions)|01 Domain and Regulation › 1.4 Glossary (plain definitions)]] · [[01 Domain and Regulation#3. Market size and pain numbers|01 Domain and Regulation › 3. Market size and pain numbers]] · [[01 Domain and Regulation]]
