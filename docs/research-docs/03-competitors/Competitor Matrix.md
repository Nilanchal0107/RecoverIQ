---
type: index
updated: 2026-12-01
tags: [index, competitor]
---

# Competitor Matrix

One note per alternative a lender could use instead of RecoverIQ. Section 4 of each competitor note feeds the side-by-side matrix below.

- [[Manual Spreadsheets and WhatsApp]]
- [[Credgenics]]
- [[Mobicule mCollect]]
- [[Bank In-House Apps]]
- [[DPDzero]]
- [[Vymo CollectIQ]]
- [[Spocto X]]
- [[Channel Vendors]]
- [[Enterprise Collections Suites]]

Related evidence:
- [[Field App Review Themes]]
- [[Past Hackathon and Open-Source Projects]]

## Market positioning summary

| Alternative                          | Model & target segment                                                                           | Does well                                                                                                                                                    | Real gap (evidenced)                                                                                                                                                                                | RecoverIQ edge                                                                                                                                                                                                                                        |
| ------------------------------------ | ------------------------------------------------------------------------------------------------ | ------------------------------------------------------------------------------------------------------------------------------------------------------------ | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| [[Manual Spreadsheets and WhatsApp]] | ₹0 manual workaround; small NBFCs, co-ops, 30–100-agent agencies [[Research Report#^src-28\|28]] | Zero license cost, familiar, instant ad-hoc filtering                                                                                                        | Unprotected PII, blind dialing, ~60% manual effort, EOD stale reconciliation, zero proof for [[G7 Rules That Protect Borrowers#RBI Recovery-Agent Directions 2026\|RBI 2026 directions]]            | One case record ([[R21 Shared Case Record\|R21]]), scored queue ([[R02 Risk Scoring and Ranked Queue\|R2]]), [[Differentiator Register#D1 Compliance Guard\|Compliance Guard (D1)]], [[Differentiator Register#D2 Payment Truth\|payment truth (D2)]] |
| [[Credgenics]]                       | Enterprise SaaS (+ `CG Collect`); 150+ lenders claimed [[Research Report#^src-20\|20]]           | Broadest Indian stack (`Smart Allocate`, `Swara` GenAI voicebot, legal/ODR, dialers)                                                                         | `CG Collect` (4.1★) draws Play complaints on login loops, slowness, phone heating [[Research Report#^src-22\|22]]; zero G2 reviews; opaque pricing                                                  | Offline-first cheap-phone app ([[Differentiator Register#D5 Field-Proof App\|D5]]), compliance enforced pre-action (`D1`), gateway-only paid state (`D2`)                                                                                             |
| [[Mobicule mCollect]]                | Modular "phygital" enterprise SaaS (+ `Neeti`) [[Sources#^src-119\|119]]                         | Offline caching concept, geo-fencing, liveness check, cash limits, `Neeti` gamification [[Research Report#^src-23\|23]]                                      | Play reviews report daily sync failures (`mCollect Bank`, 4.2★), memory/battery bloat & old UI (`mCollect Prime`, 4.0★) [[Research Report#^src-24\|24]][[Research Report#^src-25\|25]]              | Idempotent SQLite outbox with visible sync state (`D5`), lightweight RN UI, fairness-adjusted leaderboard ([[Differentiator Register#D4 Fair Leaderboard\|D4]])                                                                                       |
| [[Bank In-House Apps]]               | Captive bank/fintech Android apps (`Canara`, `IDFC`, `IDBI`, `PWR`)                              | Wired directly to each lender's own CBS/LMS and receipt batches                                                                                              | Logout/OTP loops (`Canara` 2.3★, `IDFC` 3.9★), split SMA/NPA tabs, stale status & ₹39k cash dispute (`PWR`) [[Research Report#^src-26\|26]][[Research Report#^src-27\|27]][[Sources#^src-127\|127]] | Device-bound session (`D5`), one unified prioritised queue (`R2`), gateway-confirmed cash/UPI truth (`D2`)                                                                                                                                            |
| [[DPDzero]]                          | Collection-as-a-Service (outcome fee); 30+ lenders claimed [[Research Report#^src-28\|28]]       | Pre-send compliance enforcement, 8+ language Voice AI, DRA advisors, outcome pricing [[Sources#^src-108\|108]]                                               | Outsourced agency-replacement service rather than lender-operated software; newer field ops, no public Play app [[Research Report#^src-28\|28]]                                                     | Lender keeps its data, staff, and case ownership (`R21`) with branch-ready SaaS                                                                                                                                                                       |
| [[Vymo CollectIQ]]                   | Enterprise field CRM (collections launch May 2025) [[Research Report#^src-29\|29]]               | Mobile pocket CRM, auto-logged visits, geo-verification, on-spot digital pay                                                                                 | New to collections (2025), sales-CRM roots, no named bank CollectIQ client; Vymo app reviews cite GPS battery drain & privacy friction [[Sources#^src-118\|118]]                                    | Purpose-built collections ledger (`D2`), check-in-time GPS (not background tracking), RBI 2027 Guard (`D1`)                                                                                                                                           |
| [[Spocto X]]                         | Enterprise Agentic AI suite (Yubi); PSB adoption claimed [[Research Report#^src-30\|30]]         | `Spocto Score`, `Recommendation Guru`, `Vigil`, `YuCI` call compliance, `Field Plus` [[Sources#^src-111\|111]]                                               | Outcome lifts rest on press releases with no independent data; minimal G2 reviews; no public Play reviews for `Field Plus` [[02 Landscape and Prior Art]]                                           | Plain-language reason codes ([[Differentiator Register#D8 Plain-Language Reason Codes\|D8]]), inspectable mechanisms, accessible to smaller NBFCs                                                                                                     |
| [[Channel Vendors]]                  | CPaaS / Voice AI (`Gnani.ai`, `Exotel`, `Gupshup`)                                               | 40+ language voicebots, 1600-series/DND telephony, WhatsApp 1-click UPI bill pay [[Sources#^src-129\|129]][[Sources#^src-132\|132]][[Sources#^src-133\|133]] | Communication layer only — no persistent case record, risk scoring, allocation, or field app; non-controlled case studies [[02 Landscape and Prior Art]]                                            | Unified channel adapters plugged into one shared case record (`R21`) + field + compliance core                                                                                                                                                        |
| [[Enterprise Collections Suites]]    | Heavy enterprise (`Nucleus FinnOne Neo`, `Perfios / CreditNirvana`)                              | Deep CBS/LOS APIs (80+), legal/repo/OTS, `Maestro` agentic voice + EWS [[Research Report#^src-33\|33]][[Research Report#^src-34\|34]]                        | Heavy multi-month enterprise rollouts, twice-yearly releases (Nucleus), custom high-ticket ACVs, vendor claims only                                                                                 | Light, mobile-first, RBI-2027-ready [[G8 Business and Market Words#Pilot and Rollout\|pilot]] live in one branch in a week ([[R22 Mobile-First Auditable Scalable\|R22]], [[R23 Prototype and Pilot-to-Scale\|R23]])                                  |

## Comparison

_Copied directly from Section 4 of each competitor note (`yes` / `partly` / `no` / `unknown` / `n/a`). Vendor claims without independent audit are captured as documented in the source notes. (`R23` is `n/a` across commercial and manual alternatives because it is a hackathon prototype deliverable criterion; pilot onboarding readiness is covered under `R22` and the positioning table above.)_

| Requirement | [[Manual Spreadsheets and WhatsApp\|Manual]] | [[Credgenics]] | [[Mobicule mCollect\|Mobicule]] | [[Bank In-House Apps\|Bank Apps]] | [[DPDzero]] | [[Vymo CollectIQ\|Vymo]] | [[Spocto X]] | [[Channel Vendors\|Channels]] | [[Enterprise Collections Suites\|Enterprise]] |
|---|---|---|---|---|---|---|---|---|---|
| [[R01 Case Intake\|R1]] Case Intake | no | yes | yes | partly | yes | yes | yes | partly | yes |
| [[R02 Risk Scoring and Ranked Queue\|R2]] Risk Scoring and Ranked Queue | no | yes | yes | no | yes | yes | yes | no | yes |
| [[R03 Channel Decision\|R3]] Channel Decision | no | yes | yes | no | yes | partly | yes | partly | yes |
| [[R04 Allocation\|R4]] Allocation | partly | yes | yes | partly | partly | yes | yes | no | yes |
| [[R05 Agent Mobile App\|R5]] Agent Mobile App | no | yes | yes | yes | unknown | yes | partly | no | yes |
| [[R06 Visit and Location Tracking\|R6]] Visit and Location Tracking | no | yes | yes | yes | partly | yes | yes | no | yes |
| [[R07 Offline Capability\|R7]] Offline Capability | partly | partly | partly | partly | unknown | partly | unknown | no | partly |
| [[R08 Digital Nudges\|R8]] Digital Nudges | no | yes | yes | partly | yes | partly | yes | yes | yes |
| [[R09 Payment Collection and Receipt\|R9]] Payment Collection and Receipt | partly | yes | yes | yes | partly | yes | partly | yes | yes |
| [[R10 Payment Confirmation\|R10]] Payment Confirmation | no | unknown | unknown | no | unknown | unknown | unknown | partly | unknown |
| [[R11 Promise-to-Pay and Escalation\|R11]] Promise-to-Pay and Escalation | no | partly | partly | partly | partly | partly | partly | partly | yes |
| [[R12 Dashboards\|R12]] Dashboards | no | yes | yes | partly | yes | yes | yes | partly | yes |
| [[R13 Agent Leaderboard\|R13]] Agent Leaderboard | no | partly | yes | no | unknown | unknown | unknown | no | unknown |
| [[R14 Learning Loop\|R14]] Learning Loop | no | partly | unknown | no | unknown | unknown | partly | partly | partly |
| [[R15 Audit and Compliance\|R15]] Audit and Compliance | no | partly | yes | partly | yes | partly | yes | partly | yes |
| [[R16 Security and Privacy\|R16]] Security and Privacy | no | unknown | yes | partly | unknown | unknown | unknown | partly | yes |
| [[R17 Role Permissions\|R17]] Role Permissions | no | partly | partly | partly | unknown | partly | unknown | no | yes |
| [[R18 Default Classification\|R18]] Default Classification | no | unknown | unknown | no | unknown | unknown | unknown | no | yes |
| [[R19 Sentiment View\|R19]] Sentiment View | no | partly | partly | no | partly | unknown | partly | partly | partly |
| [[R20 Borrower Note Capture\|R20]] Borrower Note Capture | no | partly | partly | partly | partly | partly | partly | partly | partly |
| [[R21 Shared Case Record\|R21]] Shared Case Record | no | partly | partly | no | partly | partly | partly | no | yes |
| [[R22 Mobile-First Auditable Scalable\|R22]] Mobile-First Auditable Scalable | no | yes | partly | partly | partly | partly | partly | partly | partly |
| [[R23 Prototype and Pilot-to-Scale\|R23]] Prototype and Pilot-to-Scale | n/a | n/a | n/a | n/a | n/a | n/a | n/a | n/a | n/a |
| [[R24 AI-Driven Approach\|R24]] AI-Driven Approach | no | yes | yes | no | yes | yes | yes | yes | yes |

## Key takeaways across the matrix

1. **White-space for small & mid-size NBFCs ahead of 1 Jan 2027:** Enterprise suites (`Credgenics`, `Mobicule`, `Spocto X`, `FinnOne Neo`, `CreditNirvana`) target large banks and Tier-1 NBFCs with quote-based contracts (`R22` heavy/quote-only rollouts), while `DPDzero` operates as an outsourced service. Smaller NBFCs and co-op banks remain stuck on `Manual Spreadsheets and WhatsApp` (`no` on 20 of 23 applicable requirements, plus `R23` n/a), despite facing the exact same **1 Jan 2027** RBI deadline [[Research Report#^src-1|1]][[Research Report#9. Business and impact case|Research Report §9]].
2. **Real-world field apps fail in weak signal (`D5`, `R7`, `R21`, `R22`):** Even commercial field apps (`Credgenics`, `Mobicule`, `Vymo`, `Bank In-House Apps`) score only `partly` on `R7` and `partly` or `no` on `R21` because public Play Store evidence shows daily sync errors, login/OTP loops, memory/battery drain, and stale status updates ([[Field App Review Themes]]).
3. **Payment truth (`R10` / `D2`) is a blind spot:** In-house apps show live reconciliation failures (`Collections PWR`, `IDFC SmartCollect`), while enterprise SaaS docs rarely publish webhook-only idempotent state guarantees (`unknown`).
4. **Geographic sentiment (`R19`), field voice-note STT (`R20`), explainability (`D8`), and manager-approved learning loops (`R14`) vs. `R24`:** Almost every commercial vendor markets AI (`R24`: `yes`), and voice AI vendors transcribe and detect sentiment inside *call-center bots* (`partly`), yet none publicly verifies **offline field-agent multilingual voice-note capture**, **city/state sentiment views**, or **manager-approved transparent model weight updates**.
5. **Prior-art advantage for Quasar 5.0 (`R21`–`R24`):** Compared to typical student hackathon builds ([[Past Hackathon and Open-Source Projects]]), delivering enforced RBI-2026 rules (`D1`), an offline outbox mobile app (`D5`) sharing one consistent record (`R21`), and gateway-confirmed payments (`D2`) directly addresses both enterprise field failures and the manual-spreadsheet gap.
