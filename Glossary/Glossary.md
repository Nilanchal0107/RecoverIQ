---
type: glossary
tags: [glossary, finance, hub]
created: 2026-11-10
---

# Glossary · Finance for RecoverIQ, from first principles

> **Who this is for:** anyone on the team who has never worked in a bank. You don't need any finance background. Every term starts from a *problem*, then asks *why it happens*, and only then gives the word that solves it.

## How to read it

Each big idea follows the same path:

1. **Scene**: a moment from our running story.
2. **Without it**: what goes wrong.
3. **Root cause**: the one-line reason.
4. ❓ **So how do we solve this?**
5. **Concept**: the term in plain words.
6. **How it fixes it**, and **the catch**: the new problem it creates, which usually leads to the next term.
7. **Takeaway**: one line to remember.

Small terms get a short card. Every term is explained **once**. Everywhere else it's linked, never repeated. Each entry ends with **Seen in**, which links to the exact notes and sections where the term appears. Your notes link back here the first time they use each term.

## The running story

**Ravi** runs a mobile-repair shop in Thane. He borrows **₹1,00,000** from **Asha Finance** (a made-up NBFC) for 12 months, with an **EMI of about ₹9,170** on the 5th of each month, auto-debited from his bank. One slow month, the debit bounces. **Priya**, a field agent, and **Mr Desai**, her branch manager, now have to get the loan back on track *without* breaking any rule. RecoverIQ is the software that helps them.

## Chapters (read in order)

| # | Chapter | The question it answers |
|---|---|---|
| 1 | [[G1 Money and Loans]] | What is a loan, and what's inside an EMI? |
| 2 | [[G2 Who Lends and Who Sets the Rules]] | Who are banks, NBFCs and RBI, and what infrastructure do they share? |
| 3 | [[G3 When Payments Stop]] | What happens day by day after a missed EMI? (DPD, buckets, SMA, NPA) |
| 4 | [[G4 Collecting the Money]] | How do lenders decide who to contact, how, and what counts as a promise? |
| 5 | [[G5 Paying Back]] | How does money travel, and how do we know it really arrived? |
| 6 | [[G6 Measuring Collections]] | Are we getting better or worse? (roll, cure, efficiency, cost) |
| 7 | [[G7 Rules That Protect Borrowers]] | What can't a lender do, and how do we prove it? |
| 8 | [[G8 Business and Market Words]] | Who pays for RecoverIQ, and why? |

## The whole story in one picture

```mermaid
flowchart TD
  L[Loan + EMI] --> B[EMI bounces]
  B --> D[DPD starts counting]
  D --> K[Bucket / SMA tag]
  K --> S[Risk score + channel decision]
  S -->|low risk| N[Digital nudge + payment link]
  S -->|high risk| F[Field agent visit, PTP]
  N --> P[Gateway confirms payment]
  F --> P
  P --> C[Case PAID, receipt, cure]
  K -->|day 91| NPA[NPA → provisioning → settlement / write-off]
  R[RBI + DPDP + TRAI rules] -. guard every step .-> N
  R -. guard every step .-> F
```

## 2-minute cheat sheet

| Term | One line |
|---|---|
| EMI | A fixed monthly repayment; the due date is what makes "late" measurable |
| NBFC | A lender that isn't a bank, regulated by RBI |
| Bounce | A failed auto-debit, often bad timing rather than bad intent |
| DPD | Days the oldest unpaid EMI is overdue; the thermometer of collections |
| Bucket | A DPD band with its own playbook (B1, B2, B3) |
| SMA-0/1/2 | RBI's tags for up to 30, 31–60 and 61–90 days overdue |
| NPA | More than 90 days overdue; the loan turns "bad" on the books |
| Provisioning | Profit set aside for loans that may not come back |
| Self-cure | The borrower pays without human contact, after a nudge |
| PTP | "₹X by date Y", recorded and tracked until kept or broken |
| OTS | The lender accepts less than full dues to close the loan |
| Write-off | Off the books, but still owed |
| Payment confirmation | "Paid" only when the gateway says so, exactly once |
| Roll rate / cure rate | How fast accounts get worse / get better |
| Collection efficiency | Of every ₹100 billed, how much came in |
| Cost-to-collect | What each recovered rupee cost |
| RBI 2026 directions | 08:00–19:00, recorded calls, notice before visits, certified agents, receipts |
| DPDP | Collect less, mask, log, protect, delete on time |
| DLT | No registered SMS template, no SMS |

