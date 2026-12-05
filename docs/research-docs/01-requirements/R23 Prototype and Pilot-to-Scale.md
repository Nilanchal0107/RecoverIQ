---
type: quality-requirement
id: R23
priority: must
status: locked
owner: AI
updated: 2026-12-06
tags: [requirement]
---

# R23 Prototype and Pilot-to-Scale

> **Status: researching (drafted by AI, pending teammate review).** Pre-filled on 2026-11-13 from the frozen [[Research Report]]. The "current plan" below is a draft until this note is `locked`. How to fill it in: [[Conventions]].

## 1. What the problem statement says

> "A working, demonstrable prototype … Teams should show a credible path from a small pilot to large-scale rollout" (Expected Outcome)

Source: [[Brief#Scope (confirmed by owner, 2026-11-09)|Brief › Scope]], verbatim text in [[Original-Problem-Statement]].

**Our reading:** The team must show a working prototype that can be demonstrated, not slides alone, and a believable plan for going from a small pilot to a large rollout [[Original-Problem-Statement]]. The prototype should show an overdue case being prioritised, acted on and tracked from start to resolution [[Original-Problem-Statement]]. **Why it matters:** this is how the entry is judged. Judges score innovation, problem understanding, technical feasibility, implementation, impact and presentation [[Research Report#^src-73|73]]; at a college event that rewards a live demo that works and a clear story [[Research Report#1. Problem decoded|Research Report §1]]. A pilot-to-scale path is what makes a lender-facing product credible beyond the hackathon. **Not settled here:** the demo path, the pilot's size and success measure, and the finals deliverable (section 6; organiser question Q6 in [[Open Questions]]).

## 2. What it means in practice

_Turn the wording into something measurable or checkable._

- **Demonstrable end-to-end prototype (`J1`):** Shows one live overdue-account flow from deduplicated intake ([[R01 Case Intake|R1]]), explainable scoring ([[R02 Risk Scoring and Ranked Queue|R2]]), and channel routing ([[R03 Channel Decision|R3]]) through live Compliance Guard rule editing ([[R15 Audit and Compliance|R15]]), Razorpay test-mode webhook `PAID` + instant receipt ([[R09 Payment Collection and Receipt|R9]], [[R10 Payment Confirmation|R10]]), airplane-mode mobile check-in/voice note/PTP + sync ([[R05 Agent Mobile App|R5]]–[[R07 Offline Capability|R7]], [[R20 Borrower Note Capture|R20]]), broken-PTP escalation ([[R11 Promise-to-Pay and Escalation|R11]]), 1-click evidence pack, sentiment map ([[R19 Sentiment View|R19]]), leaderboard ([[R13 Agent Leaderboard|R13]]), and manager-reviewed learning loop ([[R14 Learning Loop|R14]])—differentiating from README/CRUD or Kaggle-dashboard-only student entries [[Past Hackathon and Open-Source Projects]][[Research Report#^src-35|35]][[Research Report#^src-36|36]].
- **Honest demo disclosure & third-party attribution (`[[Compliance Rules Register#CR-23 Hackathon originality, IP and third-party attribution|CR-23]]`):** Explicitly labels synthetic borrowers (`AS6`, Faker `en_IN` [[Research Report#^src-71|71]]), Razorpay test mode [[Research Report#^src-44|44]], allow-listed non-DLT demo SMS (`[[Compliance Rules Register#CR-11 SMS template registration|CR-11]]`) [[Research Report#^src-52|52]][[Sources#^src-174|174]], WhatsApp Cloud API 5-number test mode (policy ban disclosed [[Research Report#^src-7|7]][[Research Report#^src-50|50]]), mock `TelephonyProvider` recordings (`S2`), and scoped `simulated_now` (`O44`, [[04 Stress Test]] #10), with a dedicated third-party licences/datasets slide (`[[04 Stress Test]]` #21).
- **Credible 4-phase pilot-to-scale path for `[[P6 Lender as Buyer|P6]]`:** Targets small/mid-size NBFCs (`656` middle-layer NBFCs [[Research Report#^src-74|74]]) and `1,457` Urban Co-op Banks (`458` in Maharashtra [[Sources#^src-169|169]]) facing the **1 Jan 2027** RBI deadline [[Research Report#^src-1|1]] via [[Research Report#9. Business and impact case|Research Report §9]]: **Phase 0 Pilot** (`1` branch, `~10` agents, `4` weeks via CSV `R1`, evaluated honestly via PTP kept & cure rate against the `5%` hold-out `R14`) → **Phase 1 Lender** (all branches, DLT/WABA/1600-series onboarding, internal audit pass) → **Phase 2 Multi-portfolio** (rule-row configuration per product) → **Phase 3 Multi-lender SaaS** (`lender_id` isolation, `[[Compliance Rules Register#CR-24 RBI outsourcing due-diligence and exit portability|CR-24]]` outsourcing due diligence & exit portability [[Sources#^src-168|168]]).
- **Hackathon submission & finals readiness (`[[Rulebook - Hackathon Rules]]`):** Round 0 PPT on official template due `2026-12-30` with embedded `≤ 90 s` demo video (`[[04 Stress Test]]` #21; [[Sources#^src-178|178]]), Round 1 online presentation, and offline 36-hour finals (`23–24 Jan 2027` at VPPCOE) contingent on resolving `Q6` / owner decision `S1` (plans `(a)` vs `(b)` in [[Open Questions]]).

## 3. Which functions carry it

_The requirements and features that together deliver this quality._

- Related requirements: [[R22 Mobile-First Auditable Scalable|R22]]
- Draft features that carry it:
  - F22 Multi-tenant hierarchy + deployment ([[01 Product Brief#Features|Product Brief › Features]])
  - F23 Seed data + demo controls ([[01 Product Brief#Features|Product Brief › Features]])

## 4. How we prove it to judges

_What is shown live, what is shown on a slide._

> **Derived by AI on 2026-12-05 from the decided rules; accepted when the note was locked on 2026-12-06.** (Input to [[PRD]] and [[Traceability Matrix]].) Each line checks the proposed rules in §5 and changes when they change. The ID (`R23-AC1` …) is proposed as the test ID in [[Test Plan]] and [[Traceability Matrix]]. **Live**: shown in the demo; **Test**: automated test; **Slide**: shown as evidence, not run. These replace the draft lines copied from [[01 Product Brief]].

1. **R23-AC1** (Live) Steps 1, 2, 3, 4, 5 and 9 of the R23-BR1 demo path run live end to end (step 3: the block live, the delivery may show in the demo inbox); steps 6 to 8 run live or from a recording (R23-BR1).
2. **R23-AC2** (Live) A 90-second cut of the same path exists as the Round 0 video (R23-BR1).
3. **R23-AC3** (Live) All demo data is labelled synthetic; simulated time shows a banner, is logged next to real time, and only an L1 manager can set it in demo mode ([[R01 Case Intake|R1]]-BR9, [[R17 Role Permissions|R17]]-BR2).
4. **R23-AC4** (Test) The seed generator writes through the import path and refuses (`409`) when real data is present.
5. **R23-AC5** (Slide) The pilot slide shows the Phase 0 measures in R23-BR2 with `n`, and no lift claim. The finals deliverable waits on `Q6` and `S1` (R23-BR3).

## 5. Approach

_What we plan to do and why._

**Current plan (draft, from [[Research Report#7a. Requirements coverage (Prescribed mode)|Research Report §7a]]):**

J1 live demo + rollout slide ([[Research Report#9. Business and impact case|§9]])

**In the demo:** Real

**Options considered:** _To research._

**Decision:** not yet recorded in [[Decision Log]].

**Proposed rules:**

> **Decided by the owner on 2026-12-06 (wave 4 grilling sitting, [[Decision Log]]).** Every rule below was accepted with a change (R23-BR1), the rest as written. Numbers marked "a starting point, not sourced" are now decisions; field interviews (`OQ-06`) may revise them through the change process in [[Conventions]] §4.

1. **R23-BR1 Demo path** (`J1`, about 7 minutes; the slot length is unknown, `Q2`). Steps marked **live** must run live; the rest may fall back to a recording if the laptop or network fails.

   | # | Step | Live? |
   |---|---|---|
   | 1 | Import the CSV; re-import creates 0 new cases ([[R01 Case Intake\|R1]]) | **live** |
   | 2 | Ranked queue with reasons ([[R02 Risk Scoring and Ranked Queue\|R2]]); track split and an audited override ([[R03 Channel Decision\|R3]]) | **live** |
   | 3 | A nudge reaches a team phone; editing the window end time blocks the next one ([[R08 Digital Nudges\|R8]], [[R15 Audit and Compliance\|R15]]) | **live** for the block; delivery to the phone may fall back to the labelled demo inbox ([[R08 Digital Nudges\|R8]]-BR8) |
   | 4 | Agent app in airplane mode: check-in, Hindi voice note, promise; reconnect and sync ([[R05 Agent Mobile App\|R5]]–[[R07 Offline Capability\|R7]], [[R20 Borrower Note Capture\|R20]]) | **live** (transcript may be pre-made) |
   | 5 | Razorpay test payment → webhook `PAID` → receipt ([[R09 Payment Collection and Receipt\|R9]], [[R10 Payment Confirmation\|R10]]) | **live** |
   | 6 | Simulated time breaks a promise → escalation ([[R11 Promise-to-Pay and Escalation\|R11]]) | recording allowed |
   | 7 | Dashboard, leaderboard drill-down, sentiment map ([[R12 Dashboards\|R12]], [[R13 Agent Leaderboard\|R13]], [[R19 Sentiment View\|R19]]) | recording allowed |
   | 8 | Learning proposal approved; queue reorders ([[R14 Learning Loop\|R14]]) | recording allowed |
   | 9 | Evidence pack; tamper with a row and verification fails ([[R15 Audit and Compliance\|R15]]) | **live** |

   The live steps are the two chosen differentiators (D1 Compliance Guard, D5 field-proof app) and the money flow. A 90-second cut of the same path is the Round 0 video.
2. **R23-BR2 Pilot.** Phase 0 as in §2: one branch, about 10 agents, 4 weeks. Success measures (a starting point, not sourced):
   - Running: every outbound contact passes the Guard with zero unflagged violations; no sync loss; at least 80 % of agents active each working day.
   - Outcome: promise kept rate and cure rate, treated cases vs the 5 % hold-out ([[R14 Learning Loop|R14]]-BR3), reported with `n` and without a lift claim unless the numbers support one.
   - Cost per recovery ([[R12 Dashboards|R12]]-BR1) against the branch's previous month.
3. **R23-BR3 Finals deliverable.** Not answerable by research: it waits on `Q6` and `S1` in [[Open Questions]]. The owner sends `Q6` to the organisers; until they answer ([[Assumptions#AS8 Finals format|AS8]]), the demo path above is built so that it can also be re-built at the finals from the vault.

## 6. Open questions

_Anything unanswered. Tick when answered and move the answer into the section above._

- [x] What is the demo path, and which steps must be live?
  - **Decided 2026-12-06:** accepted: R23-BR1.
- [x] What does the pilot look like (size, duration, success measure)?
  - **Decided 2026-12-06:** accepted: R23-BR2.
- [x] What is the finals deliverable, and may pre-built code be used (organiser question Q6)?
  - **Moved (2026-12-06):** to `Q6` / `S1` in [[Open Questions]], covered by [[Assumptions#AS8 Finals format|AS8]] (R23-BR3).

Vault-wide questions live in [[Open Questions]].

## Sources

- [[Research Report#7a. Requirements coverage (Prescribed mode)|Research Report §7a]]
- [[Brief#Scope (confirmed by owner, 2026-11-09)|Brief › Scope]]
