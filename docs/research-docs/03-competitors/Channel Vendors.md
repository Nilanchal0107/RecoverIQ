---
type: competitor
status: researching
owner: AI
updated: 2026-12-01
tags: [competitor]
---

# Channel Vendors

> **Status: researching (drafted by AI, pending teammate review).** Expands the stub copied from [[Research Report#Competitor table|Research Report › Competitor table]] and [[02 Landscape and Prior Art]].

## 1. Snapshot

- **Covers:** Communication-layer vendors used in Indian collections — **Gnani.ai (`Collect365`)**, **Exotel**, and **Gupshup** [[Research Report#^src-31|31]][[Research Report#^src-32|32]][[Sources#^src-129|129]]–[[Sources#^src-134|134]]
- **Does well:** High-scale multilingual voicebots (40+ languages on Gnani; Razorpay MCP in-call payments), cloud telephony/[[G7 Rules That Protect Borrowers#1600 and 140 Number Series|1600-series]] calling/DND checks (Exotel), and WhatsApp/RCS/SMS 1-Click [[G5 Paying Back#UPI (Unified Payments Interface)|UPI]] Bill Pay (Gupshup) [[Sources#^src-129|129]][[Sources#^src-132|132]][[Sources#^src-133|133]][[Sources#^src-160|160]][[Sources#^src-161|161]]
- **Real gap:** **Communication pipes only** — no persistent loan-case management, no risk-scored work queue, no pin-code/DPD [[G4 Collecting the Money#Allocation|allocation]], no offline [[G4 Collecting the Money#Field Agent|field agent]] app, and no GPS visit verification [[Research Report#^src-31|31]][[02 Landscape and Prior Art]]; case-study metrics lack control groups
- **Our edge:** Messaging and voice channels sit inside one [[R21 Shared Case Record|shared case record (R21)]] connected end-to-end to risk scoring ([[R02 Risk Scoring and Ranked Queue|R2]]), field allocation ([[R04 Allocation|R4]]), offline field execution ([[R05 Agent Mobile App|R5]]–[[R07 Offline Capability|R7]]), and webhook payment truth ([[R10 Payment Confirmation|R10]])
- **Evidence:** [[Research Report#^src-31|31]][[Research Report#^src-32|32]][[Sources#^src-129|129]]–[[Sources#^src-134|134]][[Sources#^src-160|160]][[Sources#^src-161|161]]

## 2. Product and how it works

Indian lenders frequently plug communication CPaaS/voice-AI vendors into an existing CRM or dialer stack rather than buying a full collections platform [[02 Landscape and Prior Art]]:

- **Gnani.ai (`Collect365`):** Conversational Voice AI across 40+ Indian languages and dialects [[Research Report#^src-32|32]]. Integrates with Razorpay via Model Context Protocol (MCP) so voicebots can generate dynamic [[G5 Paying Back#Payment Link|payment links]] or trigger UPI Collect requests during a live call, while enforcing SOC 2 Type II / GDPR controls [[Sources#^src-129|129]].
- **Exotel:** Cloud telephony and omnichannel contact-center platform covering pre-delinquency, early, and late-stage reminders via voicebots, human-agent handoffs ("Harmony"), SMS, and WhatsApp Business [[Sources#^src-131|131]][[Sources#^src-160|160]]. Markets automated DND scrubbing, calling-hour enforcement, and consent checks [[Sources#^src-132|132]].
- **Gupshup:** Conversational messaging platform offering **1-Click Bill Pay** across WhatsApp, RCS, SMS, and Truecaller Verified Business Chat, parsing bill/EMI dues and embedding clickable UPI payment triggers inside the chat thread [[Sources#^src-133|133]][[Sources#^src-161|161]].

## 3. Customers and pricing

- **Customers & self-reported outcomes:**
  - **Gnani.ai:** Case studies with KreditBee, Hero FinCorp, Central Bank of India, and Indian Bank; self-reports 82% connectivity and a 63% [[G6 Measuring Collections#Collection Efficiency|collection rate]] (vendor claims, no control group) [[02 Landscape and Prior Art]][[Sources#^src-129|129]][[Sources#^src-130|130]].
  - **Exotel:** Piramal Finance reports WhatsApp handles over 60% of its collections via Exotel (self-reported); another unnamed leading Indian financial institution case study describes no control group [[Research Report#^src-31|31]][[Sources#^src-131|131]].
  - **Gupshup:** Public lending case study covers an RBI-registered NBFC for onboarding/servicing rather than audited collections recovery lift [[Sources#^src-134|134]].
- **Pricing:** Usage-based messaging/telephony/voice-AI API pricing (per minute, per template/SMS session, or enterprise seat + traffic commitment); exact collections contract rates are custom. Note that commercial SMS requires [[Compliance Rules Register#CR-11 SMS template registration|DLT registration (CR-11)]] and WhatsApp carries [[Compliance Rules Register#CR-12 WhatsApp debt-collection ban|Meta policy restrictions (CR-12)]].

## 4. Coverage of our requirements

_Ratings evaluate channel vendors as standalone alternatives to RecoverIQ (not as plug-in adapters inside a larger stack)._

| Requirement | Has it? | Evidence |
|---|---|---|
| [[R01 Case Intake\|R1]] Case Intake | partly | Accepts campaign lists/contact payloads via API or CSV [[Research Report#^src-31\|31]], not a persistent loan-case ledger |
| [[R02 Risk Scoring and Ranked Queue\|R2]] Risk Scoring and Ranked Queue | no | Relies on upstream lender CRM/LMS for delinquency risk scoring |
| [[R03 Channel Decision\|R3]] Channel Decision | partly | Runs bucket/timing outreach sequences inside telephony/messaging [[Sources#^src-132\|132]], but lacks field-vs-digital risk routing |
| [[R04 Allocation\|R4]] Allocation | no | Routes calls to bots or call-center queues; no pin-code/DPD field-agent allocation |
| [[R05 Agent Mobile App\|R5]] Agent Mobile App | no | No field recovery agent mobile app |
| [[R06 Visit and Location Tracking\|R6]] Visit and Location Tracking | no | No field visit GPS/timestamp check-in |
| [[R07 Offline Capability\|R7]] Offline Capability | no | Cloud-hosted communication APIs only; no offline mobile persistence |
| [[R08 Digital Nudges\|R8]] Digital Nudges | yes | Core capability: SMS, WhatsApp, RCS, IVR, voicebots, calling-window and DND/consent checks [[Research Report#^src-31\|31]][[Sources#^src-132\|132]][[Sources#^src-133\|133]] |
| [[R09 Payment Collection and Receipt\|R9]] Payment Collection and Receipt | yes | In-call UPI links/collect (Gnani + Razorpay) and 1-click chat UPI bill pay (Gupshup) [[Sources#^src-133\|133]] |
| [[R10 Payment Confirmation\|R10]] Payment Confirmation | partly | Tracks link payment status in session, but does not own the lender's loan-ledger state machine |
| [[R11 Promise-to-Pay and Escalation\|R11]] Promise-to-Pay and Escalation | partly | Voicebots capture PTP intent and pass transcripts to CRM [[Research Report#^src-32\|32]]; broken-PTP/dispute SLAs reside outside |
| [[R12 Dashboards\|R12]] Dashboards | partly | Shows connectivity, call, and delivery analytics [[Sources#^src-129\|129]]; lacks ageing, field activity, and cost-per-recovery BI |
| [[R13 Agent Leaderboard\|R13]] Agent Leaderboard | no | Call-center supervision only; no field-agent fair leaderboard |
| [[R14 Learning Loop\|R14]] Learning Loop | partly | Bot/campaign A/B optimization, not explainable loan-risk score retraining |
| [[R15 Audit and Compliance\|R15]] Audit and Compliance | partly | Exotel offers calling-hour, DND, and consent checks + call recording [[Sources#^src-132\|132]]; lacks 24 h visit notice ([[Compliance Rules Register#CR-03 Pre-visit notice\|CR-03]]), IIBF gating ([[Compliance Rules Register#CR-04 Certified agents only\|CR-04]]), and field evidence packs |
| [[R16 Security and Privacy\|R16]] Security and Privacy | partly | Number masking in cloud telephony + SOC 2 claims [[Sources#^src-132\|132]]; lender still owns case-level DPDP masking/retention |
| [[R17 Role Permissions\|R17]] Role Permissions | no | Contact-center admin/supervisor permissions only, not 4-tier lender hierarchy |
| [[R18 Default Classification\|R18]] Default Classification | no | Does not classify loan defaults |
| [[R19 Sentiment View\|R19]] Sentiment View | partly | Voicebots detect call tone/intent [[Research Report#^src-32\|32]]; no geographic city/state borrower sentiment map |
| [[R20 Borrower Note Capture\|R20]] Borrower Note Capture | partly | Transcribes phone calls [[Research Report#^src-32\|32]]; no offline field-agent multilingual voice-note capture |
| [[R21 Shared Case Record\|R21]] Shared Case Record | no | Communication pipes only; case state lives in the lender's separate CRM/LMS rather than one unified case record [[02 Landscape and Prior Art]] |
| [[R22 Mobile-First Auditable Scalable\|R22]] Mobile-First Auditable Scalable | partly | High-scale cloud messaging/telephony APIs [[Sources#^src-129\|129]][[Sources#^src-160\|160]], but not mobile-first field tooling and lacks field compliance packs |
| [[R23 Prototype and Pilot-to-Scale\|R23]] Prototype and Pilot-to-Scale | n/a | Hackathon deliverable requirement — does not apply to commercial CPaaS/voice-AI vendors |
| [[R24 AI-Driven Approach\|R24]] AI-Driven Approach | yes | Conversational Voice AI (`Gnani.ai`, `Exotel`) and AI-assisted messaging (`Gupshup`) [[Research Report#^src-32\|32]][[Sources#^src-132\|132]][[Sources#^src-133\|133]] |

## 5. What users complain about

- **Evidence gap:** Public case studies (Gnani, Exotel) rely on self-reported headline numbers without randomized hold-out control groups [[02 Landscape and Prior Art]].
- **Integration burden:** Lenders using channel vendors alone still have to build or stitch together case deduplication, field tracking, cash receipt reconciliation, and cross-channel [[G7 Rules That Protect Borrowers#Frequency Cap|frequency caps]] themselves—leaving the exact spreadsheet/silo gap RecoverIQ solves.

## 6. What we copy, and what we avoid

- **Copy:** Treating cloud telephony (`TelephonyProvider`) as a pluggable masked-number + call-recording bridge in production ([[Research Report#8. Stress test|K1/K2 fix]], aligned with [[Compliance Rules Register#CR-02 Call recording and retention|CR-02]] and [[G7 Rules That Protect Borrowers#1600 and 140 Number Series|1600-series numbers]]), plus frictionless payment links embedded directly inside nudges.
- **Avoid:** Disconnected channel silos where SMS/WhatsApp/voice vendors operate without a shared case ledger (`R21`), risking double-contacting a borrower who just paid a field agent or auto-debit.

## 7. Open questions

- [ ] How do Exotel and Gupshup enforce [[Compliance Rules Register#CR-12 WhatsApp debt-collection ban|Meta's WhatsApp Business Policy]] distinction between prohibited "debt collection" and utility EMI payment reminders for NBFCs?
- [ ] What per-call / per-message blended cost does a small NBFC incur if it pairs RecoverIQ with Exotel 1600-series calling in production?

## Sources

- [[Research Report#Competitor table|Research Report › Competitor table]] (`^src-31`, `^src-32`)
- [[02 Landscape and Prior Art]]
- [[Sources#^src-129|129]]–[[Sources#^src-134|134]] · [[Sources#^src-160|160]] · [[Sources#^src-161|161]]