## A–Z index

<!--AZ-START-->
**#** · [[G7 Rules That Protect Borrowers#1600 and 140 Number Series|1600 and 140 Number Series]]

**A** · [[G2 Who Lends and Who Sets the Rules#Account Aggregator (AA)|Account Aggregator (AA)]] · [[G3 When Payments Stop#Ageing|Ageing]] · [[G6 Measuring Collections#Agent Performance and Fair Leaderboards|Agent Performance and Fair Leaderboards]] · [[G4 Collecting the Money#Allocation|Allocation]] · [[G4 Collecting the Money#Arbitration|Arbitration]] · [[G7 Rules That Protect Borrowers#Audit Trail and Evidence Pack|Audit Trail and Evidence Pack]] · [[G5 Paying Back#Auto-Debit and Mandate|Auto-Debit and Mandate]]

**B** · [[G1 Money and Loans#Balance Sheet and Assets|Balance Sheet and Assets]] · [[G2 Who Lends and Who Sets the Rules#BFSI|BFSI]] · [[G3 When Payments Stop#Bounce|Bounce]] · [[G3 When Payments Stop#Bucket|Bucket]]

**C** · [[G7 Rules That Protect Borrowers#Call Recording Rule|Call Recording Rule]] · [[G4 Collecting the Money#Case|Case]] · [[G5 Paying Back#Cash Collection Rules|Cash Collection Rules]] · [[G4 Collecting the Money#Channel Decision|Channel Decision]] · [[G2 Who Lends and Who Sets the Rules#Circulars, Directions and Master Directions|Circulars, Directions and Master Directions]] · [[G1 Money and Loans#Collateral|Collateral]] · [[G4 Collecting the Money#Collection Agency and DRA|Collection Agency and DRA]] · [[G6 Measuring Collections#Collection Efficiency|Collection Efficiency]] · [[G4 Collecting the Money#Collections and Recovery|Collections and Recovery]] · [[G7 Rules That Protect Borrowers#Consent and Opt-In|Consent and Opt-In]] · [[G7 Rules That Protect Borrowers#Contact Window|Contact Window]] · [[G6 Measuring Collections#Cost-to-Collect|Cost-to-Collect]] · [[G2 Who Lends and Who Sets the Rules#Credit Bureau and Credit Score|Credit Bureau and Credit Score]] · [[G1 Money and Loans#Credit Card and Revolving Credit|Credit Card and Revolving Credit]] · [[G6 Measuring Collections#Cure Rate|Cure Rate]]

**D** · [[G7 Rules That Protect Borrowers#Data Breach Reporting|Data Breach Reporting]] · [[G7 Rules That Protect Borrowers#Data Fiduciary and Data Principal|Data Fiduciary and Data Principal]] · [[G7 Rules That Protect Borrowers#Data Localisation|Data Localisation]] · [[G7 Rules That Protect Borrowers#Data Masking|Data Masking]] · [[G7 Rules That Protect Borrowers#Data Retention|Data Retention]] · [[G3 When Payments Stop#Default and Default Classification|Default and Default Classification]] · [[G3 When Payments Stop#Delinquency|Delinquency]] · [[G4 Collecting the Money#Device Lock|Device Lock]] · [[G2 Who Lends and Who Sets the Rules#Digital Lending, LSP and DLA|Digital Lending, LSP and DLA]] · [[G4 Collecting the Money#Dispute|Dispute]] · [[G7 Rules That Protect Borrowers#DLT (Distributed Ledger Technology)|DLT (Distributed Ledger Technology)]] · [[G5 Paying Back#Double Posting and Idempotency|Double Posting and Idempotency]] · [[G3 When Payments Stop#DPD (Days Past Due)|DPD (Days Past Due)]] · [[G7 Rules That Protect Borrowers#DPDP Act|DPDP Act]] · [[G3 When Payments Stop#Due Date and Overdue|Due Date and Overdue]]

**E** · [[G1 Money and Loans#EMI (Equated Monthly Instalment)|EMI (Equated Monthly Instalment)]] · [[G4 Collecting the Money#Empanelment|Empanelment]] · [[G4 Collecting the Money#Escalation|Escalation]]

**F** · [[G7 Rules That Protect Borrowers#Fair Practices Code|Fair Practices Code]] · [[G4 Collecting the Money#Field Agent|Field Agent]] · [[G2 Who Lends and Who Sets the Rules#Financial Stability Report (FSR)|Financial Stability Report (FSR)]] · [[G6 Measuring Collections#Flow Rate|Flow Rate]] · [[G7 Rules That Protect Borrowers#Frequency Cap|Frequency Cap]]

**G** · [[G3 When Payments Stop#GNPA and NNPA|GNPA and NNPA]] · [[G7 Rules That Protect Borrowers#Grievance Redressal and GRO|Grievance Redressal and GRO]] · [[G1 Money and Loans#Guarantor|Guarantor]]

**H** · [[G7 Rules That Protect Borrowers#Harsh Methods|Harsh Methods]]

**I** · [[G7 Rules That Protect Borrowers#IIBF Certificate|IIBF Certificate]] · [[G8 Business and Market Words#Incumbent and Vendor|Incumbent and Vendor]] · [[G1 Money and Loans#Instalment|Instalment]] · [[G1 Money and Loans#Interest|Interest]] · [[G3 When Payments Stop#IRAC Norms|IRAC Norms]]

**K** · [[G7 Rules That Protect Borrowers#KYC (Know Your Customer)|KYC (Know Your Customer)]]

**L** · [[G1 Money and Loans#Lakh and Crore|Lakh and Crore]] · [[G5 Paying Back#Ledger|Ledger]] · [[G4 Collecting the Money#Legal Notice|Legal Notice]] · [[G1 Money and Loans#Lender and Borrower|Lender and Borrower]] · [[G1 Money and Loans#Loan|Loan]] · [[G1 Money and Loans#Loan Products|Loan Products]] · [[G4 Collecting the Money#Lok Adalat|Lok Adalat]] · [[G1 Money and Loans#LTV (Loan-to-Value)|LTV (Loan-to-Value)]]

**M** · [[G2 Who Lends and Who Sets the Rules#Microfinance|Microfinance]]

**N** · [[G5 Paying Back#NACH and e-NACH|NACH and e-NACH]] · [[G2 Who Lends and Who Sets the Rules#NBFC (Non-Banking Financial Company)|NBFC (Non-Banking Financial Company)]] · [[G4 Collecting the Money#Next-Best Action|Next-Best Action]] · [[G6 Measuring Collections#Normalisation|Normalisation]] · [[G3 When Payments Stop#NPA (Non-Performing Asset)|NPA (Non-Performing Asset)]] · [[G2 Who Lends and Who Sets the Rules#NPCI|NPCI]] · [[G4 Collecting the Money#Nudge|Nudge]]

**O** · [[G2 Who Lends and Who Sets the Rules#Other Lender Types|Other Lender Types]] · [[G4 Collecting the Money#OTS (One-Time Settlement)|OTS (One-Time Settlement)]] · [[G7 Rules That Protect Borrowers#Outsourcing Rules|Outsourcing Rules]]

**P** · [[G6 Measuring Collections#PAR (Portfolio at Risk)|PAR (Portfolio at Risk)]] · [[G5 Paying Back#Partial Payment|Partial Payment]] · [[G5 Paying Back#Payment Confirmation|Payment Confirmation]] · [[G5 Paying Back#Payment Gateway|Payment Gateway]] · [[G5 Paying Back#Payment Link|Payment Link]] · [[G1 Money and Loans#Penal Charges|Penal Charges]] · [[G8 Business and Market Words#Pilot and Rollout|Pilot and Rollout]] · [[G7 Rules That Protect Borrowers#PMLA|PMLA]] · [[G5 Paying Back#Pool Account|Pool Account]] · [[G1 Money and Loans#Portfolio|Portfolio]] · [[G3 When Payments Stop#Pre-Delinquency|Pre-Delinquency]] · [[G7 Rules That Protect Borrowers#Pre-Visit Notice|Pre-Visit Notice]] · [[G1 Money and Loans#Principal|Principal]] · [[G3 When Payments Stop#Provision Coverage Ratio (PCR)|Provision Coverage Ratio (PCR)]] · [[G3 When Payments Stop#Provisioning|Provisioning]] · [[G6 Measuring Collections#PTP Kept Rate|PTP Kept Rate]] · [[G4 Collecting the Money#PTP (Promise to Pay)|PTP (Promise to Pay)]] · [[G7 Rules That Protect Borrowers#Published Agency List|Published Agency List]]

**Q** · [[G5 Paying Back#QR Code Payment|QR Code Payment]]

**R** · [[G7 Rules That Protect Borrowers#RBI Ombudsman|RBI Ombudsman]] · [[G7 Rules That Protect Borrowers#RBI Recovery-Agent Directions 2026|RBI Recovery-Agent Directions 2026]] · [[G2 Who Lends and Who Sets the Rules#RBI (Reserve Bank of India)|RBI (Reserve Bank of India)]] · [[G5 Paying Back#Receipt|Receipt]] · [[G5 Paying Back#Reconciliation|Reconciliation]] · [[G6 Measuring Collections#Recovery Rate|Recovery Rate]] · [[G2 Who Lends and Who Sets the Rules#Regulated Entity (RE)|Regulated Entity (RE)]] · [[G4 Collecting the Money#Repossession|Repossession]] · [[G5 Paying Back#Re-Presentation|Re-Presentation]] · [[G6 Measuring Collections#Resolution Rate|Resolution Rate]] · [[G4 Collecting the Money#Risk Score and Scorecard|Risk Score and Scorecard]] · [[G8 Business and Market Words#ROI (Return on Investment)|ROI (Return on Investment)]] · [[G6 Measuring Collections#Roll Rate|Roll Rate]]

**S** · [[G8 Business and Market Words#SaaS and Per-Seat Pricing|SaaS and Per-Seat Pricing]] · [[G1 Money and Loans#Sanction and Disbursal|Sanction and Disbursal]] · [[G4 Collecting the Money#SARFAESI Act|SARFAESI Act]] · [[G2 Who Lends and Who Sets the Rules#Scheduled Commercial Bank (SCB)|Scheduled Commercial Bank (SCB)]] · [[G1 Money and Loans#Secured and Unsecured Loans|Secured and Unsecured Loans]] · [[G4 Collecting the Money#Self-Cure|Self-Cure]] · [[G3 When Payments Stop#Slippage Ratio|Slippage Ratio]] · [[G3 When Payments Stop#SMA (Special Mention Account)|SMA (Special Mention Account)]] · [[G3 When Payments Stop#Soft Bucket and Hard Bucket|Soft Bucket and Hard Bucket]] · [[G7 Rules That Protect Borrowers#State Coercive-Recovery Laws|State Coercive-Recovery Laws]]

**T** · [[G8 Business and Market Words#TAM, SAM and SOM|TAM, SAM and SOM]] · [[G4 Collecting the Money#Tele-Calling, IVR and Voice Bots|Tele-Calling, IVR and Voice Bots]] · [[G1 Money and Loans#Tenure|Tenure]] · [[G5 Paying Back#Test Mode and Sandbox|Test Mode and Sandbox]] · [[G7 Rules That Protect Borrowers#TRAI and TCCCPR|TRAI and TCCCPR]]

**U** · [[G8 Business and Market Words#Unit Economics|Unit Economics]] · [[G5 Paying Back#UPI AutoPay|UPI AutoPay]] · [[G5 Paying Back#UPI (Unified Payments Interface)|UPI (Unified Payments Interface)]] · [[G4 Collecting the Money#Uplift and Hold-Out Group|Uplift and Hold-Out Group]] · [[G5 Paying Back#UTR (Unique Transaction Reference)|UTR (Unique Transaction Reference)]]

**V** · [[G5 Paying Back#VPA (UPI ID)|VPA (UPI ID)]]

**W** · [[G7 Rules That Protect Borrowers#WhatsApp Business Policy|WhatsApp Business Policy]] · [[G3 When Payments Stop#Write-Off|Write-Off]]
<!--AZ-END-->

## Notes this glossary covers

<!--NOTES-START-->
- [[Brief]] · uses 43 glossary terms
- [[Research Report]] · uses 90 glossary terms
- [[Decision Log]] · uses 5 glossary terms
- [[Rules]] · uses 5 glossary terms
- [[01 Domain and Regulation]] · uses 112 glossary terms
- [[02 Landscape and Prior Art]] · uses 63 glossary terms
- [[03 Data and APIs]] · uses 29 glossary terms
- [[04 Stress Test]] · uses 55 glossary terms
- [[01 Product Brief]] · uses 58 glossary terms
- [[02 UX Brief]] · uses 45 glossary terms
- [[03 Technical Brief]] · uses 37 glossary terms
- [[04 API & Data Brief]] · uses 44 glossary terms
- [[Original-Problem-Statement]] · uses 36 glossary terms
<!--NOTES-END-->

---

*The story and people are made up. Facts and numbers come from the project's own research notes, which carry the sources. Real-world details are simplified for beginners. Check the linked note before quoting a number to judges.*
