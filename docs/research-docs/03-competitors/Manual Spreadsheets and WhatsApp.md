---
type: competitor
status: researching
owner: AI
updated: 2026-12-01
tags: [competitor]
---

# Manual Spreadsheets and WhatsApp

> **Status: researching (drafted by AI, pending teammate review).** Expands the stub copied from [[Research Report#Competitor table|Research Report › Competitor table]] and [[02 Landscape and Prior Art]].

## 1. Snapshot

- **Covers:** Spreadsheets (Excel/CSV exports) + disconnected dialers + informal WhatsApp usage (the baseline manual workflow named in [[Original-Problem-Statement|the problem statement]]) [[02 Landscape and Prior Art]][[Sources#^src-139|139]]–[[Sources#^src-141|141]]
- **Does well:** Zero software license fee, familiar to branch managers, fast ad-hoc filtering for tiny portfolios [[Research Report#Competitor table|Research Report]]
- **Real gap:** Every account is treated alike with no dynamic scoring; unprotected PII circulated in spreadsheets; ~60% manual agency work; stale EOD reconciliation causing harassment after payment; **impossible to prove compliance** with the [[G7 Rules That Protect Borrowers#RBI Recovery-Agent Directions 2026|1 Jan 2027 RBI rules]] ([[Compliance Rules Register#CR-01 Contact window|CR-01]]–[[Compliance Rules Register#CR-03 Pre-visit notice|CR-03]]) [[Research Report#^src-28|28]][[Sources#^src-139|139]][[Sources#^src-140|140]]
- **Our edge:** One [[R21 Shared Case Record|shared case record (R21)]], explainable priority queue ([[R02 Risk Scoring and Ranked Queue|R2]] / [[Differentiator Register#D8 Plain-Language Reason Codes|D8]]), automated pin-code + DPD [[G4 Collecting the Money#Allocation|allocation]] ([[R04 Allocation|R4]]), gateway-confirmed paid state ([[Differentiator Register#D2 Payment Truth|D2]]), and an un-bypassable [[Differentiator Register#D1 Compliance Guard|Compliance Guard (D1)]]
- **Evidence:** [[Original-Problem-Statement]] · [[Research Report#^src-28|28]] · [[Research Report#^src-31|31]] · [[Sources#^src-139|139]]–[[Sources#^src-142|142]] *(⚠ no primary India survey found specifically documenting informal WhatsApp groups for agent coordination [[02 Landscape and Prior Art]])*

## 2. Product and how it works

In small and mid-sized NBFCs, co-operative banks, and traditional 30–100-agent third-party [[G4 Collecting the Money#Collection Agency and DRA|collection agencies]], recovery still runs on a fragmented manual loop [[Research Report#^src-28|28]][[Sources#^src-139|139]]–[[Sources#^src-141|141]]:

1. **Unprotected Excel exports:** Core LMS tools export daily or monthly overdue/[[G3 When Payments Stop#Bounce|bounce]] lists as unprotected Excel/CSV files, distributed across dozens or even hundreds of small agencies [[Sources#^src-139|139]][[Sources#^src-141|141]].
2. **Manual slicing & blind dialing:** Managers slice rows by region/agency; telecallers dial 150–200 numbers daily on basic dialers (industry articles cite ~70% hitting voicemail/switched-off/screened calls, 18–31% connect rates, ₹38–62 manual cost per contact, and >50% annual caller attrition — secondary practitioner estimates) [[Sources#^src-140|140]]. Roughly **60% of small-agency activity is manual** [[Research Report#^src-28|28]].
3. **Informal WhatsApp & cash handoffs:** Secondary industry sources describe agents sending ad-hoc reminders or payment QR screenshots over personal WhatsApp/web accounts, creating unmonitored "shadow" communications with zero central audit trail [[Sources#^src-141|141]]. *(Note: while Piramal Finance reports official WhatsApp API drives >60% of collections [[Research Report#^src-31|31]], no primary source was found confirming informal WhatsApp groups as an Indian agency-coordination standard [[02 Landscape and Prior Art]].)*
4. **End-of-day (EOD) reconciliation:** Cash, bank transfers, and ad-hoc [[G5 Paying Back#UPI (Unified Payments Interface)|UPI]] payments are matched back against master spreadsheets manually at EOD, causing delayed ledger updates and repeat reminder calls to borrowers who have already paid [[Sources#^src-141|141]].

## 3. Customers and pricing

- **Who uses it:** Middle- and base-layer NBFCs, co-operative banks, and small 30–100-agent regional recovery firms [[Research Report#^src-28|28]][[Research Report#9. Business and impact case|Research Report §9]][[Sources#^src-139|139]].
- **Effective cost:** Software cost appears ₹0, but **agency payout commissions** run ~2–5% of dues in DPD 7–30 and climb to **40–60% in DPD 180+**, with offline portfolio [[G6 Measuring Collections#Collection Efficiency|efficiency]] around 12–15% [[Sources#^src-139|139]]. Worse, a single RBI conduct enforcement dwarfs software fees (e.g. Bajaj Finance ₹2.5 crore penalty [[Research Report#^src-81|81]], Mahindra Finance third-party agent ban [[Research Report#^src-16|16]]).

## 4. Coverage of our requirements

_Evaluates the manual Excel + personal WhatsApp + basic dialer baseline against RecoverIQ's 20 functional requirements._

| Requirement | Has it? | Evidence |
|---|---|---|
| [[R01 Case Intake\|R1]] Case Intake | no | Static CSV/Excel exports create duplicate/stale copies across agencies [[Sources#^src-139\|139]][[Sources#^src-141\|141]] |
| [[R02 Risk Scoring and Ranked Queue\|R2]] Risk Scoring and Ranked Queue | no | No dynamic scoring; accounts are worked flatly or by "gut feel" [[Sources#^src-140\|140]] |
| [[R03 Channel Decision\|R3]] Channel Decision | no | No automated low-risk self-cure vs high-risk field routing [[Sources#^src-139\|139]] |
| [[R04 Allocation\|R4]] Allocation | partly | Managers split Excel sheets manually by region/agency [[Sources#^src-141\|141]]; no proximity/performance/workload optimization |
| [[R05 Agent Mobile App\|R5]] Agent Mobile App | no | Agents rely on personal phones, spreadsheets, and ad-hoc messaging [[Research Report#^src-28\|28]][[Sources#^src-140\|140]] |
| [[R06 Visit and Location Tracking\|R6]] Visit and Location Tracking | no | No verified GPS or timestamped check-in at borrower premises |
| [[R07 Offline Capability\|R7]] Offline Capability | partly | Local spreadsheet copies open offline, but cause conflicting versions with zero conflict-safe sync |
| [[R08 Digital Nudges\|R8]] Digital Nudges | no | Ad-hoc personal WhatsApp/SMS violates [[Compliance Rules Register#CR-11 SMS template registration\|DLT (CR-11)]], lacks [[Compliance Rules Register#CR-01 Contact window\|quiet hours (CR-01)]], and has no global [[Compliance Rules Register#CR-06 No harsh methods\|frequency caps (CR-06)]] |
| [[R09 Payment Collection and Receipt\|R9]] Payment Collection and Receipt | partly | Cash and ad-hoc QR screenshots lack standardized instant digital receipts ([[Compliance Rules Register#CR-05 Prompt receipt\|CR-05]]) [[Sources#^src-141\|141]] |
| [[R10 Payment Confirmation\|R10]] Payment Confirmation | no | Manual EOD spreadsheet matching causes stale status, cash leakage, and post-payment harassment |
| [[R11 Promise-to-Pay and Escalation\|R11]] Promise-to-Pay and Escalation | no | PTP notes sit in spreadsheet cells with no automated broken-promise escalation or dispute routing |
| [[R12 Dashboards\|R12]] Dashboards | no | Delayed manual tallying; no live collection rate, ageing, or cost-per-recovery visibility [[Research Report#^src-28\|28]] |
| [[R13 Agent Leaderboard\|R13]] Agent Leaderboard | no | Manual month-end counts unadjusted for bucket difficulty or complaints |
| [[R14 Learning Loop\|R14]] Learning Loop | no | Zero automated outcome feedback into scoring |
| [[R15 Audit and Compliance\|R15]] Audit and Compliance | no | Cannot prove 08:00–19:00 contact window ([[Compliance Rules Register#CR-01 Contact window\|CR-01]]), 6-month call recordings ([[Compliance Rules Register#CR-02 Call recording and retention\|CR-02]]), or 24 h visit notice ([[Compliance Rules Register#CR-03 Pre-visit notice\|CR-03]]) |
| [[R16 Security and Privacy\|R16]] Security and Privacy | no | Unprotected Excel files expose raw unmasked PII ([[Compliance Rules Register#CR-10 Masking, logs and breach reporting\|CR-10]]) across external agencies [[Sources#^src-139\|139]] |
| [[R17 Role Permissions\|R17]] Role Permissions | no | Shared spreadsheets grant flat unmasked row access rather than least-privilege 4-tier RBAC |
| [[R18 Default Classification\|R18]] Default Classification | no | Relies on upstream export filtering rather than configurable missed-EMI rules |
| [[R19 Sentiment View\|R19]] Sentiment View | no | No borrower sentiment tracking or geographic aggregation |
| [[R20 Borrower Note Capture\|R20]] Borrower Note Capture | no | Scattered text notes across spreadsheets/personal chats; no multilingual voice-to-text |
| [[R21 Shared Case Record\|R21]] Shared Case Record | no | Separate Excel files and personal WhatsApp chats guarantee conflicting, stale statuses [[Sources#^src-139\|139]][[Sources#^src-141\|141]] |
| [[R22 Mobile-First Auditable Scalable\|R22]] Mobile-First Auditable Scalable | no | Desktop spreadsheets with zero audit trail and manual bottlenecks (~60% manual agency work) [[Research Report#^src-28\|28]] |
| [[R23 Prototype and Pilot-to-Scale\|R23]] Prototype and Pilot-to-Scale | n/a | Hackathon deliverable requirement — does not apply to manual spreadsheet workarounds |
| [[R24 AI-Driven Approach\|R24]] AI-Driven Approach | no | Zero AI or rule-engine automation [[Sources#^src-140\|140]] |

## 5. What users complain about

- **Branch managers ([[P2 Level-2 Manager|P2]] / [[P3 Level-1 Manager|P3]]):** Zero live visibility into which agencies or agents actually visited borrowers, which [[G4 Collecting the Money#PTP (Promise to Pay)|PTPs]] broke over the weekend, or whether an agent harassed a borrower outside 08:00–19:00 [[Research Report#1. Problem decoded|Research Report §1]][[Research Report#^src-28|28]].
- **Field agents & telecallers:** Calling borrowers blind without past context across loans, wasting trips on already-paid accounts due to EOD sync lags, and high caller burnout from manual dialing [[Sources#^src-140|140]][[Sources#^src-141|141]].
- **Borrowers ([[P5 Borrower|P5]]):** Harassment after payment, calls from anonymous personal numbers instead of [[G7 Rules That Protect Borrowers#1600 and 140 Number Series|1600-series]] lines, and exposure of sensitive loan data via unprotected spreadsheets [[Research Report#^src-11|11]][[Sources#^src-139|139]].

## 6. What we copy, and what we avoid

- **Copy:** Simplicity of onboarding — importing a CSV/Excel overdue list on day one (`R1`) so a small NBFC can launch a one-branch [[G8 Business and Market Words#Pilot and Rollout|pilot]] without waiting months for core-banking API middleware.
- **Avoid:** Everything else about the manual workflow: flat unprioritised lists, unprotected PII files, personal WhatsApp shadows, EOD payment blind spots, and zero compliance proof.

## 7. Open questions

- [ ] Can we interview 2–3 local NBFC branch managers or agency coordinators ([[04 Stress Test]] item #20) to verify concrete spreadsheet + WhatsApp field workflows in Maharashtra?
- [ ] What exact per-agent SaaS price ([[Open Questions]] `OQ-03`) makes switching off "free" Excel + WhatsApp effortless for a 50-agent lender?

## Sources

- [[Original-Problem-Statement]]
- [[Research Report#Competitor table|Research Report › Competitor table]] (`^src-28`, `^src-31`, `^src-11`, `^src-16`, `^src-81`)
- [[02 Landscape and Prior Art]]
- [[Sources#^src-139|139]]–[[Sources#^src-142|142]]
