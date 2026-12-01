---
type: competitor
status: researching
owner: AI
updated: 2026-12-01
tags: [competitor]
---

# Vymo CollectIQ

> **Status: researching (drafted by AI, pending teammate review).** Expands the stub copied from [[Research Report#Competitor table|Research Report › Competitor table]] and [[02 Landscape and Prior Art]].

## 1. Snapshot

- **Covers:** Vymo **CollectIQ** (launched May 2025) [[Research Report#^src-29|29]][[Sources#^src-116|116]]
- **Does well:** Mobile-first pocket CRM for [[G4 Collecting the Money#Field Agent|field agents]] with automated activity capture, geo-verification, on-the-spot digital payments, next-best-action nudges, and supervisor dashboards [[Research Report#^src-29|29]][[Sources#^src-116|116]][[Sources#^src-117|117]]
- **Real gap:** Entered dedicated debt collections only in May 2025, extending a sales-engagement CRM rather than a collections-ledger or regulatory compliance engine; no named bank client confirmed specifically for CollectIQ; broader Vymo Android reviews (`com.getvymo.android`) cite battery drain, "Always Allow" GPS privacy complaints, and sync/login lags in weak signal [[02 Landscape and Prior Art]][[Sources#^src-118|118]]
- **Our edge:** Built purpose-first for collections truth ([[Differentiator Register#D2 Payment Truth|D2]]) and the [[G7 Rules That Protect Borrowers#RBI Recovery-Agent Directions 2026|RBI 2026 directions]] ([[Differentiator Register#D1 Compliance Guard|D1]]), with battery-aware GPS check-in and explicit offline outbox state ([[Differentiator Register#D5 Field-Proof App|D5]])
- **Evidence:** [[Research Report#^src-29|29]][[Sources#^src-115|115]]–[[Sources#^src-118|118]]

## 2. Product and how it works

Vymo launched **CollectIQ** in May 2025 to extend its BFSI sales-productivity CRM into post-disbursal collections across pre-delinquency, field/group recovery, and hardship/legal workflows [[Sources#^src-116|116]][[Sources#^src-117|117]]:

- **Auto allocation & playbooks:** Dynamically assigns cases using agent proximity, historical performance, risk profile, and [[G3 When Payments Stop#Bucket|bucket]] status, surfacing next-best-action nudges and restructuring/settlement playbooks on the agent's phone [[Sources#^src-116|116]][[Sources#^src-117|117]].
- **Pocket field CRM:** Auto-logs calls and visits to cut manual reporting friction, provides customer context (repayment history and past remarks), verifies visits via geo-tracking, and collects digital payments on the spot linked back to the lender's LMS [[Sources#^src-115|115]][[Sources#^src-116|116]][[Sources#^src-117|117]].
- **Manager dashboards:** Unified supervisor/CXO views for live recovery tracking, compliance visibility, and portfolio reallocation [[Sources#^src-117|117]].

## 3. Customers and pricing

- **Collections deployments:** Clix Capital deployed Vymo across **350+ agents in 15 states** to digitize its collections business [[02 Landscape and Prior Art]][[Sources#^src-115|115]]. While Vymo's broader enterprise CRM serves 70+ BFSI clients and 350,000+ users (including HDFC Bank, SBI Life, Aditya Birla Generali, and Mahindra Finance) [[Sources#^src-117|117]], no named bank client was publicly confirmed specifically for CollectIQ [[02 Landscape and Prior Art]].
- **Pricing:** Custom enterprise quotes on request via `vymo.com` (based on delinquent case volume, active agents/managers, and LMS integrations); third-party software directories cite ~$50/user/month baselines for standard Vymo sales packages (third-party estimate, not CollectIQ's published price) [[Sources#^src-117|117]].

## 4. Coverage of our requirements

_Ratings use `yes` / `partly` / `no` / `unknown` based on Vymo announcements, press releases, and Play Store listings._

| Requirement | Has it? | Evidence |
|---|---|---|
| [[R01 Case Intake\|R1]] Case Intake | yes | Integrates with lender LMS/CRM to ingest overdue accounts [[Sources#^src-116\|116]][[Sources#^src-117\|117]] |
| [[R02 Risk Scoring and Ranked Queue\|R2]] Risk Scoring and Ranked Queue | yes | AI/ML prioritization and risk profiling rank field queues [[Sources#^src-116\|116]][[Sources#^src-117\|117]]; plain-language reason codes are `unknown` |
| [[R03 Channel Decision\|R3]] Channel Decision | partly | Playbooks coordinate field and tele/digital actions [[Sources#^src-117\|117]]; explicit automated high-risk-field vs low-risk-self-cure split is `unknown` |
| [[R04 Allocation\|R4]] Allocation | yes | Auto case allocation by proximity, performance, risk profile, and bucket [[Sources#^src-116\|116]][[Sources#^src-117\|117]] |
| [[R05 Agent Mobile App\|R5]] Agent Mobile App | yes | Mobile-first pocket CRM with customer context, call/visit auto-logging, and nudges [[Sources#^src-115\|115]][[Sources#^src-117\|117]] |
| [[R06 Visit and Location Tracking\|R6]] Visit and Location Tracking | yes | Geo-verification, live location visibility, and route tracking [[Research Report#^src-29\|29]][[Sources#^src-117\|117]] |
| [[R07 Offline Capability\|R7]] Offline Capability | partly | Caches localized updates for field work, though real-time core sync requires connectivity and reviews cite slow sync on poor networks [[Sources#^src-118\|118]] |
| [[R08 Digital Nudges\|R8]] Digital Nudges | partly | Mentions omnichannel orchestration [[Sources#^src-117\|117]]; borrower-level quiet hours, frequency caps, and DLT/WhatsApp self-cure messaging are `unknown` |
| [[R09 Payment Collection and Receipt\|R9]] Payment Collection and Receipt | yes | On-the-spot digital payment gateway integration during visits [[Research Report#^src-29\|29]][[Sources#^src-116\|116]]; cash receipt flow is `unknown` |
| [[R10 Payment Confirmation\|R10]] Payment Confirmation | unknown | Closes transactions back to LMS [[Sources#^src-116\|116]], but strict webhook-only confirmation and idempotency guards are undocumented |
| [[R11 Promise-to-Pay and Escalation\|R11]] Promise-to-Pay and Escalation | partly | Supports recovery and hardship/legal approval workflows [[Sources#^src-117\|117]]; automated broken-PTP escalation state machine is `unknown` |
| [[R12 Dashboards\|R12]] Dashboards | yes | Supervisor and CXO dashboards tracking recovery rates and field visibility [[Research Report#^src-29\|29]][[Sources#^src-117\|117]] |
| [[R13 Agent Leaderboard\|R13]] Agent Leaderboard | unknown | Tracks team performance KPIs [[Sources#^src-117\|117]]; difficulty-adjusted fair leaderboard ([[Differentiator Register#D4 Fair Leaderboard\|D4]]) is undocumented |
| [[R14 Learning Loop\|R14]] Learning Loop | unknown | Markets ML next-best-action nudges [[Sources#^src-117\|117]]; explainable manager-approved model retraining is undocumented |
| [[R15 Audit and Compliance\|R15]] Audit and Compliance | partly | Auto-logs activities and tracks live compliance [[Sources#^src-117\|117]]; RBI 2026 rules (08:00–19:00 block, 24 h notice, 6-month call recording) are `unknown` |
| [[R16 Security and Privacy\|R16]] Security and Privacy | unknown | Enterprise MDM/Intune app variants exist [[Sources#^src-118\|118]]; agent-side borrower PII masking and DPDP retention automation are undocumented |
| [[R17 Role Permissions\|R17]] Role Permissions | partly | Supports field-agent, supervisor, and CXO views [[Sources#^src-117\|117]]; exact 4-tier L1/L2/Exec/Agent hierarchy is `unknown` |
| [[R18 Default Classification\|R18]] Default Classification | unknown | Supports pre-delinquency and recovery stages [[Sources#^src-117\|117]]; configurable missed-EMI default rule UI is undocumented |
| [[R19 Sentiment View\|R19]] Sentiment View | unknown | No city/state borrower sentiment aggregation documented |
| [[R20 Borrower Note Capture\|R20]] Borrower Note Capture | partly | Captures field customer feedback in CRM [[Sources#^src-115\|115]]; multilingual speech-to-text voice note capture is `unknown` |
| [[R21 Shared Case Record\|R21]] Shared Case Record | partly | Pocket CRM syncs field updates to supervisor dashboards and lender LMS [[Sources#^src-116\|116]][[Sources#^src-117\|117]], though reviews report lagging sync under weak network [[Sources#^src-118\|118]] |
| [[R22 Mobile-First Auditable Scalable\|R22]] Mobile-First Auditable Scalable | partly | Mobile-first field CRM deployed to 350+ Clix Capital agents across 15 states [[Sources#^src-115\|115]]; RBI-2026 compliance audit depth is `unknown` |
| [[R23 Prototype and Pilot-to-Scale\|R23]] Prototype and Pilot-to-Scale | n/a | Hackathon deliverable requirement — does not apply to an existing commercial enterprise CRM |
| [[R24 AI-Driven Approach\|R24]] AI-Driven Approach | yes | AI/ML prioritization, intelligent routing, and next-best-action agent nudges [[Sources#^src-116\|116]][[Sources#^src-117\|117]] |

## 5. What users complain about

- **General Vymo app feedback (`com.getvymo.android`):** Holds roughly **4.0★** across Google Play listings (`com.getvymo.android` / Intune variants) [[Sources#^src-118|118]]. Note that CollectIQ has no separate Play Store listing (`02 Landscape and Prior Art`), so these reflect Vymo's shared field CRM app across BFSI users:
  - Heavy **battery drain** from continuous GPS/location tracking [[Sources#^src-118|118]].
  - **Privacy resentment** over "Always Allow" background location permissions outside work hours [[Sources#^src-118|118]].
  - **Performance glitches** including login loops, hanging screens, and lagging server sync in weak connectivity [[Sources#^src-118|118]].
- See [[Field App Review Themes]] for cross-app design lessons.

## 6. What we copy, and what we avoid

- **Copy:** Mobile-first pocket CRM ergonomics (putting repayment history, past remarks, and next-best-action cues on one case screen [[Sources#^src-115|115]][[Sources#^src-117|117]]) and automatic call/visit activity capture to cut agent typing.
- **Avoid:** Continuous "Always Allow" background GPS polling that drains battery and triggers privacy backlash (use **check-in-time** GPS stamping per [[R06 Visit and Location Tracking|R6]] and [[Differentiator Register#D5 Field-Proof App|D5]]); avoid treating collections as a thin extension of a sales CRM without payment-truth and RBI-2027 compliance gates.

## 7. Open questions

- [ ] Has Vymo signed a commercial bank specifically for CollectIQ since its May 2025 launch?
- [ ] Does CollectIQ enforce [[Compliance Rules Register#CR-03 Pre-visit notice|CR-03]] (24-hour pre-visit notice) and [[Compliance Rules Register#CR-04 Certified agents only|CR-04]] (IIBF DRA gating) natively?
- [ ] How does CollectIQ reconcile failed/offline on-spot payment attempts back to the lender LMS?

## Sources

- [[Research Report#Competitor table|Research Report › Competitor table]] (`^src-29`)
- [[02 Landscape and Prior Art]]
- [[Sources#^src-115|115]]–[[Sources#^src-118|118]]
