---
type: research
status: researching
owner: AI
updated: 2026-12-01
tags: [competitor, reviews]
---

# Field App Review Themes

> **Status: researching (drafted by AI, pending teammate review).** Synthesizes field-agent and borrower app complaints across [[Research Report#Low-star review themes (field-agent apps)|Research Report › Low-star review themes]] and [[02 Landscape and Prior Art#2c. Play Store: field-collection agent apps, low-star review themes|02 Landscape and Prior Art §2c]].

## Sampling basis and caveats

- **Play Store sample (2026-11-09):** Google Play `en_IN` listing pages showed roughly 3 visible reviews per app; automated scraping of full historical review dumps was blocked [[02 Landscape and Prior Art]]. Treat counts and excerpts as a **directional qualitative sample**, not a statistical survey [[02 Landscape and Prior Art]].
- **Additional directory checks (2026-12-01):** Web search summaries of Google Play / Capterra feedback added `Vymo` (`com.getvymo.android`) [[Sources#^src-118|118]] and confirmed that `Credgenics`, `Mobicule`, and `Spocto` have zero or single-digit independent reviews on G2/Capterra [[Sources#^src-103|103]].
- **Apps without public Play Store listings:** Neither `Spocto X Field Plus` nor `DPDzero` exposed a public Play Store agent app listing as of 2026-11-09 [[02 Landscape and Prior Art]].

| App (`package`) | Rating · installs · reviews | Competitor note | Sources |
|---|---|---|---|
| **CG Collect: Credgenics** (`com.credgenics.fos`) | 4.1★ · 50K+ · 665 | [[Credgenics]] | [[Research Report#^src-22\|22]] |
| **mCollect Bank: Mobicule** (`com.mobicule.mcollect.kmbl`) | 4.2★ · 10K+ · 193 | [[Mobicule mCollect]] | [[Research Report#^src-24\|24]] |
| **mCollect Prime: Mobicule** (`com.mobicule.mcollect.kmpl`) | 4.0★ · 5K+ · 88 | [[Mobicule mCollect]] | [[Research Report#^src-25\|25]] |
| **MyFIRST Partner SmartCollect** (`com.idfcfirstbank.smartcollect`) | 3.9★ · n/a · 2.65K | [[Bank In-House Apps]] | [[Research Report#^src-26\|26]] |
| **Canara Loan Recovery** (`com.canara.loanrecovery`) | 2.3★ · 10K+ · 104 | [[Bank In-House Apps]] | [[Research Report#^src-27\|27]] |
| **IDBI Collect** (`com.idbibank.idbi_collect`) | 4.1★ · 10K+ · 75 | [[Bank In-House Apps]] | [[Sources#^src-126\|126]] |
| **Collections PWR** (`com.pwr.collections`) | 4.5★ · n/a · 539 | [[Bank In-House Apps]] | [[Sources#^src-127\|127]] |
| **Vymo** (`com.getvymo.android`, general BFSI CRM) | ~4.0★ · n/a · n/a | [[Vymo CollectIQ]] | [[Sources#^src-118\|118]] |
| **CF Collections: Capital Float** *(borrower app)* (`com.capitalfloat.collections`) | 2.9★ · 50K+ · 219 | [[Bank In-House Apps]] | [[Sources#^src-128\|128]] |

## Themes

### 1. Authentication friction (login loops, forced OTP, fast auto-logout)
- **Evidence:**
  - `CG Collect` (2★ Jan 2026): *"not logging in… keeps loading and then returns back to the same login interface"* [[Research Report#^src-22|22]][[02 Landscape and Prior Art]].
  - `Canara Loan Recovery` (1★ Aug 2026): *"unable to login at all. biometric login should be there"*, *"Everytime fresh login with otp is required"*, *"logs out too quickly"* [[Research Report#^src-27|27]][[02 Landscape and Prior Art]].
  - `IDFC SmartCollect` (1★ Aug 2026): *"logs me out repeatedly… training videos also have to be played repeatedly"* [[Research Report#^src-26|26]][[02 Landscape and Prior Art]].
  - `Vymo` web summaries also cite login loops during weak connectivity [[Sources#^src-118|118]].

### 2. Sync failures and stale case / PTP status
- **Evidence:**
  - `mCollect Bank` (1★ Aug 2025): *"everyday get issue at the time of sync… also need screenshot facility"* [[Research Report#^src-24|24]][[02 Landscape and Prior Art]].
  - `Collections PWR` (5★ with complaints, Aug 2026): *"not moving into PTP after dispo. payment status not updating live"* [[Sources#^src-127|127]][[02 Landscape and Prior Art]]; also lags in in-app calling prompts on slow connections [[Sources#^src-127|127]].
  - `CG Collect` and `Vymo` web review summaries similarly mention sync lag during heavy load or weak networks [[Sources#^src-104|104]][[Sources#^src-118|118]].

### 3. Poor performance on low-end phones (heating, battery drain, memory bloat, ANRs)
- **Evidence:**
  - `CG Collect` (1★ Aug 2026): *"Not fast… Mobile Phone Veryy Hot"*; (1★ Mar 2025): *"asking update… but update not available at play store"* [[Research Report#^src-22|22]][[02 Landscape and Prior Art]].
  - `mCollect Prime` (1★ May 2026): *"too slow and so much data and memory consumption"*; (1★ Jun 2026): *"Consums a lot of battery and the ui is very old"*; (2★ Oct 2025): *"showing continuously that app is not responding"* [[Research Report#^src-25|25]][[02 Landscape and Prior Art]].
  - `IDFC SmartCollect` (2★ Sep 2026): *"each time we need to clear memory very slow"* [[Research Report#^src-26|26]][[02 Landscape and Prior Art]].
  - `Vymo`: heavy battery consumption from continuous GPS polling [[Sources#^src-118|118]].

### 4. Payment and cash attribution mistrust
- **Evidence:**
  - `Collections PWR` (1★ Sep 2026, single review ⚠): an FOS agent disputes *"a ₹39,000 cash payment/collection that has been shown under my name"* [[Sources#^src-127|127]][[02 Landscape and Prior Art]].
  - `IDFC SmartCollect` (1★ Oct 2026): agent wants collected amount to auto-zero once paid (*"Frustrated!"*) [[Research Report#^src-26|26]][[02 Landscape and Prior Art]].

### 5. Fragmented portfolio information architecture
- **Evidence:**
  - `Canara Loan Recovery` (1★): *"real-time recovery is not visible… SWL, NPA and SMA are placed under separate tabs"* [[Research Report#^src-27|27]][[02 Landscape and Prior Art]].

### 6. Borrower over-contacting & agent background-GPS privacy friction
- **Evidence:**
  - `CF Collections` (borrower-facing, 1★ Apr 2020): *"Repeated phone calls early morning every day… they call 3 times everyday until you pick up… auto debit… executed successfully every month. Why can't they just send a sms."* [[Sources#^src-128|128]][[02 Landscape and Prior Art]].
  - `Vymo` (general CRM): agents complain about `"Always Allow"` background location permissions outside work hours [[Sources#^src-118|118]].

## What each theme means for our build

| Theme | Concrete build response in RecoverIQ | Requirement / Differentiator |
|---|---|---|
| **1. Auth friction** | Long-lived **device-bound session** unlocked locally by PIN or biometric after initial login; zero OTP loops when offline in a basement | [[R05 Agent Mobile App\|R5]] · [[Differentiator Register#D5 Field-Proof App\|D5]] |
| **2. Sync failures & stale status** | Local SQLite cache + explicit **outbox screen** showing pending / sent / failed items with client UUIDs and idempotent `/sync/push`; cases update via server truth | [[R07 Offline Capability\|R7]] · [[R11 Promise-to-Pay and Escalation\|R11]] · [[R21 Shared Case Record\|R21]] · [[Differentiator Register#D5 Field-Proof App\|D5]] |
| **3. Low-end phone performance** | Lightweight React Native UI tested on low-cost Android targets (~₹8k phone design assumption in [[02 UX Brief]]); **check-in-time GPS** instead of continuous background polling; avoid heavy interactive map tiles on list views | [[R05 Agent Mobile App\|R5]] · [[R06 Visit and Location Tracking\|R6]] · [[R22 Mobile-First Auditable Scalable\|R22]] · [[Differentiator Register#D5 Field-Proof App\|D5]] |
| **4. Payment & cash attribution mistrust** | **"Paid" only from gateway webhook** (`reference_id` + HMAC + deduplicated event log); cash path issues a GPS+photo provisional receipt, pauses nudges, and moves to paid only upon confirmed deposit; collected balances clear immediately on confirmation | [[R09 Payment Collection and Receipt\|R9]] · [[R10 Payment Confirmation\|R10]] · [[Compliance Rules Register#CR-05 Prompt receipt\|CR-05]] · [[Differentiator Register#D2 Payment Truth\|D2]] |
| **5. Fragmented portfolio IA** | **One prioritised worklist** combining [[G3 When Payments Stop#SMA (Special Mention Account)\|SMA]] and [[G3 When Payments Stop#NPA (Non-Performing Asset)\|NPA]] accounts ranked by risk score and proximity, with live recovery figures visible | [[R02 Risk Scoring and Ranked Queue\|R2]] · [[R05 Agent Mobile App\|R5]] |
| **6. Over-contacting & privacy** | Per-borrower **frequency caps**, **08:00–19:00 contact window**, and **automatic nudge cancellation** the moment a payment or auto-debit confirms; capture GPS only at visit check-in | [[R06 Visit and Location Tracking\|R6]] · [[R08 Digital Nudges\|R8]] · [[Compliance Rules Register#CR-01 Contact window\|CR-01]] · [[Compliance Rules Register#CR-06 No harsh methods\|CR-06]] · [[Differentiator Register#D1 Compliance Guard\|D1]] |

### Quality & bonus requirements (`R21`–`R24`)

- **[[R21 Shared Case Record|R21]] Shared Case Record:** Directly motivated by Theme 2 (`mCollect Bank` sync failures and `Collections PWR` stale payment/PTP status) — one server-owned case record keeps agent phones and manager web views consistent [[Sources#^src-127|127]][[Research Report#^src-24|24]].
- **[[R22 Mobile-First Auditable Scalable|R22]] Mobile-First Auditable Scalable:** Directly motivated by Theme 3 (`CG Collect`, `mCollect Prime`, `IDFC SmartCollect`, and `Vymo` heating, memory bloat, and battery complaints on field phones) — scaling from a pilot requires an app that survives cheap Android hardware [[Research Report#^src-22|22]][[Research Report#^src-25|25]][[Research Report#^src-26|26]][[Sources#^src-118|118]].
- **[[R23 Prototype and Pilot-to-Scale|R23]] Prototype and Pilot-to-Scale:** Does not apply as an app review theme directly, though testing the prototype on low-end phones with outside users (week 6 in [[Research Report#7e. Build order (owner plan, everything working before Round 1)|Research Report §7e]]) prevents shipping these same Play Store failures into a branch pilot.
- **[[R24 AI-Driven Approach|R24]] AI-Driven Approach:** Does not apply to Play Store app-UX complaints directly; keeping heavy AI models (STT and LLM sentiment) off the agent's ₹8k handset and on the backend service avoids adding to local battery and memory drain [[Research Report#7c. Architecture|Research Report §7c]].

## Open questions

- [ ] Can we run a larger review pull (or interview 3–5 local field agents per [[04 Stress Test]] item #20) to validate whether sync failures or auth timeouts are the #1 daily blocker?

## Sources

- [[Research Report#Low-star review themes (field-agent apps)|Research Report › Low-star review themes]] (`^src-22`, `^src-24`, `^src-25`, `^src-26`, `^src-27`)
- [[02 Landscape and Prior Art#2c. Play Store: field-collection agent apps, low-star review themes|02 Landscape and Prior Art §2c]]
- [[Sources#^src-103|103]] · [[Sources#^src-104|104]] · [[Sources#^src-118|118]] · [[Sources#^src-126|126]] · [[Sources#^src-127|127]] · [[Sources#^src-128|128]]
