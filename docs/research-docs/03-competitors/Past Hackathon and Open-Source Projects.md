---
type: research
status: researching
owner: AI
updated: 2026-12-01
tags: [competitor, prior-art]
---

# Past Hackathon and Open-Source Projects

> **Status: researching (drafted by AI, pending teammate review).** Maps prior student, hackathon, and open-source loan-recovery builds from [[Research Report#Past hackathon and open-source projects|Research Report › Past projects]] and [[02 Landscape and Prior Art#1. Past hackathon, student and open-source projects|02 Landscape and Prior Art §1]], plus global digital-collections reference points.

## Projects

### 1. GitHub open-source repositories (searched 2026-11-09)

No open-source debt-collections repo showed meaningful ecosystem traction — the highest-starred relevant project has **55 stars** [[02 Landscape and Prior Art]].

| Project | Stars / updated | What it builds | What it misses vs RecoverIQ | Source |
|---|---|---|---|---|
| **DavieObi/Smart-Loan-Recovery-System** (+ tutorial forks `rohanpagadala`, `Ayushix17`) | 55★ · 2026-04 | ML default-risk classifier, borrower segmentation, suggested "tailored recovery strategies" (appears derived from a widely copied tutorial) | No field app, offline sync, payment gateway confirmation, PTP lifecycle, or RBI compliance enforcement | [[Research Report#^src-35\|35]][[Sources#^src-151\|151]][[Sources#^src-152\|152]] |
| **wannabes48/intellidebt** | 3★ · 2026-05 | Random Forest [[G4 Collecting the Money#Risk Score and Scorecard\|risk score]], dashboard, SMS/email nudges (low risk = gentle, high risk = escalated warning) + PDF [[G4 Collecting the Money#OTS (One-Time Settlement)\|OTS]] offer | Almost the textbook "obvious idea": no field layer, no gateway truth, no audit trail | [[Research Report#^src-36\|36]] |
| **Lejit-AI/lejit-npa-prototype** (IDBI Innovate 2026) | 0★ · 2026-07 | Deterministic **explainable 0–100 score**, default analysis, [[G4 Collecting the Money#SARFAESI Act\|SARFAESI]] §13(2) / recall notice drafting, maker-checker approval | Focused on secured-lending legal recovery; no field app, digital nudges, or payment confirmation | [[Research Report#^src-37\|37]] |
| **vasu-devs/Vaani** | 8★ · 2026-11 | LLM voice debt-collection negotiator (LiveKit, Groq, Deepgram) with personas | Single voice channel; raises [[Compliance Rules Register#CR-02 Call recording and retention\|call recording (CR-02)]] and [[Compliance Rules Register#CR-06 No harsh methods\|harsh-conduct (CR-06)]] compliance concerns | [[Research Report#^src-38\|38]] |
| **Madhuarvind/AK-Finserv** ("Vasool Drive") | 6★ · 2026-09 | Tamil-first [[G2 Who Lends and Who Sets the Rules#Microfinance\|microfinance]] Flutter app with biometric security, ML "problem loan" flag, and NL admin query | Single language/vertical; no dynamic multi-channel triage, gateway webhook truth, or RBI compliance gate | [[Research Report#^src-39\|39]] |
| **LogicMason5/AI-Native-Collections-Platform** | 21★ · 2026-10 | README-only summary of Skit.ai with no working build | Not an implementation | [[Sources#^src-152\|152]] |
| **yceny/RL-project-debt-collection** | 11★ · 2025-05 | Code accompanying Yang et al. (2023) deep-RL debt-collection paper (cut harsh actions 49–60% in microloan simulations) | Research simulation code only, not a product | [[Research Report#^src-41\|41]][[Sources#^src-153\|153]] |
| **ChedlyRebai/debt-collection-manager** | 9★ · 2026-10 | Next.js + Express CRUD debt-recovery tracker | Basic CRUD only; no ML, field app, payments, or compliance | [[Sources#^src-152\|152]] |
| **cjsatishvit/team3** | 6★ · 2023-10 | Student auto-loan collection manager | Narrow CRUD scope | [[Sources#^src-152\|152]] |
| **shaadclt/Conversation-Analysis-LangChain-Groq** | 4★ · 2025-06 | LLM analysis of loan-recovery call transcripts | Transcript analytics utility only | [[Sources#^src-152\|152]] |
| **priyanka-insights/loan-collection-intelligence-system** | 1★ · 2026-08 | NBFC collections BI in Excel, MySQL, Power BI | Static BI dashboard only | [[Sources#^src-152\|152]] |
| **vigneshjnathan/Collection-App-for-NPA-Recovery-Agent** | 0★ · 2022-05 | Early agent-app prototype | No offline outbox, gateway webhooks, or scoring | [[Sources#^src-152\|152]] |
| **Voice/reminder scripts** (`microdev1/debt-collection-agent`, `SinghSeema/LumenFinance`, `varshithreddybokka4444-netizen/loancall`) | 0–n/a · 2026 | Outbound US-FDCPA or EMI-reminder calling bots | Single channel; US rules or simple reminders without case/field lifecycle | [[Sources#^src-152\|152]] |

### 2. Hackathon galleries and Indian bank hackathons

- **RecoveryFlow** (Devpost): AI-powered loan recovery platform for syndicated loans claiming "Recovery 60% faster" *(⚠ HTTP 403 on fetch; search snippet only)* [[Sources#^src-154|154]].
- **Keeping Loans** (Devpost): Early risk detection for community banks and credit unions rather than post-delinquency field recovery [[Sources#^src-155|155]].
- **ProjectNudge** (AI Tinkerers Seattle): "AI Smart-Bucket Collections System" built for insurers [[Sources#^src-156|156]].
- **SBI FINNOVATION 2025 / PSB Hackathon series:** Featured a skip-tracing problem statement on loan defaulters who vanish *(⚠ PDF returned HTTP 404 on fetch; search snippet only)* [[Sources#^src-157|157]].
- **IDBI Innovate 2026:** Produced `Lejit` (above) on legal NPA recovery [[Research Report#^src-37|37]].
- **PSBs Hackathon Series 2026:** Confirmed Bank of India + IIT Hyderabad (fraud APKs) and UCO Bank (credit for thin-file borrowers); no collections statement confirmed [[Sources#^src-158|158]].
- **Smart India Hackathon (SIH):** No loan-recovery or NPA problem statement found in the 2020 and 2025 lists checked *(⚠ check not exhaustive)* [[Sources#^src-159|159]].

### 3. Global digital-collections reference points (out of India market)

Global platforms in [[02 Landscape and Prior Art#2b. Global|02 Landscape and Prior Art §2b]] reinforce the same lessons from non-Indian markets:
- **TrueAccord (US):** ML-driven consumer-friendly digital channel/timing optimization [[Sources#^src-143|143]], though Wired noted 94 CFPB complaints (against ~4M consumers contacted) [[Sources#^src-144|144]]. US FDCPA focus, no India field/UPI presence.
- **Collectly (US):** Healthcare patient-billing AI agent with 20+ EHR integrations (TechCrunch reported 75% collections increase), though a Capterra review flags payments not always applied correctly [[Sources#^src-145|145]][[Sources#^src-146|146]].

## What most teams build

Across the GitHub and hackathon projects above, student teams converge on one predictable **"obvious idea"** [[02 Landscape and Prior Art]]:

> **Train a default classifier (Random Forest / XGBoost) on a Kaggle-style dataset → show a colour-coded risk dashboard → trigger risk-tiered SMS/email/WhatsApp reminders → optionally tack on an LLM voice bot.** [[Research Report#4. Landscape and prior art|Research Report §4]][[02 Landscape and Prior Art]]

### Six capabilities rival teams consistently miss

1. **Field operations & offline resilience:** Pin-code + DPD [[G4 Collecting the Money#Allocation|allocation]] ([[R04 Allocation|R4]]), an offline-first field app with visible outbox sync ([[R05 Agent Mobile App|R5]], [[R07 Offline Capability|R7]], [[Differentiator Register#D5 Field-Proof App|D5]]), GPS check-in stamping ([[R06 Visit and Location Tracking|R6]]), and cash receipts ([[R09 Payment Collection and Receipt|R9]]) [[02 Landscape and Prior Art]].
2. **Payment-truth state machine:** Marking a case `PAID` **only** via deduplicated gateway webhooks ([[R10 Payment Confirmation|R10]], [[Differentiator Register#D2 Payment Truth|D2]]), instead of sending payment links with no webhook reconciliation [[02 Landscape and Prior Art]].
3. **Closed-loop PTP lifecycle:** Tracking created → kept / partially kept / broken [[G4 Collecting the Money#PTP (Promise to Pay)|PTPs]] driven by confirmed payments, with automated broken-promise escalation and dispute routing ([[R11 Promise-to-Pay and Escalation|R11]]) [[02 Landscape and Prior Art]].
4. **Regulation as enforced code:** Hard-enforcing the **1 Jan 2027** [[G7 Rules That Protect Borrowers#RBI Recovery-Agent Directions 2026|RBI directions]] ([[Compliance Rules Register#CR-01 Contact window|08:00–19:00 window]], [[Compliance Rules Register#CR-03 Pre-visit notice|24 h pre-visit notice]], [[Compliance Rules Register#CR-02 Call recording and retention|6-month call recording retention]], [[Compliance Rules Register#CR-04 Certified agents only|IIBF agent filter]], [[Compliance Rules Register#CR-06 No harsh methods|per-borrower frequency caps]]) and producing a hash-chained evidence pack ([[R15 Audit and Compliance|R15]], [[Differentiator Register#D1 Compliance Guard|D1]]) [[02 Landscape and Prior Art]].
5. **Uplift / hold-out learning loop:** Scoring *who will default* instead of measuring whether contact actually helps, with a permanent random hold-out and manager-approved weight updates ([[R14 Learning Loop|R14]]) [[Research Report#^src-43|43]][[02 Landscape and Prior Art]].
6. **Plain-language explainability:** Only `Lejit` (among OSS projects) gives human-readable reasons; most emit raw probabilities without agent- and auditor-readable reason codes ([[R02 Risk Scoring and Ranked Queue|R2]], [[Differentiator Register#D8 Plain-Language Reason Codes|D8]]) [[02 Landscape and Prior Art]].

### Quality & bonus requirements (`R21`–`R24`) across prior art

- **[[R21 Shared Case Record|R21]] Shared Case Record:** **Missed.** Tutorial CRUD/dashboard apps (`Smart-Loan-Recovery-System`, `intellidebt`, `debt-collection-manager`) lack a mobile field app, while standalone mobile prototypes (`Vasool Drive`, `Collection-App-for-NPA-Recovery-Agent`) lack a synchronized multi-role case ledger [[Research Report#^src-35|35]][[Research Report#^src-36|36]][[Research Report#^src-39|39]][[Sources#^src-152|152]].
- **[[R22 Mobile-First Auditable Scalable|R22]] Mobile-First Auditable Scalable:** **Missed.** No open-source project combines mobile-first field execution, hash-chained compliance auditability, and a multi-branch/multi-portfolio rollout architecture [[02 Landscape and Prior Art]].
- **[[R23 Prototype and Pilot-to-Scale|R23]] Prototype and Pilot-to-Scale:** **Partly / mostly missed.** Several repos are README-only (`LogicMason5`) or research/analysis scripts (`yceny`, `shaadclt`, `priyanka-insights`) rather than runnable end-to-end prototypes with a credible branch-pilot rollout path [[Sources#^src-152|152]][[Sources#^src-153|153]].
- **[[R24 AI-Driven Approach|R24]] AI-Driven Approach:** **Partly covered.** Many OSS projects use basic Kaggle-trained classifiers (`Smart-Loan-Recovery-System`, `intellidebt`) or standalone LLM voice/transcript demos (`Vaani`, `shaadclt`) [[Research Report#^src-35|35]][[Research Report#^src-36|36]][[Research Report#^src-38|38]][[Sources#^src-152|152]], whereas `Lejit` explicitly builds deterministic explainable scoring (`0–100`) [[Research Report#^src-37|37]]. None combines calibrated/explainable scoring, multilingual field voice-note STT, sentiment mapping, and a manager-reviewed learning loop [[02 Landscape and Prior Art]].

## Open questions

- [ ] Can we inspect any public GitHub repos from recent 2025–2026 Indian banking hackathons (e.g., SBI x GFF entries) to confirm whether any student build combined offline field sync with RBI 2026 rules?

## Sources

- [[Research Report#Past hackathon and open-source projects|Research Report › Past projects]] (`^src-35`–`^src-43`)
- [[02 Landscape and Prior Art#1. Past hackathon, student and open-source projects|02 Landscape and Prior Art §1]]
- [[Sources#^src-143|143]]–[[Sources#^src-159|159]]
