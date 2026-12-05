---
type: research-report
event: Quasar 5.0 2027
status: complete
depth: deep
style: narrative
created: 2026-11-09
updated: 2026-11-09
tags: [hackathon, research]
---

# Quasar 5.0 2027: Research Report (RecoverIQ, fintech track)

> 📖 New to a finance term? Linked words open the [[Glossary]].

> **Status: complete.** The owner chose the build at the Phase A checkpoint ([[Decision Log]], 2026-11-09). The Build Pack: [[01 Product Brief]] · [[02 UX Brief]] · [[03 Technical Brief]] · [[04 API & Data Brief]].

## TL;DR
- **Verdict:** 🟡 **Go with named risks.** Single biggest reason: the organisers haven't said whether a prototype built before the event may be used at the finals (Q6), and the owner's plan depends on it. Ask now.
- **Build (owner-chosen):** RecoverIQ with all of [[#7a. Requirements coverage (Prescribed mode)|R1]]–[[#7a. Requirements coverage (Prescribed mode)|R24]] (locked) + **D1 Compliance Guard** (the [[G2 Who Lends and Who Sets the Rules#RBI (Reserve Bank of India)|RBI]] recovery rules in force [[G7 Rules That Protect Borrowers#RBI Recovery-Agent Directions 2026|1 Jan 2027]] [[#^src-1|1]][[#^src-3|3]] enforced in code, with an [[G7 Rules That Protect Borrowers#Audit Trail and Evidence Pack|evidence pack]] per case) + **D5 Field-proof app** (works in airplane mode, syncs safely). Stack (updated 2026-12-04, [[Decision Log]]): React Native (Expo) + React/Vite web + FastAPI (API and AI worker in one codebase) + PostgreSQL/PostGIS, AI on CPU, hosted on Azure for Students (India region). ₹0 budget.
- **Edge:**
  - The likely rival build is "Kaggle default model + dashboard + SMS" [[#^src-35|35]][[#^src-36|36]]. It has no field app that survives bad signal and no enforced conduct rules.
  - **Lead fact:** "From 1 January 2027 every lender must prove each recovery call was made between [[G7 Rules That Protect Borrowers#Contact Window|08:00 and 19:00]] and recorded [[#^src-1|1]]."
  - **Sponsor angle:** none; no sponsors are published [[#^src-73|73]].
- **Top 3 risks → mitigations:**
  1. **Pre-built-code rule unknown** → email Q6 now; finals plan (a) or (b) ready ([[#7e. Build order (owner plan, everything working before Round 1)|§7e]]).
  2. **23 musts in 7 weeks** → riskiest integrations in week 1; a minimal version of every R-id by the 7 Dec gate; feature freeze 21 Dec.
  3. **Honesty traps:**
     - [[G7 Rules That Protect Borrowers#Call Recording Rule|call recording]]: telephony bridge, mock in the demo, [[G7 Rules That Protect Borrowers#1600 and 140 Number Series|1600]]-series provider in production;
     - [[G7 Rules That Protect Borrowers#WhatsApp Business Policy|WhatsApp]] bans debt collection [[#^src-7|7]]: disclosed, switchable channel;
     - synthetic data: mechanisms shown, no invented results.
- **Next 3 actions:**
  1. Owner confirms S1–S4 ([[#11. Go/No-Go and open questions|§11]]) and emails the organisers Q6 and the template question.
  2. Week 1 (10–16 Nov): Oracle VM in an [[G7 Rules That Protect Borrowers#Data Localisation|Indian region]], [[G5 Paying Back#Payment Gateway|Razorpay]] test [[G5 Paying Back#Payment Confirmation|webhook]] end to end, WhatsApp template submitted, RN shell on a phone.
  3. Every member reads the primer pages (Primers folder) in [[#2. Domain in 60 seconds|§2]] before building.

---

## Contents

- [[#1. Problem decoded|1. Problem decoded]]
- [[#2. Domain in 60 seconds|2. Domain in 60 seconds]]
- [[#3. Sponsor map|3. Sponsor map]]
- [[#4. Landscape and prior art|4. Landscape and prior art]]
- [[#5. Data and APIs|5. Data and APIs]]
- [[#6. Ideas and scoring|6. Ideas and scoring]]
  - [[#6a. Implementation options for the open decisions|6a. Implementation options for the open decisions]]
  - [[#6b. Differentiator candidates (impact × effort)|6b. Differentiator candidates (impact × effort)]]
  - [[#6c. Weighted scoring (top 6)|6c. Weighted scoring (top 6)]]
- [[#7. MVP plan|7. MVP plan]]
  - [[#7a. Requirements coverage (Prescribed mode)|7a. Requirements coverage (Prescribed mode)]]
  - [[#7b. Golden path (J1, about 5 minutes, first aha within 60 s)|7b. Golden path (J1, about 5 minutes, first aha within 60 s)]]
  - [[#7c. Architecture|7c. Architecture]]
  - [[#7d. AI 20/80 split|7d. AI 20/80 split]]
  - [[#7e. Build order (owner plan, everything working before Round 1)|7e. Build order (owner plan, everything working before Round 1)]]
  - [[#7f. Demo safety|7f. Demo safety]]
  - [[#7g. Cut list (depth only, no must is cut)|7g. Cut list (depth only, no must is cut)]]
- [[#8. Stress test|8. Stress test]]
- [[#9. Business and impact case|9. Business and impact case]]
- [[#10. Judge prep|10. Judge prep]]
- [[#11. Go/No-Go and open questions|11. Go/No-Go and open questions]]
- [[#Sources|Sources]]

## Codes used in this report

| Code | Means | Defined in |
|---|---|---|
| R1–R24 | The problem statement's requirements (R1–R23 must, R24 AI bonus) | [[#7a. Requirements coverage (Prescribed mode)\|§7a requirements table]] |
| D1–D10 | Differentiator ideas on top of the requirements (we build D1 and D5) | [[#6b. Differentiator candidates (impact × effort)\|§6b]] |
| J1 | The golden demo path shown to judges | [[#7b. Golden path (J1, about 5 minutes, first aha within 60 s)\|§7b]] |
| K1–K21 | Weaknesses found by the stress test | [[#8. Stress test\|§8]] · [[04 Stress Test]] |
| S1–S4 | Decisions the owner still has to make | [[#11. Go/No-Go and open questions\|§11]] |
| AS1–AS6 | Working assumptions made until the organisers answer | [[Brief#Working assumptions (delegated by owner)\|Brief › Working assumptions]] |
| Q1–Q8 (Q6) | Questions for the organisers; Q6 = can pre-built code be used at the finals? | [[Brief#Flags\|Brief › Flags]] · [[#11. Go/No-Go and open questions\|§11]] |
| [1]–[83] | Numbered sources; click to jump to the source list | [[#Sources\|Sources]] |
| rule 0 · rule 7 | Research-framework rules: the owner decides scope (0); in Prescribed mode no requirement is cut (7) | [[Idea Scoring]] · [[Stress Tests]] |
| Judge Lens rule 2 | With no published weights, score the criteria equally | [[Judge Lens#2. Fallback rubric\|Judge Lens › Fallback rubric]] |
| Finance terms | [[G3 When Payments Stop#DPD (Days Past Due)\|DPD]], [[G3 When Payments Stop#SMA (Special Mention Account)\|SMA]], [[G3 When Payments Stop#NPA (Non-Performing Asset)\|NPA]], [[G4 Collecting the Money#PTP (Promise to Pay)\|PTP]], [[G2 Who Lends and Who Sets the Rules#NBFC (Non-Banking Financial Company)\|NBFC]], [[G7 Rules That Protect Borrowers#DLT (Distributed Ledger Technology)\|DLT]]… | [[Glossary]] |

---

## 1. Problem decoded

**What we found.** Quasar 5.0 is a college-run, in-person, 36-hour hackathon. It is organised by VPPCOE & VA, Mumbai, with five problem statements and ₹30,000 per statement [[#^src-73|73]]. In the framework's event-type terms it is a **student/college event** with a strong **"prescribed corporate problem"** flavour. The fintech statement reads like a product spec a lender wrote: 17 essential requirements, plus core features, plus a business requirement. The judges score "innovation, problem understanding, technical feasibility, implementation, potential impact, and presentation quality", with no published weights [[#^src-73|73]]. At a college event that usually means a clear story, a live demo that works, and a team that can explain every part. The owner has locked all of [[#7a. Requirements coverage (Prescribed mode)|R1]]–[[#7a. Requirements coverage (Prescribed mode)|R24]]. So we are **not** deciding *what* to build; we are deciding *how* to build each piece and what to add on top that judges will remember.

**Why it matters.** The obvious way to lose a prescribed problem is to deliver all 23 features as a thin, generic CRUD app. The judges will see thirty of those. The way to win is to show **problem understanding** that only research produces. And the timing hands us a gift. On 6 Aug 2026 the RBI issued uniform conduct rules for loan recovery and [[G4 Collecting the Money#Collection Agency and DRA|recovery agents]], covering banks, NBFCs and housing finance companies. They take effect on **1 January 2027** [[#^src-1|1]][[#^src-2|2]][[#^src-3|3]]: three weeks before the finals, and in the middle of Round 1. Most of the "compliance" requirements in the problem statement ([[#7a. Requirements coverage (Prescribed mode)|R15]] contact-time rules, [[#7a. Requirements coverage (Prescribed mode)|R9]] [[G5 Paying Back#Receipt|receipts]], [[#7a. Requirements coverage (Prescribed mode)|R16]] [[G7 Rules That Protect Borrowers#Data Masking|masked]] data) map directly onto paragraphs of these new rules. A team that can say "paragraph 100Y(4) of RBI/2026-27/230 limits contact to 08:00–19:00, and here is the code that enforces it" shows problem understanding no other team is likely to match.

**What it means for our build.** We build all 23 requirements. We frame the product as *the collections platform that is compliant with the 1 Jan 2027 rules by design*, and we point our differentiators at the [[G4 Collecting the Money#Field Agent|field agent]]'s real daily pain: apps that fail in weak signal, as shown in low-star app reviews ([[#4. Landscape and prior art|§4]]).

| Decoding item         | Finding                                                                                                                                                                                                                                                                                                                                                                                                                                                                                              |
| --------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Event type            | Student/college (primary) + prescribed corporate-style spec (secondary). Winning means a clear story, a working golden-path demo, every member able to explain any part, and visible domain depth                                                                                                                                                                                                                                                                                                    |
| 10-second restatement | Lenders chase [[G3 When Payments Stop#Due Date and Overdue\|overdue]] loans with spreadsheets and blind field work. Build one mobile-first, auditable system where each overdue account is one case. Each case is scored, routed to a field agent or a digital [[G4 Collecting the Money#Nudge\|nudge]], and tracked until the payment gateway confirms payment                                                                                                                                                                                                                         |
| Scope mode            | **Prescribed**. [[#7a. Requirements coverage (Prescribed mode)\|R1]]–[[#7a. Requirements coverage (Prescribed mode)\|R23]] must, [[#7a. Requirements coverage (Prescribed mode)\|R24]] (AI) bonus. All locked by the owner ([[Brief]], [[Decision Log]])                                                                                                                                                                                                                                                                                                                                                                                                           |
| Bleeding point        | **A collections manager at an NBFC branch on a Monday morning.** About 2,000 overdue accounts sit in an Excel sheet. Agents report visits on WhatsApp. Nobody knows which promises to pay broke over the weekend. From 1 Jan 2027 the manager must *prove* that every call was made between 08:00 and 19:00 and was recorded [[#^src-1\|1]]. Second bleeding point: **the field agent** whose app loses a visit log in a basement shop with no signal [[#^src-24\|24]][[#^src-26\|26]]               |
| Root cause            | **Coordination and evidence gap.** Case data, field activity, digital contact and payment confirmation live in separate systems. So nobody can prioritise, nobody can prove conduct, and status is never trustworthy                                                                                                                                                                                                                                                                                 |
| Current workaround    | Excel [[G4 Collecting the Money#Allocation\|allocation]]; WhatsApp groups for field updates (⚠ unverified for India, we found no primary source); agency [[G4 Collecting the Money#Tele-Calling, IVR and Voice Bots\|call centres]]; and, at larger lenders, [[G8 Business and Market Words#Incumbent and Vendor\|vendor]] platforms such as Credgenics or Mobicule ([[#4. Landscape and prior art\|§4]])                                                                                                                                                                                                                                                                                          |
| Why now               | (1) RBI recovery directions in force from 1 Jan 2027 [[#^src-1\|1]][[#^src-3\|3]]. (2) [[G2 Who Lends and Who Sets the Rules#Microfinance\|Microfinance]] stress: loans 31–180 days overdue rose from 2.1% to 6.4% of the microfinance [[G1 Money and Loans#Portfolio\|portfolio]] between Mar and Dec 2024 [[#^src-6\|6]]; [[G7 Rules That Protect Borrowers#State Coercive-Recovery Laws\|Karnataka]] (2025) and Tamil Nadu passed laws against [[G7 Rules That Protect Borrowers#Harsh Methods\|coercive]] recovery [[#^src-14\|14]][[#^src-15\|15]]. (3) The [[G7 Rules That Protect Borrowers#DPDP Act\|DPDP]] Rules 2025 phase in fully around May 2027 [[#^src-9\|9]]. (4) [[G7 Rules That Protect Borrowers#TRAI and TCCCPR\|TRAI]] tightened SMS and calling rules in 2025 [[#^src-11\|11]][[#^src-12\|12]] |
| Misreading risks      | The PS says "[[G4 Collecting the Money#Self-Cure\|self-care]]" where it means **self-cure**. Allocation is described two ways (assumption AS1: do both). "Paid" must come **only** from the gateway, never from an agent's tap ([[#7a. Requirements coverage (Prescribed mode)\|R10]]). The sentiment source isn't specified (AS3). The roles are four levels, not three ([[#7a. Requirements coverage (Prescribed mode)\|R17]], AS2)                                                                                                                                                                                                           |
| Implicit requirements | Borrower-facing messages in the borrower's language (the [[G7 Rules That Protect Borrowers#Fair Practices Code\|Fair Practices Code]] requires vernacular communication [[#^src-17\|17]]). Data hosted in India ([[G2 Who Lends and Who Sets the Rules#Digital Lending, LSP and DLA\|Digital Lending Directions]] 2025, para 13(iv) [[#^src-8\|8]]). Payments must settle into the lender's own account, never a [[G5 Paying Back#Pool Account\|pool account]] (para 9(ii) [[#^src-8\|8]])                                                                                                                                                                           |
| Domain gaps → primer  | DPD/SMA/NPA, [[G3 When Payments Stop#Bucket\|buckets]], PTP, roll/cure/[[G6 Measuring Collections#Collection Efficiency\|collection efficiency]], [[G4 Collecting the Money#Uplift and Hold-Out Group\|uplift]], RBI 2026 rules, DPDP, DLT, offline sync, webhook [[G5 Paying Back#Double Posting and Idempotency\|idempotency]] → [[#2. Domain in 60 seconds\|§2]]                                                                                                                                                                                                                                                                                                                                                                |
| Data/API first pass   | No real borrower data exists for students, so we need a synthetic generator plus a public Indian loan-default dataset for model training. Every channel has a ₹0 [[G5 Paying Back#Test Mode and Sandbox\|sandbox]], but each comes with a catch ([[#5. Data and APIs\|§5]])                                                                                                                                                                                                                                                                                           |
---

## 2. Domain in 60 seconds

**What we found.** Collections works like an emergency-room triage line. A loan becomes "overdue" the day an [[G1 Money and Loans#EMI (Equated Monthly Instalment)|EMI]] (the fixed monthly loan payment) [[G3 When Payments Stop#Bounce|bounces]]. From then on, the number that rules everything is **DPD**, days past due. RBI tags loans as **SMA-0, SMA-1 and SMA-2** (Special Mention Account) at up to 30, 31–60 and 61–90 DPD. Past 90 DPD the loan becomes an **NPA**, a non-performing asset, and the lender must set money aside against it [[#^src-5|5]]. Lenders split overdue loans into **buckets** by DPD. Early ("soft") buckets are worked cheaply by SMS, WhatsApp and calls. Late ("hard") buckets need **field agents**, people who visit the borrower. Agents mostly work for third-party agencies and must hold an **[[G7 Rules That Protect Borrowers#IIBF Certificate|IIBF certificate]]** (from the Indian Institute of Banking and Finance) [[#^src-1|1]].

When an agent reaches the borrower, the most common outcome is a **promise to pay (PTP)**: "I'll pay ₹5,000 on the 15th". The team then measures itself by:
- **[[G6 Measuring Collections#Roll Rate|roll rate]]:** how many loans slide into a worse bucket;
- **[[G6 Measuring Collections#Cure Rate|cure rate]]:** how many come back;
- **collection efficiency:** collected ÷ billed;
- **[[G6 Measuring Collections#Cost-to-Collect|cost-to-collect]]:** what each recovered rupee cost.

**Why it matters.** Every requirement in the problem statement is one of these ideas turned into software:
- [[#7a. Requirements coverage (Prescribed mode)|R1]] is the case list, built from DPD.
- [[#7a. Requirements coverage (Prescribed mode)|R2]] and [[#7a. Requirements coverage (Prescribed mode)|R3]] are triage.
- [[#7a. Requirements coverage (Prescribed mode)|R4]] is agent assignment.
- [[#7a. Requirements coverage (Prescribed mode)|R11]] is PTP tracking.
- [[#7a. Requirements coverage (Prescribed mode)|R12]]'s dashboard shows [[G3 When Payments Stop#Ageing|ageing]], collection rate and cost per recovery.
- [[#7a. Requirements coverage (Prescribed mode)|R18]]'s "[[G3 When Payments Stop#Default and Default Classification|default classification]]" is the lender's own configurable DPD or missed-EMI threshold.

A domain judge will ask what "roll rate" or "SMA-2" means. The team must answer without hesitating.

**What it means for our build.** Use the real vocabulary in the UI and the deck: bucket labels, SMA tags, "[[G6 Measuring Collections#PTP Kept Rate|PTP kept rate]]". Read the primer pages below before writing a single screen.

**Primer pages (Primers folder):**
- Topic hub: [[Loan Collections in India]]
- [[Days Past Due and Delinquency Buckets]]: DPD, SMA, NPA, default rules
- [[Promise to Pay]]: the PTP state machine
- [[Collections Metrics]]: roll, cure, efficiency, cost-to-collect, fair [[G6 Measuring Collections#Agent Performance and Fair Leaderboards|leaderboards]]
- [[Uplift Modelling]]: contact the people a contact actually helps
- [[RBI Recovery Rules 2026]]: the rules the software must enforce
- [[Offline-First Sync]]: the field app pattern
- [[Idempotency and Webhooks]]: "paid" exactly once, and only when the gateway says so

### The rules that bind RecoverIQ

These are checked against the primary RBI text [[#^src-1|1]] on 2026-11-09. Paragraph numbers are from the NBFC version; the bank version [[#^src-2|2]] mirrors it in the 454x series.

| Rule                                   | Requirement                                                                                                             | Our software response                                                                                                | Req      |
| -------------------------------------- | ----------------------------------------------------------------------------------------------------------------------- | -------------------------------------------------------------------------------------------------------------------- | -------- |
| Para 100Y(4) [[#^src-1\|1]]                       | "contact / visit the borrower / [[G1 Money and Loans#Guarantor\|guarantor]] only between 08:00 hours and 19:00 hours", unless the borrower asks otherwise | Every call, visit and nudge passes through a contact-window check. Exceptions are logged with the borrower's request | [[#7a. Requirements coverage (Prescribed mode)\|R8]], [[#7a. Requirements coverage (Prescribed mode)\|R15]]  |
| Para 100P [[#^src-1\|1]]                          | Recovery calls recorded; borrower told; "preserved for a period of six months"; time and number of calls documented     | Recording-consent prompt in the call log, a [[G7 Rules That Protect Borrowers#Data Retention\|retention]] timer, and a call counter per case                             | [[#7a. Requirements coverage (Prescribed mode)\|R15]], [[#7a. Requirements coverage (Prescribed mode)\|R16]] |
| Para 100L [[#^src-1\|1]]                          | Agency details sent "at least [[G7 Rules That Protect Borrowers#Pre-Visit Notice\|one day prior]] to the first visit"                                                         | Auto-notice by SMS or email when a field case is allocated; the visit check-in is blocked for 24 h                   | [[#7a. Requirements coverage (Prescribed mode)\|R4]], [[#7a. Requirements coverage (Prescribed mode)\|R15]]  |
| Para 100I [[#^src-1\|1]]                          | Only IIBF-certified agents (existing agents get one year)                                                               | Allocation filters out uncertified agents                                                                            | [[#7a. Requirements coverage (Prescribed mode)\|R4]]       |
| Para 100Y(9) [[#^src-1\|1]]                       | "promptly give proper acknowledgement / receipt"                                                                        | Instant receipt on gateway confirmation                                                                              | [[#7a. Requirements coverage (Prescribed mode)\|R9]]       |
| Para 100Z [[#^src-1\|1]]                          | No harsh methods, including out-of-hours calls or messages                                                              | [[G7 Rules That Protect Borrowers#Frequency Cap\|Frequency caps]], template-only messages, a harsh-action counter                                                       | [[#7a. Requirements coverage (Prescribed mode)\|R8]], [[#7a. Requirements coverage (Prescribed mode)\|R13]]  |
| Para 100AA [[#^src-1\|1]]                         | [[G7 Rules That Protect Borrowers#Grievance Redressal and GRO\|Grievance]] mechanism; grievance officer details on recovery communications                                               | Grievance footer on every nudge; [[G4 Collecting the Money#Dispute\|dispute]] routing                                                                     | [[#7a. Requirements coverage (Prescribed mode)\|R11]]      |
| Digital Lending 2025, 9(ii) [[#^src-8\|8]]        | Repayment "directly in the [[G2 Who Lends and Who Sets the Rules#Regulated Entity (RE)\|RE]]'s bank account"                                                                           | [[G5 Paying Back#Payment Link\|Payment links]] are created on the lender's own gateway account; RecoverIQ never holds money                           | [[#7a. Requirements coverage (Prescribed mode)\|R9]]       |
| Digital Lending 2025, 13(iv) [[#^src-8\|8]]       | Data "stored only in servers located within India"                                                                      | Host in an Indian region                                                                                             | [[#7a. Requirements coverage (Prescribed mode)\|R16]]      |
| DPDP Rules 2025, Rules 6–8 [[#^src-9\|9]]         | Masking or tokenisation; logs kept at least 1 year; [[G7 Rules That Protect Borrowers#Data Breach Reporting\|breach]] reported within 72 h                                         | Masked views, an audit log, a retention policy                                                                       | [[#7a. Requirements coverage (Prescribed mode)\|R16]]      |
| TRAI TCCCPR / DLT [[#^src-11\|11]][[#^src-12\|12]]             | Registered SMS templates, headers and (since Nov 2025) whitelisted links                                                | Demo uses an Android SMS gateway; DLT registration listed as a production step                                       | [[#7a. Requirements coverage (Prescribed mode)\|R8]]       |
| WhatsApp Business Messaging Policy [[#^src-7\|7]] | "Debt collection" is a prohibited business category "irrespective of" licences                                          | **Conflicts with [[#7a. Requirements coverage (Prescribed mode)\|R8]].** See the checkpoint                                                                            | [[#7a. Requirements coverage (Prescribed mode)\|R8]]       |
Not in the final RBI text: **no GPS or geo-tagging requirement**, and no pause on recovery while a grievance is pending [[#^src-1|1]]. [[#7a. Requirements coverage (Prescribed mode)|R6]]'s GPS stamping is therefore our design strength (it proves conduct), not a legal duty. Say it that way in the pitch.

---

## 3. Sponsor map

**What we found.** The Quasar site names no sponsors and no sponsor tracks. It says only "Through Quasar we have collaborated and partnered with sponsors under various tiers" and offers a "Sponsorship deck on request" [[#^src-73|73]]. The prize is ₹30,000 per problem statement, and no sponsor API is required.

**Why it matters.** Rule 2 says sponsors are an edge, but there is no sponsor to aim at. Inventing one would waste effort. The organiser itself is an engineering college. Its likely interest is a polished showcase and student learning (assumption: not stated anywhere).

**What it means for our build.** Sponsor fit is **excluded from scoring** (weight 0). There is one cheap check: ask the organisers whether a fintech or payments company sponsors the fintech track. If a payment gateway such as Razorpay or Cashfree turned out to be a sponsor, [[#7a. Requirements coverage (Prescribed mode)|R9]]/[[#7a. Requirements coverage (Prescribed mode)|R10]] would already use its product meaningfully, and we would rename it on the slides.

| Sponsor | Sells / pushing now | Their customers' pain | Track & prize | Best-fit angle | Fit level | Setup risk |
|---|---|---|---|---|---|---|
| none published | n/a | n/a | ₹30,000 per PS [[#^src-73\|73]] | Ask organisers (open question) | None | n/a |

---

## 4. Landscape and prior art

**What we found.** The market is crowded at the enterprise end and empty at the open-source end.

- **Credgenics** has the broadest Indian stack: digital, dialer, legal, field and payments, plus ML recoverability scores. It reports ₹220 crore revenue in FY25 [[#^src-20|20]][[#^src-21|21]] (vendor figure). Yet its field app (CG Collect) draws complaints about login loops, slowness and phones heating up [[#^src-22|22]].
- **Mobicule mCollect** sells offline-first field collection with geo-tagging [[#^src-23|23]], but its Play listings show daily sync failures and battery drain [[#^src-24|24]][[#^src-25|25]].
- **Banks' own apps** fare worse: Canara's recovery app and IDFC's SmartCollect draw complaints about logout loops and slowness [[#^src-26|26]][[#^src-27|27]].
- **Communication-only players** run the channels but have no case or field layer. Gnani.ai does multilingual voice bots [[#^src-32|32]]. Exotel/Gupshup-style WhatsApp collections are big: Piramal says WhatsApp drives over 60% of its collections [[#^src-31|31]] (self-reported).
- **DPDzero** is a service that replaces agencies, not software a lender runs [[#^src-28|28]].
- **Vymo** only entered collections in 2025 [[#^src-29|29]].

On the student side, open-source "loan recovery" projects follow one pattern. A default classifier trained on a Kaggle-style dataset, a colour-coded dashboard, and risk-tiered SMS or email [[#^src-35|35]][[#^src-36|36]]. Sometimes an LLM voice bot is added [[#^src-38|38]]. Only one prototype (Lejit, an IDBI hackathon entry) has explainable scores with maker-checker approval [[#^src-37|37]].

**Why it matters.** Two conclusions. First, the "obvious idea" for this problem statement is clear: *Kaggle model + dashboard + SMS*. Many Quasar teams will build roughly that, and it misses most of what the statement asks for: field allocation, offline sync, gateway-confirmed payment, PTP [[G4 Collecting the Money#Escalation|escalation]] and enforced conduct rules. Second, the field-agent app is where *real products* fail in their reviews. The same complaints repeat: sync failures, stale payment status, dying on cheap phones, logout loops. Prescribed requirements [[#7a. Requirements coverage (Prescribed mode)|R5]]/[[#7a. Requirements coverage (Prescribed mode)|R7]]/[[#7a. Requirements coverage (Prescribed mode)|R10]] already target exactly these pains. A team that *visibly* solves them on stage gets "problem understanding" points that a slide can't earn.

**What it means for our build.** Our edge is **completeness plus enforced compliance plus a field app that survives bad signal**, not a smarter model. The model should be explainable (reasons per score), and its learning loop should be honest. A random hold-out group is the cheapest credible method from the uplift literature [[#^src-43|43]].

### Competitor table

| Alternative | What it does well | Its real gap (from reviews or docs) | Our edge | Source |
|---|---|---|---|---|
| Spreadsheet + WhatsApp groups (manual) | Free, familiar, flexible | No prioritisation, no audit trail, status never trustworthy, can't prove contact hours | One case record, scored queue, full audit trail | PS text; ⚠ no primary source for WhatsApp-group practice |
| Credgenics (+ CG Collect app) | Broadest Indian stack; ML scores; multilingual bots; 150+ lenders claimed | Field app: login loops, slowness, phone heating (4.1★) | Offline-first app built for cheap phones; compliance enforced in the core | [[#^src-20\|20]][[#^src-21\|21]][[#^src-22\|22]] |
| Mobicule mCollect | Offline field app, geo-tagging, face verification, [[G5 Paying Back#Cash Collection Rules\|cash]] limits | Daily sync failures; slow, battery and memory drain | Idempotent outbox sync with visible sync state | [[#^src-23\|23]][[#^src-24\|24]][[#^src-25\|25]] |
| Bank in-house apps (Canara, IDFC SmartCollect) | Integrated with core banking | Logout loops, slowness; SMA and NPA lists split across tabs | Device-bound session; one prioritised worklist | [[#^src-26\|26]][[#^src-27\|27]] |
| DPDzero | Risk-tiered AI voice + people + field; paid on results | A service business, not lender-owned software | Lender keeps its data and its process | [[#^src-28\|28]] |
| Vymo CollectIQ | Field CRM, geo-verification, payments, dashboards | New to collections (2025); little public evidence yet | Compliance pack built for the 2027 rules | [[#^src-29\|29]] |
| Spocto X (Yubi) | Used by public-sector banks | Evidence is press releases only | Explainable, auditable scoring | [[#^src-30\|30]] |
| Gnani.ai / Exotel / Gupshup | Multilingual voice and WhatsApp at scale | Channels only; no case, allocation or field layer | Channels are one part of a single case record | [[#^src-31\|31]][[#^src-32\|32]] |
| Nucleus FinnOne Neo; Perfios/Credit Nirvana | Enterprise rule engines, legal workflows | Heavy enterprise products; vendor claims only | Light, mobile-first, [[G8 Business and Market Words#Pilot and Rollout\|pilot]] in one branch | [[#^src-33\|33]][[#^src-34\|34]] |

### Low-star review themes (field-agent apps)

About 3 visible reviews per listing, fetched 2026-11-09. Directional only.

| Theme | Example evidence | Req that answers it |
|---|---|---|
| Login and session trouble (loops, forced OTP, quick logout) | CG Collect, Canara, IDFC SmartCollect [[#^src-22\|22]][[#^src-26\|26]][[#^src-27\|27]] | [[#7a. Requirements coverage (Prescribed mode)\|R5]] (+ D5) |
| Sync failures, stale payment or PTP status | mCollect Bank [[#^src-24\|24]]; "payment status not updating live" (Collections PWR, in notes) | [[#7a. Requirements coverage (Prescribed mode)\|R7]], [[#7a. Requirements coverage (Prescribed mode)\|R10]], [[#7a. Requirements coverage (Prescribed mode)\|R21]] |
| Slow or "not responding" on cheap phones, battery drain, heating | mCollect Prime, CG Collect [[#^src-22\|22]][[#^src-25\|25]] | [[#7a. Requirements coverage (Prescribed mode)\|R5]], [[#7a. Requirements coverage (Prescribed mode)\|R7]] (+ D5) |
| Disputed cash attribution (₹39,000 recorded against the wrong agent) | Collections PWR (in notes, ⚠ single review) | [[#7a. Requirements coverage (Prescribed mode)\|R9]], [[#7a. Requirements coverage (Prescribed mode)\|R10]], [[#7a. Requirements coverage (Prescribed mode)\|R15]] |
| Borrower harassed even when [[G5 Paying Back#Auto-Debit and Mandate\|auto-debit]] succeeds | Capital Float listing (in notes, ⚠ single review) | [[#7a. Requirements coverage (Prescribed mode)\|R8]] caps + auto-stop after payment |

### Past hackathon and open-source projects

| Project | What it built | What it misses | Link |
|---|---|---|---|
| Smart-Loan-Recovery-System (55★, many forks) | Risk classifier + segmentation + strategy suggestions | No field layer, payments or audit | [[#^src-35\|35]] |
| intellidebt | Random Forest score, dashboard, tiered SMS/email | No field app, no gateway truth | [[#^src-36\|36]] |
| Lejit (IDBI hackathon 2026) | Explainable recoverability score, [[G4 Collecting the Money#SARFAESI Act\|SARFAESI]] notices, maker-checker | NPA/legal focus; no field or nudges | [[#^src-37\|37]] |
| Vaani | LLM voice negotiator | A single channel; raises call-recording and harsh-conduct concerns | [[#^src-38\|38]] |
| Vasool Drive / AK-Finserv | Tamil-first microfinance collections app (Flutter) | Single language; no scoring | [[#^src-39\|39]] |

**Obvious-idea check:** the most likely rival build is "train a default classifier on a Kaggle dataset → colour-coded risk dashboard → tiered SMS/WhatsApp reminders (+ maybe a voice bot)" [[#^src-35|35]][[#^src-36|36]][[#^src-38|38]]. Our recommended build differs on four visible axes:
- an offline field app that survives airplane mode;
- "paid" set only by a gateway webhook;
- RBI 2026 conduct rules enforced in code, with an evidence pack per case;
- a learning loop with a hold-out group instead of a one-off model.

### Research papers

| Paper | Takeaway for us | Source |
|---|---|---|
| Sancarlos et al. 2023 | [[G4 Collecting the Money#Risk Score and Scorecard\|Propensity]]-to-pay pipeline that chooses models by calibration; beat the industry strategy on real debt data | [[#^src-40\|40]] |
| Yang et al. 2023 | Deep RL cut "harsh" actions by 49–60% while optimising recovery: light treatment early, firmer late | [[#^src-41\|41]] |
| Cao & Zhu 2022 (PLoS One) | [[G4 Collecting the Money#Next-Best Action\|Next-best-action]] model for collections; about 21% reward lift over Wide & Deep | [[#^src-42\|42]] |
| Tala 2021 (practitioner write-up, not peer-reviewed) | Uplift: calling the top 10% captured over half the extra revenue; a 5% random hold-out kept in production | [[#^src-43\|43]] |

We found no 2020–26 paper on survival or "cure" models specifically for collections.

---

## 5. Data and APIs

**What we found.** Every channel the problem statement asks for has a ₹0 route, but each comes with a catch.

- **Payments:** Razorpay test mode works "without [[G7 Rules That Protect Borrowers#KYC (Know Your Customer)|KYC]] completion" [[#^src-44|44]]. It offers payment links with a unique `reference_id` (a reused ID is rejected, which gives us idempotency for free) [[#^src-45|45]]. Its `payment_link.paid` webhooks are signed with HMAC-SHA256 [[#^src-46|46]][[#^src-47|47]], and test [[G5 Paying Back#VPA (UPI ID)|UPI IDs]] (`success@razorpay`) exist [[#^src-48|48]]. Razorpay warns that the same webhook can arrive more than once. It also blocks ngrok and localhost URLs, so we need a public host or a tunnel such as zrok [[#^src-47|47]]. Cashfree's sandbox is the fallback [[#^src-49|49]].
- **WhatsApp:** Meta's Cloud API gives a free test number that messages up to 5 verified recipients [[#^src-50|50]]. Template messages have been billed per message since July 2025 [[#^src-51|51]]. The policy lists "debt collection" as prohibited [[#^src-7|7]].
- **SMS:** real commercial SMS in India needs TRAI DLT registration: a business entity, a header and templates, and (since the 18 Nov 2025 direction) whitelisted links [[#^src-12|12]]. Twilio's India rules also prohibit loan content [[#^src-53|53]]. The ₹0 demo route is an open-source Android app that sends SMS from a team phone's SIM [[#^src-52|52]].
- **Email:** Brevo's free plan sends 300 a day [[#^src-54|54]]; Resend (3,000 a month) is the fallback [[#^src-55|55]].
- **Speech-to-text:** AI4Bharat's IndicConformer (MIT) covers all 22 scheduled Indian languages and should fit the RTX 3050 [[#^src-56|56]] (⚠ our estimate: no VRAM figure is published). faster-whisper large-v2 int8 used about 2.9 GB VRAM in its benchmark, but Whisper has no Odia [[#^src-57|57]]. Vosk runs on the phone offline, but only for Hindi, Gujarati, Telugu and Indian English [[#^src-58|58]]. Sarvam gives ₹100 of free credit, about 200 minutes [[#^src-59|59]].
- **Sentiment:** MuRIL handles Indian languages and transliterated Hinglish [[#^src-60|60]]. A 4B local model (Gemma 3 via Ollama, 3.4 GB) fits the GPU [[#^src-61|61]].
- **Offline sync:**
  - Google's offline-first guidance (local database as truth, queued writes) [[#^src-62|62]] and WatermelonDB's push/pull protocol [[#^src-63|63]] both suit a Spring backend.
  - **Realm sync reached end of life on 30 Sep 2025, so avoid it** [[#^src-64|64]].
  - PowerSync has a free, self-hostable edition with MySQL support [[#^src-65|65]].
- **Maps:** OSM tiles need visible attribution and may not be bulk-cached for offline use [[#^src-66|66]]. A self-hosted OSRM on Geofabrik's Western India extract (211 MB) gives road distances without the public server's 1 request/s limit [[#^src-67|67]][[#^src-68|68]].
- **Training data:** the L&T Vehicle Loan Default dataset on Kaggle is Indian [[#^src-69|69]]. Home Credit has payment-history tables [[#^src-70|70]]. Faker's `en_IN` locale generates realistic Indian names, pin codes and phone numbers for synthetic cases [[#^src-71|71]].
- **Hosting:** Oracle Always Free offers an ARM VM with 2 OCPU and 12 GB RAM [[#^src-72|72]], enough for the whole backend on Docker.

**Why it matters.** Three of these catches decide the architecture:
- **The WhatsApp policy** conflicts with a locked requirement. That is an owner decision (checkpoint).
- **DLT** means no student team can send *real* compliant commercial SMS. Everyone will demo through a workaround, and being honest about it is a credibility win.
- **Webhooks need a public HTTPS URL.** Unless we plan for it on day one, "payment confirmed" can't be demonstrated live.

**What it means for our build.** Run everything on our own hardware and free tiers, with a sandbox for each channel and a signed mock fallback behind the same interface. Payment links are always created on the *lender's* gateway account, which is also what the Digital Lending Directions require [[#^src-8|8]]. Personal data is masked before any cloud AI call.

| Need (R-id) | ₹0 primary | Fallback | Catch | Sources |
|---|---|---|---|---|
| Payment link + confirmation ([[#7a. Requirements coverage (Prescribed mode)\|R9]], [[#7a. Requirements coverage (Prescribed mode)\|R10]]) | Razorpay test mode + `payment_link.paid` webhook, dedupe on event ID | Cashfree sandbox; mock gateway sending signed webhooks | Public HTTPS needed (no ngrok/localhost) | [[#^src-44\|44]]–[[#^src-49\|49]] |
| WhatsApp nudge ([[#7a. Requirements coverage (Prescribed mode)\|R8]]) | Meta Cloud API test number, utility "payment reminder" template, 5 team phones | Mock inbox + `wa.me` click-to-chat link | **Policy bans debt collection** [[#^src-7\|7]] | [[#^src-50\|50]][[#^src-51\|51]] |
| SMS nudge ([[#7a. Requirements coverage (Prescribed mode)\|R8]]) | Android SMS gateway on a spare phone | Logged mock | Not DLT-compliant; demo only | [[#^src-52\|52]][[#^src-12\|12]][[#^src-53\|53]] |
| Email nudge ([[#7a. Requirements coverage (Prescribed mode)\|R8]]) | Brevo free plan (300/day) | Resend or Gmail SMTP | Sender verification | [[#^src-54\|54]][[#^src-55\|55]] |
| Speech-to-text, Indian languages ([[#7a. Requirements coverage (Prescribed mode)\|R20]]) | IndicConformer on CPU in the AI worker | faster-whisper on CPU; Sarvam credits | Gated Hugging Face model; VRAM fit ⚠ estimate | [[#^src-56\|56]]–[[#^src-59\|59]] |
| Sentiment ([[#7a. Requirements coverage (Prescribed mode)\|R19]]) | XLM-RoBERTa multilingual sentiment on CPU, nightly batch → aggregated by person, city, state | Fine-tuned MuRIL | Accuracy on code-mixed text must be shown honestly | [[#^src-60\|60]][[#^src-61\|61]] |
| Offline sync ([[#7a. Requirements coverage (Prescribed mode)\|R7]]) | Local SQLite outbox + idempotent `/sync/push` and `/sync/pull` | PowerSync Open Edition | Realm is end of life | [[#^src-62\|62]]–[[#^src-65\|65]] |
| Allocation distance ([[#7a. Requirements coverage (Prescribed mode)\|R4]]) | Pin-code centroids + self-hosted OSRM | Straight-line (haversine) distance | No OSM tile caching offline | [[#^src-66\|66]]–[[#^src-68\|68]] |
| Risk-model training ([[#7a. Requirements coverage (Prescribed mode)\|R2]], [[#7a. Requirements coverage (Prescribed mode)\|R14]]) | L&T Vehicle Loan Default (Kaggle) | Home Credit | Licence ⚠ not checked; not true collections data | [[#^src-69\|69]][[#^src-70\|70]] |
| Seed cases ([[#7a. Requirements coverage (Prescribed mode)\|R1]]) | Faker `en_IN` + DPD and EMI generator | — | Must be labelled synthetic | [[#^src-71\|71]] |
| Hosting ([[#7a. Requirements coverage (Prescribed mode)\|R22]]) | Azure for Students VM, India region (Docker Compose) | Local `docker compose up` | Student credit runs out; India region on the student subscription ⚠; Indian region needed [[#^src-8\|8]] | Microsoft offer page |

---

## 6. Ideas and scoring

**What we found.** In Prescribed mode the framework allows two kinds of ideation only: (a) **how** to build each locked requirement, and (b) **differentiators** on top. Nothing gets cut or replaced. Most of the requirements have one sensible build given the ₹0 budget and the team's skills. A few decisions really are open and change the project: the mobile technology, the scoring approach and the allocation method. On differentiators, the evidence in [[#2. Domain in 60 seconds|§2]] and [[#4. Landscape and prior art|§4]] points to a few candidates. Each one traces to a found gap, not to a guess.

**Why it matters.** The rubric has no published weights, so we treat its six criteria equally (Judge Lens rule 2). Under equal weights, a differentiator that lifts *problem understanding* and *impact* at moderate effort beats a clever one that's hard to demo. The team's real skills ([[Brief#Team (this event)|Brief]]) are TypeScript, React, Spring Boot with MySQL, and Python ML. Nobody has shown native Android work, and that tips the mobile choice.

**What it means for our build.** We recommend **React Native (Expo) + Spring Boot + MySQL + a Python ML service**, a **hybrid explainable score** (a rules scorecard first, then a LightGBM model whose reasons come from SHAP), and two differentiators: **D1 Compliance Guard** and **D5 Field-proof app**. Several other good ideas cost almost nothing because they are simply *how we implement* a locked requirement (D2, D4, D8). They are adopted without adding scope.

### 6a. Implementation options for the open decisions

> **Superseded 2026-12-04:** this table and the checkpoint below record the 9 Nov choice. The current stack is in [[Decision Log]]: React Native (Expo) + React/Vite web + FastAPI (API and AI worker in one codebase) + PostgreSQL/PostGIS, AI on CPU, hosted on Azure for Students (India region).

| Decision | Option A | Option B | Option C | Recommendation and why |
|---|---|---|---|---|
| **Agent app** ([[#7a. Requirements coverage (Prescribed mode)\|R5]], [[#7a. Requirements coverage (Prescribed mode)\|R6]], [[#7a. Requirements coverage (Prescribed mode)\|R7]], [[#7a. Requirements coverage (Prescribed mode)\|R20]]) | **React Native (Expo)** + local SQLite outbox | Native Kotlin + Room + WorkManager (Google's reference pattern [[#^src-62\|62]]) | PWA (React) + IndexedDB + service worker | **A.** It matches the team's TypeScript and React skills and gives a real installed Android app with GPS, microphone and background sync. B is the textbook pattern, but nobody on the team has shown Kotlin. C is fastest, but browser background sync and GPS are weaker, and judges may not count it as an "app" |
| **Backend** ([[#7a. Requirements coverage (Prescribed mode)\|R1]], [[#7a. Requirements coverage (Prescribed mode)\|R4]], [[#7a. Requirements coverage (Prescribed mode)\|R10]], [[#7a. Requirements coverage (Prescribed mode)\|R15]], [[#7a. Requirements coverage (Prescribed mode)\|R21]]) | **Spring Boot + JPA + MySQL** | Node/NestJS + Postgres | FastAPI only | **A.** Nilanchal has already shipped this exact stack in a hackathon MVP (PULSE_CCTS). Transactions and unique constraints give exactly-once posting |
| **AI services** ([[#7a. Requirements coverage (Prescribed mode)\|R2]], [[#7a. Requirements coverage (Prescribed mode)\|R14]], [[#7a. Requirements coverage (Prescribed mode)\|R19]], [[#7a. Requirements coverage (Prescribed mode)\|R20]]) | **Python FastAPI on the 3050 laptop** (LightGBM + SHAP, IndicConformer, Ollama) | Cloud free tiers (Gemini or Groq) | — | **A, with B as fallback.** ₹0, keeps borrower data off third-party clouds, and Jamil has the ML background. Free cloud tiers may train on our data ([[03 Data and APIs\|Data notes]]) |
| **Risk score** ([[#7a. Requirements coverage (Prescribed mode)\|R2]], [[#7a. Requirements coverage (Prescribed mode)\|R14]]) | Rules scorecard only (DPD, bounce count, PTP history → points) | ML only (LightGBM on L&T) | **Hybrid**: scorecard v1 → ML v2 with SHAP reasons; manager approves weight changes | **C.** Explainable from day 1, AI as the bonus ([[#7a. Requirements coverage (Prescribed mode)\|R24]]), and "subject to manager review" ([[#7a. Requirements coverage (Prescribed mode)\|R14]]) taken literally |
| **Allocation** ([[#7a. Requirements coverage (Prescribed mode)\|R4]]) | Greedy: filter → rank → assign | **Constrained assignment** (OR-Tools min-cost with per-agent capacity) after the same filters | — | **B with A as fallback.** Filters: pin code, DPD bucket, IIBF-certified, capacity. Cost: road distance + risk × agent skill. This answers "workload balancing" with something real |
| **Sync** ([[#7a. Requirements coverage (Prescribed mode)\|R7]], [[#7a. Requirements coverage (Prescribed mode)\|R21]]) | **Custom outbox + idempotent push/pull** on Spring | PowerSync Open Edition (MySQL) | — | **A.** We control it, can explain it end to end, and visit logs are append-only so they never conflict |

### 6b. Differentiator candidates (impact × effort)

| ID | Differentiator | Evidence it answers | Impact | Effort | Keep? |
|---|---|---|---|---|---|
| D1 | **Compliance Guard**: a rules engine for the RBI 2026 directions (08:00–19:00 window, 24 h notice before the first visit, recording [[G7 Rules That Protect Borrowers#Consent and Opt-In\|consent]] and 6-month retention, IIBF-only allocation, receipt, grievance footer) + a one-click **evidence pack per case** for audit | New rules in force 1 Jan 2027 [[#^src-1\|1]]; the RBI has penalised lenders for recovery conduct (e.g. barred Mahindra Finance from using third-party agents [[#^src-16\|16]]) | High | Med | Score |
| D2 | **Payment truth**: gateway-only "paid", deduplicated webhooks, instant receipt, nudges auto-stopped after payment, [[G5 Paying Back#Reconciliation\|reconciliation]] view | Stale payment status and cash-attribution reviews [[#^src-24\|24]]; borrower harassed after paying (in notes) | High | Low | Score (mostly [[#7a. Requirements coverage (Prescribed mode)\|R10]] already) |
| D3 | **Uplift targeting + permanent hold-out** as the learning loop | Tala write-up [[#^src-43\|43]]; uplift literature | Med–High | High (no real treatment data; must be simulated) | Score |
| D4 | **Fair leaderboard**: difficulty-adjusted recovery, harsh-action and complaint penalties | [[#7a. Requirements coverage (Prescribed mode)\|R13]] "no fabricated rankings"; Yang et al. [[#^src-41\|41]]; RBI para 100Z [[#^src-1\|1]] | Med | Low | Score (it is how we build [[#7a. Requirements coverage (Prescribed mode)\|R13]]) |
| D5 | **Field-proof app**: airplane-mode demo, visible outbox and sync state, device-bound session (no OTP loops), battery-aware GPS, works on a ₹8k phone | Low-star review themes [[#^src-22\|22]][[#^src-24\|24]]–[[#^src-27\|27]] | High | Med | Score |
| D6 | **Borrower self-cure page in the borrower's language**: pay, set a PTP, raise a dispute, see the grievance officer | Fair Practices Code vernacular rule [[#^src-17\|17]]; the self-cure track in [[#7a. Requirements coverage (Prescribed mode)\|R3]] | High | Med | Score |
| D7 | **LLM voice negotiator bot** | Vaani-type projects [[#^src-38\|38]] | Med | High | **Cut**: obvious, raises call-recording and harsh-conduct concerns (para 100P/100Z), not asked for |
| D8 | **Plain-language reason codes** on every score, in the agent's language | Only Lejit does this among open-source projects [[#^src-37\|37]]; [[#7a. Requirements coverage (Prescribed mode)\|R2]] "with reasons" | Med | Low | Adopt as how we build [[#7a. Requirements coverage (Prescribed mode)\|R2]] (no score needed) |
| D9 | **Visit authenticity check**: check-in distance from the borrower's pin code, flagged when far | [[#7a. Requirements coverage (Prescribed mode)\|R6]] "so managers can verify field activity" | Med | Low | Adopt as how we build [[#7a. Requirements coverage (Prescribed mode)\|R6]] |
| D10 | **[[G3 When Payments Stop#Pre-Delinquency\|Pre-delinquency]] early warning** (before the due date) | — | Low (outside the "overdue accounts" scope) | Med | **Cut** |

### 6c. Weighted scoring (top 6)

Weights: the event's six published criteria at **equal weight (1 each)**, because no weights are published [[#^src-73|73]] (Judge Lens rule 2). Sponsor fit is excluded (no sponsors). Score 1–5. "Technical feasibility" is judged for *this* team and *this* ₹0 budget.

| ID | Innovation | Problem understanding | Technical feasibility | Implementation / demo | Potential impact | Presentation | **Weighted (/5)** |
|---|---|---|---|---|---|---|---|
| **D1 Compliance Guard** | 5 | 5 | 4 | 4 | 5 | 5 | **4.67** |
| **D5 Field-proof app** | 4 | 4 | 3 | 5 | 4 | 5 | **4.17** |
| D6 Borrower self-cure page | 4 | 4 | 4 | 4 | 4 | 4 | 4.00 |
| D2 Payment truth | 3 | 4 | 5 | 4 | 4 | 4 | 4.00 |
| D4 Fair leaderboard | 3 | 4 | 5 | 4 | 3 | 4 | 3.83 |
| D3 Uplift + hold-out | 5 | 4 | 2 | 2 | 4 | 3 | 3.33 |

Reasoning behind the close calls:
- **D1 beats D5 on problem understanding and impact.** D5 wins on the live demo moment (airplane mode on, log a visit, airplane mode off, watch it sync), but D1 is the one only research could produce, and it carries the "why now" story.
- **D2 and D4 score well, but they are mostly how we build [[#7a. Requirements coverage (Prescribed mode)|R10]] and [[#7a. Requirements coverage (Prescribed mode)|R13]].** We adopt them without counting them as extra differentiators. That keeps us inside the framework's limit of 1–2 differentiators in Prescribed mode.
- **D3 is the most innovative, but it can't be shown honestly.** With no real treatment data, uplift would run on simulated responses. We use its cheap half (a random hold-out group inside the [[#7a. Requirements coverage (Prescribed mode)|R14]] learning loop) and keep full uplift as a stretch goal.
- **D6 is the runner-up.** It would need a borrower-facing web flow in several languages on top of an already heavy scope.

**Obvious-idea check:** none of D1, D5 or D6 appears in the open-source or hackathon projects we found [[#^src-35|35]]–[[#^src-39|39]]. The obvious build (model + dashboard + SMS) has no field-proof app and no compliance engine.

**Recommended pick:** all of [[#7a. Requirements coverage (Prescribed mode)|R1]]–[[#7a. Requirements coverage (Prescribed mode)|R24]] (locked), built per [[#6a. Implementation options for the open decisions|§6a]], with **D1 Compliance Guard + D5 Field-proof app**. D2, D4, D8 and D9 come along as implementation choices, and the hold-out group sits inside [[#7a. Requirements coverage (Prescribed mode)|R14]]. **Runner-up:** swap D5 for **D6 Borrower self-cure page** if the owner prefers a stronger borrower story over the field-agent story.

### Checkpoint (resolved 2026-11-09)

The owner chose **D1 + D5**, **React Native + Spring**, and **[[#7a. Requirements coverage (Prescribed mode)|R8]] built + disclosed** ([[Decision Log]]). The original questions were:

1. **Differentiators:** D1 + D5 (recommended), D1 + D6, or another combination?
2. **Stack:** React Native (Expo) + Spring Boot + MySQL + Python FastAPI on the 3050 (recommended)? Or Kotlin, or a PWA?
3. **[[#7a. Requirements coverage (Prescribed mode)|R8]] vs the WhatsApp policy:** WhatsApp lists "debt collection" as prohibited [[#^src-7|7]], and [[#7a. Requirements coverage (Prescribed mode)|R8]] requires WhatsApp nudges.
   - **Recommended:** keep [[#7a. Requirements coverage (Prescribed mode)|R8]] unchanged. Build it on the free Cloud API test number as a lender-owned, opted-in *utility payment reminder*, behind a channel switch, and say the policy limit openly in the pitch.
   - **Alternative:** build it the same way, but present SMS and email as the production channels.
   - Either way [[#7a. Requirements coverage (Prescribed mode)|R8]] stays delivered. Only the framing differs.

---

## 7. MVP plan

> Owner-chosen build ([[Decision Log]], 2026-11-09): all of [[#7a. Requirements coverage (Prescribed mode)|R1]]–[[#7a. Requirements coverage (Prescribed mode)|R24]], plus **D1 Compliance Guard** and **D5 Field-proof app**, on **React Native (Expo) + React/Vite web + FastAPI (API and AI worker in one codebase) + PostgreSQL/PostGIS, AI on CPU, hosted on Azure for Students (India region)** (updated 2026-12-04). [[#7a. Requirements coverage (Prescribed mode)|R8]] WhatsApp is built and the policy limit is disclosed.

**What we found.** In Prescribed mode the MVP *is* every must-requirement. The framework forbids cutting any of them (framework rule 7). The owner's plan is to have all 23 working before the Round 1 presentations, roughly seven weeks with three people. That is tight but not unrealistic, for two reasons. First, about half the requirements are ordinary CRUD-and-rules work that AI coding tools scaffold quickly: intake, roles, dashboards, PTP tracking, audit log. Second, the hard parts are few and can be named in advance:
- offline sync;
- gateway webhooks behind a public URL;
- Indian-language speech-to-text;
- the allocation optimiser.

The plan front-loads exactly those risks. Each one has a *minimal compliant version* that already satisfies its requirement's wording, and a *full version* we deepen into if time allows.

**Why it matters.** At a college hackathon, judges reward what they can *see working*. A rough feature that is 100% real beats a smooth one that is half mocked. So the golden path (J1 below) touches only real features. The few unavoidable substitutes are synthetic borrower data, payment test mode, the WhatsApp test number, an SMS sent from a team SIM, and a labelled demo clock. Each one is named on screen and in the pitch.

**What it means for our build.** One shared case record in PostgreSQL is the single source of truth ([[#7a. Requirements coverage (Prescribed mode)|R21]]). Everything else is a client of it:
- the web dashboards;
- the agent app with its offline outbox;
- the AI service;
- the channel adapters;
- the Razorpay webhook.

The Compliance Guard is not a screen. It is a **gate every outbound action passes through**: nudge, call log, visit check-in and allocation. That makes D1 impossible to bypass, and easy to explain under questioning.

### 7a. Requirements coverage (Prescribed mode)

| R-id | Requirement | Type | How we meet it: minimal compliant → full | Real/mocked in demo | Status |
|---|---|---|---|---|---|
| **R1** | Case intake, one case per account | must | CSV/JSON import → upsert on `UNIQUE(lender_id, loan_account_no)`; DPD computed from the oldest unpaid due date. Re-importing the same file creates 0 new cases (shown live) | Real (synthetic data) | Planned |
| **R2** | Dynamic score with reasons, ranked queue | must | v1 points scorecard (DPD, bounces, PTP history, contactability) with reason strings → v2 LightGBM trained on Home Credit [[G1 Money and Loans#Instalment\|instalment]] behaviour [[#^src-70\|70]] (L&T [[#^src-69\|69]] is a first-EMI default dataset and doesn't match collections), SHAP top-3 reasons in plain words (D8). Pin code, city and other location features are **excluded** from the model (proxy-discrimination risk). Score recomputed on every case event | Real (model trained on a proxy dataset; stated) | Planned |
| **R3** | High risk → field, low risk → digital | must | Configurable thresholds per portfolio; a manager can override, and the override is logged | Real | Planned |
| **R4** | Allocation by pin code + DPD / proximity, performance, risk; reassignment; workload balance | must | Hard filters (pin-code cluster, DPD bucket, IIBF-certified, capacity) → greedy rank → OR-Tools min-cost assignment with capacity (AS1). Bulk reassignment screen | Real | Planned |
| **R5** | Agent app: prioritised worklist, case history, call + visit log | must | React Native app; worklist ordered by score and distance; timeline of every event on the case | Real | Planned |
| **R6** | Visit stamped with time + GPS at check-in | must | `expo-location` fix + accuracy + timestamp at check-in; distance from the borrower's pin-code centroid flagged above a threshold (D9) | Real | Planned |
| **R7** | Offline cache + safe sync | must | SQLite cache + outbox with client UUIDs and idempotency keys → `/sync/push` (one transaction, deduplicated) and `/sync/pull` (since cursor). Visible sync state (D5). Syncs immediately when the app is open or the network returns; background sync runs no more often than every 15 min (Android/Expo floor [[#^src-82\|82]]). Case reassigned while the agent is offline: the server rejects later actions on it with "reassigned", the agent's local copy is marked read-only, and any captured notes are kept and routed to the new owner | Real (airplane-mode demo) | Planned |
| **R8** | SMS + WhatsApp + email nudges with payment link, frequency caps, quiet hours | must | Nudge orchestrator → channel adapters: Brevo email [[#^src-54\|54]], Android SMS gateway [[#^src-52\|52]] (sends only to an allow-list of team phones), WhatsApp Cloud API test number [[#^src-50\|50]] (template submitted in week 1). Caps counted **per borrower**, not per loan, and quiet hours enforced by the Compliance Guard. Per-channel kill switch | Real sends; WhatsApp to 5 test numbers; SMS not DLT-registered (stated) | Planned |
| **R9** | On-spot capture or payment link; instant receipt | must | Razorpay test-mode payment link (`reference_id` = instalment ID) [[#^src-45\|45]], shown as a [[G5 Paying Back#QR Code Payment\|QR]] on the agent's phone for on-the-spot payment. **Cash path:** a provisional receipt is issued immediately → nudges paused → the agent's deposit is confirmed by the lender's bank → the case moves to paid. Cash of ₹2 lakh or more is **blocked** (section 269ST; ⚠ the section number may differ under the Income-tax Act 2025). Final receipt sent by SMS/email on confirmation | Real (test mode) | Planned |
| **R10** | Paid only after gateway confirms; no double posting | must | Webhook-only state change: HMAC check → `processed_events` UNIQUE on event ID → [[G5 Paying Back#Ledger\|ledger]] post in one transaction → receipt → nudges auto-stopped (D2) [[#^src-46\|46]][[#^src-47\|47]]. A reconciliation poller fetches the payment-link status every few minutes, because Razorpay disables a webhook after 24 h of failed retries [[#^src-83\|83]]. Webhook health is checked before every demo | Real (test mode) | Planned |
| **R11** | PTP tracking; broken → next action or escalation; disputes and overdue PTPs routed | must | PTP state machine (Created → Kept / Partially kept / Broken) set by confirmed payments; scheduler flags broken PTPs → next-best action or L2 escalation; disputes go to a dispute-owner queue (AS5) | Real (demo clock to pass the due date) | Planned |
| **R12** | Role-restricted dashboards: collection rate, ageing, cost per recovery, agent performance, live field activity | must | React web app; metric definitions from [[Collections Metrics]]; cost per recovery = logged effort cost ÷ recovered (assumption: unit costs configurable); live map of today's check-ins | Real | Planned |
| **R13** | Leaderboard + progress, no fabricated rankings | must | Computed only from confirmed events; difficulty-adjusted recovery with a penalty for harsh actions and complaints (D4); every rank links to the events behind it | Real | Planned |
| **R14** | Learning loop: outcomes → scores and next-best actions; explainable; manager review | must | Nightly job compares predicted and actual outcomes → proposes new scorecard weights / retrained model → **manager approves before activation**; a 5% random hold-out is the lift-measurement design [[#^src-43\|43]]. Demo shows the **mechanism only**; no lift number is claimed from simulated data. Backtest the score on Home Credit's real instalment-payment history [[#^src-70\|70]] | Real mechanism; outcomes simulated (stated) | Planned |
| **R15** | Every action logged; contact-time + fair-practice rules enforced | must | Append-only, hash-chained audit log (tamper-evident; retention purges leave a tombstone with its hash, so the chain survives). **Compliance Guard (D1)**:<br>• blocks out-of-window contact;<br>• enforces 24 h notice before the first visit and shows a "visitable from" time;<br>• allocates only IIBF-certified agents, honouring the 1-year grace for existing agents;<br>• adds the grievance footer [[#^src-1\|1]].<br>**Enforced online, verified on sync:** the rule table ships to the phone and is checked locally, actions carry the GPS fix time (harder to fake than the phone clock), and the server re-checks everything on sync and flags late violations.<br>**Calls (para 100P):** agents call through an in-app `TelephonyProvider`. The number is never shown to the agent. In the demo, a mock bridge stores a consented recording with a 6-month retention timer. In production the slot takes the lender's 1600-series click-to-call provider [[#^src-11\|11]]. Ordinary Android apps cannot record calls themselves [[#^src-80\|80]]. In-person visits can be recorded with consent through the app microphone | Real | Planned |
| **R16** | Least privilege, encryption, masking, retention policy | must | FastAPI role-based access (JWT + role checks); PII columns encrypted (AES-GCM) with an HMAC blind index so `UNIQUE` lookups still work; masked by default (phone `98xxxxxx21`); agents call through the bridge, never the raw number; unmasking logged; retention jobs (6-month call records [[#^src-1\|1]], 1-year logs [[#^src-9\|9]]); TLS. AI service traffic stays inside India where possible; the cloud speech-to-text fallback is disclosed | Real | Planned |
| **R17** | Agent / L2 Manager / L1 Manager / Executive views | must | Four roles, ordered as in AS2; the hierarchy is configurable | Real | Planned |
| **R18** | Default classification, configurable | must | Rule config (for example "≥ 3 missed EMIs OR DPD > 90") editable by L1, versioned in the audit log | Real | Planned |
| **R19** | Sentiment by person, city, state | must | Every borrower note, call outcome and nudge reply is labelled −1 / 0 / +1 by the local LLM in a batch job (not alongside speech-to-text, to fit in VRAM) → aggregated per person, city and state → shown on a choropleth map with the reasons behind each label (AS3). The synthetic data generator is seeded from cited state stress figures (e.g. [[G2 Who Lends and Who Sets the Rules#Credit Bureau and Credit Score\|CRIF]] [[#^src-6\|6]]), so the map is not a self-portrait of random noise; it is labelled as a demo | Real pipeline; synthetic notes (stated) | Planned |
| **R20** | Borrower note typed or by voice; multilingual STT; timestamped | must | Typed or recorded on the phone (offline-capable; audio queued in the outbox) → IndicConformer (int8 encoder where possible, ⚠ community repack) on the AI service [[#^src-56\|56]] → transcript + language + timestamp saved to the case. We record ~50 real voice notes in Hindi, Marathi and English from friends and family, with consent, and report the measured word error rate | Real | Planned |
| **R21** | One shared case record, consistent status across sessions | must | One `case` row is the truth; status changes only through server commands; app and web subscribe to updates (polling or SSE) | Real | Planned |
| **R22** | Mobile-first, auditable, scalable branch → multi-region | must | Lender → portfolio → region → branch hierarchy in the data model from day 1; stateless FastAPI service; scale path in [[#9. Business and impact case\|§9]] | Real (model) + slide (scale) | Planned |
| **R23** | Working prototype + pilot-to-scale path | must | J1 live demo + rollout slide ([[#9. Business and impact case\|§9]]) | Real | Planned |
| **R24** | AI-driven approach | bonus | ML score v2 + SHAP, STT, LLM sentiment, learning loop | Real | Planned |

Every must-requirement is covered. Nothing is cut.

### 7b. Golden path (J1, about 5 minutes, first aha within 60 s)

| # | Actor → action | System response | Real / mocked |
|---|---|---|---|
| 1 | Executive opens the dashboard | 2,000 overdue accounts across 3 states; ageing by bucket, collection rate | Real; synthetic data (labelled) |
| 2 | Re-imports the same file | "0 new cases, 2,000 updated": no duplicates ([[#7a. Requirements coverage (Prescribed mode)\|R1]]) | Real |
| 3 | Opens the ranked queue → case #1 | Score 82, "SMA-1, 3 bounced EMIs, broken PTP on 12 Oct", routed to Field ([[#7a. Requirements coverage (Prescribed mode)\|R2]], [[#7a. Requirements coverage (Prescribed mode)\|R3]]) | Real |
| 4 | **Aha #1 (≤ 60 s):** a low-risk case goes to digital, and an SMS, email and WhatsApp arrive on a team phone shown to the judges, with a payment link. The presenter edits the contact-window rule live so it ends *now*, then sends again → **blocked: "Outside the permitted contact window (RBI para 100Y(4))"**. The rule edit itself appears in the audit log (D1) | Real (no fake clock) |
| 5 | The judge pays with test [[G5 Paying Back#UPI (Unified Payments Interface)\|UPI]] `success@razorpay` | Webhook → case **PAID** live on the manager screen, receipt SMS sent, remaining nudges cancelled ([[#7a. Requirements coverage (Prescribed mode)\|R9]], [[#7a. Requirements coverage (Prescribed mode)\|R10]]) | Real (test mode) |
| 6 | **Aha #2:** a high-risk case is allocated to the agent (pin code + DPD). The agent turns **airplane mode on**, checks in (GPS stamped), records a Hindi or Marathi voice note, logs a PTP | Saved locally; the outbox shows 3 pending ([[#7a. Requirements coverage (Prescribed mode)\|R5]], [[#7a. Requirements coverage (Prescribed mode)\|R6]], [[#7a. Requirements coverage (Prescribed mode)\|R7]], [[#7a. Requirements coverage (Prescribed mode)\|R20]]) | Real |
| 7 | Airplane mode off | Syncs in seconds; the manager view updates; the transcript appears ([[#7a. Requirements coverage (Prescribed mode)\|R7]], [[#7a. Requirements coverage (Prescribed mode)\|R21]]) | Real |
| 8 | A scoped `simulated_now` (shown on screen, logged next to real time) moves this one PTP past its due date | PTP → Broken → escalated to the L2 manager queue ([[#7a. Requirements coverage (Prescribed mode)\|R11]]) | Real logic; time simulation labelled |
| 9 | Manager downloads the case **evidence pack** | PDF and JSON: every contact with timestamp, window check, notice sent, recording consent, receipts, hash-chain verification (D1, [[#7a. Requirements coverage (Prescribed mode)\|R15]]) | Real |
| 10 | Close: state sentiment map, leaderboard, learning-loop proposal awaiting approval ([[#7a. Requirements coverage (Prescribed mode)\|R12]], [[#7a. Requirements coverage (Prescribed mode)\|R13]], [[#7a. Requirements coverage (Prescribed mode)\|R14]], [[#7a. Requirements coverage (Prescribed mode)\|R19]]) | | Real |

### 7c. Architecture

```mermaid
flowchart LR
  subgraph Phone[Agent app · React Native Expo]
    UI[Worklist / Case / Visit / Note] --> LDB[(SQLite cache + outbox)]
  end
  subgraph Web[Web · React + Vite]
    D[Dashboards L2 / L1 / Exec] 
  end
  LDB <-->|/sync/push · /sync/pull| API
  D <--> API
  subgraph Core[FastAPI core · Azure VM, India region]
    API[REST API + RBAC] --> CG{Compliance Guard}
    CG --> N[Nudge orchestrator]
    API --> AL[Allocation · OR-Tools]
    API --> PTP[PTP + escalation scheduler]
    API --> PAY[Payments + webhook]
    API --> AUD[(Hash-chained audit log)]
    API --> DB[(PostgreSQL + PostGIS: one case record)]
  end
  N --> E[Brevo email] & S[Android SMS gateway] & W[WhatsApp Cloud API test no.]
  PAY <-->|payment link / signed webhook| RZP[Razorpay test mode]
  API <-->|job queue| AI
  subgraph AI[AI worker · same codebase · CPU]
    SC[Score: scorecard + LightGBM/SHAP] 
    STT[IndicConformer STT]
    SEN[Sentiment: XLM-RoBERTa, batch]
  end
```

| Component | Responsibility | Tech | Why this over the obvious alternative | Who explains it (suggested, owner to confirm) |
|---|---|---|---|---|
| Agent app | Worklist, case, visit, notes, payments QR, offline outbox | React Native (Expo dev build), expo-sqlite, expo-location, expo-audio | The team knows TypeScript; a real installed app beats a PWA for GPS, mic and background sync. Kotlin is not in the team's skills | Mahipal |
| Core API | Cases, scoring client, allocation, PTP, payments, sync, RBAC | FastAPI + SQLAlchemy | The team knows it best; one language for API and AI; transactions + unique constraints = exactly-once | Nilanchal |
| Database | One case record, ledger, outbox dedupe, audit | PostgreSQL + PostGIS | Distance queries for allocation; PowerSync supports PostgreSQL as a fallback [[#^src-65\|65]] | Nilanchal |
| Compliance Guard | Pre-check every outbound action; evidence pack | FastAPI service + rule table | A gate, not a report: can't be bypassed; rules are data, so the window can be 09–18 for microfinance | Nilanchal |
| Allocation | Filter + optimise assignments | Google OR-Tools (Python) | Real workload balancing vs greedy; greedy kept as fallback | Jamil / Nilanchal |
| AI service | Score, STT, sentiment | Python worker, LightGBM, SHAP, IndicConformer, XLM-RoBERTa | ₹0, private, CPU only; cloud free tiers only as fallback | Jamil |
| Web dashboards | Role views, map, leaderboard | React + Vite + Recharts + Leaflet (OSM, attributed [[#^src-66\|66]]) | The team knows React | Mahipal / Nilanchal |
| Channels | Email, SMS, WhatsApp | Brevo, android-sms-gateway, Meta Cloud API | ₹0; each behind one `Channel` interface with a mock | Nilanchal |
| Payments | Links, webhooks, receipts | Razorpay test mode; Cashfree sandbox fallback | No KYC for test mode [[#^src-44\|44]] | Nilanchal |
| Hosting | Public HTTPS for webhooks | Azure for Students VM + Docker Compose + Caddy | Student credits, no card; India region | Jamil |

### 7d. AI 20/80 split

| Part | AI builds fast | Team must design and own |
|---|---|---|
| FastAPI CRUD, Pydantic models, SQLAlchemy entities, React screens, RN screens | ✅ scaffolding | Data model, state machines (case, PTP, payment) |
| Offline sync | Boilerplate for SQLite and fetch | Idempotency, conflict rules, cursor semantics |
| Webhook handler | HMAC helper | Exactly-once ledger, auto-stop logic |
| Compliance Guard | Rule table CRUD | Which RBI paragraph maps to which check; evidence-pack contents |
| Scoring | LightGBM / SHAP code | Features, label leakage, reason wording, manager-approval flow |
| Allocation | OR-Tools sample | Cost function, filters, fairness |
| STT / sentiment | Model loading code | Language routing, accuracy check on real voice samples, labelling rubric |
| Deck | Layout | The numbers, the story, the honesty slide |

### 7e. Build order (owner plan, everything working before Round 1)

Window: 10 Nov → deck due 30 Dec 2026 (aim for the 28th) → presentations 1–10 Jan 2027 [[#^src-73|73]].

| Week | Dates | Goal | Milestone (demoable) |
|---|---|---|---|
| 1 (~15%) | 10–16 Nov | **Riskiest first**: data model, seed generator, intake ([[#7a. Requirements coverage (Prescribed mode)\|R1]]), roles + masking ([[#7a. Requirements coverage (Prescribed mode)\|R16]], [[#7a. Requirements coverage (Prescribed mode)\|R17]]); Oracle A1 in an Indian home region (start the capacity-retry loop on day 1); a Razorpay test webhook end to end; WhatsApp template submitted; RN app shell on a real phone | "Pay a test link → row flips to PAID" |
| 2 (~15%) | 17–23 Nov | Scorecard v1 + queue ([[#7a. Requirements coverage (Prescribed mode)\|R2]]), [[G4 Collecting the Money#Channel Decision\|channel decision]] ([[#7a. Requirements coverage (Prescribed mode)\|R3]]), greedy allocation ([[#7a. Requirements coverage (Prescribed mode)\|R4]]), default rule ([[#7a. Requirements coverage (Prescribed mode)\|R18]]), online worklist ([[#7a. Requirements coverage (Prescribed mode)\|R5]]), email + SMS nudges ([[#7a. Requirements coverage (Prescribed mode)\|R8]] part); OR-Tools smoke test on ARM | Thin end-to-end J1 skeleton |
| 3 (~15%) | 24–30 Nov | Offline outbox + sync ([[#7a. Requirements coverage (Prescribed mode)\|R7]]), GPS check-in ([[#7a. Requirements coverage (Prescribed mode)\|R6]]), receipts + cash path ([[#7a. Requirements coverage (Prescribed mode)\|R9]]), PTP state machine ([[#7a. Requirements coverage (Prescribed mode)\|R11]]), leaderboard v1 ([[#7a. Requirements coverage (Prescribed mode)\|R13]]) | Airplane-mode demo works |
| 4 (~15%) | 1–7 Dec | Compliance Guard on server + device ([[#7a. Requirements coverage (Prescribed mode)\|R15]]/D1), telephony bridge mock, hash-chained audit, encryption ([[#7a. Requirements coverage (Prescribed mode)\|R16]]), WhatsApp ([[#7a. Requirements coverage (Prescribed mode)\|R8]]), voice note + STT ([[#7a. Requirements coverage (Prescribed mode)\|R20]]), dashboards v1 ([[#7a. Requirements coverage (Prescribed mode)\|R12]]), sentiment v1 ([[#7a. Requirements coverage (Prescribed mode)\|R19]]), learning-loop skeleton ([[#7a. Requirements coverage (Prescribed mode)\|R14]]) | **7 Dec gate: a minimal compliant version of every R-id works** |
| 5 (~15%) | 8–14 Dec | Depth only: ML v2 + SHAP ([[#7a. Requirements coverage (Prescribed mode)\|R2]]/[[#7a. Requirements coverage (Prescribed mode)\|R24]]), OR-Tools ([[#7a. Requirements coverage (Prescribed mode)\|R4]] full), hold-out mechanism ([[#7a. Requirements coverage (Prescribed mode)\|R14]]), dashboard polish, WER measurement on real voice notes | Every R-id at full depth or a documented minimal version |
| 6 (~10%) | 15–21 Dec | **Feature freeze 21 Dec.** Polish J1, error states, Hindi/Marathi UI strings for the agent app, cheap-phone test, 3–5 people outside the team try the agent app | Clean J1 run by someone who didn't build it |
| 7 (~15%) | 22–30 Dec | Deck on the official template with an embedded 90-second "aha" video, an RBI-paragraph → code slide, and a third-party resources and licences slide (T&C 03/06); backup demo video; rehearsals and Q&A drills | Submit by 28 Dec |

**Ownership (suggested, owner to confirm):** every critical path has two people who can explain it, to reduce the bus-factor risk (K6):
- **Payments and Compliance Guard:** Nilanchal leads, Mahipal is second.
- **Sync and agent app:** Mahipal leads, Nilanchal is second.
- **AI service and allocation:** Jamil leads, Nilanchal is second.

**Finals (23–24 Jan) depend on the organisers' answer to Q6 (owner decision S1):**
- **(a) Pre-built code is allowed:** the 36 hours go to new depth: full uplift, a second language for the agent UI, a lender-integration adapter, and hardening.
- **(b) Code must be written on site:** the Nov–Dec build becomes a rehearsed blueprint, rebuilt from clean scaffolds within the 36 hours, with the riskiest integrations already proven.

### 7f. Demo safety

| Live dependency | Failure mode | Fallback |
|---|---|---|
| Razorpay webhook | Tunnel or VM down; delayed event | Signed mock-gateway button (same code path, labelled); recorded clip |
| WhatsApp test number | Template not approved; recipient not verified | Mock inbox screen; show approved template screenshot |
| Android SMS gateway | SIM, battery or network | Email + logged mock SMS |
| AI worker on CPU | Slow transcription or sentiment on CPU | Sentiment runs as a nightly batch; STT runs in the background; cached scores in PostgreSQL; Sarvam/Groq for STT (disclosed, data leaves India) |
| Venue Wi-Fi | Down | Phone hotspot; the offline demo is the point anyway |
| GPS indoors | No fix | Last-known fix with accuracy shown; flagged, not faked |

### 7g. Cut list (depth only, no must is cut)

Ranked safest-to-reduce first, decided now, so any cut under pressure follows the plan:
1. Full uplift modelling → keep only the 5% hold-out ([[#7a. Requirements coverage (Prescribed mode)|R14]] still met)
2. OR-Tools optimiser → greedy filter-and-rank ([[#7a. Requirements coverage (Prescribed mode)|R4]] wording still met)
3. MuRIL fine-tune → direct LLM labels ([[#7a. Requirements coverage (Prescribed mode)|R19]] still met)
4. IndicConformer on CPU → faster-whisper on CPU / Sarvam credits / Groq Whisper ([[#7a. Requirements coverage (Prescribed mode)|R20]] still met; data leaves the device, which must be disclosed)
5. Azure hosting → local `docker compose` + zrok ([[#7a. Requirements coverage (Prescribed mode)|R22]] story moves to a slide)
6. LightGBM v2 → scorecard v1 only ([[#7a. Requirements coverage (Prescribed mode)|R2]] met; [[#7a. Requirements coverage (Prescribed mode)|R24]] bonus weakened)

If any **must** slips past 14 Dec, the owner decides which minimal version ships (rule 0). The AI does not decide this.

---

## 8. Stress test

> Run by a separate red-team agent that did not build the plan (framework rule). Full table with 21 findings, evidence, fixes and fix cost: [[04 Stress Test]].

**What we found.** The idea, the two differentiators and the stack all survived. The plan as first drafted had two near-fatal holes, both in our *own* headline differentiator.

- **First, the Compliance Guard promised call recording but nothing recorded calls.** RBI para 100P requires call recordings [[#^src-1|1]]. Ordinary Android apps can't record calls: Google banned Accessibility-API call recording from Play in May 2022 [[#^src-80|80]], so an agent dialling from their own phone leaves no audio. An evidence pack showing "consent given" for a recording that doesn't exist is exactly what a domain judge would catch, and one caught claim makes judges doubt everything else.
- **Second, the Guard was a server gate, but D5 makes the agent work offline.** An agent offline at 21:00 would never meet the gate.
- **Smaller issues:**
  - the demo clock would write fake times into a tamper-evident log;
  - cash payments had no path to "paid", so nudges would keep hitting someone who had already paid;
  - two AI models can't share a 4 GB GPU;
  - the L&T dataset predicts first-EMI default at origination, not repayment once overdue;
  - simulated outcomes can't honestly produce a "lift" number.

**Why it matters.** Each of these would have been found live by a technical or domain judge. All but four were cheap to fix inside the owner's choices, and they are now in [[#7. MVP plan|§7]]. The remaining four change scope or a claim, so the owner decides them (rule 0).

**What it means for our build.** The pitch line for D1 becomes **"enforced online, verified on sync"**. Calls go through a telephony slot: a mock bridge in the demo, the lender's 1600-series provider in production. We claim **mechanisms, not results**, for anything that runs on synthetic data.

### Findings and what we did

| # | Weakness | Severity | Fix | Status |
|---|---|---|---|---|
| K1 | Calls logged but never recorded (para 100P); masked numbers vs agents who must call | High | `TelephonyProvider` bridge: number never shown; mock recording in the demo, 1600-series provider in production; consented in-person recording | **Applied in [[#7. MVP plan\|§7]] [[#7a. Requirements coverage (Prescribed mode)\|R15]]/[[#7a. Requirements coverage (Prescribed mode)\|R16]]; owner to confirm (S2)** |
| K2 | Compliance Guard bypassable offline; phone clock can be changed | High | Rules on the device + GPS-time stamps + re-check on sync | Applied ([[#7. MVP plan\|§7]] [[#7a. Requirements coverage (Prescribed mode)\|R15]]) |
| K3 | No finals plan; pre-built-code rule unknown | High | Ask organisers Q6 now; plans (a) and (b) in [[#7e. Build order (owner plan, everything working before Round 1)\|§7e]] | **Owner decision (S1)** |
| K4 | 23 musts back-loaded into week 5 | High | 7 Dec gate: minimal version of every R-id; depth after | Applied ([[#7e. Build order (owner plan, everything working before Round 1)\|§7e]]); **owner to confirm the re-baseline (S3)** |
| K5 | Learning loop and sentiment on simulated data look like evidence | Med | Claim mechanism only; backtest on Home Credit; 50 real voice notes for WER | Applied ([[#7. MVP plan\|§7]] [[#7a. Requirements coverage (Prescribed mode)\|R14]], [[#7a. Requirements coverage (Prescribed mode)\|R19]], [[#7a. Requirements coverage (Prescribed mode)\|R20]]); **owner to confirm the claim policy (S4)** |
| K6 | Bus factor: one person owns most critical paths | High | A second person for every critical path | Applied ([[#7e. Build order (owner plan, everything working before Round 1)\|§7e]], suggested) |
| K7 | Demo clock writes fake times into the hash chain | Med | Live rule edit for the 19:05 block; scoped, logged `simulated_now` for PTPs | Applied ([[#7b. Golden path (J1, about 5 minutes, first aha within 60 s)\|§7b]]) |
| K8 | Cash has no path to "paid"; nudges continue after a cash payment | Med | Provisional → nudges paused → deposit confirmed → paid; ≥ ₹2 lakh blocked | Applied ([[#7. MVP plan\|§7]] [[#7a. Requirements coverage (Prescribed mode)\|R9]]) |
| K9 | L&T is the wrong label for collections | Med | Train on Home Credit instalment history | Applied ([[#7. MVP plan\|§7]] [[#7a. Requirements coverage (Prescribed mode)\|R2]]) |
| K10 | Data-in-India vs laptop over a tunnel; Oracle capacity in Indian regions | Med | Indian home region from day 1; disclose the cloud STT fallback | Applied ([[#7. MVP plan\|§7]] [[#7a. Requirements coverage (Prescribed mode)\|R16]], [[#7e. Build order (owner plan, everything working before Round 1)\|§7e]]) |
| K11 | Gemma + IndicConformer don't fit in 4 GB VRAM together | Med | Sentiment as a batch job; int8 encoder | Applied ([[#7. MVP plan\|§7]] [[#7a. Requirements coverage (Prescribed mode)\|R19]], [[#7a. Requirements coverage (Prescribed mode)\|R20]]) |
| K12 | Expo background sync has a 15-min floor; reassignment while offline is undefined | Med | Honest sync wording; a reassignment rule | Applied ([[#7. MVP plan\|§7]] [[#7a. Requirements coverage (Prescribed mode)\|R7]]) [[#^src-82\|82]] |
| K13 | Razorpay disables webhooks after 24 h of failures | Med | Reconciliation poller + pre-demo check | Applied ([[#7. MVP plan\|§7]] [[#7a. Requirements coverage (Prescribed mode)\|R10]]) [[#^src-83\|83]] |
| K14 | Caps counted per loan, not per borrower | Med | Count per borrower | Applied ([[#7. MVP plan\|§7]] [[#7a. Requirements coverage (Prescribed mode)\|R8]]) |
| K15 | No outside user has tested it; no Hindi/Marathi UI | Med | 3–5 outside testers; translated UI strings | Applied ([[#7e. Build order (owner plan, everything working before Round 1)\|§7e]] week 6) |
| K16 | Round 1 is a PPT; the demo may not be seen | Med | Embedded 90 s video; an RBI-paragraph → code slide | Applied ([[#7e. Build order (owner plan, everything working before Round 1)\|§7e]] week 7) |
| K17 | Retention purge breaks the hash chain; random-IV encryption breaks UNIQUE | Low | Tombstone hashes; HMAC blind index | Applied ([[#7. MVP plan\|§7]] [[#7a. Requirements coverage (Prescribed mode)\|R15]], [[#7a. Requirements coverage (Prescribed mode)\|R16]]) |
| K18 | IIBF grace period; same-day visits blocked with no explanation | Low | Honour the grace period; show "visitable from" | Applied ([[#7. MVP plan\|§7]] [[#7a. Requirements coverage (Prescribed mode)\|R15]]) |
| K19 | OR-Tools on ARM is unproven | Low | Smoke test in week 2; greedy fallback | Applied ([[#7e. Build order (owner plan, everything working before Round 1)\|§7e]]) |
| K20 | Location features as a proxy for caste or community; state map may stigmatise regions | Med (ethics) | Exclude location from the model; label the map as a demo | Applied ([[#7. MVP plan\|§7]] [[#7a. Requirements coverage (Prescribed mode)\|R2]], [[#7a. Requirements coverage (Prescribed mode)\|R19]]) |
| K21 | T&C 03/06 third-party resources (Kaggle licences ⚠, Gemma terms, OSM, gated model) | Low | A licences slide; check the Home Credit competition rules | Applied ([[#7e. Build order (owner plan, everything working before Round 1)\|§7e]]) |

**Survives?** 🟡 **Yes, with the fixes listed.** Nothing structural forces a change of idea. The four owner decisions are S1–S4 below.

**Top 3 judge questions this exposed:**
1. "Play me the para 100P recording for this case."
2. "What did you build during the 36 hours?"
3. "Where do your lift and sentiment numbers come from, if the data is synthetic?" (All three are carried into [[#10. Judge prep|§10]].)

---

## 9. Business and impact case

**What we found.** The rubric gives "potential impact" one of six unweighted criteria [[#^src-73|73]]. The problem statement also explicitly asks for "a credible path from a small pilot to large-scale rollout" ([[#7a. Requirements coverage (Prescribed mode)|R23]]). So, following the framework, we do a light business case: the business-model snapshot, a bottom-up first-year number with every rate labelled as an assumption, a cost check, and, most importantly, the pilot-to-scale path. India has roughly 9,000 registered NBFCs, of which 656 are in the RBI's middle layer and 15 in the upper layer (approximate; 2025) [[#^src-74|74]][[#^src-75|75]]. **Every one of them**, and every bank, must comply with the recovery directions from 1 Jan 2027 [[#^src-1|1]][[#^src-2|2]]. Collections software is already a market: one analyst puts India's debt-collection software market at USD 190.9 million in 2025 [[#^src-76|76]] (⚠ single paid-analyst source; cross-check only). The incumbents sell to large lenders. Smaller NBFCs and [[G2 Who Lends and Who Sets the Rules#Other Lender Types|co-operative banks]] are the part of the market where spreadsheets still dominate (assumption: inferred from the problem statement's own description and the enterprise positioning of the vendors in [[#4. Landscape and prior art|§4]]; no survey found).

**Why it matters.** Judges have heard "billion-dollar market" all day. What earns trust is a small, specific number that adds up, and an honest statement of who pays and why *now*. Our "why now" is unusually strong: a regulation with a date on it [[#^src-1|1]].

**What it means for our build.** Pitch RecoverIQ as **"RBI-2027-ready collections for small and mid-size lenders, live in one branch in a week"**. Lead with the compliance deadline, and show the rollout as configuration, not a rebuild. The data model already carries lender → portfolio → region → branch ([[#7a. Requirements coverage (Prescribed mode)|R22]]).

### Business-model snapshot

| Block | One line | Test |
|---|---|---|
| Customer segment | Middle- and base-layer NBFCs and co-operative banks with field collections, starting with Maharashtra lenders near the team | Nameable: RBI publishes the NBFC registry; 656 are middle-layer [[#^src-74\|74]] |
| Value proposition | Before: Excel allocation, blind field work, unprovable conduct. After: one scored queue, field app that works offline, gateway-true payments, an RBI evidence pack per case | An outcome, not a feature list |
| Channel | Pilot with one branch (an introduction through a college or alumni network: assumption) → case study → NBFC industry events | Not just "social media" |
| Revenue stream | [[G8 Business and Market Words#SaaS and Per-Seat Pricing\|Per active agent per month]] (SaaS); assumption: ₹500–1,000 per agent per month, below the cost of one extra recovered EMI per agent | Owner to validate with a pilot conversation |
| Cost drivers | Hosting (one VM per small lender), SMS/WhatsApp message fees (passed through at cost), support and onboarding | AI runs on self-hosted open models, so there is no per-call API bill |

### SOM first (year 1, bottom-up)

| Line | Value | Basis |
|---|---|---|
| Lenders reachable in year 1 | 5 small NBFCs / co-op banks | assumption: one founder-led sale every ~2 months after a pilot |
| Field agents per lender | 50 | assumption: a small lender with a few branches |
| Price | ₹750 per agent per month | assumption: midpoint of the range above |
| **[[G8 Business and Market Words#TAM, SAM and SOM\|SOM]]** | 5 × 50 × ₹750 × 12 = **₹22.5 lakh / year** | arithmetic on the labelled assumptions |
| SAM (pointer) | Middle-layer NBFCs: 656 [[#^src-74\|74]] | sourced count; how many run field collections is unknown |
| TAM (cross-check only) | USD 190.9 M debt-collection software, India, 2025 [[#^src-76\|76]] | ⚠ single source |

### Unit economics and ROI

- **[[G8 Business and Market Words#Unit Economics|Cost to serve]] one small lender**, assumption: one 2-vCPU VM-class server plus storage, plus pass-through messaging. AI inference runs on our own open models, so cost doesn't grow per call. DLT SMS costs a fraction of a rupee per message from bulk vendors: ₹0.11–0.25 at one vendor [[#^src-79|79]] (⚠ vendor claim, not verified for DLT-registered loan templates). It is billed at cost.
- **[[G8 Business and Market Words#ROI (Return on Investment)|ROI]] sentence:** "For every ₹750 a lender spends on one agent's RecoverIQ seat in a month, one extra cured EMI (assumption: a typical small-ticket EMI of a few thousand rupees) pays it back several times over. And a single avoided RBI penalty for recovery conduct (the RBI fined Bajaj Finance ₹2.5 crore in 2021 over recovery-agent harassment [[#^src-81|81]], and barred Mahindra Finance from using third-party recovery agents in 2022 [[#^src-16|16]]) dwarfs a year of seats." The ROI's numbers are labelled assumptions until a pilot measures cure-rate change.

### Pilot-to-scale path (R22, R23)

| Phase | Scope | What changes technically | Exit criterion |
|---|---|---|---|
| 0 · Pilot | 1 branch, 1 portfolio, ~10 agents, 4 weeks | Nothing: one Docker Compose stack in an Indian region | PTP kept rate and cure rate measured against the 5% hold-out |
| 1 · Lender | All branches of one lender | Region/branch hierarchy already in the data model; managed PostgreSQL; DLT templates registered; WhatsApp from the lender's own business account | Evidence pack passes the lender's internal audit |
| 2 · Multi-portfolio | Personal, two-wheeler, microfinance | Contact-window and cap rules per product (e.g. microfinance 09:00–18:00 [[#^src-17\|17]]) are just rule rows | No code change for a new product |
| 3 · Multi-lender | SaaS, one tenant per lender | Tenant isolation by `lender_id`; horizontally scaled stateless FastAPI service; AI worker on its own node | Per-tenant data residency and retention honoured |

---

## 10. Judge prep

**What we found.** Quasar publishes six criteria with **no weights** [[#^src-73|73]], so we assume equal weights (Judge Lens rule 2; this is a fallback, not a published rubric). Round 1 is judged on the idea deck presented to a review panel [[#^src-73|73]], so the *deck* carries the demo through an embedded video. The finals add "live demos, judging" [[#^src-73|73]]. The panel's make-up isn't published. We prepare for the default archetypes (Technical, Business, Domain), plus Design and Wildcard. There is no Sponsor judge, because there are no sponsors.

**Why it matters.** The halo effect means the first concrete claim anchors everything after it. Our strongest *verified* fact is a date: the RBI's uniform recovery-conduct rules start on **1 January 2027** [[#^src-1|1]][[#^src-3|3]], three weeks before the finals. Our weakest point is that every number we show runs on synthetic data and no real lender has used the product. A judge who finds that on their own will discount the whole demo. If we say it first, it reads as rigour.

**What it means for our build.** Open with the date and one RBI paragraph. Name the weakest point in the second minute. Every team member should be able to answer every question below from memory.

### Rubric mapping (equal weights, fallback)

| Criterion | Where we score | Proof on screen |
|---|---|---|
| Innovation | D1 Compliance Guard + evidence pack; D5 field-proof app | The 19:05 block; the airplane-mode sync |
| Problem understanding | RBI 2026 paragraph-level mapping; review-mined field pains | The RBI-paragraph → code slide |
| Technical feasibility | ₹0 stack, every live dependency with a fallback | The architecture slide |
| Implementation | All 23 musts working; J1 fully real | The coverage table slide + video |
| Potential impact | Compliance deadline for every lender; pilot-to-scale path | The [[#9. Business and impact case\|§9]] rollout table |
| Presentation | 5-minute golden path, two "aha" moments, honesty slide | Rehearsed J1 |

### Q&A by archetype (draft answers use only facts from this report)

| Archetype | Question | Draft answer | Likely follow-up |
|---|---|---|---|
| Technical | "Walk me through what happens when the borrower pays." | "The gateway sends a signed webhook. We check the HMAC, insert the event ID into a table with a UNIQUE key, and post the ledger in the same transaction. Only then does the case become PAID. A repeated webhook hits the unique key and does nothing. A poller reconciles in case webhooks fail." [[#^src-46\|46]][[#^src-47\|47]][[#^src-83\|83]] | "And if the agent says the borrower paid cash?" → provisional receipt, nudges paused, PAID only after the deposit is confirmed |
| Technical | "Your agent was offline at 21:00. How did the Guard stop that visit?" | "The rule table lives on the phone too, so the app blocks it locally. Every action is stamped with the GPS fix time, not just the phone clock. When the phone syncs, the server re-checks everything and flags any violation it finds late. Enforced online, verified on sync." | "Can't GPS time be spoofed?" → it's harder than the phone clock; anything flagged goes to a manager, it isn't silently accepted |
| Business | "Who is your first paying customer?" | "A small NBFC or co-operative bank with field collections and no enterprise platform, starting with one branch. Pricing per agent seat, assumption ₹750 a month. We have no customer yet; the next 30 days are about getting one pilot conversation." | "Why wouldn't they just buy Credgenics?" → enterprise breadth vs a light, compliance-first tool for small lenders that runs in one branch in a week |
| Business | "Why now?" | "RBI/2026-27/230 and its bank equivalent take effect on 1 January 2027 [[#^src-1\|1]][[#^src-2\|2]]. Every lender must prove contact hours, record calls, give notice before visits and use certified agents. Most small lenders run collections on spreadsheets that can't prove any of that." | "What's your moat?" → honestly, speed to compliance and the field app; the rules are public |
| Domain | "Which regulation governs this, and what do outsiders get wrong?" | "The RBI recovery directions of August 2026, the Fair Practices Code, Digital Lending 2025 (payments straight into the lender's account [[#^src-8\|8]]), the DPDP Rules [[#^src-9\|9]] and TRAI DLT for SMS [[#^src-12\|12]]. Outsiders think a payment link alone is enough. It must settle into the lender's own account, and 'paid' must come from the gateway." | "What's the difference between SMA-2 and NPA?" → 61–90 DPD vs over 90 DPD with [[G3 When Payments Stop#Provisioning\|provisioning]] [[#^src-5\|5]] |
| Domain | "Play me the para 100P recording for this case." | "In the demo, calls go through our telephony bridge, which stores the consented recording with a 6-month retention timer. Ordinary Android apps can't record calls [[#^src-80\|80]], so in production that slot takes the lender's 1600-series click-to-call provider [[#^src-11\|11]]. The agent never sees the borrower's number." | "So the recording in the demo is mocked?" → yes, the bridge is mocked and we say so; the retention, consent and evidence logic around it is real |
| Design | "Could a field agent with an ₹8k phone and weak signal actually use this?" | "That's the D5 design target: local-first storage, a visible outbox, a device-bound session instead of OTP loops, and a Hindi/Marathi UI. 3–5 people outside the team tested it in week 6." (Fill in their real feedback) | "What confused your testers?" → team input needed after week 6 |
| Design | "Why would a manager trust the score?" | "Every score shows its top three reasons in plain words. Model changes need a manager's approval before they go live, and location features are excluded from the model." | "Show me a wrong score" → have one example ready |
| Wildcard | "What did you build during the 36 hours?" | Depends on the organisers' answer to Q6: plan (a), new depth on a disclosed prototype, or plan (b), a rehearsed rebuild. **Owner decision S1.** | "Is this pre-built?" → answer honestly, using the organisers' written answer |
| Wildcard | "Where do your lift and sentiment numbers come from?" | "They don't come from real borrowers, so we don't claim any. The data is synthetic and labelled. We show the mechanism: a random 5% hold-out and manager-approved retraining. The model was backtested on Home Credit's real instalment history, and we measured speech-to-text accuracy on 50 real voice notes." | "Then how do you know it works?" → a pilot with the hold-out is the first thing we'd run |

### Weakest point, named first
> "Everything you'll see runs on synthetic borrowers and payment test mode. No real lender has used it yet. WhatsApp's policy bars debt collection, so our WhatsApp channel is a switchable, opt-in reminder. What *is* real: every rule, every state change and every sync you'll see."

### What we didn't build, and the next 30 days
- **Not built:** DLT-registered SMS, production WhatsApp, a real telephony recording provider, integration with a lender's loan system, a real pilot.
- **Next 30 days:** one pilot conversation with a small lender; DLT template registration through the lender; replace the mock telephony bridge with a 1600-series provider sandbox; run the hold-out on real outcomes.

### Lead number / fact
**"From 1 January 2027, every lender in India must prove that each recovery call was made between 08:00 and 19:00, and was recorded and kept for six months [[#^src-1|1]]. RecoverIQ makes that proof one click."**

---

## 11. Go/No-Go and open questions

**What we found.** The six-point gate from [[Idea Scoring]]:

| # | Gate | Status |
|---|---|---|
| 1 | Clarity: one sentence everyone says the same way | ✅ "One case, one trail: an RBI-2027-compliant collections platform whose field app works offline." |
| 2 | AI split known | ✅ [[#7d. AI 20/80 split\|§7d]] |
| 3 | Positioning: 2–3 named alternatives with an edge over each | ✅ [[#4. Landscape and prior art\|§4]]: spreadsheets, Credgenics, Mobicule |
| 4 | Resources reachable, with backups | ✅ [[#5. Data and APIs\|§5]], [[#7f. Demo safety\|§7f]] (all ₹0; every channel has a fallback) |
| 5 | Judge readiness: hardest questions and weakest point known | ✅ [[#8. Stress test\|§8]], [[#10. Judge prep\|§10]] |
| 6 | Locked requirements covered | ✅ [[#7a. Requirements coverage (Prescribed mode)\|§7a]]: [[#7a. Requirements coverage (Prescribed mode)\|R1]]–[[#7a. Requirements coverage (Prescribed mode)\|R23]] musts and [[#7a. Requirements coverage (Prescribed mode)\|R24]] bonus, nothing cut |

**Verdict: 🟡 Go with named risks.** The single biggest reason it isn't green: **the organisers haven't said whether a prototype built before the event is allowed at the finals (Q6)**, and the owner's plan depends on the answer. Close behind are the scope-to-time ratio (23 musts by the 7 Dec gate) and the WhatsApp policy conflict, now disclosed rather than hidden.

**Owner decisions needed (from the stress test, rule 0):**
- **S1:** send Q6 to the organisers now, then choose finals plan (a) or (b) ([[#7e. Build order (owner plan, everything working before Round 1)|§7e]]).
- **S2:** confirm the `TelephonyProvider` bridge as how call recording (para 100P) and masked calling are met. It adds one component and makes the D1 claim honest ([[#7. MVP plan|§7]] [[#7a. Requirements coverage (Prescribed mode)|R15]]).
- **S3:** confirm the re-baselined schedule: a minimal version of every R-id by 7 Dec, depth afterwards ([[#7e. Build order (owner plan, everything working before Round 1)|§7e]]).
- **S4:** confirm the claim policy: show mechanisms, not lift or sentiment *results*, from synthetic data ([[#7. MVP plan|§7]] [[#7a. Requirements coverage (Prescribed mode)|R14]], [[#7a. Requirements coverage (Prescribed mode)|R19]]).

**Open assumptions:** AS1–AS6 ([[Brief#Working assumptions (delegated by owner)|Brief]]); the per-agent price range; a pilot reachable through a college or alumni network; Kaggle/Home Credit licence terms ⚠; the IndicConformer int8 repack ⚠.

**Open questions for organisers** (add to the [[Brief#Flags|Brief's list]]):
1. Can a prototype built before the event be shown and extended at the finals? (**Q6, most urgent**)
2. Where is the official PPT template?
3. Are prize amounts per track or per winner?
4. Are sandbox or test-mode integrations acceptable?
5. Which manager level is senior, L1 or L2?
6. Is the finals deliverable a repo, a video or a live demo only?

---

## Sources
All accessed 2026-11-09. Full notes: [[01 Domain and Regulation]], [[02 Landscape and Prior Art]], [[03 Data and APIs]].

1. RBI, (NBFC – Responsible Business Conduct) Third Amendment Directions 2026, RBI/2026-27/230, 6 Aug 2026: https://www.rbi.org.in/scripts/NotificationUser.aspx?Id=13672 ^src-1
2. RBI, Commercial Banks amendment directions on recovery, RBI/2026-27/223: https://www.rbi.org.in/scripts/NotificationUser.aspx?Id=13665 ^src-2
3. RBI press release on the recovery directions: https://www.rbi.org.in/scripts/BS_PressReleaseDisplay.aspx?prid=63305 ^src-3
4. Business Standard, "RBI extends recovery norms deadline, eases certification timeline" (Aug 2026): https://www.business-standard.com/finance/news/rbi-extends-recovery-norms-deadline-eases-certification-timeline-126080602037_1.html ^src-4
5. RBI Financial Stability Report, June 2026: https://rbi.org.in/scripts/PublicationReportDetails.aspx?ID=1325 ^src-5
6. CRIF High Mark, MicroLend March 2025: https://www.crifhighmark.com/media/4936/microlend-report-mar-2025.pdf ^src-6
7. WhatsApp Business Messaging Policy: https://business.whatsapp.com/policy ^src-7
8. RBI Digital Lending Directions 2025: https://www.rbi.org.in/scripts/NotificationUser.aspx?Id=12848 ^src-8
9. MeitY, DPDP Rules 2025: https://www.meity.gov.in/static/uploads/2025/11/53450e6e5dc0bfa85ebd78686cadad39.pdf ^src-9
10. MeitY, DPDP Act 2023: https://www.meity.gov.in/static/uploads/2024/06/2bf1f0e9f04e6fb4f8fef35e82c42aa5.pdf ^src-10
11. TRAI Press Release 135 of 2025 (1600-series numbers): https://trai.gov.in/sites/default/files/2025-11/PR_No.135of2025.pdf ^src-11
12. TRAI Directions, 18 Nov 2025: https://trai.gov.in/sites/default/files/2025-11/Directions_18112025_0.PDF ^src-12
13. RBI Ombudsman Annual Report 2024-25: https://rbi.org.in/Scripts/PublicationsView.aspx?id=23441 ^src-13
14. Karnataka Act 15 of 2025 (coercive recovery): https://www.casemine.com/act/in/68dbbd81d6f397433e2ca00f ^src-14
15. Vinod Kothari, Tamil Nadu coercive-recovery law (Jun 2025): https://vinodkothari.com/2025/06/new-tamil-nadu-law-on-coercive-recovery-alarm-bells-for-nbfcs/ ^src-15
16. Tribune, RBI bars Mahindra Finance from third-party recovery: https://www.tribuneindia.com/news/business/rbi-bars-mahindra-financial-services-from-loan-recovery-through-third-party-agents-434314 ^src-16
17. RBI (NBFC – Responsible Business Conduct) Directions 2025: https://rbi.org.in/Scripts/BS_ViewMasDirections.aspx?id=12942 ^src-17
18. Deccan Chronicle citing ICRA, collection efficiency: https://deccanchronicle.com/nation/collection-efficiency-in-unsecured-asset-classes-under-pressure-says-icra-1866748 ^src-18
19. Business Today, "Loan recovery agents or bullies" (2023): https://www.businesstoday.in/interactive/longread/loan-recovery-agents-or-bullies-inside-the-dark-underbelly-of-indian-banking-262-01-06-2023 ^src-19
20. Credgenics, digital debt collections: https://credgenics.com/digital-debt-collections ^src-20
21. Credgenics, FY2024-25 revenue: https://credgenics.com/credgenics-clocks-40-growth-with-inr-220-cr-revenue-in-fy2024-25 ^src-21
22. Google Play, CG Collect: https://play.google.com/store/apps/details?id=com.credgenics.fos ^src-22
23. Mobicule, field collections: https://mobicule.com/solutions/field-collections/ ^src-23
24. Google Play, mCollect (KMBL): https://play.google.com/store/apps/details?id=com.mobicule.mcollect.kmbl ^src-24
25. Google Play, mCollect (KMPL): https://play.google.com/store/apps/details?id=com.mobicule.mcollect.kmpl ^src-25
26. Google Play, IDFC SmartCollect: https://play.google.com/store/apps/details?id=com.idfcfirstbank.smartcollect ^src-26
27. Google Play, Canara loan recovery: https://play.google.com/store/apps/details?id=com.canara.loanrecovery ^src-27
28. Inc42, DPDzero: https://inc42.com/startups/can-dpdzeros-ai-bet-end-the-fear-around-debt-recovery-collections/ ^src-28
29. Tribune, Vymo CollectIQ launch: https://www.tribuneindia.com/news/business/vymo-launches-collectiq-to-transform-debt-collections-for-financial-institutions ^src-29
30. Tribune, Spocto X and public-sector banks: https://www.tribuneindia.com/news/business/public-sector-banks-embrace-ai-driven-debt-collection-with-spocto-x-boosting-recoveries-by-60-percent ^src-30
31. Exotel, Piramal Finance case study: https://exotel.com/case-study/piramal-finance/ ^src-31
32. Gnani.ai, debt collections voice AI: https://gnani.ai/debt-collections-voice-ai ^src-32
33. Nucleus Software, FinnOne Neo Collections: https://www.nucleussoftware.com/resources/brochures/finnone-neo-collections-maximizing-loan-recoveries-while-reducing-costs/ ^src-33
34. YourStory, Perfios acquires Credit Nirvana (Mar 2025): https://yourstory.com/2025/03/perfios-acquires-credit-nirvana-to-strengthen-ai-driven-debt-management ^src-34
35. GitHub, Smart-Loan-Recovery-System: https://github.com/DavieObi/Smart-Loan-Recovery-System ^src-35
36. GitHub, intellidebt: https://github.com/wannabes48/intellidebt ^src-36
37. GitHub, Lejit NPA prototype: https://github.com/Lejit-AI/lejit-npa-prototype ^src-37
38. GitHub, Vaani: https://github.com/vasu-devs/Vaani ^src-38
39. GitHub, AK-Finserv (Vasool Drive): https://github.com/Madhuarvind/AK-Finserv ^src-39
40. Sancarlos et al. 2023, arXiv 2311.06292: https://arxiv.org/abs/2311.06292 ^src-40
41. Yang et al. 2023, SSRN 4488673: https://papers.ssrn.com/abstract=4488673 ^src-41
42. Cao & Zhu 2022, PLoS One: https://pmc.ncbi.nlm.nih.gov/articles/PMC8794143 ^src-42
43. Tala, uplift modelling for late borrowers (2021): https://tala.co/blog/2021/01/14/helping-late-borrowers-repay-with-uplift-modeling/ ^src-43
44. Razorpay, quickstart (test mode without KYC): https://razorpay.com/docs/payments/quickstart/ ^src-44
45. Razorpay, create payment link: https://razorpay.com/docs/api/payments/payment-links/create-standard/ ^src-45
46. Razorpay, payment link webhooks: https://razorpay.com/docs/webhooks/payment-links/ ^src-46
47. Razorpay, validate and test webhooks: https://razorpay.com/docs/webhooks/validate-test/ ^src-47
48. Razorpay, test UPI details: https://razorpay.com/docs/payments/payments/test-upi-details/ ^src-48
49. Cashfree, sandbox environment: https://www.cashfree.com/docs/payments/online/resources/sandbox-environment ^src-49
50. Meta, WhatsApp Cloud API get started: https://developers.facebook.com/docs/whatsapp/cloud-api/get-started/ ^src-50
51. Meta, WhatsApp pricing: https://developers.facebook.com/docs/whatsapp/pricing/ ^src-51
52. GitHub, capcom6 android-sms-gateway: https://github.com/capcom6/android-sms-gateway ^src-52
53. Twilio, India SMS guidelines: https://www.twilio.com/en-us/guidelines/in/sms ^src-53
54. Brevo, free plan limits: https://help.brevo.com/hc/en-us/articles/208580669-FAQs-What-are-the-limits-of-the-Free-plan ^src-54
55. Resend, pricing: https://resend.com/pricing ^src-55
56. Hugging Face, IndicConformer 600M multilingual: https://huggingface.co/ai4bharat/indic-conformer-600m-multilingual ^src-56
57. GitHub, faster-whisper: https://github.com/SYSTRAN/faster-whisper ^src-57
58. Vosk models: https://alphacephei.com/vosk/models ^src-58
59. Sarvam AI, pricing: https://docs.sarvam.ai/api-reference-docs/getting-started/pricing ^src-59
60. Hugging Face, MuRIL: https://huggingface.co/google/muril-base-cased ^src-60
61. Ollama, Gemma 3: https://ollama.com/library/gemma3 ^src-61
62. Android Developers, offline-first data layer: https://developer.android.com/topic/architecture/data-layer/offline-first ^src-62
63. WatermelonDB, sync backend: https://watermelondb.dev/docs/Sync/Backend ^src-63
64. MongoDB, Device Sync deprecation: https://www.mongodb.com/docs/device-sync-deprecation/ ^src-64
65. PowerSync, pricing: https://www.powersync.com/pricing ^src-65
66. OSMF, tile usage policy: https://operations.osmfoundation.org/policies/tiles/ ^src-66
67. Geofabrik, India extracts: https://download.geofabrik.de/asia/india.html ^src-67
68. OSRM, demo server policy: https://github.com/Project-OSRM/osrm-backend/wiki/Demo-server ^src-68
69. Kaggle, L&T Vehicle Loan Default: https://www.kaggle.com/datasets/mamtadhaker/lt-vehicle-loan-default-prediction ^src-69
70. Kaggle, Home Credit Default Risk: https://www.kaggle.com/competitions/home-credit-default-risk/data ^src-70
71. Faker, en_IN locale: https://faker.readthedocs.io/en/master/locales/en_IN.html ^src-71
72. Oracle, Always Free resources: https://docs.oracle.com/en-us/iaas/Content/FreeTier/freetier_topic-Always_Free_Resources.htm ^src-72
73. Quasar 5.0 official site (snapshot in `Rules.md`): https://quasar-vppcoe.vercel.app/ ^src-73
74. Business Standard, RBI Governor at NBFC meet (NBFC counts): https://www.business-standard.com/finance/news/rbi-guv-flags-asset-quality-risks-urges-sound-underwriting-at-nbfc-meet-126010501125_1.html ^src-74
75. Cyril Amarchand Mangaldas, regulatory trends in the NBFC sector (Mar 2025): https://corporate.cyrilamarchandblogs.com/2025/03/fig-paper-no-42-series-1-regulatory-trends-in-nbfc-sector/ ^src-75
76. IMARC, India debt collection software market: https://www.imarcgroup.com/india-debt-collection-software-market ^src-76
77. Business Today, FSR June 2026 coverage: https://www.businesstoday.in/latest/corporate/story/bank-npas-may-edge-up-to-1-9-by-fy28-despite-stronger-balance-sheets-rbi-in-financial-stability-report-540134-2026-06-30 ^src-77
78. Tribune, RBI Ombudsman FY25 complaints: https://www.tribuneindia.com/news/business/rbi-ombudsman-sees-13-34-lakh-complaints-in-fy25-loans-credit-cards-dominate ^src-78
79. Fast2SMS, bulk SMS pricing (vendor page): https://www.fast2sms.com/bulk-sms-pricing ^src-79
80. Engadget, Google bans third-party call recording apps from Play (2022): https://www.engadget.com/google-is-banning-third-party-call-recording-apps-from-the-play-store-093201443.html ^src-80
81. RBI press release, penalty on Bajaj Finance (2021): https://rbi.org.in/Scripts/BS_PressReleaseDisplay.aspx?prid=50918 ^src-81
82. Expo, BackgroundTask SDK (15-minute minimum interval on Android): https://docs.expo.dev/versions/latest/sdk/background-task ^src-82
83. Razorpay, webhooks FAQ (disabled after 24 h of failures): https://razorpay.com/docs/webhooks/faqs.md ^src-83
