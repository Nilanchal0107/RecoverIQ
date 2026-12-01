---
type: competitor
status: researching
owner: AI
updated: 2026-12-01
tags: [competitor]
---

# Bank In-House Apps

> **Status: researching (drafted by AI, pending teammate review).** Expands the stub copied from [[Research Report#Competitor table|Research Report › Competitor table]] and [[02 Landscape and Prior Art]].

## 1. Snapshot

- **Covers:** Lender-built field apps on Google Play — **Canara Loan Recovery** (`com.canara.loanrecovery`), **MyFIRST Partner SmartCollect** by IDFC FIRST (`com.idfcfirstbank.smartcollect`), **IDBI Collect** (`com.idbibank.idbi_collect`), and fintech employee app **Collections PWR** (`com.pwr.collections`, Ring/Kissht) [[Research Report#^src-26|26]][[Research Report#^src-27|27]][[Sources#^src-126|126]][[Sources#^src-127|127]]
- **Does well:** Integrated directly with each institution's core banking/LMS records, payment receipt batching, and supervisor tracking [[Research Report#^src-26|26]][[Sources#^src-126|126]]
- **Real gap:** Severe UX and reliability issues — Canara scores **2.3★** (forced OTP re-logins, quick logouts, SWL/SMA/NPA split across separate tabs, no live recovery view) [[Research Report#^src-27|27]]; IDFC SmartCollect scores **3.9★** (repeated logouts, slowness/memory clears, collected amounts not auto-zeroing) [[Research Report#^src-26|26]]; Collections PWR draws a ₹39,000 disputed cash attribution and stale PTP/payment updates [[Sources#^src-127|127]]
- **Our edge:** Device-bound session after initial login (no OTP loops, [[Differentiator Register#D5 Field-Proof App|D5]]), one unified risk-ranked worklist ([[R02 Risk Scoring and Ranked Queue|R2]]), gateway-only payment truth ([[Differentiator Register#D2 Payment Truth|D2]]), and [[Differentiator Register#D1 Compliance Guard|Compliance Guard (D1)]]
- **Evidence:** [[Research Report#^src-26|26]][[Research Report#^src-27|27]][[Sources#^src-126|126]]–[[Sources#^src-128|128]]

## 2. Product and how it works

Large banks and digital lenders often build bespoke employee/partner Android apps wired straight into their core loan systems rather than buying a unified multi-channel collections platform [[02 Landscape and Prior Art]]:

- **Canara Loan Recovery (`com.canara.loanrecovery`):** Built for internal bank staff and authorized agents to track [[G3 When Payments Stop#NPA (Non-Performing Asset)|NPA]] accounts and access internal recovery reports [[Research Report#^src-27|27]]. Separates SWL, NPA, and [[G3 When Payments Stop#SMA (Special Mention Account)|SMA]] portfolios across different tabs [[02 Landscape and Prior Art]].
- **MyFIRST Partner SmartCollect (`com.idfcfirstbank.smartcollect`):** Built for registered IDFC FIRST field agents (including JLG/microfinance) to view newly assigned cases in list and map mode, inspect borrower details, dial borrowers, geo-tag visits, issue multi-mode receipts, create/edit receipt batches, and trigger SMS/email [[G5 Paying Back#Payment Link|payment links]] with OTP validation [[Research Report#^src-26|26]].
- **IDBI Collect (`com.idbibank.idbi_collect`):** Built for office teams and field officers with Customer-360 profiles, one-touch calling, geo-tagged visit feedback, OTP-secured online payment links, and supervisor monitoring [[Sources#^src-126|126]].
- **Collections PWR (`com.pwr.collections`):** Employee CRM app for Ring and Kissht field/collections staff to manage work schedules, client repayment tracking, and in-app calling [[Sources#^src-127|127]].

## 3. Customers and pricing

- **Users & install base (Play Store listings, 2026-11-09):** Captive to each bank or NBFC's own employees and empanelled partner agents (`Canara` 10K+ installs / 104 reviews; `IDFC SmartCollect` 2.65K reviews; `IDBI Collect` 10K+ installs / 75 reviews; `Collections PWR` 539 reviews) [[02 Landscape and Prior Art]][[Research Report#^src-26|26]][[Research Report#^src-27|27]][[Sources#^src-126|126]][[Sources#^src-127|127]].
- **Pricing / availability:** Not sold externally to other lenders; requires substantial internal IT engineering, Play Store release cycles, and core-banking maintenance that small NBFCs and co-op banks cannot fund.

## 4. Coverage of our requirements

_Ratings evaluate the bank in-house app category as evidenced by Google Play descriptions and public user reviews; unadvertised backend capabilities are marked `no` or `unknown`._

| Requirement | Has it? | Evidence |
|---|---|---|
| [[R01 Case Intake\|R1]] Case Intake | partly | Wired to a single lender's internal CBS/LMS [[Research Report#^src-27\|27]][[Sources#^src-126\|126]]; not a reusable multi-lender intake system |
| [[R02 Risk Scoring and Ranked Queue\|R2]] Risk Scoring and Ranked Queue | no | Canara reviews note static SWL/NPA/SMA tabs rather than one dynamic priority-scored worklist [[Research Report#^src-27\|27]] |
| [[R03 Channel Decision\|R3]] Channel Decision | no | Purely field/employee apps; no automated risk-based digital self-cure vs field triage documented |
| [[R04 Allocation\|R4]] Allocation | partly | Displays newly assigned cases in list/map mode [[Research Report#^src-26\|26]]; proximity + performance + risk balancing is `unknown` |
| [[R05 Agent Mobile App\|R5]] Agent Mobile App | yes | Dedicated Android apps for viewing cases, calling, logging visits, and capturing feedback [[Research Report#^src-26\|26]][[Sources#^src-126\|126]] |
| [[R06 Visit and Location Tracking\|R6]] Visit and Location Tracking | yes | Geo-tagging visits and map navigation documented in IDFC SmartCollect and IDBI Collect [[Research Report#^src-26\|26]][[Sources#^src-126\|126]] |
| [[R07 Offline Capability\|R7]] Offline Capability | partly | Weak connectivity causes loading hangs, failed calling prompts, and stale state in reviews [[Research Report#^src-26\|26]][[Research Report#^src-27\|27]][[Sources#^src-127\|127]] |
| [[R08 Digital Nudges\|R8]] Digital Nudges | partly | IDFC/IDBI send payment links via SMS/email [[Research Report#^src-26\|26]][[Sources#^src-126\|126]]; automated frequency-capped multi-channel nudging is `no` (Capital Float borrower listing `CF Collections` drew harassment complaints despite active auto-debit [[Sources#^src-128\|128]]) |
| [[R09 Payment Collection and Receipt\|R9]] Payment Collection and Receipt | yes | Issues digital receipts across payment modes and receipt batches [[Research Report#^src-26\|26]][[Sources#^src-126\|126]] |
| [[R10 Payment Confirmation\|R10]] Payment Confirmation | no | PWR review flags "payment status not updating live" and disputed ₹39,000 cash attribution; IDFC review wants collected balance to auto-zero on pay [[Research Report#^src-26\|26]][[Sources#^src-127\|127]] |
| [[R11 Promise-to-Pay and Escalation\|R11]] Promise-to-Pay and Escalation | partly | Logs visit outcomes/dispositions, though PWR reviews complain cases stay stuck ("not moving into PTP after dispo") [[Sources#^src-127\|127]]; dispute routing is `unknown` |
| [[R12 Dashboards\|R12]] Dashboards | partly | Supervisor monitoring exists in IDBI/Canara descriptions [[Sources#^src-126\|126]], but Canara agents note real-time recovery is not visible [[Research Report#^src-27\|27]] |
| [[R13 Agent Leaderboard\|R13]] Agent Leaderboard | no | No agent leaderboard documented in Play Store listings |
| [[R14 Learning Loop\|R14]] Learning Loop | no | No ML feedback/retraining loop documented |
| [[R15 Audit and Compliance\|R15]] Audit and Compliance | partly | Captures geo-tags, OTPs, and visit reports [[Research Report#^src-26\|26]][[Sources#^src-126\|126]]; automated Jan 2027 RBI window blocks ([[Compliance Rules Register#CR-01 Contact window\|CR-01]]), 24 h notices ([[Compliance Rules Register#CR-03 Pre-visit notice\|CR-03]]), and evidence packs are `no` / `unknown` |
| [[R16 Security and Privacy\|R16]] Security and Privacy | partly | Enforces strict OTP timeouts/logins [[Research Report#^src-27\|27]], but direct one-touch dialing exposes raw borrower numbers instead of masked call proxies [[Sources#^src-126\|126]] |
| [[R17 Role Permissions\|R17]] Role Permissions | partly | Separates employee/agent and supervisor visibility [[Sources#^src-126\|126]]; 4-tier L1/L2/Exec/Agent parity is `unknown` |
| [[R18 Default Classification\|R18]] Default Classification | no | Consumes static core-banking SMA/NPA tags rather than configurable missed-EMI rules [[Research Report#^src-27\|27]] |
| [[R19 Sentiment View\|R19]] Sentiment View | no | No borrower sentiment analysis or city/state view documented |
| [[R20 Borrower Note Capture\|R20]] Borrower Note Capture | partly | Typed visit feedback forms exist [[Research Report#^src-26\|26]]; multilingual voice-to-text borrower note capture is `no` |
| [[R21 Shared Case Record\|R21]] Shared Case Record | no | Reviews flag "payment status not updating live", "not moving into PTP after dispo", and split SWL/SMA/NPA tabs lacking live recovery visibility [[Research Report#^src-27\|27]][[Sources#^src-127\|127]] |
| [[R22 Mobile-First Auditable Scalable\|R22]] Mobile-First Auditable Scalable | partly | Mobile apps tied to single-bank infrastructure [[Research Report#^src-27\|27]][[Sources#^src-126\|126]], but not multi-lender scalable and poor on reliability (2.3★–4.1★) [[Research Report#^src-26\|26]][[Research Report#^src-27\|27]] |
| [[R23 Prototype and Pilot-to-Scale\|R23]] Prototype and Pilot-to-Scale | n/a | Hackathon deliverable requirement — does not apply to captive bank apps |
| [[R24 AI-Driven Approach\|R24]] AI-Driven Approach | no | Operational workflow apps only; no AI scoring, STT, or learning loop documented [[Research Report#^src-26\|26]][[Research Report#^src-27\|27]][[Sources#^src-126\|126]] |

## 5. What users complain about

Play Store samples fetched 2026-11-09 show deep daily usability failures [[02 Landscape and Prior Art]]:
- **Canara Loan Recovery (2.3★, 104 reviews):** "unable to login at all. biometric login should be there" (1★ Aug 2026); "Everytime fresh login with otp is required"; "real-time recovery is not visible… SWL, NPA and SMA are placed under separate tabs… logs out too quickly" [[Research Report#^src-27|27]][[02 Landscape and Prior Art]].
- **MyFIRST Partner SmartCollect (3.9★, 2.65K reviews):** "logs me out repeatedly… training videos also have to be played repeatedly" (1★ Aug 2026); "each time we need to clear memory very slow" (2★ Sep 2026); wants collected amount to auto-zero once paid ("Frustrated!", 1★ Oct 2026) [[Research Report#^src-26|26]][[02 Landscape and Prior Art]].
- **IDBI Collect (4.1★, 75 reviews):** Sparse text-light negative ratings ("Third class app… Not recommaned", "Wasting time") [[Sources#^src-126|126]][[02 Landscape and Prior Art]].
- **Collections PWR (4.5★, 539 reviews):** Disputed "₹39,000 cash payment/collection that has been shown under my name" (1★ Sep 2026); "not moving into PTP after dispo. payment status not updating live" (5★ Aug 2026); in-app call prompt failures on slow connections [[Sources#^src-127|127]][[02 Landscape and Prior Art]].
- **Borrower-side (`CF Collections`, `com.capitalfloat.collections`, 2.9★, 219 reviews):** "Repeated phone calls early morning every day… auto debit… executed successfully every month. Why can't they just send a sms." [[Sources#^src-128|128]][[02 Landscape and Prior Art]].
- See [[Field App Review Themes]] for synthesized build requirements.

## 6. What we copy, and what we avoid

- **Copy:** List + map case switcher and batch digital receipt capability (`IDFC SmartCollect`) [[Research Report#^src-26|26]]; direct core-system alignment (adapted into a single shared case record [[R21 Shared Case Record|R21]]).
- **Avoid:** Forced OTP re-logins and short session timeouts (use device-bound PIN/biometric unlock per [[Differentiator Register#D5 Field-Proof App|D5]]), split SMA/NPA portfolio tabs, manual payment status updates that leave stale balances or unverified cash attribution ([[Differentiator Register#D2 Payment Truth|D2]]), and calling borrowers who already paid via auto-debit ([[Compliance Rules Register#CR-06 No harsh methods|CR-06]]).

## 7. Open questions

- [ ] Have any public-sector banks updated their in-house recovery apps with [[Compliance Rules Register#CR-03 Pre-visit notice|CR-03]] 24-hour visit blocks ahead of 1 Jan 2027?
- [ ] How do IDFC SmartCollect and IDBI Collect reconcile cash receipt batches when an agent's device loses connectivity mid-batch?

## Sources

- [[Research Report#Competitor table|Research Report › Competitor table]] (`^src-26`, `^src-27`)
- [[02 Landscape and Prior Art]]
- [[Sources#^src-126|126]]–[[Sources#^src-128|128]]
