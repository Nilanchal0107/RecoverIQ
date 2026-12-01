---
type: customer
id: P2
status: researching
owner: AI
updated: 2026-12-01
tags: [customer]
---

# P2 Level-2 Manager

> **Status: researching (drafted by AI, pending teammate review).** Expands the stub copied from [[01 Product Brief#Personas|Product Brief › Personas]] using [[Assumptions#AS2 Manager seniority|AS2]] (branch/team manager supervising agents), industry workflow evidence, and compliance obligations. Seniority order vs [[P3 Level-1 Manager|P3]] remains open with the organisers (`Q5` in [[Open Questions]]).

## 1. Snapshot

- **Who:** Level-2 Manager — branch or team collections lead supervising in-house telecallers, field officers, and third-party [[G4 Collecting the Money#Collection Agency and DRA|collection agencies]] ([[Assumptions#AS2 Manager seniority|AS2]]).
- **Situation:** Runs daily execution on a branch/team portfolio (e.g., ~2,000 [[G3 When Payments Stop#Due Date and Overdue|overdue]] accounts in [[Research Report#1. Problem decoded|Research Report §1]]). [[G4 Collecting the Money#Allocation|Allocates]] and reassigns cases by [[G3 When Payments Stop#DPD (Days Past Due)|DPD]] [[G3 When Payments Stop#Bucket|bucket]] and geography, coordinates tele-calling and field visits, chases broken [[G4 Collecting the Money#PTP (Promise to Pay)|PTPs]], reconciles receipts, and answers to [[P3 Level-1 Manager|P3]] on monthly [[G6 Measuring Collections#Roll Rate|roll rates]] and [[G6 Measuring Collections#Collection Efficiency|collection efficiency]] [[01 Domain and Regulation#1.3 Who does the collecting|01 Domain and Regulation §1.3]][[Sources#^src-139|139]]–[[Sources#^src-141|141]].
- **Current workaround:** Exports unprotected overdue CSV/Excel dumps from the core LMS, manually slices sheets with VLOOKUPs across internal teams and external agencies (often dozens of small 30–100-agent agencies [[Research Report#^src-28|28]][[Sources#^src-139|139]]), checks disconnected dialer reports, and chases field updates over phone calls or informal messages [[01 Product Brief#Personas|01 Product Brief]][[Sources#^src-140|140]] *(WhatsApp group coordination ⚠ unverified in primary India sources [[02 Landscape and Prior Art]])*.
- **Needs:** Deduplicated CSV/JSON intake, an explainable risk-ranked queue, automated pin-code + DPD + [[G7 Rules That Protect Borrowers#IIBF Certificate|IIBF]]-gated allocation with bulk reassignment, live GPS check-in visibility, an automated broken-PTP and [[G4 Collecting the Money#Dispute|dispute]] inbox, branch deposit confirmation for cash truth, and 1-click case [[G7 Rules That Protect Borrowers#Audit Trail and Evidence Pack|evidence packs]] [[01 Product Brief#Features|01 Product Brief › Features]][[Differentiator Register#D1 Compliance Guard|D1]][[Differentiator Register#D2 Payment Truth|D2]].

## 2. A day in their work

_Workflow synthesized from [[Research Report#1. Problem decoded|Research Report §1]], [[Sources#^src-139|139]]–[[Sources#^src-141|141]], and RecoverIQ's draft journeys `J1` and `J4` in [[02 UX Brief#Journeys|02 UX Brief › Journeys]]._

1. **Monday morning intake & triage (`S12`, `S3`):** Imports fresh overdue/[[G3 When Payments Stop#Bounce|bounce]] CSV exports from the core LMS without creating duplicate cases ([[R01 Case Intake|R1]]) or breaking Excel macros [[Original-Problem-Statement]]. Opens the priority-ranked queue (`S3`) to inspect top-scored [[G3 When Payments Stop#SMA (Special Mention Account)|SMA]] and [[G3 When Payments Stop#NPA (Non-Performing Asset)|NPA]] accounts with top-3 plain-language reasons ([[R02 Risk Scoring and Ranked Queue|R2]], `D8`), and overrides digital vs field routing ([[R03 Channel Decision|R3]], logged) when local context warrants.
2. **Morning allocation & rebalancing (`S5`):** Runs pin-code + DPD-bucket + IIBF-eligibility allocation ([[Assumptions#AS1 Allocation basis|AS1]], [[R04 Allocation|R4]]), blocking assignment to uncertified agents outside the 1-year grace window ([[Compliance Rules Register#CR-04 Certified agents only|CR-04]]) and balancing case loads. Bulk-reassigns cases when a telecaller or field agent is absent or drops out—important given >50% annual telecaller attrition cited in industry articles [[Sources#^src-140|140]].
3. **Midday escalation, broken PTPs & disputes (`S6`, `S4`):** Works the escalation inbox (`S6`) where the scheduler automatically flags overnight/weekend broken PTPs ([[R11 Promise-to-Pay and Escalation|R11]]), late offline compliance violations ([[04 Stress Test]] #3), and flagged GPS check-in distances (`D9`). Routes borrower disputes (`"already paid"`, `"wrong fee"`) to resolution while nudges stay paused ([[Assumptions#AS5 Promise-to-pay routing|AS5]]). May send ad-hoc compliant nudges or generate payment links (`S4`, [[R08 Digital Nudges|R8]]), or unmask a masked phone/address for an escalated follow-up with a logged audit reason ([[04 API & Data Brief#Auth and roles|04 API & Data Brief]] O9).
4. **Live field verification & cash deposit confirmation (`S2`, `S4`):** Monitors today's field check-ins on the branch dashboard/map ([[R06 Visit and Location Tracking|R6]], [[R12 Dashboards|R12]]). When an agent returns with cash collected against a provisional receipt, confirms the bank/branch deposit (`O32` in [[04 API & Data Brief#Operations|04 API & Data Brief]]) so the [[G5 Paying Back#Ledger|ledger]] flips the case to `PAID` and issues the final receipt ([[04 Stress Test]] #11, [[R10 Payment Confirmation|R10]]).
5. **Evening review & audit readiness (`S10`, `S4`):** Checks branch collection rate, [[G3 When Payments Stop#Ageing|ageing]] movement, and difficulty-adjusted agent leaderboard ([[R13 Agent Leaderboard|R13]], `D4`) without manual MIS spreadsheet assembly. Downloads a PDF/JSON [[G7 Rules That Protect Borrowers#Audit Trail and Evidence Pack|evidence pack]] (`O8`) whenever a borrower complains or [[P3 Level-1 Manager|P3]] asks to verify conduct on a contested case.

## 3. Goals

- **Prevent bucket roll-forward and lift branch cure rates:** Stop SMA-0/1/2 accounts from slipping past 90 DPD into [[G3 When Payments Stop#NPA (Non-Performing Asset)|NPA]] by prioritising persuadable/high-risk accounts rather than working flat lists equally [[Original-Problem-Statement]][[01 Domain and Regulation#1.4 Glossary (plain definitions)|01 Domain and Regulation §1.4]].
- **Eliminate wasted tele-calling and field trips:** Secondary industry practitioner data cites telecallers making 150–200 calls/day with ~70% unanswered/screened, 18–31% connect rates, and ₹38–62 manual cost per contact [[Sources#^src-140|140]]; routing low-risk cases to digital [[G4 Collecting the Money#Self-Cure|self-cure]] frees scarce field capacity [[Original-Problem-Statement]].
- **Keep agencies and agents within RBI 2026 guardrails:** Ensure zero out-of-window contacts (`CR-01`), valid 24-hour pre-visit notices (`CR-03`), IIBF compliance (`CR-04`), and complete call recording/logs (`CR-02`) before `P3` or RBI audits surface a breach [[Research Report#1. Problem decoded|Research Report §1]].
- **Eliminate EOD cash and agency commission disputes:** Ensure agency recovery claims match confirmed gateway/deposit receipts rather than delayed spreadsheets [[Sources#^src-127|127]][[Sources#^src-139|139]][[Sources#^src-141|141]].

## 4. Pains, with evidence

1. **Spreadsheet chaos, duplicate/stale sheets, and manual MIS:** Agencies receive unprotected Excel files and manual monthly/daily slices [[Sources#^src-139|139]][[Sources#^src-141|141]]; LeadSquared notes *"Most NBFCs are still running collections on Excel, disconnected dialers, and gut feel"* (vendor claim [[Sources#^src-140|140]]). Re-importing daily dumps risks duplicates and conflicting versions across agencies [[Original-Problem-Statement]][[Manual Spreadsheets and WhatsApp]].
2. **Blindness into field activity and broken PTPs:** Branch managers on Monday mornings cannot verify whether agents actually visited borrowers or which weekend promises broke [[Research Report#1. Problem decoded|Research Report §1]][[Original-Problem-Statement]]. Existing apps show stale disposition states (`Collections PWR`: *"not moving into PTP after dispo. payment status not updating live"* [[Sources#^src-127|127]]).
3. **EOD reconciliation lag causing post-payment harassment & attribution fights:** Delayed manual matching between cash/UPI and Excel leads to follow-up calls after payment [[Sources#^src-141|141]] and disputed cash figures such as the ₹39,000 misattributed cash review on `Collections PWR` [[Sources#^src-127|127]].
4. **High agent/caller churn and agency turnover:** Secondary practitioner articles report >50% annual telecaller attrition [[Sources#^src-140|140]], while *Business Today* documents sole-proprietorship agencies living *"hand to mouth"* and shutting down on the fly [[Research Report#^src-19|19]]—requiring constant reassignment without losing case notes (`R4`, `R21`).
5. **No pre-action compliance proof ahead of 1 Jan 2027:** Spreadsheets and ad-hoc phone calls cannot prove every contact stayed inside 08:00–19:00 (`CR-01`), gave 24 h visit notice (`CR-03`), or recorded consent (`CR-02`), exposing the branch to [[P3 Level-1 Manager|P3]]/regulator escalation [[Research Report#1. Problem decoded|Research Report §1]][[Research Report#^src-1|1]].
6. **Unfair/uninspectable staff rankings and PII exposure:** Raw collection totals ignore bucket difficulty and harsh-conduct complaints (`D4` [[Collections Metrics]]), while circulating unmasked borrower phones in Excel breaches [[Compliance Rules Register#CR-10 Masking, logs and breach reporting|DPDP masking (CR-10)]] [[Sources#^src-139|139]].

## 5. What they need from RecoverIQ

Requirements whose draft features in [[01 Product Brief#Features|Product Brief › Features]] name this persona: [[R01 Case Intake|R1]] · [[R02 Risk Scoring and Ranked Queue|R2]] · [[R03 Channel Decision|R3]] · [[R04 Allocation|R4]] · [[R06 Visit and Location Tracking|R6]] · [[R08 Digital Nudges|R8]] · [[R10 Payment Confirmation|R10]] · [[R11 Promise-to-Pay and Escalation|R11]] · [[R12 Dashboards|R12]] · [[R13 Agent Leaderboard|R13]] · [[R15 Audit and Compliance|R15]] · [[R17 Role Permissions|R17]] · [[R22 Mobile-First Auditable Scalable|R22]] · [[R24 AI-Driven Approach|R24]] *(plus logged unmasking in [[R16 Security and Privacy|R16]] and single-record parity in [[R21 Shared Case Record|R21]])*.

- **Idempotent intake & unified case record (`F1`, `F5` · `S12`, `S4`):** CSV/JSON upload deduplicating on `(lender_id, loan_account_no)` with clear created/updated/rejected counts (`R1`), backed by one shared case record (`R21`).
- **Explainable queue & channel control (`F2`, `F3` · `D8` · `S3`, `S4`):** Priority score + top-3 plain-language reasons (`R2`) and logged channel overrides (`R3`).
- **Constraint-aware allocation & bulk reassignment (`F4` · `S5`):** Pin-code, DPD-bucket, IIBF-certification, and capacity filters with greedy/OR-Tools assignment ([[Assumptions#AS1 Allocation basis|AS1]], `CR-04`) plus instant bulk reassignment (`R4`) that gracefully locks reassigned mobile copies (`R7`).
- **Escalation inbox, deposit confirmation & evidence packs (`F9`–`F11`, `F15` · `D1`, `D2` · `S4`, `S6`):** Flagged far check-ins (`D9`), automated broken-PTP and dispute queues (`R11`), branch cash deposit confirmation (`O32`), logged PII unmasking (`O9`), and 1-click PDF/JSON evidence pack export (`O8`).
- **Branch dashboards & fair leaderboard (`F12`, `F13` · `D4` · `S2`, `S10`):** Scoped collection rate, ageing, cost per recovery, live field check-in map (`R12`), and drill-down leaderboard penalising harsh actions (`R13`).

## 6. Device, language and working conditions

- **Devices:** Desktop/laptop browser for dense tables, bulk imports, and allocation boards, paired with mobile phone for branch check-ins and supervisor calls [[02 UX Brief#Personas recap (UX traits)|02 UX Brief]].
- **Language:** Primarily English UI at branch-management level, with optional Hindi/regional labels ([[02 UX Brief#Personas recap (UX traits)|02 UX Brief]]) to read vernacular borrower notes captured via [[R20 Borrower Note Capture|R20]] transcripts.
- **Bandwidth & workspace:** Branch-office broadband; high multitasking load juggling field agents, telecallers, agency coordinators, and month-end bucket closures—requiring dense, scannable tables and instant status badges (`S3`, `S5`, `S6`) rather than bloated multi-page forms [[02 UX Brief#Personas recap (UX traits)|02 UX Brief]].
- **Tech literacy:** Spreadsheet-fluent (heavy Excel VLOOKUP/pivot users) [[02 UX Brief#Personas recap (UX traits)|02 UX Brief]]; comfortable adopting structured web queues if import/export friction is lower than manual Excel.

## 7. Quotes and evidence

- **Problem statement baseline:** *"Lenders still chase overdue accounts using spreadsheet-based allocation, delayed updates, limited visibility into field activity, inefficient field efforts, and poorly maintained data."* [[Original-Problem-Statement]]
- **Industry Excel & dialer baseline (LeadSquared):** *"Most NBFCs are still running collections on Excel, disconnected dialers, and gut feel."* Also cites 150–200 daily manual dials, ~70% hitting voicemail/switched-off/screened calls, 18–31% connect rates, ₹38–62 manual cost/contact, and >50% annual caller attrition (secondary practitioner estimates) [[Sources#^src-140|140]].
- **Agency Excel & commission baseline (EightyEight Substack):** Agencies *"typically receive borrower data in the form of unprotected excel files"*; a lender may use *"anywhere from a dozen to hundreds"* of agencies, with payouts escalating from 2–5% (DPD 7–30) to 40–60% (DPD 180+) and offline collection efficiency around 12–15% [[Sources#^src-139|139]].
- **Manual agency proportion (DPDzero / Inc42):** Third-party agencies are often 30–100 agents working from Excel sheets or dialers, with **~60% of activity manual** [[Research Report#^src-28|28]].
- **Evidence gap:** Primary interviews with 2–3 local NBFC branch/team managers ([[04 Stress Test]] item #20; [[Manual Spreadsheets and WhatsApp]]) have not yet been conducted to validate exact branch span-of-control and case volume per L2 manager.

## 8. Open questions

- [ ] Confirm organiser answer to `Q5` in [[Open Questions]] (whether L2 or L1 is senior; currently governed by [[Assumptions#AS2 Manager seniority|AS2]]).
- [ ] Interview 2–3 local NBFC branch collections managers ([[04 Stress Test]] item #20) to validate typical span of control (agents/agencies per L2 manager), daily active queue size (~2,000 accounts assumption in [[Research Report#1. Problem decoded|Research Report §1]]), and cash-deposit reconciliation cadence.
- [ ] Define exact L2 unmasking and channel-override permissions vs [[P3 Level-1 Manager|P3]] in [[R17 Role Permissions]] and [[R03 Channel Decision]].
- [ ] Confirm what unit cost defaults are needed for branch-level `"cost per recovery"` (`A8` in [[01 Product Brief#Assumptions and open questions|01 Product Brief]], feeds [[R12 Dashboards]]).

## Sources

- [[Original-Problem-Statement]] · [[Assumptions#AS1 Allocation basis|AS1]] · [[Assumptions#AS2 Manager seniority|AS2]] · [[Assumptions#AS5 Promise-to-pay routing|AS5]]
- [[01 Product Brief#Personas|Product Brief › Personas]] · [[02 UX Brief#Personas recap (UX traits)|UX Brief › Personas recap]] · [[04 API & Data Brief#Auth and roles|API & Data Brief › Auth and roles]]
- [[Research Report#1. Problem decoded|Research Report §1]] (`^src-1`, `^src-19`, `^src-28`)
- [[Sources#^src-127|127]] · [[Sources#^src-139|139]]–[[Sources#^src-141|141]]
