---
type: competitor
status: researching
owner: AI
updated: 2026-12-01
tags: [competitor]
---

# Spocto X

> **Status: researching (drafted by AI, pending teammate review).** Expands the stub copied from [[Research Report#Competitor table|Research Report › Competitor table]] and [[02 Landscape and Prior Art]].

## 1. Snapshot

- **Covers:** Spocto X (by Yubi) — including `Spocto Score`, `Recommendation Guru`, `Field Plus`, `Vigil`, `YuCI`, `YuVoice`, `Smart Collect`, `Smart Settle`, and `Smart Legal` [[Research Report#^src-30|30]][[Sources#^src-111|111]]
- **Does well:** Enterprise "agentic AI" and compliance-monitoring suite adopted by Indian public-sector banks ([[G2 Who Lends and Who Sets the Rules#Scheduled Commercial Bank (SCB)|SCBs]]/PSBs) [[Research Report#^src-30|30]]
- **Real gap:** All outcome metrics come from press releases and vendor pages with no independent benchmark data; minimal G2 presence (listed under SMART Collect with sparse reviews); no public Play Store listing or field-agent reviews found for `Field Plus` [[02 Landscape and Prior Art]]
- **Our edge:** Plain-language explainable scoring ([[Differentiator Register#D8 Plain-Language Reason Codes|D8]]), open verifiable mechanisms instead of opaque vendor claims, and a lightweight offline field app ([[Differentiator Register#D5 Field-Proof App|D5]]) built for smaller lenders too
- **Evidence:** [[Research Report#^src-30|30]][[Sources#^src-110|110]]–[[Sources#^src-114|114]]

## 2. Product and how it works

Spocto X is Yubi's enterprise debt-collections and risk-mitigation suite combining predictive scoring, conversational AI, compliance monitoring, and field/legal workflows [[Sources#^src-110|110]][[Sources#^src-111|111]]:

- **Scoring & allocation (`Spocto Score` & `Recommendation Guru`):** Uses ML over behavioral and alternate data to score repayment propensity/capacity, then micro-segments portfolios and recommends [[G4 Collecting the Money#Next-Best Action|next-best actions]], channels, and dynamic allocations across products, [[G3 When Payments Stop#Bucket|buckets]], and micro-markets (vendor claims) [[Sources#^src-111|111]].
- **Compliance & voice governance (`Vigil` & `YuCI`):** `Vigil` manages regulatory governance and audit trails, while `YuCI` runs real-time call transcription and AI risk monitoring to flag risky phrases or compliance breaches during borrower-agent conversations [[Sources#^src-112|112]][[Sources#^src-113|113]][[Sources#^src-114|114]]. Spocto also ran a compliance framework initiative with FACE [[02 Landscape and Prior Art]].
- **Field & digital execution (`Field Plus`, `YuVoice`, `Smart Collect`, `Smart Settle`, `Smart Legal`):** `Field Plus` provides geo-tagging, prioritized visit routing, and live tracking for [[G4 Collecting the Money#Field Agent|field agents]] [[Sources#^src-112|112]]; `YuVoice` / `YuVin` handle multilingual voicebots and video nudges; `Smart Settle` and `Smart Legal` handle digital [[G4 Collecting the Money#OTS (One-Time Settlement)|settlements]] and legal escalations [[Sources#^src-111|111]].

## 3. Customers and pricing

- **Traction (press/vendor claims):** Public-sector bank adoption highlighted in Jan 2026 coverage alongside a partnership with Finagle [[Research Report#^src-30|30]][[Sources#^src-110|110]]. Press articles cite vendor/bank claims of 60% higher recoveries, 25–30% lower [[G3 When Payments Stop#Bounce|bounce]] rates, and a Central Bank of India executive quoting [[G3 When Payments Stop#SMA (Special Mention Account)|SMA]] dropping from 8% to 3% — all without independent controlled study data [[Research Report#^src-30|30]][[02 Landscape and Prior Art]].
- **Pricing:** Enterprise B2B quote-only; no public pricing on `spocto.com` or G2 [[Sources#^src-111|111]].

## 4. Coverage of our requirements

_Ratings use `yes` / `partly` / `no` / `unknown` based on vendor module descriptions and press articles; outcome numbers are self-reported._

| Requirement | Has it? | Evidence |
|---|---|---|
| [[R01 Case Intake\|R1]] Case Intake | yes | Ingests allocation files directly to launch multi-channel campaigns [[Sources#^src-111\|111]] |
| [[R02 Risk Scoring and Ranked Queue\|R2]] Risk Scoring and Ranked Queue | yes | `Spocto Score` prioritizes high-risk/high-propensity accounts on upload [[Sources#^src-111\|111]]; plain-language reason codes are `unknown` |
| [[R03 Channel Decision\|R3]] Channel Decision | yes | `Recommendation Guru` chooses digital, voice, or field channel per account [[Sources#^src-111\|111]] |
| [[R04 Allocation\|R4]] Allocation | yes | Dynamically allocates cases to agents/agencies by product, bucket, and micro-market [[Sources#^src-111\|111]][[Sources#^src-112\|112]] |
| [[R05 Agent Mobile App\|R5]] Agent Mobile App | partly | `Field Plus` equips field officers with case prioritization and visit updates [[Sources#^src-112\|112]], but no public Play Store listing was found to verify mobile UX |
| [[R06 Visit and Location Tracking\|R6]] Visit and Location Tracking | yes | `Field Plus` includes geo-tagging and real-time location tracking [[Sources#^src-112\|112]] |
| [[R07 Offline Capability\|R7]] Offline Capability | unknown | Offline caching and conflict-safe sync are not publicly documented for `Field Plus` |
| [[R08 Digital Nudges\|R8]] Digital Nudges | yes | `Smart Collect`, `YuVoice`, and `YuVin` send omnichannel links, voicebots, and video messages [[Sources#^src-111\|111]] |
| [[R09 Payment Collection and Receipt\|R9]] Payment Collection and Receipt | partly | Supports digital payment links and `Smart Settle` [[Sources#^src-111\|111]]; field-agent cash/receipt handling is `unknown` |
| [[R10 Payment Confirmation\|R10]] Payment Confirmation | unknown | Webhook-only "paid" state machine and idempotent double-posting prevention are undocumented |
| [[R11 Promise-to-Pay and Escalation\|R11]] Promise-to-Pay and Escalation | partly | Tracks visit updates and legal escalations (`Smart Legal`) [[Sources#^src-111\|111]]; automated broken-PTP and dispute-owner routing are undocumented |
| [[R12 Dashboards\|R12]] Dashboards | yes | Centralized dashboards track agency performance, calls, and field visits [[Sources#^src-111\|111]][[Sources#^src-112\|112]] |
| [[R13 Agent Leaderboard\|R13]] Agent Leaderboard | unknown | Tracks agent productivity and deviations [[Sources#^src-112\|112]]; fair difficulty-adjusted leaderboards ([[Differentiator Register#D4 Fair Leaderboard\|D4]]) are undocumented |
| [[R14 Learning Loop\|R14]] Learning Loop | partly | Markets adaptive/agentic ML optimization [[Sources#^src-110\|110]][[Sources#^src-111\|111]]; manager-approval gate over model changes is `unknown` |
| [[R15 Audit and Compliance\|R15]] Audit and Compliance | yes | `Vigil` + `YuCI` transcribe calls, flag compliance breaches in real time, and retain audit logs [[Sources#^src-113\|113]][[Sources#^src-114\|114]]; 24 h pre-visit lock ([[Compliance Rules Register#CR-03 Pre-visit notice\|CR-03]]) is `unknown` |
| [[R16 Security and Privacy\|R16]] Security and Privacy | unknown | Compliance governance is claimed [[Sources#^src-113\|113]], but agent-side PII masking and DPDP retention automation are undocumented |
| [[R17 Role Permissions\|R17]] Role Permissions | unknown | Supports bank and agency oversight, but exact 4-tier L1/L2/Exec/Agent role parity is undocumented |
| [[R18 Default Classification\|R18]] Default Classification | unknown | Operates across SMA/NPA portfolios [[Research Report#^src-30\|30]]; configurable missed-EMI rules are undocumented |
| [[R19 Sentiment View\|R19]] Sentiment View | partly | `YuCI` monitors real-time conversational risk/tone [[Sources#^src-114\|114]]; city/state sentiment aggregation is `unknown` |
| [[R20 Borrower Note Capture\|R20]] Borrower Note Capture | partly | `YuCI` provides real-time call transcription [[Sources#^src-114\|114]]; offline field-agent multilingual voice-note capture is `unknown` |
| [[R21 Shared Case Record\|R21]] Shared Case Record | partly | `Field Plus` and central dashboards share field and digital updates [[Sources#^src-112\|112]]; offline consistency and single-record sync are `unknown` |
| [[R22 Mobile-First Auditable Scalable\|R22]] Mobile-First Auditable Scalable | partly | Enterprise-scalable across PSBs with `Vigil`/`YuCI` audit governance [[Research Report#^src-30\|30]][[Sources#^src-113\|113]]; mobile-first cheap-phone evidence for `Field Plus` is `unknown` |
| [[R23 Prototype and Pilot-to-Scale\|R23]] Prototype and Pilot-to-Scale | n/a | Hackathon deliverable requirement — does not apply to an existing commercial enterprise suite |
| [[R24 AI-Driven Approach\|R24]] AI-Driven Approach | yes | Markets "agentic AI", `Spocto Score`, `Recommendation Guru`, `YuVoice`, and `YuCI` conversational monitoring [[Sources#^src-110\|110]][[Sources#^src-111\|111]][[Sources#^src-114\|114]] |

## 5. What users complain about

- **Play Store & independent review gap:** No public Play Store listing or reviews were found for `Field Plus` as of 2026-11-09 [[02 Landscape and Prior Art]]. On G2, Spocto (under SMART Collect) has only sparse single-digit review presence, leaving independent field-usability evidence unverified.

## 6. What we copy, and what we avoid

- **Copy:** Real-time call compliance monitoring and transcription concepts (`YuCI`, mapped to [[Compliance Rules Register#CR-02 Call recording and retention|CR-02]] via a `TelephonyProvider` bridge) and clear compliance governance (`Vigil` → [[Differentiator Register#D1 Compliance Guard|D1]]).
- **Avoid:** Opaque black-box scoring claims and unverified headline percentage lifts ("60% boost") without showing underlying mechanisms and reason codes ([[Research Report#10. Judge prep|Claim policy S4]]).

## 7. Open questions

- [ ] Does `Field Plus` support offline worklists and SQLite-style outbox sync, or does it require live data?
- [ ] Are `Field Plus` app builds distributed privately via enterprise MDM only, explaining the absence of Play Store reviews?
- [ ] How does `Spocto Score` explain individual borrower scores to branch managers or auditors?

## Sources

- [[Research Report#Competitor table|Research Report › Competitor table]] (`^src-30`)
- [[02 Landscape and Prior Art]]
- [[Sources#^src-110|110]]–[[Sources#^src-114|114]]
