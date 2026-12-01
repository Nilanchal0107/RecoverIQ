---
type: competitor
status: researching
owner: AI
updated: 2026-12-01
tags: [competitor]
---

# Credgenics

> **Status: researching (drafted by AI, pending teammate review).** Expands the stub copied from [[Research Report#Competitor table|Research Report › Competitor table]] and [[02 Landscape and Prior Art]].

## 1. Snapshot

- **Covers:** Credgenics platform + **CG Collect** field mobile app [[Research Report#^src-20|20]][[Research Report#^src-22|22]]
- **Does well:** Broadest Indian [[G8 Business and Market Words#SaaS and Per-Seat Pricing|SaaS]] collections stack across digital nudges, dialers, notices, litigation/ODR, `Smart Allocate`, `Swara` GenAI voicebot, and field operations [[Research Report#^src-20|20]][[Sources#^src-104|104]][[Sources#^src-105|105]][[Sources#^src-106|106]]
- **Real gap:** Field app `CG Collect` (`com.credgenics.fos`, 4.1★) draws recurring Play Store complaints about login loops, slowness, phone heating, and Play Store update mismatches [[Research Report#^src-22|22]]; zero independent G2 reviews [[Sources#^src-103|103]]; no public evidence of gateway-webhook-only payment state truth or field-agent voice-note STT
- **Our edge:** Offline-first [[Differentiator Register#D5 Field-Proof App|field-proof app (D5)]] tuned for low-end phones, [[Differentiator Register#D1 Compliance Guard|RBI 2027 Compliance Guard (D1)]] enforced before outbound actions, and gateway-confirmed [[Differentiator Register#D2 Payment Truth|payment truth (D2)]]
- **Evidence:** [[Research Report#^src-20|20]][[Research Report#^src-21|21]][[Research Report#^src-22|22]][[Sources#^src-101|101]]–[[Sources#^src-106|106]]

## 2. Product and how it works

Credgenics positions itself as an end-to-end AI-powered debt collections and resolution SaaS platform for banks, [[G2 Who Lends and Who Sets the Rules#NBFC (Non-Banking Financial Company)|NBFCs]], fintechs, and asset reconstruction companies [[Research Report#^src-20|20]][[Sources#^src-102|102]]:

- **Digital & voice engagement:** Automates omnichannel reminders (SMS, WhatsApp, email, IVR, predictive dialers) and legal notices/litigation/ODR workflows [[Research Report#^src-20|20]]. Its **Swara** GenAI voicebot uses proprietary LLM, STT, and TTS models for multilingual, intent-aware calls that can send payment or [[G4 Collecting the Money#OTS (One-Time Settlement)|settlement]] links during live conversations (vendor claim) [[Sources#^src-105|105]].
- **Scoring & allocation:** Uses ML recoverability and reachability scoring to choose channels and prioritize queues [[Sources#^src-101|101]][[Sources#^src-102|102]]. **Smart Allocate** assigns cases across internal teams, agencies, and agents by borrower proximity/pin code, language preference, product, [[G3 When Payments Stop#Bucket|bucket]], agent capacity, targets, and past performance [[Sources#^src-104|104]][[Sources#^src-106|106]].
- **CG Collect (field app):** Mobile and web module supporting 22+ Indian regional languages, route planning, geo-tagging, geofencing, offline visit/[[G4 Collecting the Money#PTP (Promise to Pay)|PTP]]/collection logging with sync on reconnect, digital receipts, and payment integrations [[Sources#^src-104|104]].
- **Analytics & compliance:** Provides portfolio dashboards, performance benchmarking, and user-management audit logs tracking verified field visits and communications [[Sources#^src-101|101]][[Sources#^src-104|104]].

## 3. Customers and pricing

- **Traction (vendor/press claims):** Claims 150+ lenders, 98 million loan accounts handled in FY24, and FY2024–25 revenue of ₹220 crore (+40% YoY; PBT ₹25 crore in secondary press coverage) [[Research Report#^src-21|21]][[Research Report#^src-20|20]].
- **Pricing:** Not published publicly [[Sources#^src-102|102]]. Sold as custom-quoted enterprise B2B SaaS based on loan portfolio volume, active accounts, deployed modules (core digital, dialers, legal, `CG Collect`), and user/agent counts (third-party summary [[Sources#^src-102|102]]). Likely priced for mid-to-large institutions rather than small branch pilots (see [[Open Questions]] `OQ-03`).

## 4. Coverage of our requirements

_Ratings use `yes` / `partly` / `no` / `unknown` based on public product docs and reviews; marketing claims are noted as vendor claims._

| Requirement | Has it? | Evidence |
|---|---|---|
| [[R01 Case Intake\|R1]] Case Intake | yes | Ingests retail loan portfolios at scale via platform integrations/uploads [[Research Report#^src-20\|20]][[Sources#^src-102\|102]] |
| [[R02 Risk Scoring and Ranked Queue\|R2]] Risk Scoring and Ranked Queue | yes | ML recoverability and reachability scoring prioritizes accounts (vendor claim) [[Sources#^src-101\|101]]; plain-language agent reason codes are `unknown` |
| [[R03 Channel Decision\|R3]] Channel Decision | yes | Analytics routes borrowers across digital, calling, and field channels [[Sources#^src-101\|101]][[Sources#^src-102\|102]] |
| [[R04 Allocation\|R4]] Allocation | yes | `Smart Allocate` maps cases by pin code, language, bucket, capacity, and performance [[Sources#^src-104\|104]][[Sources#^src-106\|106]] |
| [[R05 Agent Mobile App\|R5]] Agent Mobile App | yes | `CG Collect` mobile app for field agents in 22+ languages [[Research Report#^src-22\|22]][[Sources#^src-104\|104]] |
| [[R06 Visit and Location Tracking\|R6]] Visit and Location Tracking | yes | Geo-tagging, geofencing, and live collector tracking in `CG Collect` [[Sources#^src-104\|104]] |
| [[R07 Offline Capability\|R7]] Offline Capability | partly | Advertises offline visit/PTP/collection logging with sync on reconnect [[Sources#^src-104\|104]], though Play reviews cite sync/login friction [[Research Report#^src-22\|22]] |
| [[R08 Digital Nudges\|R8]] Digital Nudges | yes | SMS, WhatsApp, email, IVR, and `Swara` voicebot with payment links [[Research Report#^src-20\|20]][[Sources#^src-105\|105]] |
| [[R09 Payment Collection and Receipt\|R9]] Payment Collection and Receipt | yes | Digital receipt generation in `CG Collect` and payment links during calls [[Sources#^src-104\|104]][[Sources#^src-105\|105]] |
| [[R10 Payment Confirmation\|R10]] Payment Confirmation | unknown | Payment links/integrations exist [[Sources#^src-104\|104]], but strict webhook-only "paid" transitions and double-posting guards are undocumented |
| [[R11 Promise-to-Pay and Escalation\|R11]] Promise-to-Pay and Escalation | partly | `CG Collect` logs PTP dates and triggers follow-ups [[Sources#^src-104\|104]]; automated broken-PTP/dispute-owner routing rules are undocumented |
| [[R12 Dashboards\|R12]] Dashboards | yes | Centralized dashboards for portfolio metrics and touchpoint analytics [[Sources#^src-101\|101]] |
| [[R13 Agent Leaderboard\|R13]] Agent Leaderboard | partly | Agent performance benchmarking exists in manager views; difficulty adjustment and harsh-action penalties ([[Differentiator Register#D4 Fair Leaderboard\|D4]]) are `unknown` |
| [[R14 Learning Loop\|R14]] Learning Loop | partly | ML models adapt from interaction and payment outcomes [[Sources#^src-101\|101]]; manager-approved weight governance is `unknown` |
| [[R15 Audit and Compliance\|R15]] Audit and Compliance | partly | Logs visits, communications, and user policies [[Sources#^src-104\|104]]; automated 24 h pre-visit lock ([[Compliance Rules Register#CR-03 Pre-visit notice\|CR-03]]) and hash-chained evidence packs are `unknown` |
| [[R16 Security and Privacy\|R16]] Security and Privacy | unknown | Mentions user policies and secure sync [[Sources#^src-104\|104]]; agent-side phone masking and [[Compliance Rules Register#CR-10 Masking, logs and breach reporting\|DPDP]] retention automation are undocumented |
| [[R17 Role Permissions\|R17]] Role Permissions | partly | Supports field-agent, agency, and manager views [[Sources#^src-104\|104]]; exact 4-tier hierarchy parity is `unknown` |
| [[R18 Default Classification\|R18]] Default Classification | unknown | Handles delinquency buckets, but a configurable missed-EMI default rule UI is undocumented |
| [[R19 Sentiment View\|R19]] Sentiment View | partly | `Swara` and analytics analyze call sentiment and intent [[Sources#^src-105\|105]]; city/state geographic sentiment aggregation is `unknown` |
| [[R20 Borrower Note Capture\|R20]] Borrower Note Capture | partly | `Swara` uses STT on borrower calls [[Sources#^src-105\|105]] and agents log visit remarks [[Sources#^src-104\|104]]; field-agent multilingual voice-note STT is `unknown` |
| [[R21 Shared Case Record\|R21]] Shared Case Record | partly | Central cloud platform syncs `CG Collect` and web dashboards [[Sources#^src-104\|104]], though Play Store reviews cite sync/update lag [[Research Report#^src-22\|22]] |
| [[R22 Mobile-First Auditable Scalable\|R22]] Mobile-First Auditable Scalable | yes | Mobile app + web audit logs serving 150+ lenders and 98M accounts (vendor claim) [[Research Report#^src-20\|20]][[Sources#^src-104\|104]], though `CG Collect` struggles on cheap phones [[Research Report#^src-22\|22]] |
| [[R23 Prototype and Pilot-to-Scale\|R23]] Prototype and Pilot-to-Scale | n/a | Hackathon deliverable requirement — does not apply to an existing commercial platform (enterprise quote-based rollout [[Sources#^src-102\|102]]) |
| [[R24 AI-Driven Approach\|R24]] AI-Driven Approach | yes | ML recoverability/reachability scoring, `Smart Allocate`, and `Swara` GenAI voicebot (vendor claims) [[Sources#^src-101\|101]][[Sources#^src-105\|105]][[Sources#^src-106\|106]] |

## 5. What users complain about

- **Play Store (`CG Collect`, `com.credgenics.fos`):** Listed at **4.1★** across **50K+ installs** and **665 reviews** on 2026-11-09 [[Research Report#^src-22|22]][[02 Landscape and Prior Art]]. Visible low-star excerpts complain of infinite login loops ("keeps loading and then returns back to the same login interface"), slowness and severe phone heating ("Not fast… Mobile Phone Veryy Hot"), and broken update prompts ("asking update… but update not available at play store") [[Research Report#^src-22|22]]. Web review summaries also note battery drain from continuous GPS tracking and permission friction [[Sources#^src-104|104]].
- **Independent software reviews:** Zero independent user reviews on G2 as of 2026-11-09 [[Sources#^src-103|103]].
- See [[Field App Review Themes]] for how these compare across other field apps.

## 6. What we copy, and what we avoid

- **Copy:** Pin-code + capacity-aware allocation (`Smart Allocate`) [[Sources#^src-106|106]]; vernacular agent support and instant digital receipts [[Sources#^src-104|104]]; reason visibility alongside scores (adapted as plain-language reason codes [[Differentiator Register#D8 Plain-Language Reason Codes|D8]]).
- **Avoid:** Heavy background tracking that heats low-end Android phones [[Research Report#^src-22|22]], opaque enterprise pricing/bloat that locks out small NBFCs, and compliance treated solely as post-hoc audit reporting rather than pre-action enforcement ([[Differentiator Register#D1 Compliance Guard|D1]]).

## 7. Open questions

- [ ] Does `CG Collect` expose an explicit sync outbox or enforce a 24-hour pre-visit block under [[Compliance Rules Register#CR-03 Pre-visit notice|CR-03]]?
- [ ] Does Credgenics mask borrower phone numbers from field agents on `CG Collect` ([[Compliance Rules Register#CR-10 Masking, logs and breach reporting|CR-10]])?
- [ ] What per-account or per-seat pricing does Credgenics quote to smaller middle-layer NBFCs?

## Sources

- [[Research Report#Competitor table|Research Report › Competitor table]] (`^src-20`, `^src-21`, `^src-22`)
- [[02 Landscape and Prior Art]]
- [[Sources#^src-101|101]]–[[Sources#^src-106|106]]
