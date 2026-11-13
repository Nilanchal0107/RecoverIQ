---
type: research-notes
event: Quasar 5.0 2027
created: 2026-11-09
status: raw
tags: [hackathon, research]
---

# 01 Domain and Regulation: RecoverIQ (India debt collections)

> 📖 New to a finance term? Linked words open the [[Glossary]].

Research date: 2026-11-09. Scope: domain primer, binding regulation, market and pain numbers, "why now".

Conventions:
- **[P]** = primary source ([[G2 Who Lends and Who Sets the Rules#RBI (Reserve Bank of India)|RBI]], MeitY/Gazette, [[G7 Rules That Protect Borrowers#TRAI and TCCCPR|TRAI]], PIB, [[G2 Who Lends and Who Sets the Rules#Credit Bureau and Credit Score|CRIF]]/CIBIL own report, statute). **[S]** = secondary (news, law firm, [[G8 Business and Market Words#Incumbent and Vendor|vendor]]).
- ⚠ single source = only one source found for that number. ⚠ unverified = could not confirm in a primary or second source.
- Every number carries its year or as-of date.

> **Headline finding:** RBI issued **final, harmonised [[G7 Rules That Protect Borrowers#RBI Recovery-Agent Directions 2026|recovery-agent directions]] on 6 Aug 2026, effective 1 Jan 2027**, the same month as Quasar 5.0. They require [[G7 Rules That Protect Borrowers#Call Recording Rule|call recording]] kept 6 months, an [[G7 Rules That Protect Borrowers#Contact Window|08:00–19:00]] contact window, SMS/email notice at least 1 day [[G7 Rules That Protect Borrowers#Pre-Visit Notice|before the first field visit]], [[G7 Rules That Protect Borrowers#IIBF Certificate|IIBF-certified]] agents, a published [[G7 Rules That Protect Borrowers#Published Agency List|list of agencies]], [[G5 Paying Back#Receipt|receipts]] for every collection, and a recovery-specific [[G7 Rules That Protect Borrowers#Grievance Redressal and GRO|grievance]] mechanism. Most of these map directly onto RecoverIQ features. This is the strongest "why now".

---

## 1. How loan collections work in India (domain primer)

### 1.1 The delinquency lifecycle (plain language)

1. **Current (0 [[G3 When Payments Stop#DPD (Days Past Due)|DPD]]).** [[G1 Money and Loans#EMI (Equated Monthly Instalment)|EMI]] paid on time. [[G3 When Payments Stop#Pre-Delinquency|Pre-due]] reminders ("your EMI of ₹X is due on the 5th") are sent here. Industry calls this pre-delinquency or "before [[G3 When Payments Stop#Due Date and Overdue|due date]]" (BDD).
2. **[[G3 When Payments Stop#Bounce|Bounce]] / first miss.** Most retail EMIs are collected by [[G5 Paying Back#Auto-Debit and Mandate|auto-debit]]: [[G5 Paying Back#NACH and e-NACH|NACH]]/e-NACH mandates or [[G5 Paying Back#UPI AutoPay|UPI AutoPay]]. If the debit fails ("bounce"), the account turns 1 DPD the next day. In India a large share of early [[G3 When Payments Stop#Delinquency|delinquency]] is "technical", for example insufficient balance on the debit date, and cures within days.
3. **Early delinquency, 1–30 DPD ([[G3 When Payments Stop#SMA (Special Mention Account)|SMA-0]], "[[G3 When Payments Stop#Bucket|Bucket]] 1"/"B1").** Handled by digital [[G4 Collecting the Money#Nudge|nudges]] (SMS, WhatsApp, email, [[G4 Collecting the Money#Tele-Calling, IVR and Voice Bots|IVR]], voice bots) and tele-calling. This is the "[[G3 When Payments Stop#Soft Bucket and Hard Bucket|soft bucket]]". [[G5 Paying Back#Re-Presentation|Re-presentation]] of the mandate and [[G5 Paying Back#Payment Link|payment links]] are typical.
4. **31–60 DPD (SMA-1, "B2")** and **61–90 DPD (SMA-2, "B3").** Tele-calling intensifies and [[G4 Collecting the Money#Field Agent|field visits]] start, usually through [[G7 Rules That Protect Borrowers#Outsourcing Rules|outsourced]] [[G4 Collecting the Money#Collection Agency and DRA|collection agencies]]. This is the "hard bucket", and promise-to-pay tracking matters most here.
5. **90+ DPD = [[G3 When Payments Stop#NPA (Non-Performing Asset)|NPA]]** (non-performing asset, for banks and for [[G2 Who Lends and Who Sets the Rules#NBFC (Non-Banking Financial Company)|NBFCs]] under current [[G3 When Payments Stop#IRAC Norms|IRAC]] norms). [[G3 When Payments Stop#Provisioning|Provisioning]] starts. Collections move to recovery: field, legal notices, [[G4 Collecting the Money#SARFAESI Act|SARFAESI]] for [[G1 Money and Loans#Secured and Unsecured Loans|secured]] loans, [[G4 Collecting the Money#Lok Adalat|Lok Adalat]], [[G4 Collecting the Money#Arbitration|arbitration]], [[G4 Collecting the Money#OTS (One-Time Settlement)|settlement]]/OTS.
6. **Settlement / [[G3 When Payments Stop#Write-Off|write-off]].** A compromise settlement (OTS) accepts less than the dues. A write-off removes the loan from the [[G1 Money and Loans#Balance Sheet and Assets|balance sheet]]. A "technical write-off" keeps the claim alive and recovery continues.

Industry bucket naming varies by lender and is not regulatory. Common schemes include "X bucket" (current but bounced this month, or 0–29 DPD in some lenders), B1/B2/B3, and DPD7/DPD30/DPD90/DPD180. [S] https://javajack.github.io/b2b-lending-india/17-recovery/strategy-by-bucket/ ; [S] https://fintechinside.substack.com/p/eightyeight ⚠ The meaning of "X bucket" differs between lenders; no authoritative definition was found.

### 1.2 SMA / NPA classification (RBI, regulatory)

RBI's [[G2 Who Lends and Who Sets the Rules#Financial Stability Report (FSR)|FSR]] June 2026 (footnote 5, Ch. II) restates the official definition. For non-revolving loans, **SMA-0 = [[G1 Money and Loans#Principal|principal]]/interest overdue up to 30 days; SMA-1 = 31–60 days; SMA-2 = 61–90 days.** [[G1 Money and Loans#Credit Card and Revolving Credit|Revolving]] facilities (CC/OD) use outstanding balance above the limit or drawing power over the same day bands. [P] https://rbi.org.in/scripts/PublicationReportDetails.aspx?ID=1325
- Origin: RBI Prudential Framework for Resolution of Stressed Assets, 7 Jun 2019 (DBR.No.BP.BC.45/21.04.048/2018-19). [P] https://www.ibbi.gov.in/webadmin/pdf/whatsnew/2019/Jun/PRUDENTIALB20DA810F3E148B099C113C2457FBF8C_2019-06-07%2019:42:47.pdf
- **NPA at more than 90 days overdue.** Classification is borrower-level and runs on day-end processing. Example: overdue day 1 → SMA-0, day 31 → SMA-1, day 61 → SMA-2, day 91 → NPA. RBI's 12 Nov 2021 IRAC clarification says an NPA is upgraded only when *all* arrears are cleared. [S, reproducing RBI] https://www.tvscredit.com/wp-content/uploads/2023/08/10-Concepts-of-Date-of-Overdue-SMA-and-NPA-Classification-and-upgradation.pdf
- For NBFCs, the 2021 norms were applicable from October 2022 (ICRA note). [S] https://www.icra.in/Rating/DownloadResearchSummaryReport?id=4407
- **Implication for RecoverIQ:** the problem statement's "[[G3 When Payments Stop#Default and Default Classification|default classification]] by missed EMIs (configurable)" should map DPD to SMA-0/1/2/NPA by default. Keep the thresholds configurable because lender policies and older NBFC norms differ. Count by days, not by EMIs.

### 1.3 Who does the collecting

- **Digital / [[G4 Collecting the Money#Self-Cure|self-cure]]:** SMS ([[G7 Rules That Protect Borrowers#DLT (Distributed Ledger Technology)|DLT]]-registered), WhatsApp (see the policy caveat in §2.8), email, IVR, AI voice bots, payment links ([[G5 Paying Back#UPI (Unified Payments Interface)|UPI]]/[[G5 Paying Back#Payment Gateway|PG]]), mandate re-presentation.
- **Tele-calling:** in-house or outsourced call centres. Recovery calls must be recorded from 1 Jan 2027 (§2.1).
- **Field collections:** agents visit home or work, collect cash, cheque or UPI, issue receipts, and log visits. Agents usually work for third-party **collection agencies** (DRAs, debt recovery agencies), many of them small regional firms. Business Today (2023) describes "Thousands of such mom-and-pop recovery offices, mostly sole proprietorships". [S] https://www.businesstoday.in/interactive/longread/loan-recovery-agents-or-bullies-inside-the-dark-underbelly-of-indian-banking-262-01-06-2023
- **[[G4 Collecting the Money#Allocation|Allocation]] practice (industry, not regulated):** cases are split by DPD bucket, product and geography (pin code / branch cluster) and allocated to an agency or agent. Agencies are paid a percentage of amount collected or a fixed fee per [[G6 Measuring Collections#Resolution Rate|resolved]] case, often with higher rates for older buckets. ⚠ unverified: no primary source found for payout structures. The Business Today article had none.
- **[[G2 Who Lends and Who Sets the Rules#Microfinance|Microfinance]]:** collection is at a mutually decided "designated / central designated place" (group meeting). Home or work visits are allowed only after the borrower misses the designated place twice in a row (NBFC [[G2 Who Lends and Who Sets the Rules#Circulars, Directions and Master Directions|RBC Directions]] para 100Y(7), as amended 2026). [P] https://www.rbi.org.in/scripts/NotificationUser.aspx?Id=13672

### 1.4 Glossary (plain definitions)

| Term | Plain definition | Source |
|---|---|---|
| DPD (days past due) | Number of days the oldest unpaid [[G1 Money and Loans#Instalment\|instalment]] is overdue | [S] https://www.terra-insight.com/insights/what-are-dpd-sma-and-npa-days-past-due-explained |
| Bucket | A DPD band used to group cases (e.g. 1–30, 31–60, 61–90, 90+). Lender-defined | [S] javajack link above |
| X bucket / Bucket 0 | Lender jargon for accounts that bounced this cycle but are under 30 DPD. ⚠ definition varies | ⚠ unverified |
| SMA-0/1/2 | RBI "Special Mention Account" early-warning tags: ≤30, 31–60, 61–90 days overdue | [P] RBI FSR Jun 2026 fn 5 |
| NPA | Non-performing asset: overdue more than 90 days. Lender must provision | [P] RBI IRAC |
| Early vs late collections | Early = pre-due to ~60 DPD (cheap, digital/tele). Late = 60/90+ (field, legal, settlement) | industry usage |
| Soft bucket / hard bucket | Soft = early buckets handled by calls/messages. Hard = later buckets needing field visits/legal | [S] https://javajack.github.io/b2b-lending-india/03-product-modules/k-collections/ |
| Bounce | Failed auto-debit (NACH/UPI AutoPay) on the due date | [S] https://www.business-standard.com/article/economy-policy/bounce-rate-eases-to-22-5-in-april-despite-inflationary-pressures-122052401766_1.html |
| [[G4 Collecting the Money#PTP (Promise to Pay)\|PTP]] (promise to pay) | Borrower's commitment to pay amount X by date Y. A "broken PTP" means the date passed unpaid, which triggers [[G4 Collecting the Money#Escalation\|escalation]] | industry usage |
| Self-cure | Borrower pays without human contact (e.g. via a payment link) | industry usage |
| [[G6 Measuring Collections#Roll Rate\|Roll rate]] / roll-forward | % of accounts (or balance) in bucket N this month that move to bucket N+1 next month | [S] https://www.brytsoftware.com/debt-collections-performance-metrics-kpis/ |
| [[G6 Measuring Collections#Flow Rate\|Flow rate]] | Same idea as roll rate, chained across buckets (e.g. % of current flowing to 90+) | industry usage |
| [[G6 Measuring Collections#Cure Rate\|Cure rate]] / roll-back | % of delinquent accounts that return to current (or a lower bucket) | [S] https://javajack.github.io/b2b-lending-india/17-recovery/strategy-by-bucket/ |
| [[G6 Measuring Collections#Normalisation\|Normalisation]] | Industry term for a case fully cured back to 0 DPD | ⚠ unverified |
| Resolution rate | % of allocated cases resolved (cured, normalised, settled, or rolled back) in the period | industry usage |
| [[G6 Measuring Collections#Collection Efficiency\|Collection efficiency]] (CE) | ICRA: (current collections + overdue collections) ÷ current billing | [S] https://www.icra.in/Rating/DownloadResearchSpecialCommentReport?id=3917 |
| [[G6 Measuring Collections#Cost-to-Collect\|Cost-to-collect]] / cost per recovery | Total collection cost (agency fees, calling, SMS, field travel) ÷ amount recovered (or per account) | industry usage |
| [[G6 Measuring Collections#PAR (Portfolio at Risk)\|PAR 31-180]] | Microfinance "[[G1 Money and Loans#Portfolio\|portfolio]] at risk": % of portfolio 31–180 days overdue | [P] CRIF MicroLend |
| OTS / compromise settlement | Lender accepts less than full dues to close the loan. RBI framework 8 Jun 2023 (RBI/2023-24/40), with a ≥12-month cooling period before fresh loans (non-farm) | [P] https://website.rbi.org.in/web/rbi/-/notifications/framework-for-compromise-settlements-and-technical-write-offs-12513 |
| Write-off / technical write-off | Removing the loan from the books. A technical write-off keeps the claim and recovery continues | [P] same |
| Recovery agent / DRA | Person engaged directly or through an agency to collect dues. Must hold an IIBF DRA certificate (§2.1) | [P] RBI 2026 directions |
| IIBF DRA certificate | Indian Institute of Banking & Finance Debt Recovery Agents certification | [P] RBI 2026 directions |
| SARFAESI | 2002 Act letting secured lenders enforce security (e.g. possess property) without court | statute |
| e-NACH / UPI AutoPay | Electronic recurring debit mandates run by [[G2 Who Lends and Who Sets the Rules#NPCI\|NPCI]] | NPCI |
| DLT | TRAI-mandated blockchain registry for SMS senders, headers and templates | [P] TRAI |
| [[G2 Who Lends and Who Sets the Rules#Digital Lending, LSP and DLA\|LSP]] / DLA | Lending Service Provider / Digital Lending App (Digital Lending Directions 2025) | [P] RBI |
| [[G7 Rules That Protect Borrowers#Data Fiduciary and Data Principal\|Data Fiduciary]] / Data Principal | [[G7 Rules That Protect Borrowers#DPDP Act\|DPDP]] Act: the entity deciding processing purpose / the person whose data it is | [P] MeitY |

---

## 2. Regulation that binds the platform

### 2.0 Map of instruments (as of 9 Nov 2026)

| Instrument | Status | Applies to |
|---|---|---|
| RBI ([[G2 Who Lends and Who Sets the Rules#Scheduled Commercial Bank (SCB)\|Commercial Banks]] – Responsible Business Conduct) Fourth Amendment Directions, 2026, RBI/2026-27/223, 6 Aug 2026 | **Final, effective 1 Jan 2027** | Commercial banks (excl. [[G2 Who Lends and Who Sets the Rules#Other Lender Types\|SFB]], PB, RRB, LAB) |
| RBI (NBFC – RBC) Third Amendment Directions, 2026, RBI/2026-27/230, 6 Aug 2026 | **Final, effective 1 Jan 2027** | All NBFCs (excl. MGC, CIC, NBFC-AA, SPD, NOFHC, no-customer-interface) |
| Parallel 6 Aug 2026 amendments for RRBs (RBI/2026-2027/226), AIFIs (RBI/2026-27/229), UCBs (RBI/2026-27/227), HFCs (RBI/2026-2027/231), SFBs, LABs, Rural co-ops | Final, effective 1 Jan 2027 | respective [[G2 Who Lends and Who Sets the Rules#Regulated Entity (RE)\|REs]] |
| RBI (NBFC – Responsible Business Conduct) Directions, 2025, RBI/DOR/2025-26/362, 28 Nov 2025 (updated 1 Jul 2026) | In force. Contains the [[G7 Rules That Protect Borrowers#Fair Practices Code\|Fair Practices Code]] | NBFCs |
| RBI Nov 2025 consolidation: ~9,000 circulars → 238–244 entity-wise Master Directions | Done 28 Nov 2025 | all REs |
| RBI (Digital Lending) Directions, 2025, RBI/2025-26/36, 8 May 2025 | In force (⚠ unverified whether it was re-housed in the Nov 2025 consolidation) | Banks, NBFCs, etc. lending digitally |
| RBI circular "Outsourcing of Financial Services – Responsibilities of REs employing Recovery Agents", 12 Aug 2022 | Older text. Its content is now carried into the RBC directions | all REs except microfinance |
| DPDP Act 2023 + DPDP Rules 2025 (notified 13/14 Nov 2025) | Phased. Main obligations from ~13/14 May 2027 | all data fiduciaries |
| TRAI TCCCPR 2018 (amended 12 Feb 2025) + [[G7 Rules That Protect Borrowers#1600 and 140 Number Series\|1600]]-series Direction (19 Nov 2025) | In force | SMS/voice senders |
| [[G7 Rules That Protect Borrowers#WhatsApp Business Policy\|WhatsApp]] Business Messaging Policy (updated 23 Sep 2026) | Platform policy | WhatsApp senders |
| Income-tax Act s.[[G5 Paying Back#Cash Collection Rules\|269ST]] (cash ≥ ₹2 lakh) | In force since 1 Apr 2017 (⚠ section number may have changed under the Income-tax Act 2025; verify) | anyone receiving cash |
| [[G7 Rules That Protect Borrowers#State Coercive-Recovery Laws\|State laws]]: Karnataka Micro Loan and Small Loan (Prevention of [[G7 Rules That Protect Borrowers#Harsh Methods\|Coercive]] Actions) Act 2025 (Act 15 of 2025); Tamil Nadu 2025 law | In force (state-level) | lenders/agents in those states |

### 2.1 RBI recovery-agent directions 2026 (final; effective 1 Jan 2027). THE core rulebook

**Primary texts:**
- Commercial banks: https://www.rbi.org.in/scripts/NotificationUser.aspx?Id=13665 (RBI/2026-27/223, DOR.MCS.REC.No.193/01-01-032/2026-27, 6 Aug 2026)
- NBFCs: https://www.rbi.org.in/scripts/NotificationUser.aspx?Id=13672 (RBI/2026-27/230, DOR.MCS.REC.No.199/01-01-039/2026-27)
- RRBs: https://www.rbi.org.in/scripts/NotificationUser.aspx?Id=13668&Mode=0
- AIFIs: https://www.rbi.org.in/scripts/NotificationUser.aspx?Id=13671&Mode=0
- History: Feb 12, 2026 draft → May 20, 2026 revised draft (press release 2026-2027/298) → final 6 Aug 2026. https://www.rbi.org.in/ScriptS/BS_PressReleaseDisplay.aspx?prid=62776 . The drafts proposed effective dates of 1 Jul / 1 Oct 2026. **The final date is 1 Jan 2027.**

Clause-by-clause (bank para numbers / NBFC para numbers). Quotes are from the RBI notification pages above.

| # | Rule | Quote (primary) | Para (Bank / NBFC) | What RecoverIQ must do |
|---|---|---|---|---|
| R1 | Contact window | "contact / visit the borrower / [[G1 Money and Loans#Guarantor\|guarantor]] only between 08:00 hours and 19:00 hours" (earlier/later only on borrower's express request) | 454Y(4) / 100Y(4) | Hard-block calls, visits and agent check-ins outside 08:00–19:00 local time. Store a per-borrower "preferred time / do-not-contact window" override with [[G7 Rules That Protect Borrowers#Consent and Opt-In\|consent]] evidence |
| R2 | Call recording + [[G7 Rules That Protect Borrowers#Data Retention\|retention]] | "there is a recording of the content / text of the calls made by the employee / recovery agent"; "The record shall be preserved for a period of six months from the date the call was made" (until disposal if sub judice) | 454P / 100P | Record all recovery calls, announce the recording, keep ≥6 months, add legal-hold flag for [[G4 Collecting the Money#Dispute\|disputed]] cases |
| R3 | Prior notice before first field visit | "intimate the details of the recovery agency to the borrower / guarantor at least one day prior to the first visit" (NBFC: by SMS/email; if none, letter ≥3 days before) | 454L / 100L | Allocation to field triggers an automatic SMS/email with agency name, agent ID and contact. Block the visit until T+1 day |
| R4 | Agent certification | Agencies must engage "only those agents who have obtained the certificate from Indian Institute of Banking and Finance (IIBF)". NBFC: existing uncertified agents get "one year from the effective date" | 454I / 100I | Agent master with IIBF certificate number and expiry. Allocation engine refuses uncertified agents (with a transition flag until 1 Jan 2028 for NBFC legacy agents) |
| R5 | Published agency list | "make available an up-to-date list of recovery agencies [[G4 Collecting the Money#Empanelment\|empanelled]] with or engaged by it on its website"; update within 7 calendar days of change | 454K / 100H–K | Export or public page of active agencies and assigned areas, with change log |
| R6 | Receipts | "promptly give proper acknowledgement / receipt on collection / recovery of loan dues" | 454Y(9) / 100Y(9) | Every payment capture produces an instant digital receipt (SMS/WhatsApp/email) tied to a gateway or [[G5 Paying Back#UTR (Unique Transaction Reference)\|UTR]] reference |
| R7 | Discuss dues only with borrower/guarantor | "discuss the matters related to the loan dues and collection / recovery thereof only with the borrower / guarantor" | 454Y(1) | No third-party contact flows. [[G7 Rules That Protect Borrowers#Data Masking\|Masked]] data for agents. Scripts must not reveal debt to whoever answers |
| R8 | Harsh methods banned | "shall not engage in any harsh methods towards collection / recovery". The deemed-harsh list includes minatory/abusive language, posting recordings or personal details on social media, inappropriate messages, [[G7 Rules That Protect Borrowers#Frequency Cap\|excessive]] or out-of-hours calls/messages, threatening or anonymous calls, intimidating relatives/referees/friends/co-workers, threats of violence, false or misleading representations about the debt | 454Z / 100X–Z | Frequency caps, template approval, AI tone check on notes and voice, complaint triggers. All outbound comms from identifiable registered headers (no anonymous numbers) |
| R9 | Grievance mechanism | Dedicated recovery grievance mechanism; GRO details in recovery communications | 454AA / 92, 100… | Every message carries GRO contact. In-app "raise grievance" that pauses the case (the revised draft paused recovery while a grievance is pending ⚠ check final text) |
| R10 | [[G4 Collecting the Money#Device Lock\|Device lock]] (financed phones only) | Restrictions only after 30 DPD with notices, full restriction only after 60 DPD, reverse within 1 hour of payment, ₹250/hour compensation for bank-attributable delay | 454S–T | Out of scope, but note it for consumer-durable lenders |
| R11 | Microfinance place of collection | Collection "at a designated / central designated place decided mutually"; home/work visits only after 2+ missed appearances | — / 100Y(7) | Microfinance mode in allocation |
| R12 | Lender liability | Lender remains responsible for agents; code of conduct + undertaking from agency | [S] https://taxguru.in/rbi/rbi-issues-comprehensive-ucb-recovery-agent-loan-recovery-conduct-directions-january-2027.html | Agency onboarding with signed code-of-conduct record |

Pre-2027 baseline (still in force until 31 Dec 2026): RBI circular 12 Aug 2022 (RBI/2022-23/108) said REs "shall strictly ensure that they or their agents do not resort to intimidation or harassment of any kind" and prohibited "calling the borrower before 8:00 a.m. and after 7:00 p.m. for recovery of overdue loans". [P] https://www.rbi.org.in/Scripts/NotificationUser.aspx?Id=12378

**Microfinance-specific hours (NBFC RBC Directions 2025, para 91(2)):** "calling the borrower before 9:00 a.m. and after 6:00 p.m." is a harsh practice for microfinance loans. [P] https://rbi.org.in/Scripts/BS_ViewMasDirections.aspx?id=12942 ⚠ Check whether the Aug 2026 amendment harmonised microfinance hours to 08:00–19:00. Our fetch of the amended NBFC text did not confirm this. Make the contact window **configurable per product**.

### 2.2 Fair Practices Code (NBFC RBC Directions 2025; banks have an equivalent)

Source: RBI (NBFC – Responsible Business Conduct) Directions 2025, RBI/DOR/2025-26/362, 28 Nov 2025, updated 1 Jul 2026. [P] https://rbi.org.in/Scripts/BS_ViewMasDirections.aspx?id=12942
- ¶20: NBFCs "shall not resort to undue harassment viz., persistently bothering the borrowers at odd hours" or "use muscle power for recovery of loans".
- ¶10: "All communications to the borrower shall be in the vernacular language or a language as understood by the borrower." **This directly justifies RecoverIQ's multilingual nudges and voice notes.**
- ¶26(1), (4) (vehicle loans): the loan agreement must specify the "notice period before taking possession", and the borrower gets a final chance to repay before sale or auction.
- ¶30(1), (6): [[G1 Money and Loans#Penal Charges|penal]] charges are not "penal interest" and their "quantum and reason … shall be clearly disclosed". So the nudge text must show charges correctly.
- ¶76: FPC displayed in branches and on the website. ¶92: details of the recovery grievance mechanism are given at [[G1 Money and Loans#Sanction and Disbursal|disbursal]].
- ¶95–96: agents carry a notice, an authorisation letter and an ID card showing agency and NBFC contacts. ¶98–99: agents are trained on the "privacy of customer information" and "observe strict customer confidentiality".
- ¶101: telemarketers must be registered with DoT.

### 2.3 RBI Digital Lending Directions, 2025

[P] https://www.rbi.org.in/scripts/NotificationUser.aspx?Id=12848 (RBI/2025-26/36, DOR.STR.REC.19/21.07.001/2025-26, 8 May 2025; para 6 from 1 Nov 2025, para 17 from 15 Jun 2025)
- ¶9(ii): "all loan servicing, repayment, etc. is executed by the borrower directly in the RE's bank account". ¶9(iii): fund flows "shall not be controlled either directly or indirectly by a third-party, including the LSP". **The payment links and agent UPI collection must settle to the lender's own account or lender-owned [[G5 Paying Back#VPA (UPI ID)|VPA]]. RecoverIQ must never be a [[G5 Paying Back#Pool Account|pass-through]] or pool account.**
- ¶8(v): on default, recovery agent details "shall be communicated to the borrower through email/ SMS before the recovery agent contacts the borrower". In the 2022 guidelines this was disclosed at loan sanction; it now applies at the point of default ([S] https://nishithdesai.com/research-and-articles/hotline/regulatory-hotline/indias-new-digital-lending-law-building-trust-transparency-and-accountability-15354).
- ¶5(v): RE to "impart necessary guidance to LSP acting as a recovery agent".
- ¶12(i): data collection "need-based and with prior and explicit consent". ¶12(iv): "Explicit consent … before sharing personal information with any third party". ¶13(iv): "all data is stored only in servers located [[G7 Rules That Protect Borrowers#Data Localisation|within India]]". **Host in an India region.**

### 2.4 Outsourcing rules

- 12 Aug 2022 circular (above): the RE stays responsible for its agents. Does not apply to microfinance loans under the 14 Mar 2022 MF directions. [P] https://www.rbi.org.in/Scripts/NotificationUser.aspx?Id=12378
- NBFC outsourcing directions (Nov 2017): an NBFC is responsible for its service providers, including recovery agents; board-approved code of conduct for DSAs/recovery agents with written undertaking. [P] https://website.rbi.org.in/web/rbi/-/notifications/directions-on-managing-risks-and-code-of-conduct-in-outsourcing-of-financial-services-by-nbfcs-11160
- ⚠ unverified: whether the Oct 2023 draft consolidated "Master Direction on Managing Risks and Code of Conduct in Outsourcing of Financial Services" was finalised, or absorbed into the Nov 2025 consolidation.
- **Implication:** RecoverIQ is itself an outsourced tech vendor. Expect lender due-diligence asks: [[G7 Rules That Protect Borrowers#Audit Trail and Evidence Pack|audit trail]], data localisation, access control, and a BCP.

### 2.5 DPDP Act 2023 + DPDP Rules 2025

Primary: Rules text (Gazette) https://www.meity.gov.in/static/uploads/2025/11/53450e6e5dc0bfa85ebd78686cadad39.pdf ; Act https://www.meity.gov.in/static/uploads/2024/06/2bf1f0e9f04e6fb4f8fef35e82c42aa5.pdf ; PIB backgrounder (17 Nov 2025) https://static.pib.gov.in/WriteReadData/specificdocs/documents/2025/nov/doc20251117695301.pdf

- **Dates:** PIB says the Rules were notified 14 Nov 2025 (some sources say 13 Nov). Rule 1(2)–(4): rules 1, 2, 17–21 take effect immediately; rule 4 (Consent Managers) after 1 year (~Nov 2026); **"Rules 3, 5 to 16, 22 and 23 shall come into force eighteen months after the date of publication"**, i.e. ~13/14 May 2027 for notice, security, breach, retention and rights.
- **Rule 3 (notice):** the notice must be standalone and in "clear and plain language", with "an itemised description of such personal data" and "the specified purpose". Withdrawal must be as easy as giving consent.
- **Rule 6 (security):** minimum safeguards include "encryption, obfuscation, masking or the use of virtual tokens"; access control; "appropriate logs, monitoring and review"; **retain such logs and personal data "for a period of one year"**; backups; DPA-processor contracts. **This validates the "masked data" feature: show agents masked phone/account numbers and use click-to-call proxies.**
- **Rule 7 (breach):** inform affected people "without delay" and inform the Board, with a detailed report "within [[G7 Rules That Protect Borrowers#Data Breach Reporting|seventy-two hours]]".
- **Rule 8 (retention/erasure):** erase after the Third Schedule periods (the Schedule covers e-commerce, gaming and social media classes, not lenders). Notify "at least forty-eight hours before" erasure. Rule 8(3): keep personal data and processing logs "for a minimum period of one year from the date of such processing".
- **Act s.8(7):** erase on withdrawal of consent or when "the specified purpose is no longer being served", **unless retention is necessary for compliance with any law** (lenders have RBI/[[G7 Rules That Protect Borrowers#PMLA|PMLA]] record-keeping duties, so a loan file isn't erased on request while the loan or the legal retention period runs).
- **Rights:** access, correction, update, erasure, nomination. Respond "within a maximum of ninety days" (PIB).
- **Penalties:** up to ₹250 crore for security safeguard failure; ₹200 crore for breach-notification and children's data failures; ₹50 crore for other failures (PIB).
- **Key exemption for collections. Act s.17(1):** Chapter II (except s.8(1) and 8(5)), Chapter III and s.16 "shall not apply where— (a) the processing of personal data is necessary for enforcing any legal right or claim; … (f) the processing is for the purpose of ascertaining the financial information and assets and liabilities of any person who has defaulted in payment due on account of a loan or advance taken from a financial institution". **So many consent and data-principal-rights duties are relaxed for default-recovery processing, but security safeguards (s.8(5)) still apply.** ⚠ Interpretation; get legal review before relying on it. Do not tell judges "DPDP doesn't apply". Say "we design to DPDP anyway".
- **Implication (RBI + DPDP together):** RBI requires call recordings for ≥6 months; DPDP Rule 8(3) requires ≥1 year of processing logs. Use a **retention policy engine**: recordings ≥6 months (legal hold if sub judice), processing logs ≥1 year, loan file per lender policy and law, then auto-erase with a 48-hour notice where Rule 8 applies.

### 2.6 TRAI TCCCPR 2018 + DLT (SMS and voice)

- **DLT basics:** businesses ("Principal Entities") must register themselves, their **headers** (sender IDs) and **content templates** on the operators' DLT platform. Messages that don't match a registered template are blocked at scrubbing. Commercial messages may only go out under registered headers. [P] TRAI PR 47/2023 https://cms.trai.gov.in/sites/default/files/2024-08/PR_No.47of2023.pdf ; [P] TRAI Direction 20 Aug 2024 (template misuse, URL/APK/OTT links/callback whitelisting) https://trai.gov.in/sites/default/files/Direction_20082024.pdf
- **TCCCPR Second Amendment, 12 Feb 2025 (TRAI PR 11/2025):** 140-series stays for promotional calls and **1600-series for service and transactional calls**. Complaints can be filed within 7 days (was 3). Senders face 15-day suspension on a first violation and **1-year disconnection and blacklisting** on repeat. Deceptive communications count as UCC. [P, scanned PDF] https://cms.trai.gov.in/sites/default/files/2025-02/PR_No.11of2025.pdf ; summary [S] https://sarafpartners.com/?p=31162
- **TRAI Direction 19 Nov 2025 (PR 135/2025):** RBI-regulated entities must move service/transactional *voice calls* to the 1600 series. "Commercial Banks … shall onboard by 1st January, 2026"; "Large NBFCs (Asset size above 5000 crore), Payments Banks, and Small Finance Banks shall onboard by 1st February, 2026"; remaining NBFCs, co-ops and RRBs by 1 Mar 2026. About 485 entities had adopted it by then. [P] https://trai.gov.in/sites/default/files/2025-11/PR_No.135of2025.pdf
- **SMS header suffixes (2025):** operators append -P (promotional), -S (service), -T (transactional) or -G (government) at DLT scrubbing. The "service explicit" category was folded into promotional. Effective ~6 May 2025. [S] https://www.storyboard18.com/how-it-works/why-your-sms-now-looks-like-a-code-trais-new-message-format-explained-70270.htm ⚠ unverified against TRAI primary.
- **Implication:** EMI reminders and payment links are **service/transactional** templates. Pre-register every nudge template with variables (name, amount, due date, link). Links must be whitelisted on DLT. Tele-calling and voice bots must originate from the lender's 1600 numbers.

### 2.7 Cash collection by agents

- RBI requires a receipt for every collection (R6 above), but **no RBI cash cap for recovery agents was found**. ⚠ unverified.
- Income-tax Act 1961 s.269ST: no person may receive ₹2 lakh or more in cash from one person in a day, in one transaction, or for one event. The penalty under s.271DA equals the amount received. [P] https://www.incometaxindia.gov.in/w/section-269st-8 ; https://www.incometaxindia.gov.in/w/section-271da . A CBDT clarification says each loan instalment to an NBFC/HFC is treated as a separate transaction. [S] https://cleartax.in/s/update-sec-269st-clarification-repayment-loan-instalments-cash . ⚠ The Income-tax Act 2025 replaced the 1961 Act from 1 Apr 2026, so the section number may differ. Verify.
- **Implication:** the agent app should push UPI/[[G5 Paying Back#QR Code Payment|QR]]/payment link first. Cash entries get a receipt, GPS stamp and photo, and are flagged above a configurable threshold.

### 2.8 WhatsApp Business Messaging Policy (updated 23 Sep 2026)

[P] https://whatsappbusiness.com/policy/
- Prohibited list: "Payday loans, paycheck advances, peer-to-peer lending, debt collection, and bail bonds". "These prohibitions apply irrespective of the global or local licenses, registrations, or other approvals".
- Opt-in: "you have received opt-in permission from the recipient confirming that they wish to receive subsequent messages".
- **Interpretation (⚠ unverified, no Meta statement found):** the ban targets businesses *whose business is* debt collection (third-party collection agencies) and promoting or facilitating debt collection. Banks and NBFCs commonly send EMI-due and payment-confirmation messages to their own customers as **utility** templates. A collection *agency* sending dunning messages under its own WABA is at high risk of a ban. Using a utility category for marketing-type content is itself a violation ([S] third-party guides).
- **Design implication:** WhatsApp nudges go only from the **lender's own** WhatsApp Business account, to opted-in customers, as neutral utility reminders ("EMI of ₹X due on …, pay here"). Never threatening. SMS is the fallback channel. Treat this as a known risk and say so to judges.

### 2.9 State laws (coercive recovery)

- **Karnataka Micro Loan and Small Loan (Prevention of Coercive Actions) Act, 2025 (Act 15 of 2025)**, deemed in force from 12 Feb 2025. Media report up to 10 years' imprisonment and ₹5 lakh fine. [S] https://www.casemine.com/act/in/68dbbd81d6f397433e2ca00f ; https://www.theweek.in/news/india/2025/02/13/karnataka-enacts-ordinance-to-curb-harassment-by-microfinance-companies.html (⚠ penalty figures from media)
- **Tamil Nadu 2025 law on coercive recovery** (Vinod Kothari analysis, Jun 2025). [S] https://vinodkothari.com/2025/06/new-tamil-nadu-law-on-coercive-recovery-alarm-bells-for-nbfcs/
- **Implication:** the rule engine should support **state-specific overlays** (pin code → state → extra rules).

### 2.10 Enforcement precedents (RBI)

- **Mahindra & Mahindra Financial Services, 22 Sep 2022:** RBI barred recovery/[[G4 Collecting the Money#Repossession|repossession]] through third-party agents after a pregnant woman was allegedly run over by a tractor during a repossession in Hazaribagh, Jharkhand. The ban was later lifted (Jan 2023). [S] https://www.tribuneindia.com/news/business/rbi-bars-mahindra-financial-services-from-loan-recovery-through-third-party-agents-434314 ; [S] https://bsppd.business-standard.com/article/companies/rbi-lifts-ban-on-m-m-finance-for-outsourcing-recovery-repossession-agents-123010401037_1.html
- **Bajaj Finance, Jan 2021:** ₹2.5 crore penalty for recovery agent harassment. [P] https://rbi.org.in/Scripts/BS_PressReleaseDisplay.aspx?prid=50918
- **RBL Bank, 2023:** ₹2.27 crore, including recovery-agent lapses and no police verification. [S] https://www.deccanherald.com/business/rbi-imposes-rs-227-crore-penalty-on-rbl-bank-1202015.html
- **HDFC Bank, 2024:** ₹1 crore, including agents contacting customers outside permitted hours. [S] https://business-standard.com/finance/personal-finance/rs-1-cr-penalty-on-hdfc-bank-how-to-protect-yourself-from-recovery-agents-124091700205_1.html ⚠ single source
- **Navi Finserv, Feb 2026:** monetary penalty for non-compliance with recovery-agent directions. [P] https://website.rbi.org.in/documents/d/rbi/rbiimposesmonetarypenaltyonnavifinservlimited (amount per secondary summary ₹3.80 lakh ⚠ single source)

---

## 3. Market size and pain numbers

| # | Number | As of / pub. year | Source | Sourcing |
|---|---|---|---|---|
| N1 | SCB [[G3 When Payments Stop#GNPA and NNPA\|gross NPA]] ratio **1.8%** (multi-decadal low); [[G3 When Payments Stop#Slippage Ratio\|slippage]] ratio 1.2% in 2025-26; [[G3 When Payments Stop#Provision Coverage Ratio (PCR)\|PCR]] 75.6% | Mar 2026 (FSR Jun 2026) | [P] https://rbi.org.in/scripts/PublicationReportDetails.aspx?ID=1325 ; [S] https://www.businesstoday.in/latest/corporate/story/bank-npas-may-edge-up-to-1-9-by-fy28-despite-stronger-balance-sheets-rbi-in-financial-stability-report-540134-2026-06-30 | double |
| N2 | SCB GNPA projected **1.9%** by Mar 2028 (baseline); 3.8–4.1% under adverse scenarios | FSR Jun 2026 | same | double |
| N3 | Agriculture has the highest sectoral GNPA at 5.1% | Mar 2026 | [P] FSR Ch II | ⚠ single source |
| N4 | NBFC GNPA (sample of 174 UL+ML NBFCs, ₹34.45 lakh cr advances) **2.4%**, projected 2.8% by Mar 2027 (baseline) | Mar 2026 (FSR Jun 2026) | [P] FSR Ch II para 2.65 | ⚠ single source |
| N5 | ~9,000 NBFCs registered (15 upper-layer, 656 middle-layer); 9,443 (Mar 2023) → 9,306 (Jun 2024) | Mar 2025 | [S] https://www.business-standard.com/finance/news/rbi-guv-flags-asset-quality-risks-urges-sound-underwriting-at-nbfc-meet-126010501125_1.html ; [S] https://corporate.cyrilamarchandblogs.com/2025/03/fig-paper-no-42-series-1-regulatory-trends-in-nbfc-sector/ | double (approx.) |
| N6 | Microfinance PAR 31-180: **2.1% (Mar 2024) → 6.4% (Dec 2024) → 6.2% (Mar 2025)**; PAR 180+ incl. write-off 1.6% → 5.1%; GLP ₹4.43 lakh cr → ₹3.81 lakh cr (-13.9% YoY); Karnataka PAR 31-180 jumped 4.5% → 10.2% in one quarter | Mar 2025 | [P] CRIF MicroLend Mar 2025 https://www.crifhighmark.com/media/4936/microlend-report-mar-2025.pdf | primary (press echoes) |
| N7 | Microfinance recovery: PAR 31-180 **4.6% (Sep 2025) → 1.6% (Sep 2026)**; GLP ₹3.28 lakh cr; 6.4 crore live borrowers; PAR 31-180 6.6% for borrowers with >3 lenders | Sep 2026 | [S citing CRIF] https://www.businesstoday.in/personal-finance/story/microfinance-sectors-gross-loan-portfolio-reaches-rs-3-28-lakh-crore-but-theres-a-flipside-565939-2026-11-05 | ⚠ single source (CRIF via BT) |
| N8 | Credit cards 91–179 DPD: **1.7%** (Mar 2026) vs 2.0% (Mar 2025); overall retail delinquency 1.3%; personal loans <1% | Mar 2026 | [S citing TransUnion CIBIL] https://www.deccanherald.com/business/persona-led-credit-cards-drive-growth-transunion-cibil-4067094 ; [P, blocked to fetch] https://www.transunioncibil.com/lp/cmi-report-mar-2026 | ⚠ single source (primary PDF returned 403) |
| N9 | Live credit cards 10.7 crore; card balances ₹3.1 lakh cr | Mar 2026 | same as N8 | ⚠ single source |
| N10 | Unsecured retail loans ≈ ₹15.1 lakh cr incl. ₹2.95 lakh cr credit cards | Mar 2025 | [S] https://www.businesstoday.in/impact-feature/story/key-debt-collections-technology-platforms-to-watch-in-2026-515729-2026-02-11 | ⚠ single source |
| N11 | ICRA-rated unsecured pools (MFI, PL, unsecured SME): collection efficiency **88%** (Dec 2024) vs 92% (Mar 2024); secured SME > 95% | Dec 2024 | [S] https://deccanchronicle.com/nation/collection-efficiency-in-unsecured-asset-classes-under-pressure-says-icra-1866748 | ⚠ single source |
| N12 | Collection spend by banks + NBFCs **~₹42,000 crore/yr** (Credgenics CEO quote) | 2023 | [S] Business Today 2023 longread | ⚠ single source, vendor claim |
| N13 | Debt collection "₹40,000 crore industry growing 18% annually" | undated | [S] https://decentro.tech/blog/debt-collection-guide/ | ⚠ single source, undated. Treat N12/N13 as "₹40–42k cr order of magnitude, vendor estimates" |
| N14 | IIBF has trained **3,00,000 recovery agents** cumulatively; "30,000-plus" in the prior year | 2023 | [S] Business Today 2023 (IIBF CEO quote) | ⚠ single source. No current headcount of field agents found |
| N15 | India debt-collection *software* market USD 190.9 mn (2025) → USD 484.4 mn by 2034 (IMARC) | 2025 | [S] https://www.imarcgroup.com/india-debt-collection-software-market | ⚠ single source, paid analyst |
| N16 | Credgenics FY25 revenue ₹220 cr (+40%), PBT ₹25 cr | FY25 (pub. Jun 2025) | [S] https://india.entrepreneur.com/news-and-trends/credgenics-posts-40-revenue-growth-for-fy24-25-eyes/493114 | ⚠ single source |
| N17 | RBI Integrated [[G7 Rules That Protect Borrowers#RBI Ombudsman\|Ombudsman]]: **13,34,244 complaints** in FY 2024-25 (+13.55%); loans/advances and credit cards are the top categories; banks 81.5% then NBFCs | FY25 | [P] https://rbi.org.in/Scripts/PublicationsView.aspx?id=23441 ; [S] https://www.tribuneindia.com/news/business/rbi-ombudsman-sees-13-34-lakh-complaints-in-fy25-loans-credit-cards-dominate | double. No recovery-agent sub-count found |
| N18 | NACH auto-debit bounce rate: 34.75% by volume, 25.88% by value in FY22; peak >45% (Jun 2020) | FY22 | [S] https://www.business-standard.com/article/economy-policy/bounce-rate-eases-to-22-5-in-april-despite-inflationary-pressures-122052401766_1.html | ⚠ old. NPCI stopped headline publication; **no 2025–26 bounce rate found** |
| N19 | NACH debit volumes 99.3 crore (2021-22) → 159.7 crore (2025-26 till Dec) | 2026 | [S] https://factly.in/nach-e-mandates-scale-up-but-rejections-rise (403 on fetch; snippet only) | ⚠ single source |
| N20 | [[G2 Who Lends and Who Sets the Rules#Account Aggregator (AA)\|Account Aggregator]]: **>500 million** fulfilled consents (2 Sep 2026); 17 AAs; ~989 FIUs live (Mar 2026); Sahamati recognised as SRO on 5 Jun 2026 | 2026 | [S/P] https://sahamati.org.in/varta-the-sahamati-newsletter-march-2026/ ; https://sahamati.org.in/media-article/rbi-sro-recognition-account-aggregator-ecosystem/ | ⚠ single source (Sahamati) |
| N21 | TRAI: ~485 entities adopted 1600 series, >2,800 numbers | Nov 2025 | [P] TRAI PR 135/2025 | primary |
| N22 | [[G6 Measuring Collections#Recovery Rate\|Recovery success]] rate on bad loans "15-16 per cent" (one agency owner, Vadodara) | 2023 | [S] Business Today 2023 | ⚠ anecdotal, single |

**Not found (do not quote):** a current national count of field recovery agents; authoritative cost-to-collect per ₹ or per account in India; 2025–26 NACH/UPI AutoPay bounce rates; RBI Ombudsman complaints specifically about recovery agents.

---

## 4. "Why now" (2024–2026)

1. **New RBI recovery rulebook goes live 1 Jan 2027, the month of the hackathon.** All banks and NBFCs must have recorded calls (6-month retention), 08:00–19:00 enforcement, a pre-visit SMS/email, IIBF-certified agents, a public agency list and receipts. Lenders need compliance-by-design tooling now. [P] https://www.rbi.org.in/scripts/NotificationUser.aspx?Id=13665 ; https://www.rbi.org.in/scripts/NotificationUser.aspx?Id=13672
2. **Microfinance stress and political backlash (2024–25).** PAR 31-180 tripled from 2.1% to 6.4% in nine months (Mar→Dec 2024). Karnataka passed a coercive-recovery law with criminal penalties (Feb–Mar 2025) and Tamil Nadu followed. Stress has since eased (1.6% Sep 2026), but the lesson is that coercive field collection is now a criminal risk. [P] CRIF Mar 2025 ; [S] Casemine Act 15/2025.
3. **DPDP Rules full compliance by ~May 2027.** Masking, 1-year logs, 72-hour breach reporting and erasure workflows become mandatory for every lender and vendor. [P] MeitY Rules PDF.
4. **Channel regulation tightening.** TRAI 1600-series mandate for [[G2 Who Lends and Who Sets the Rules#BFSI|BFSI]] voice (Jan–Mar 2026), 1-year blacklisting for spam violators (Feb 2025), and SMS suffixes. Collections tele-calling from random 10-digit numbers is now non-compliant. [P] TRAI PR 135/2025.
5. **Credit-cycle risk is still on the radar despite low headline NPAs.** FSR Jun 2026 projects SCB GNPA rising to 1.9% (baseline) and up to 4.1% (adverse) by Mar 2028. The RBI Governor flagged asset-quality risks and underwriting at the NBFC meet (Jan 2026). Unsecured retail is ~₹15 lakh cr. [P] FSR ; [S] https://www.business-standard.com/finance/news/rbi-guv-flags-asset-quality-risks-urges-sound-underwriting-at-nbfc-meet-126010501125_1.html
6. (Bonus) **Digital rails exist:** AA at 500M+ consents, and NACH volumes up ~60% in four years. This makes digital self-cure and income-aware [[G4 Collecting the Money#Risk Score and Scorecard|risk scoring]] feasible. [S] Sahamati.

---

## 5. Requirements traceability: PS feature → rule

| PS feature | Rule driver |
|---|---|
| Quiet hours | R1 (08:00–19:00; microfinance 09:00–18:00 under ¶91 ⚠ check) + borrower preference override |
| Frequency caps | R8 "excessive … calls / messages" is a harsh method. ⚠ No numeric cap in RBI text, so make it configurable (e.g. ≤3 contacts/day, lender-set) |
| Masked data | DPDP Rule 6(1)(a) masking/tokenisation; NBFC RBC ¶99 confidentiality; R7 |
| Audit trail | R2 call records (6 months); DPDP Rule 6(1)(c),(e) and 8(3) logs (1 year) |
| Data retention | R2 + DPDP Rule 8 + s.8(7) "unless retention is necessary for compliance with any law" |
| GPS-stamped visits | Evidence for R1/R3/R11 disputes (no RBI GPS mandate found ⚠) |
| Payment capture + gateway confirmation + receipt | R6; Digital Lending ¶9(ii) direct to RE account |
| Agent allocation | R3 (notice before visit), R4 (IIBF only), R5 (published list), R11 (MFI designated place) |
| Multilingual nudges / voice notes | NBFC RBC ¶10 vernacular language |
| Fair-practice rules engine | R7–R9, FPC ¶20, state overlays (§2.9) |
| SMS / WhatsApp nudges | TRAI DLT templates + headers, 1600 voice; WhatsApp opt-in + lender-owned WABA |
| Default classification | SMA-0/1/2/NPA (RBI), configurable |
| Escalation of broken PTP | Industry practice; escalation must not become "harsh" (R8) |

---

## 6. Could not verify / open items

- ⚠ Whether the Aug 2026 NBFC amendment harmonised **microfinance** contact hours (¶91 says 9 am–6 pm) with the 08:00–19:00 window.
- ⚠ Whether the final 2026 text keeps the revised-draft rule that **no referral to recovery while a grievance is pending** (our bank-text extract didn't show it).
- ⚠ Whether Digital Lending Directions 2025 and the Outsourcing Master Direction were re-housed or finalised in the Nov 2025 consolidation.
- ⚠ WhatsApp: no official Meta statement on whether lender EMI reminders count as "debt collection". This is an interpretation.
- ⚠ TRAI TCCCPR 2025 primary text (scanned PDF). Suffix rules come from secondary sources.
- ⚠ Income-tax s.269ST numbering after the Income-tax Act 2025.
- ⚠ CIBIL Mar 2026 delinquency figures (primary PDF blocked; numbers via news).
- ⚠ Debt-collection industry size (₹40–42k cr) and agent headcount. These are vendor/anecdotal only.
- ⚠ No current NACH/UPI AutoPay bounce-rate data. No authoritative Indian cost-to-collect benchmark.
- ⚠ No RBI-mandated numeric call-frequency cap found; only "excessive" calls are prohibited.
- ⚠ Exact DPDP notification date: 13 vs 14 Nov 2025. PIB says 14 Nov.
