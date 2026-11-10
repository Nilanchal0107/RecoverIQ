---
type: research-notes
event: Quasar 5.0 2027
created: 2026-11-09
status: raw
tags: [hackathon, research]
---

# 02 Landscape and Prior Art: RecoverIQ

> 📖 New to a finance term? Linked words open the [[Glossary]].

Scope: past and open-source projects, commercial competitors (India and global), today's manual workaround, research papers, and gap-driven differentiators for RecoverIQ, an AI collections platform for Indian banks and [[G2 Who Lends and Who Sets the Rules#NBFC (Non-Banking Financial Company)|NBFCs]].
Method: web search plus page fetches on 2026-11-09. Play Store data comes from the public listing HTML fetched that day. Only the 3 or so reviews Google shows on each listing page were parsed, so treat it as a small qualitative sample, not a statistical one.
Legend: ⚠ unverified means a claim I could not confirm from a primary or independent source. [[G8 Business and Market Words#Incumbent and Vendor|Vendor]] numbers are vendor claims unless stated otherwise.

---

## 0. Headline: the regulatory "why now" (very important for the pitch)

- On **6 Aug 2026** the [[G2 Who Lends and Who Sets the Rules#RBI (Reserve Bank of India)|RBI]] issued nine parallel Amendment Directions on the "Conduct of [[G2 Who Lends and Who Sets the Rules#Regulated Entity (RE)|Regulated Entities]] in Recovery of Loans and Engagement of [[G4 Collecting the Money#Collection Agency and DRA|Recovery Agents]]", covering banks, [[G2 Who Lends and Who Sets the Rules#Other Lender Types|SFBs]], RRBs, UCBs, NBFCs and HFCs. They take **effect on [[G7 Rules That Protect Borrowers#RBI Recovery-Agent Directions 2026|1 Jan 2027]]**, the month of the hackathon. https://www.corplawupdates.in/updates/rbi-amendment-directions-recovery-agents-loan-dues-2026
  - Contact is allowed only between [[G7 Rules That Protect Borrowers#Contact Window|08:00 and 19:00]]. Agents must avoid bereavement, medical emergencies and marriages, and should contact the borrower at a place the borrower chooses, with residence or workplace visits only after failed attempts.
  - Recovery calls must be logged and recorded, with the borrower told the call is recorded. [[G7 Rules That Protect Borrowers#Call Recording Rule|Recordings]] are kept for 6 months.
  - The borrower must be told which agency is assigned **at least one day before** a visit, and told again if the agency changes.
  - Agents must carry an ID, an authorisation letter and the notice. They must issue a prompt [[G5 Paying Back#Receipt|receipt]] and hold an [[G7 Rules That Protect Borrowers#IIBF Certificate|IIBF DRA certificate]]. Data shared with agents must be the minimum needed.
  - Lenders must publish their list of [[G4 Collecting the Money#Empanelment|empanelled]] agencies and update it within 7 days of a change. Every communication must carry the [[G7 Rules That Protect Borrowers#Grievance Redressal and GRO|grievance]] officer's details.
  - The directions set no numeric cap on call frequency. "[[G7 Rules That Protect Borrowers#Frequency Cap|Excessive]] or out-of-hours calling/messaging" is listed as a [[G7 Rules That Protect Borrowers#Harsh Methods|harsh]] practice.
  - These points are corroborated by https://vinodkothari.com/2026/08/rbis-recovery-norms-allow-device-locking-by-lenders/ (receipts, notice one day before a visit, contact only with the borrower or [[G1 Money and Loans#Guarantor|guarantor]], records kept 6 months, harsh practices including misuse of social media). That article states no effective date.
  - Geo-tagged [[G4 Collecting the Money#Field Agent|field visit]] reports and AI-based monitoring were **suggested in the draft stage**, per https://www.signzy.com/blogs/rbi-loan-recovery-draft-may-2026 and search summaries. Neither summary of the final directions mentions geo-tagging. ⚠ unverified whether geo-tagging is in the final text, so check the RBI press release 2026-2027/827 on rbi.org.in.
- Earlier baseline: RBI [[G2 Who Lends and Who Sets the Rules#Circulars, Directions and Master Directions|circular]] RBI/2022-23/108 (12 Aug 2022). It made lenders ultimately responsible for their recovery agents, banned intimidation, and set the 8am–7pm window. https://www.rbi.org.in/Scripts/NotificationUser.aspx?Id=12378 and https://theprint.in/economy/rbi-directs-loan-recovery-agents-not-to-intimidate-borrowers-no-calling-before-8am-after-7pm/1080375
- Complaint pressure: about 12,903 complaints about [[G2 Who Lends and Who Sets the Rules#Digital Lending, LSP and DLA|digital lending]] apps and recovery-agent harassment were filed under the RBI Integrated [[G7 Rules That Protect Borrowers#RBI Ombudsman|Ombudsman]] Scheme from Apr 2021 to Nov 2022. https://www.business-standard.com/article/finance/digital-lending-apps-rbi-received-13-000-complaints-against-banks-nbfcs-122121200895_1.html. I found no official figure for 2024–25 (⚠).

**Implication:** a team that ships "compliance-by-construction" in Jan 2027 is aligned with a regulation that takes effect that same month. Most competitors' marketing still treats compliance as [[G7 Rules That Protect Borrowers#Audit Trail and Evidence Pack|audit]] and reporting.

---

## 1. Past hackathon, student and open-source projects

### 1a. GitHub (via `gh search repos`, 2026-11-09)

| Repo | Stars | Last updated | What it builds |
|---|---|---|---|
| [DavieObi/Smart-Loan-Recovery-System](https://github.com/DavieObi/Smart-Loan-Recovery-System) | 55 | 2026-04 | ML default-risk prediction, borrower segmentation, recommended "tailored recovery strategies". Many near-identical repos exist ([rohanpagadala](https://github.com/rohanpagadala/Smart-Loan-Recovery-System-with-Machine-Learning), [Ayushix17](https://github.com/Ayushix17/Smart-Loan-Recovery-System), [wannabes48/intellidebt](https://github.com/wannabes48/intellidebt)). They appear to derive from a widely copied tutorial "Smart Loan Recovery System with Machine Learning" ([mirror](https://kishnakushwaha.github.io/my_ai_portfolio/articles/smart-loan-recovery-system-with-machine-learning.html)). ⚠ The original author is unverified. |
| [wannabes48/intellidebt](https://github.com/wannabes48/intellidebt) | 3 | 2026-05 | Random Forest [[G4 Collecting the Money#Risk Score and Scorecard\|risk score]], risk dashboards, SMS and email [[G4 Collecting the Money#Nudge\|nudges]] where low risk gets a "gentle nudge" and high risk an "[[G4 Collecting the Money#Escalation\|escalated]] warning" plus a PDF [[G4 Collecting the Money#OTS (One-Time Settlement)\|settlement]] offer. This is almost exactly the obvious idea. |
| [Lejit-AI/lejit-npa-prototype](https://github.com/Lejit-AI/lejit-npa-prototype) | 0 | 2026-07 | **IDBI Innovate 2026** submission. It gives a deterministic, explainable 0–100 recoverability score, a default analysis, legal notice drafting ([[G4 Collecting the Money#SARFAESI Act\|SARFAESI]] §13(2), Demand-cum-Recall) and a maker-checker approval flow. It focuses on legal recovery in [[G1 Money and Loans#Secured and Unsecured Loans\|secured]] lending, not field or digital collections. |
| [vasu-devs/Vaani](https://github.com/vasu-devs/Vaani) | 8 | 2026-11 | A voice AI debt-collection negotiator built on LiveKit, Groq and Deepgram, with personas. |
| [Madhuarvind/AK-Finserv ("Vasool Drive")](https://github.com/Madhuarvind/AK-Finserv) | 6 | 2026-09 | A Tamil-first [[G2 Who Lends and Who Sets the Rules#Microfinance\|microfinance]] collections app in Flutter. It has biometric security, ML "problem loan" flagging and an NL admin analyst. |
| [LogicMason5/AI-Native-Collections-Platform](https://github.com/LogicMason5/AI-Native-Collections-Platform) | 21 | 2026-10 | A README-only description of Skit.ai with no real build. |
| [yceny/RL-project-debt-collection](https://github.com/yceny/RL-project-debt-collection) | 11 | 2025-05 | Code accompanying the Yang et al. deep-RL debt-collection paper (§4). |
| [ChedlyRebai/debt-collection-manager](https://github.com/ChedlyRebai/debt-collection-manager) | 9 | 2026-10 | A Next.js and Express debt-recovery tracker CRUD app. |
| [cjsatishvit/team3](https://github.com/cjsatishvit/team3) | 6 | 2023-10 | Auto-loan collection management (a student team). |
| [vigneshjnathan/Collection-App-for-NPA-Recovery-Agent](https://github.com/vigneshjnathan/Collection-App-for-NPA-Recovery-Agent) | 0 | 2022-05 | A collection-agent app prototype. |
| [microdev1/debt-collection-agent](https://awesome.ecosyste.ms/projects/github.com%2Fmicrodev1%2Fdebt-collection-agent) | n/a | n/a | An outbound voice agent following FDCPA rules (US). |
| [shaadclt/Conversation-Analysis-LangChain-Groq](https://github.com/shaadclt/Conversation-Analysis-LangChain-Groq) | 4 | 2025-06 | LLM analysis of loan-recovery call transcripts. |
| [priyanka-insights/loan-collection-intelligence-system](https://github.com/priyanka-insights/loan-collection-intelligence-system) | 1 | 2026-08 | NBFC collections analytics in Excel, MySQL and Power BI. |
| [[G1 Money and Loans#EMI (Equated Monthly Instalment)\|EMI]] reminder repos (e.g. [SinghSeema/LumenFinance](https://github.com/SinghSeema/LumenFinance), [varshithreddybokka4444-netizen/loancall](https://github.com/varshithreddybokka4444-netizen/loancall)) | 0 | 2026 | EMI reminder voice agents and calling backends. |

No OSS repo has meaningful traction: the most-starred relevant one has 55 stars. None I found combines field [[G4 Collecting the Money#Allocation|allocation]], offline sync, a [[G5 Paying Back#Payment Gateway|gateway]]-confirmed payment state machine and compliance enforcement.

### 1b. Devpost and other hackathon galleries
- **RecoveryFlow** (Devpost) is an AI-powered loan recovery platform for **syndicated** loans. Its write-up claims "Recovery 60% faster". https://devpost.com/software/recoveryflow-ai-powered-loan-recovery-platform. The page returned 403, so this rests on the search snippet only (⚠).
- **Keeping Loans** (Devpost) does early detection of loan risk for community banks and credit unions. https://devpost.com/software/keeping-loans
- **ProjectNudge** (AI Tinkerers Seattle) is an "AI Smart-Bucket Collections System" for insurers. https://seattle.aitinkerers.org/hackathons/h_xpmVurIO9IY/entries/ht_DePdXLpJ5KE

### 1c. Bank-sponsored hackathons and SIH
- **SBI FINNOVATION 2025 / PSB hackathon series** had a problem statement about loan [[G3 When Payments Stop#Default and Default Classification|defaulters]] "who vanish into thin air", i.e. skip-tracing. https://financialservices.gov.in/beta/sites/default/files/2025-10/State-Bank-of-India.pdf. The PDF returned 404 on fetch, so this is from the search snippet only (⚠).
- **IDBI Innovate 2026** received at least one [[G3 When Payments Stop#NPA (Non-Performing Asset)|NPA]] recovery intelligence submission (Lejit, above).
- **PSBs Hackathon Series 2026**: Bank of India + IIT Hyderabad focused on fraud APKs, and UCO Bank on credit for thin-file borrowers. https://www.coeptech.ac.in/news-and-announcement/psbs-hackathon-series-2026/, https://onlineappl.ucoonline.bank.in/HackathonPortal/. No collections problem statement was confirmed.
- **SIH**: I found no loan-recovery or NPA problem statement in the SIH 2020 or 2025 lists I saw (https://pncnmnp.github.io/blogs/sih-problem-statements-2020.html, https://www.driems.ac.in/wp-content/uploads/2025/09/Smart-India-Hackathon_PROBLEM-STATEMENTS.pdf). ⚠ This is not exhaustive.

### 1d. What most teams build (the "obvious idea")
The pattern across the OSS projects above:
**"Train a default/risk classifier (Random Forest or XGBoost) on a Kaggle-style dataset → colour-coded risk dashboard → auto SMS/email/WhatsApp reminders tiered by risk → maybe an LLM [[G4 Collecting the Money#Tele-Calling, IVR and Voice Bots|voice bot]]."**
What they consistently miss:
1. Anything about the **field**: allocation by geography and [[G3 When Payments Stop#DPD (Days Past Due)|DPD]] [[G3 When Payments Stop#Bucket|bucket]], offline-first agent app, GPS-verified visits, cash-in-hand and receipts.
2. A **[[G5 Paying Back#Payment Confirmation|payment truth]]** layer. Reminders are sent, but nobody [[G5 Paying Back#Reconciliation|reconciles]] gateway webhooks so that "paid" means confirmed.
3. **Promise-to-pay lifecycle**: a [[G4 Collecting the Money#PTP (Promise to Pay)|PTP]] that is created, tracked as kept or broken, and escalated.
4. **Regulation as code**: calling window, notice one day before a visit, recording [[G7 Rules That Protect Borrowers#Consent and Opt-In|consent]], frequency caps, data minimisation.
5. **Causal targeting**. They score "who will default", not "whom does contacting actually change". See Tala's [[G4 Collecting the Money#Uplift and Hold-Out Group|uplift]] result in §4.
6. Explainability limited to a score, with no reason codes an agent or auditor can read. Lejit is the exception.

---

## 2. Commercial competitors

### 2a. India

| Alternative | What it does well (fair) | Real gap / weakness found | Sources |
|---|---|---|---|
| **Credgenics** (incl. **CG Collect** field app) | Broadest Indian stack: digital comms, predictive dialer, notices, litigation, field app, payments, ODR. It has ML recoverability and reachability scores, a GenAI multilingual voicebot "Swara", and claims 150+ lenders, 98M loan accounts in FY24, and FY25 revenue of ₹220 Cr. | **CG Collect** (com.credgenics.fos, 50K+ installs, 4.1★, 665 reviews) has low-star reviews about login loops, slowness and the phone heating up (see §2c). There are no independent G2 reviews. | https://credgenics.com/digital-debt-collections, https://credgenics.com/debt-collection-analytics, https://www.voiceaispace.com/tool/credgenics, https://credgenics.com/credgenics-clocks-40-growth-with-inr-220-cr-revenue-in-fy2024-25, https://www.g2.com/products/credgenics/reviews, https://play.google.com/store/apps/details?id=com.credgenics.fos |
| **Spocto X** (Yubi) | End-to-end "agentic AI" collections that has been adopted by PSBs. It claims [[G3 When Payments Stop#Bounce\|bounce]] rates cut by 25–30%, and a Central Bank of India exec reports [[G3 When Payments Stop#SMA (Special Mention Account)\|SMA]] falling from 8% to 3%. It ran a compliance framework with FACE. | All outcome evidence is press releases with no independent data. I found no public field-app reviews (⚠). | https://www.tribuneindia.com/news/business/public-sector-banks-embrace-ai-driven-debt-collection-with-spocto-x-boosting-recoveries-by-60-percent, https://www.theweek.in/wire-updates/business/2026/01/02/spocto-x-enters-strategic-partnership-with-finagle-to-deliver-agentic-ai-driven-collections.html |
| **Mobicule mCollect** | A "phygital" platform since Oct 2023. Its offline-first field app has geo-tagging, liveness face verification and cash-in-hand limits, plus [[G4 Collecting the Money#Repossession\|repossession]] and legal modules. | **mCollect Bank** (Kotak listing, 4.2★, 193 reviews) has complaints about sync failing daily. **mCollect Prime** (4.0★, 88 reviews) has complaints about being slow, data and memory hungry, battery drain and an old UI. | https://mobicule.com/solutions/field-collections/, https://www.freepressjournal.in/press-release/mobicule-launches-industrys-first-phygital-collection-platform-mcollect, https://cxotoday.com/others/5-signs-your-debt-collections-stack-was-built-for-recovery-not-for-audit-know-more-about-a-compliant-and-efficient-debt-recovery-platform/, https://play.google.com/store/apps/details?id=com.mobicule.mcollect.kmbl, https://play.google.com/store/apps/details?id=com.mobicule.mcollect.kmpl |
| **DPDzero** | Full-stack collections plus an operations service. AI segments borrowers by risk. AI voice handles low risk, human "advisors" with live AI recommendations handle high risk, and field advisors are new. It is paid only on recovery, raised a $7M Series A, and works with 30+ lenders. It claims 22% NPA reduction (vendor claim). | It is a **service business** (an agency replacement), not a tool lenders run themselves. Field work is described as recently started. | https://inc42.com/startups/can-dpdzeros-ai-bet-end-the-fear-around-debt-recovery-collections/, https://yourstory.com/2025/08/debt-collection-startup-dpdzero-raises-7m-from-gmo-blume-and-others |
| **Vymo CollectIQ** | Launched May 2025. It offers a field-agent mobile CRM, manager real-time dashboards, geo-verification and on-the-spot digital payments. Clix Capital deployed Vymo to 350+ agents in 15 states. | It entered collections only in 2025 and grew out of sales-engagement software. I found no named bank client for CollectIQ. | https://www.tribuneindia.com/news/business/vymo-launches-collectiq-to-transform-debt-collections-for-financial-institutions, https://vymo.com/press/loan-provider-clix-capital-digitizes-collections-business-with-vymo-for-improved-customer-engagement/ |
| **Gnani.ai Collect365** | Multilingual voice AI at scale. It has case studies with KreditBee, Hero FinCorp, Central Bank of India and Indian Bank, and claims 82% connectivity and a 63% [[G6 Measuring Collections#Collection Efficiency\|collection rate]] (vendor claims). | Voice-channel only, with no field or allocation layer. The metrics are self-reported. | https://gnani.ai/resources/case-studies/kreditbee-collect365-collections, https://www.gnani.ai/resources/case-studies/business-loan-nbfc-collect365-collections, https://gnani.ai/debt-collections-voice-ai |
| **Exotel** | Telephony, voicebots and WhatsApp. Piramal Finance reports WhatsApp handles over 60% of its collections. Exotel markets DND, calling-hour and consent checks. | It is a communication layer, not a case or field system. The financier in its case study is unnamed and no control group is described. | https://exotel.com/case-study/piramal-finance/, https://exotel.com/case-study/leading-financial-institution-india/, https://exotel.com/blog/rbi-compliant-ai-collections/ |
| **Gupshup** | WhatsApp and SMS "1-click bill pay" with a [[G5 Paying Back#Payment Link\|payment link]] inside the message. | Its public lending case studies cover onboarding, not collections outcomes. | https://stag-smapi.gupshup.io/developer/1-click-bill-pay, https://www.gupshup.io/resources/wp-content/uploads/2022/01/Case_Study_-_RBI_Registered_NBFC.pdf |
| **Nucleus FinnOne Neo Collections** | Incumbent LOS/LMS-integrated collections. It has classification queues, rule engines, legal, repossession and settlement workflows, 80+ APIs, and covers [[G3 When Payments Stop#Pre-Delinquency\|pre-delinquency]]. | Enterprise, rule-engine-centric. Releases come twice a year. I found no independent reviews (⚠). | https://www.nucleussoftware.com/resources/brochures/finnone-neo-collections-maximizing-loan-recoveries-while-reducing-costs/, https://appsource.microsoft.com/ms-my/product/saas/nucleussoftwareexportslimited1637667207618.finnone_neo_collections |
| **Perfios / Credit Nirvana** | Perfios acquired Credit Nirvana in Mar 2025. Credit Nirvana covers $9B+ of [[G1 Money and Loans#Portfolio\|portfolio]] and 42M accounts, and offers an Early Warning System that forecasts collections 3 months ahead plus "150+ agents" (agentic). Garner handles [[G5 Paying Back#NACH and e-NACH\|eNACH]] representation. | Vendor claims only. | https://yourstory.com/2025/03/perfios-acquires-credit-nirvana-to-strengthen-ai-driven-debt-management, https://creditnirvana.ai/ |
| **Bank in-house agent apps** (Canara Loan Recovery, IDFC FIRST SmartCollect, IDBI Collect) | Banks are digitising their own staff and partner collections. | Canara is **2.3★** and IDFC SmartCollect **3.9★ (2.65K reviews)**, with themes of login and logout loops, slowness and a bad information architecture (see §2c). | https://play.google.com/store/apps/details?id=com.canara.loanrecovery, https://play.google.com/store/apps/details?id=com.idfcfirstbank.smartcollect, https://play.google.com/store/apps/details?id=com.idbibank.idbi_collect |
| **Vertisystem, Kalolytic, Lentra (collections), Mintifi, Haptik (collections bot)** | n/a | ⚠ **Could not verify** any collections product for these names. Mintifi is, as far as I know, a supply-chain lender, not a collections vendor, so do not cite it as a competitor. | — |

### 2b. Global

| Alternative | Does well | Gap | Sources |
|---|---|---|---|
| **TrueAccord** (US) | ML-driven, digital-first, consumer-friendly collections with personalised channel and timing. Its own blog covers its ML. | US/FDCPA-centric. Wired reported 94 CFPB complaints from 2014 (date unclear), against which the company cited contact with about 4M consumers. No India presence. | https://blog.trueaccord.com/2021/12/how-trueaccord-embraces-machine-learning-to-create-positive-consumer-experiences-in-debt-collections/, https://wirednews.pages.dev/story/silicon-valley-algorithms-for-debt-collection |
| **Collectly** (US) | Healthcare patient-billing AI agent "Billie", 20+ EHR integrations. TechCrunch reports a 75% average increase in collections. | Healthcare-only. One Capterra reviewer notes payments are not always applied correctly. | https://techcrunch.com/2023/07/20/collectly-healthcare-bills-fintech, https://capterra.com/p/174375/Collectly/reviews/ |
| **C&R Software Debt Manager** | Cloud-native end-to-end platform covering pre-collections, recovery, debt sale, vendor management and repossession, with no-code workflows. | Capterra 3.0/5 from a few reviews. Pricing is not public. | https://www.g2.com/sellers/c-r-software, https://www.capterra.com/p/10007100/Debt-Manager/ |
| **Experian PowerCurve Collections** | Customisable strategy and decisioning, with adaptive learning. | FitGap says deployment needs "substantial time, resources, and specialized expertise" and may be overkill for small lenders (third-party ⚠). | https://www.experian.co.za/business/optimise-collections/Seamlessly-manage-all-your-collections-needs, https://us.fitgap.com/products/powercurve-collections |
| **FICO Debt Manager** | An established enterprise suite. G2 shows 4.4 from 7 reviews. | No review text was retrievable (⚠). | https://g2.com/products/fico-debt-management-solutions/reviews |

### 2c. Play Store: field-collection agent apps, low-star review themes
Fetched 2026-11-09 from listing pages (en_IN). Ratings and counts come from the listing. Reviews are verbatim excerpts.

| App (package) | Rating · installs · reviews | Low-star excerpts |
|---|---|---|
| CG Collect: Credgenics (com.credgenics.fos) | 4.1 · 50K+ · 665 | 2★ Jan 2026: "not logging in… keeps loading and then returns back to the same login interface". 1★ Aug 2026: "Not fast… Mobile Phone Veryy Hot". 1★ Mar 2025: "asking update… but update not available at play store" |
| mCollect Bank: Mobicule (com.mobicule.mcollect.kmbl) | 4.2 · 10K+ · 193 | 1★ Aug 2025: "everyday get issue at the time of sync… also need screenshot facility" |
| mCollect Prime: Mobicule (com.mobicule.mcollect.kmpl) | 4.0 · 5K+ · 88 | 1★ May 2026: "too slow and so much data and memory consumption". 1★ Jun 2026: "Consums a lot of battery and the ui is very old". 2★ Oct 2025: "showing continuously that app is not responding" |
| MyFIRST Partner SmartCollect: IDFC FIRST (com.idfcfirstbank.smartcollect) | 3.9 · n/a · 2.65K | 1★ Aug 2026: "logs me out repeatedly… training videos also have to be played repeatedly". 2★ Sep 2026: "each time we need to clear memory very slow". 1★ Oct 2026: wants collected amount to auto-zero once paid ("Frustrated!") |
| Canara Loan Recovery (com.canara.loanrecovery) | 2.3 · 10K+ · 104 | 1★ Aug 2026: "unable to login at all. biometric login should be there". 1★: "Everytime fresh login with otp is required". 1★: "real-time recovery is not visible… SWL, NPA and SMA are placed under separate tabs… logs out too quickly" |
| Collections PWR: for employees (com.pwr.collections) | 4.5 · n/a · 539 | 1★ Sep 2026: an FOS agent [[G4 Collecting the Money#Dispute\|disputes]] "a ₹39,000 cash payment/collection that has been shown under my name". 5★ (with complaints) Aug 2026: "not moving into PTP after dispo. payment status not updating live" |
| IDBI Collect (com.idbibank.idbi_collect) | 4.1 · 10K+ · 75 | 1★: "Third class app… Not recommaned". 1★: "This not useful. Wasting time." |
| CF Collections: Capital Float (borrower-facing) | 2.9 · 50K+ · 219 | 1★ Apr 2020: "Repeated phone calls early morning every day… they call 3 times everyday until you pick up… auto debit… executed successfully every month. Why can't they just send a sms." |

**Themes** (sample is small, so treat these as directional):
1. **Auth friction**: login loops, forced OTP re-login and fast auto-logout (CG Collect, Canara, IDFC).
2. **Sync failure** and stale status: daily sync errors (mCollect Bank), and payment status and PTP not updating after a disposition (PWR).
3. **Performance on low-end phones**: slow, "not responding", heavy memory and data use, battery drain, phone heating (mCollect Prime, CG Collect, IDFC).
4. **Trust and attribution of cash**: a [[G5 Paying Back#Cash Collection Rules|cash collection]] wrongly attributed to an agent (PWR). This argues for receipts tied to gateway confirmation.
5. **Information architecture**: the portfolio is split across tabs with no real-time recovery view (Canara).
6. **Borrower side**: over-contacting customers who are already on [[G5 Paying Back#Auto-Debit and Mandate|auto-debit]] (Capital Float). This is a direct argument for frequency caps and suppression once a mandate succeeds.

---

## 3. The manual workaround today

- Agencies "typically receive borrower data in the form of unprotected excel files". One lender may use "anywhere from a dozen to hundreds" of agencies. Payouts run about 2–5% of dues for DPD 7–30, up to 40–60% for DPD 180+. Offline portfolio efficiency is about 12–15%. For DPD 90+, "digital just doesn't cut it". https://fintechinside.substack.com/p/eightyeight
- DPDzero's CEO says third-party agencies are small, often 30–100 agents, work from **Excel sheets or dialers**, and that about **60% of their activity is manual**. He calls the industry "completely fragmented and unorganised" with "no technology and no transparency". https://inc42.com/startups/can-dpdzeros-ai-bet-end-the-fear-around-debt-recovery-collections/
- LeadSquared marketing says "Most NBFCs are still running collections on Excel, disconnected dialers, and gut feel" (vendor claim). https://www.leadsquared.com/debt-collection-platform/
- Agency workflow: a monthly data share from the lender, assignment to agents, field visits marked in the vendor's app, and cash collection policy varying by agency. https://sangamcrm.com/blog/working-of-debt-collection-agency/
- WhatsApp: Piramal Finance says WhatsApp handles over 60% of collections (Exotel). https://exotel.com/case-study/piramal-finance/. I found **no primary source** describing WhatsApp *groups* as the agent-coordination tool. ⚠ unverified, though it is widely believed.
- Earlier context on the shadowy agency model: https://www.bloombergquint.com/amp/bq-blue-exclusive/loan-recovery-agents-operating-amid-many-shades-of-grey (headline only, not read in full).

---

## 4. Research papers

| Paper | Year / venue | Link | Takeaway for RecoverIQ |
|---|---|---|---|
| Sancarlos et al., "Towards a data-driven debt collection strategy based on an advanced ML framework" | 2023, arXiv 2311.06292 | https://arxiv.org/abs/2311.06292 | A propensity-to-pay and expected-cash-flow pipeline that **selects models by calibration** (ECE, proper scoring rules). It reports beating industry strategies on real debt data. Use calibrated probabilities, not raw scores. |
| Yang et al., "When Less Is More? Deep RL-Based Optimization of Debt Collection" | 2023, SSRN 4488673 | https://papers.ssrn.com/abstract=4488673 (code: https://github.com/yceny/RL-project-debt-collection) | Deep RL on microloan collections cut "harsh" actions by **49% ([[G1 Money and Loans#Instalment\|installment]] level) and 60% (loan level)**. The policy uses few actions early and escalates late. This supports a fairness argument: you can recover as much while being less harsh. |
| Cao & Zhu, "Personalized [[G4 Collecting the Money#Next-Best Action\|next-best action]] recommendation with multi-party interaction learning" | 2022, PLoS One 17(1) | https://pmc.ncbi.nlm.nih.gov/articles/PMC8794143 | A reinforced coupled RNN recommends the next-best debt-collection action, tested on 5 years of Australian government agency data. It reports about 21% higher average reward lift than Wide & Deep. |
| Tala, "Helping late borrowers repay with uplift modeling" | 2021, practitioner write-up (not peer-reviewed) | https://tala.co/blog/2021/01/14/helping-late-borrowers-repay-with-uplift-modeling/ | A randomised call vs no-call test plus an S-learner uplift model. The top 10% by revenue uplift captured over half of the incremental revenue, and **only the top 50% were profitable to call**. A 5% call and 5% hold-out stay permanently in production. This is the template for the "learning loop". |
| Chehrazi, Glynn & Weber, "Dynamic Credit-Collections Optimization" | 2019, Management Science 65(6) | https://pubsonline.informs.org/doi/full/10.1287/mnsc.2018.3070 | [[G3 When Payments Stop#Delinquency\|Delinquent]]-account repayments are modelled as a self-exciting point process, giving an optimal policy for when and how hard to intervene. This is the theory behind escalation timing. |
| Abe et al., "Optimizing Debt Collections Using Constrained Reinforcement Learning" | 2010, KDD (pre-2019, classic) | https://www.academia.edu/271852/Optimizing_Debt_Collections_Using_Constrained_Reinforcement_Learning | A constrained MDP where legal rules are encoded as constraints. It was deployed at NY State tax authority with about $100M of savings projected over 3 years. Precedent for "regulation as constraints in the policy". |
| SAS, "Optimizing Collection Strategies with SAS Intelligent Decisioning" | 2020, SAS Global Forum paper | https://support.sas.com/resources/papers/proceedings20/4301-2020.pdf | Industry "Action Scoring / Next Best Action" that recommends randomised channel experiments to measure each action's effect. |
| Survival and cure literature (supporting) | various | https://arxiv.org/pdf/1912.10828 (Appel et al. 2019, invoice payment and survival), https://www.arxiv.org/pdf/1805.11804 (Boutchaktchiev 2018, Markov and survival [[G6 Measuring Collections#Cure Rate\|cure rates]] for NPLs) | Models time-to-pay and cure rates. I found **no 2020–2026 peer-reviewed paper** specifically on survival or cure models for *post-delinquency* collections (⚠ gap). |

---

## 5. Differentiator candidates (each tied to a gap found)

1. **Compliance-by-construction engine timed to the 1 Jan 2027 RBI directions.** It blocks any contact outside 08:00–19:00, sends the visit notice to the borrower a day in advance with the agency, agent ID and grievance officer, attaches recording consent, keeps an evidence pack for 6 months, and shows only the [[G7 Rules That Protect Borrowers#Data Masking|masked]] minimum data to the agent. *Gap:* the directions take effect in the hackathon month (corplawupdates), and the OSS projects reviewed enforce none of this (§1d).
2. **Payment-truth state machine.** "Paid" only after a gateway webhook confirms it. The receipt is generated from the webhook, and reminders are suppressed automatically once payment or auto-debit is confirmed. *Gap:* PWR reviews ("payment status not updating live", a disputed ₹39,000 cash attribution), IDFC ("collected… should be zero"), and Capital Float's borrower annoyed by calls despite successful auto-debit. The directions also require prompt receipts.
3. **Offline-first, low-end-phone agent app** with an outbox and conflict-safe sync, a long-lived device-bound session or biometric unlock instead of repeated OTP, and battery-aware GPS stamping. *Gap:* the low-star themes on CG Collect, mCollect, Canara and IDFC (§2c).
4. **Uplift ("persuadability") targeting plus a permanent hold-out as the learning loop**, rather than plain default risk. *Gap:* the obvious idea scores risk, while Tala shows only about 50% of borrowers are profitable to contact and the top 10% capture over half the value.
5. **"Less harsh, same recovery" fairness KPI.** Track contacts per rupee recovered and harsh-action rate per agent, and show them on the [[G6 Measuring Collections#Agent Performance and Fair Leaderboards|leaderboard]] so agents are not ranked on [[G6 Measuring Collections#Recovery Rate|recovery rate]] alone. *Gap/evidence:* Yang et al. show 49–60% fewer harsh actions with RL. The 2022 RBI framing noted the regulator wanted agents paid on service and borrower satisfaction, not just recovery rate (secondary source: https://sangamcrm.com/blog/working-of-debt-collection-agency/ via search summary ⚠).
6. **Explainable reason codes on every score**, readable by agent and auditor. *Gap:* only Lejit among the OSS projects is explicitly explainable, and incumbents market "AI scores" without published explanations (⚠ for incumbents).
7. **PTP lifecycle that closes the loop automatically**: kept or broken status is determined from the gateway, and a broken promise escalates. *Gap:* the PWR review "not moving into PTP after dispo".
8. **Single-screen portfolio view** for the field officer (SMA, NPA and dues together, live recovery). *Gap:* the Canara review about tabs being split.

---

## 6. Could not verify / open items
- Whether **geo-tagged field visits** are in the *final* 6 Aug 2026 RBI directions or only the draft.
- Any collections product from **Vertisystem, Perfios Kalolytic, Lentra, Mintifi, Haptik**.
- Full text of **SBI FINNOVATION 2025** "Detecting Loan…" (PDF 404) and the **RecoveryFlow** Devpost page (403).
- Spocto X and Vymo CollectIQ field-app Play Store reviews (no listing found).
- Primary evidence of **WhatsApp groups** used for agent coordination.
- RBI ombudsman complaint totals for 2024–25.
- Any 2020–26 paper on survival or cure models specifically for post-delinquency collections.
- All vendor outcome metrics (Spocto 60%, DPDzero 22%, Gnani 63%, and so on) are self-reported.
- The Play Store review sample is about 3 reviews per app, taken from the listing page. An automated pull of hundreds of reviews was blocked in this environment.
