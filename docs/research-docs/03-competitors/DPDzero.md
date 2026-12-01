---
type: competitor
status: researching
owner: AI
updated: 2026-12-01
tags: [competitor]
---

# DPDzero

> **Status: researching (drafted by AI, pending teammate review).** Expands the stub copied from [[Research Report#Competitor table|Research Report › Competitor table]] and [[02 Landscape and Prior Art]].

## 1. Snapshot

- **Covers:** DPDzero (Collection-as-a-Service + AI orchestration) [[Research Report#^src-28|28]][[Sources#^src-108|108]]
- **Does well:** Risk-tiered omnichannel outreach (digital nudges, multilingual Voice AI, DRA-certified human advisors, and field network) with pre-send compliance checks and outcome-based pricing [[Sources#^src-107|107]][[Sources#^src-108|108]]
- **Real gap:** Primarily a **managed collections service** (an external agency replacement) rather than software a lender installs and runs with its own staff; field operations were added relatively recently, and no public field-agent app listing/reviews were found [[Research Report#^src-28|28]][[02 Landscape and Prior Art]]
- **Our edge:** Lender retains full ownership of its customer data, internal field teams, and case workflow ([[R21 Shared Case Record|R21]]), with an offline-first field app ([[Differentiator Register#D5 Field-Proof App|D5]]) and inspectable [[Differentiator Register#D1 Compliance Guard|Compliance Guard (D1)]]
- **Evidence:** [[Research Report#^src-28|28]][[Sources#^src-107|107]][[Sources#^src-108|108]][[Sources#^src-109|109]]

## 2. Product and how it works

Founded in 2022 in Bengaluru, DPDzero describes itself as an AI-led, full-stack collections platform / "Collection-as-a-Service" alternative to traditional fragmented recovery agencies [[Sources#^src-107|107]][[Sources#^src-108|108]]:

- **Bucket-stratified orchestration:** Evaluates propensity-to-pay and segments borrowers into risk cohorts [[Sources#^src-108|108]]. Early [[G3 When Payments Stop#DPD (Days Past Due)|DPD]] (pre-due to 30 DPD) runs primarily on automated WhatsApp/SMS/RCS nudges with [[G5 Paying Back#Payment Link|payment links]], escalating to Voice AI if unanswered; mid-bucket (31–90 DPD) deploys conversational Voice AI across 8+ Indian languages to detect cash-flow gaps, disputes, or [[G4 Collecting the Money#PTP (Promise to Pay)|PTP]] intent; late-bucket (90+ DPD) runs high-concurrency AI calling to establish right-party contact before handing high-intent cases to [[G4 Collecting the Money#Collection Agency and DRA|DRA]]-certified human advisors or field advisors (vendor claims) [[Sources#^src-108|108]].
- **Compliance-before-send:** Enforces calling windows, global cross-channel frequency caps, DNC preferences, [[G7 Rules That Protect Borrowers#1600 and 140 Number Series|TRAI 160-series]] rules, and immutable logging of messages, recordings, and transcripts prior to dispatch [[Sources#^src-108|108]].
- **Service + field hybrid:** Unlike pure SaaS tools, DPDzero operates its own trained human advisors and a newer managed field-agent network rather than selling self-hosted software for a lender's existing branch staff [[Research Report#^src-28|28]][[Sources#^src-108|108]].

## 3. Customers and pricing

- **Traction & funding:** Raised a **$7M Series A** in Aug 2025 (GMO, Blume Ventures, others) and claims 30+ lending partners [[Research Report#^src-28|28]][[Sources#^src-107|107]][[Sources#^src-109|109]]. Claims 22% [[G3 When Payments Stop#NPA (Non-Performing Asset)|NPA]] reduction (vendor claim, no independent verification) [[02 Landscape and Prior Art]].
- **Pricing model:** Paid on **outcomes / recovery** (contingency/success fee on recovered capital, sometimes blended with volume/usage terms) rather than a flat per-seat SaaS CRM fee [[Research Report#^src-28|28]][[Sources#^src-108|108]]. Exact fee percentages are custom-negotiated and not publicly disclosed [[Sources#^src-108|108]].

## 4. Coverage of our requirements

_Ratings use `yes` / `partly` / `no` / `unknown` based on public product docs and press coverage; vendor claims are marked._

| Requirement | Has it? | Evidence |
|---|---|---|
| [[R01 Case Intake\|R1]] Case Intake | yes | Ingests lender overdue portfolios across early to 90+ DPD buckets [[Sources#^src-108\|108]] |
| [[R02 Risk Scoring and Ranked Queue\|R2]] Risk Scoring and Ranked Queue | yes | Propensity-to-pay and behavioral cohorting prioritizes accounts [[Sources#^src-108\|108]]; plain-language reason codes are `unknown` |
| [[R03 Channel Decision\|R3]] Channel Decision | yes | Routes risk cohorts across digital nudges, Voice AI, human advisors, and field [[Sources#^src-108\|108]] |
| [[R04 Allocation\|R4]] Allocation | partly | Routes qualified cases to DPDzero's internal DRA advisors and field network [[Research Report#^src-28\|28]][[Sources#^src-108\|108]]; lender-operated pin-code/DPD self-allocation is `unknown` |
| [[R05 Agent Mobile App\|R5]] Agent Mobile App | unknown | Markets digitally tracked field advisors [[Sources#^src-108\|108]], but no public Play Store listing or lender-usable agent app was found |
| [[R06 Visit and Location Tracking\|R6]] Visit and Location Tracking | partly | Claims geo-optimized field routing and real-time tracking [[Sources#^src-108\|108]]; unverified by independent app docs |
| [[R07 Offline Capability\|R7]] Offline Capability | unknown | No public documentation on offline field-app caching or sync |
| [[R08 Digital Nudges\|R8]] Digital Nudges | yes | Automated WhatsApp, SMS, RCS, IVR, and Voice AI in 8+ languages with caps and time windows [[Sources#^src-108\|108]] |
| [[R09 Payment Collection and Receipt\|R9]] Payment Collection and Receipt | partly | Sends payment links across digital and voice journeys [[Sources#^src-108\|108]]; field-agent cash/QR receipt workflows are `unknown` |
| [[R10 Payment Confirmation\|R10]] Payment Confirmation | unknown | Measures recovery outcomes [[Sources#^src-108\|108]], but gateway webhook-only truth and idempotency rules are undocumented |
| [[R11 Promise-to-Pay and Escalation\|R11]] Promise-to-Pay and Escalation | partly | Voice AI captures PTPs and hands high-intent borrowers to advisors [[Sources#^src-108\|108]]; formal dispute-owner SLA routing is undocumented |
| [[R12 Dashboards\|R12]] Dashboards | yes | Centralized dashboards tracking [[G6 Measuring Collections#Collection Efficiency\|collection efficiency]], [[G6 Measuring Collections#Flow Rate\|flow rates]], and portfolio health [[Sources#^src-108\|108]] |
| [[R13 Agent Leaderboard\|R13]] Agent Leaderboard | unknown | Tracks advisor metrics [[Sources#^src-108\|108]]; difficulty-adjusted fair agent leaderboard ([[Differentiator Register#D4 Fair Leaderboard\|D4]]) is undocumented |
| [[R14 Learning Loop\|R14]] Learning Loop | unknown | Uses portfolio insights to refine strategies [[Sources#^src-108\|108]]; explainable manager-approved weight updates are undocumented |
| [[R15 Audit and Compliance\|R15]] Audit and Compliance | yes | Pre-send enforcement of calling hours, global frequency caps, DNC, TRAI 160-series, and immutable call/transcript logs [[Sources#^src-108\|108]]; 24 h pre-visit notice lock is `unknown` |
| [[R16 Security and Privacy\|R16]] Security and Privacy | unknown | Highlights compliant voice infra [[Sources#^src-108\|108]]; agent-level PII masking and DPDP retention specs are undocumented |
| [[R17 Role Permissions\|R17]] Role Permissions | unknown | Managed-service model abstracts internal lender L1/L2/Exec/Agent hierarchy |
| [[R18 Default Classification\|R18]] Default Classification | unknown | Segments standard DPD bands (0–30, 31–90, 90+) [[Sources#^src-108\|108]]; user-configurable default rules are undocumented |
| [[R19 Sentiment View\|R19]] Sentiment View | partly | Voice AI detects live intent, refusal, and distress during calls [[Sources#^src-108\|108]]; city/state sentiment aggregation is `unknown` |
| [[R20 Borrower Note Capture\|R20]] Borrower Note Capture | partly | Logs AI call transcripts and borrower intent [[Sources#^src-108\|108]]; field-agent multilingual voice-note STT is `unknown` |
| [[R21 Shared Case Record\|R21]] Shared Case Record | partly | Central orchestration logs AI calls, transcripts, and handoffs to DPDzero advisors [[Sources#^src-108\|108]], though the lender does not operate internal staff on one shared system [[Research Report#^src-28\|28]] |
| [[R22 Mobile-First Auditable Scalable\|R22]] Mobile-First Auditable Scalable | partly | Scalable across 30+ lenders with immutable voice/message logs [[Research Report#^src-28\|28]][[Sources#^src-108\|108]], but field mobile maturity is recent and unverified [[02 Landscape and Prior Art]] |
| [[R23 Prototype and Pilot-to-Scale\|R23]] Prototype and Pilot-to-Scale | n/a | Hackathon deliverable requirement — does not apply to an existing commercial service (operates managed recovery deployments [[Research Report#^src-28\|28]]) |
| [[R24 AI-Driven Approach\|R24]] AI-Driven Approach | yes | Behavioral PTP scoring, risk cohorting, and multilingual Voice AI [[Sources#^src-108\|108]] |

## 5. What users complain about

- **Public reviews:** No public Google Play field-app listing, G2 reviews, or Capterra reviews were found as of 2026-11-09 / 2026-12-01 [[02 Landscape and Prior Art]].
- **Market positioning caveat:** Because DPDzero operates primarily as an outsourced recovery service rather than lender-owned SaaS [[Research Report#^src-28|28]][[Sources#^src-108|108]], lenders wanting to equip their own branch teams or retain direct control over case records cannot simply deploy it as an internal tool without outsourcing portfolio execution.

## 6. What we copy, and what we avoid

- **Copy:** **Pre-send compliance enforcement** (`CR-01`, `CR-06`, DNC, and global per-borrower frequency caps checked *before* dispatch, not audited afterwards) [[Sources#^src-108|108]], plus low-friction digital nudges on early buckets before burning field capacity.
- **Avoid:** Lock-in to an outsourced agency-replacement service model where the lender gives up hands-on ownership of its field workflow and in-house staff tooling [[Research Report#^src-28|28]].

## 7. Open questions

- [ ] Does DPDzero license its software standalone to lenders' internal field teams, or only bundle it with DPDzero-managed advisors?
- [ ] How mature is DPDzero's field-advisor mobile app offline capability and Play Store track record?

## Sources

- [[Research Report#Competitor table|Research Report › Competitor table]] (`^src-28`)
- [[02 Landscape and Prior Art]]
- [[Sources#^src-107|107]]–[[Sources#^src-109|109]]
