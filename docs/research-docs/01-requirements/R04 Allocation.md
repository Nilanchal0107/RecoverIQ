---
type: requirement
id: R04
priority: must
status: locked
owner: AI
updated: 2026-12-16
tags: [requirement]
---

# R04 Allocation

> **Status: researching (drafted by AI, pending teammate review).** Pre-filled on 2026-11-13 from the frozen [[Research Report]]. The "current plan" below is a draft until this note is `locked`. How to fill it in: [[Conventions]].

## 1. What the problem statement says

> "assign cases to agents based on agent proximity, performance, and risk, with support for reassignment and workload balancing" (Core) + "allocated to agents by pin code and DPD (days past due) bucket" (Essentials)

Source: [[Brief#Scope (confirmed by owner, 2026-11-09)|Brief › Scope]], verbatim text in [[Original-Problem-Statement]].

**Our reading:** Field cases are handed to specific agents. The statement describes the basis two ways: by proximity, performance and risk (Core), and by pin code and DPD bucket (Essentials) [[Original-Problem-Statement]]. Both ask for reassignment (moving cases between agents) and workload balancing (no agent gets more than they can work) [[Original-Problem-Statement]]. [[Assumptions#AS1 Allocation basis|AS1]] reads the two as one: pin code and bucket filter, then proximity, performance and risk rank. See [[G4 Collecting the Money#Allocation|allocation]]. **Why it matters:** "spreadsheet-based allocation" is the first failure the statement lists [[Original-Problem-Statement]]. From 1 Jan 2027 only IIBF-certified agents may be used ([[Compliance Rules Register#CR-04 Certified agents only|CR-04]]) and the borrower must get agency details a day before the first visit ([[Compliance Rules Register#CR-03 Pre-visit notice|CR-03]]), so allocation is also where those rules bite [[Research Report#The rules that bind RecoverIQ|Research Report §2 rules table]]. **Not settled here:** pin-code mapping, capacity, the performance measure, and reassignment triggers (section 11).

**Assumptions in force:** [[Assumptions#AS1 Allocation basis|AS1]]

## 2. Users, trigger, inputs, outputs

_Who uses it, what starts it, what goes in, what comes out._

- **Personas:** [[P2 Level-2 Manager|P2]] runs branch allocation and bulk reassignment (`S5`); [[P3 Level-1 Manager|P3]] monitors regional agency capacity and certification compliance; [[P1 Field Recovery Agent|P1]] receives allocated cases in their mobile worklist (`S14`); [[P5 Borrower|P5]] receives the mandatory pre-visit agency notice triggered by field assignment ([[Compliance Rules Register#CR-03 Pre-visit notice|CR-03]]).
- **Trigger:** Manager invokes "Run allocation" (`O11`) or "Bulk reassign" (`O12`) on `S5`, or a scheduled allocation batch runs for unassigned `FIELD` cases ([[04 API & Data Brief#Operations|04 API & Data Brief › O11–O13]]).
- **Inputs:** Unassigned/reassignable `FIELD` cases (`E8`) with risk score ([[R02 Risk Scoring and Ranked Queue|R2]]), DPD bucket, pin-code centroid, and state; `AgentProfile` records (`E5`) with home pin code, bucket skills, IIBF certification and engagement date, active load vs capacity, and performance metrics; compliance constraints ([[Assumptions#AS1 Allocation basis|AS1]], [[04 API & Data Brief#Entities (key fields)|04 API & Data Brief › E5, E10]]).
- **Outputs:** Active `Allocation` records (`E10`) with method (`GREEDY`, `OPTIMISER`, `MANUAL`) and assignment reason, updated agent workloads, queued pre-visit / agent-disclosure notices ([[Compliance Rules Register#CR-03 Pre-visit notice|CR-03]], [[Compliance Rules Register#CR-20 Digital-lending pre-contact agent disclosure and data minimisation|CR-20]]), `"visitable from"` timestamps (`S14`), and `AuditEvent` entries (`E22`), or `422` infeasibility error when no eligible agent exists ([[02 UX Brief#Screen inventory|02 UX Brief › S5]], [[Feature Catalogue|F4]]).

## 3. Business rules

_Number each rule `R04-BR1`, `R04-BR2`, … One rule per line, with exact values._

> **Decided by the owner on 2026-12-05 (wave 2 grilling sitting, [[Decision Log]]).** Every rule below was accepted as written. Numbers marked "a starting point, not sourced" are now decisions; field interviews (`OQ-06`) may revise them through the change process in [[Conventions]] §4.

1. **R04-BR1 Scope.** Only cases on the `FIELD` channel ([[R03 Channel Decision|R3]]) are allocated to agents.
2. **R04-BR2 Pin codes.** Each branch (`OrgUnit`, `E3`) owns a list of pin codes, loaded from a CSV by the L1 manager. A case belongs to the branch that owns its borrower's pin code. A pin code owned by no branch puts the case in an "Unmapped pin code" list for the L1 manager. Each agent belongs to one branch and serves that branch's pin codes. This is the pin-code filter in [[Assumptions#AS1 Allocation basis|AS1]].
3. **R04-BR3 Hard filters (all must pass):** same branch (R04-BR2); the case's bucket is in the agent's `skills[]` ([[Assumptions#AS1 Allocation basis|AS1]]); certificate rule of [[Compliance Rules Register#CR-04 Certified agents only|CR-04]] as written in `E5` ([[04 API & Data Brief#Entities (key fields)|04 API & Data Brief]]); open field cases below capacity (R04-BR5). The microfinance [[Compliance Rules Register#CR-14 Microfinance designated-place collection|CR-14]] gate is **not** an allocation filter: the agent needs the case allocated to record the meetings that open the gate, so the gate blocks the home or workplace visit instead ([[R06 Visit and Location Tracking|R6]]-BR7, [[R15 Audit and Compliance|R15]]-BR6; decided 2026-12-07).
4. **R04-BR4 Ranking.** Cases are taken in queue order ([[R02 Risk Scoring and Ranked Queue|R2]]-BR7), so the riskiest cases are placed first. Each goes to the eligible agent with the highest `0.5 × proximity + 0.3 × performance + 0.2 × spare capacity`, where `proximity = 1 − min(distance_km, 20) / 20`, `performance` is R04-BR6 (0–1) and `spare capacity = 1 − open_cases / capacity`. Distance is straight-line PostGIS distance from the agent's **home pin-code centroid** to the case's pin-code centroid ([[Integration - Maps and Distance]]). The last GPS fix is not used: the app takes GPS only at check-in, never in the background ([[Compliance Rules Register#CR-20 Digital-lending pre-contact agent disclosure and data minimisation|CR-20]]), so it is sparse and stale. Weights are a starting point, not sourced.
5. **R04-BR5 Capacity.** `capacity` = the most open field cases an agent may hold; default **25** (the `E5` example), editable per agent by the L2 manager.
6. **R04-BR6 Performance.** For allocation, performance = (cases paid + promises kept) ÷ cases allocated, over the last 60 days; an agent with fewer than 10 cases in that period gets 0.5. Decided for v1. When wave 4 decides [[R13 Agent Leaderboard|R13]], the owner decides whether allocation switches to the fair score (R13-BR1).
7. **R04-BR7 Method.** v1 is the greedy method above (`method = GREEDY`). OR-Tools is an optional upgrade after an install smoke test on the VM ([[04 Stress Test]] `K19`).
8. **R04-BR8 Confirm step.** "Run allocation" returns proposed assignments; nothing is active until the L2 manager confirms (bulk confirm allowed). A manual reassignment by the L2 or L1 manager (R04-BR11 a) is active at once, with no confirm step (decided 2026-12-07).
9. **R04-BR9 Notice and "visitable from".** On confirm, the borrower is sent the agent and agency details by SMS or email ([[Compliance Rules Register#CR-03 Pre-visit notice|CR-03]], [[Compliance Rules Register#CR-20 Digital-lending pre-contact agent disclosure and data minimisation|CR-20]]). `visitable_from = notice_sent_at + 24 h`; with no phone or email, a letter: the L2 manager enters the date it was posted and `visitable_from = posted_on + 3 days` (clarified 2026-12-06). The agent sees the time in the worklist; no contact before it.
10. **R04-BR10 Infeasible.** If no agent passes the filters, the case stays unassigned in a "Needs attention" list, with the filter that emptied the pool (`422` for a manual reassign).
11. **R04-BR11 Reassignment triggers.** (a) The L2 or L1 manager moves cases, giving a reason (required). (b) An agent is deactivated, or their certificate or grace period ends ([[Compliance Rules Register#CR-04 Certified agents only|CR-04]]): their cases return to unassigned and are re-allocated. (c) Capacity is lowered below current load: the newest cases are proposed for re-allocation. (d) No field activity on an allocated case for 7 days: the case is **suggested** to the L2 manager, not moved automatically.
12. **R04-BR12 New owner.** A reassignment to a different agent sends a fresh notice and resets `visitable_from` (R04-BR9), because the borrower must know who will contact them ([[Compliance Rules Register#CR-20 Digital-lending pre-contact agent disclosure and data minimisation|CR-20]]).
13. **R04-BR13 Losing agent.** The case leaves their worklist on the next sync. If they acted on it offline, the push returns `REJECTED_REASSIGNED`, the local copy turns read-only with the banner "Reassigned by your manager on <date>", and notes, visits or cash captured before the reassignment are kept. The new owner sees the notes and visits. The cash is stored as `PROVISIONAL` and stays credited to the agent who took it, because the borrower already has a receipt (decided 2026-12-16) ([[04 API & Data Brief#Entities (key fields)|04 API & Data Brief]] edge cases). The losing agent is not told who the new owner is.
14. **R04-BR14 Concurrent edits.** Every allocation change checks the case `version`; a stale write gets `409` ([[R21 Shared Case Record|R21]]-BR8).

## 4. States and transitions

_The statuses this function owns and what moves a record between them. Write "Not applicable" if none._

Proposed (see the banner in §3). `Allocation` (`E10`): `PROPOSED → ACTIVE` (manager confirms) · `PROPOSED → DISCARDED` (manager rejects or a new run replaces it) · `ACTIVE → ENDED` (reassigned, case paid or closed, agent deactivated). One `ACTIVE` allocation per case at a time.

## 5. Edge cases and failures

_What can go wrong, and what the system does in each case._

1. **Over-strict IIBF filtering and opaque same-day visit blocks:** Excluding all uncertified agents ignores RBI's 1-year grace period for existing NBFC agents (`CR-04`), while blocking visits for 24 h (`CR-03`) stalls morning dispatch unless `"visitable from"` is surfaced clearly in `S14` ([[04 Stress Test]] #19).
2. **Infeasible cluster pool (`422` on `S5`):** Small 30–100-agent agencies [[Research Report#^src-28|28]] or combined pin-code, bucket, IIBF, and capacity filters can leave a cluster with zero eligible agents ([[02 UX Brief#Screen inventory|02 UX Brief › S5]]).
3. **High agent/agency churn and offline reassignment races:** High annual caller/agent churn [[Sources#^src-140|140]] and abrupt sole-proprietorship agency exits [[Research Report#^src-19|19]] require mid-cycle bulk reassignment; if an offline agent acts on a reassigned case, the stale copy must become read-only while preserving captured notes for the new owner ([[04 Stress Test]] #14).
4. **OR-Tools install failure and OSRM distance limits:** the OR-Tools Python wheel must be smoke-tested early on the Azure VM, with a greedy fallback ([[04 Stress Test]] Quick checks / `K19`); public OSRM caps at 1 req/s [[Research Report#^src-68|68]] and `data.gov.in` pin-code coordinates can be imprecise ([[03 Data and APIs#8. Maps / geo|03 Data and APIs §8]]).
5. **Concurrent manager reassignments:** Two managers reassigning the same case simultaneously overwrite each other unless optimistic locking (`version` → `409`) is enforced ([[04 Stress Test]] Edge cases).
6. **Unprotected Excel handout leakage:** Manual allocation via emailed spreadsheets exposes raw PII across dozens or hundreds of agencies and creates duplicate chasing [[Manual Spreadsheets and WhatsApp]][[Sources#^src-139|139]].

## 6. Compliance rules that apply

_Link each rule in the [[Compliance Rules Register]] and say how this function obeys it._

- [[Compliance Rules Register#CR-03 Pre-visit notice|CR-03]]: Field allocation dispatches the required prior agency notice and calculates `"visitable from"` before any first visit check-in is allowed [[Research Report#^src-1|1]][[04 Stress Test]].
- [[Compliance Rules Register#CR-04 Certified agents only|CR-04]]: Allocation gates assignment on IIBF DRA certification while allowing legacy NBFC agents inside the statutory grace window with expiry warnings [[Research Report#^src-1|1]][[04 Stress Test]].
- [[Compliance Rules Register#CR-14 Microfinance designated-place collection|CR-14]]: For microfinance portfolios, allocation must block home/work visit assignment until consecutive designated-place misses occur [[01 Domain and Regulation#2.1 RBI recovery-agent directions 2026 (final; effective 1 Jan 2027). THE core rulebook|01 Domain §2.1]][[Sources#^src-172|172]].
- [[Compliance Rules Register#CR-18 State coercive-recovery overlays|CR-18]]: Allocation resolves borrower pin code to state so strict state anti-coercion flags attach to assigned cases [[Sources#^src-176|176]].
- [[Compliance Rules Register#CR-20 Digital-lending pre-contact agent disclosure and data minimisation|CR-20]]: Digital-lending defaults trigger recovery-agent detail disclosure to the borrower prior to any first call or visit [[Research Report#^src-8|8]].

## 7. How competitors do it

_Link notes in `03-competitors`. See [[Competitor Matrix]]._

- [[Manual Spreadsheets and WhatsApp]]: **partly** — Managers split Excel sheets manually by region/agency [[Sources#^src-141|141]]; no proximity/performance/workload optimization.
- [[Credgenics]]: **yes** — `Smart Allocate` maps cases by pin code, language, bucket, capacity, and performance (vendor claim) [[Sources#^src-104|104]][[Sources#^src-106|106]].
- [[Mobicule mCollect]]: **yes** — AI-optimized beat plans and case allocation across field teams and agencies (vendor claim) [[Sources#^src-122|122]].
- [[Bank In-House Apps]]: **partly** — Displays newly assigned cases in list/map mode [[Research Report#^src-26|26]]; proximity + performance + risk balancing is `unknown`.
- [[DPDzero]]: **partly** — Routes qualified cases to DPDzero's internal DRA advisors and field network (vendor claim) [[Research Report#^src-28|28]][[Sources#^src-108|108]]; lender-operated pin-code/DPD self-allocation is `unknown`.
- [[Vymo CollectIQ]]: **yes** — Auto case allocation by proximity, performance, risk profile, and bucket (vendor claim) [[Sources#^src-116|116]][[Sources#^src-117|117]].
- [[Spocto X]]: **yes** — Dynamically allocates cases to agents/agencies by product, bucket, and micro-market (vendor claim) [[Sources#^src-111|111]][[Sources#^src-112|112]].
- [[Channel Vendors]]: **no** — Routes calls to bots or call-center queues; no pin-code/DPD field-agent allocation.
- [[Enterprise Collections Suites]]: **yes** — Rule-based allocation to internal callers, agencies, and legal teams by geography, bucket, and performance (vendor claim) [[Sources#^src-135|135]][[Sources#^src-136|136]].

See [[Competitor Matrix]].

## 8. Options and chosen approach

_What we considered, what we chose, and why._

**Current plan (draft, from [[Research Report#7a. Requirements coverage (Prescribed mode)|Research Report §7a]]):**

Hard filters (pin-code cluster, DPD bucket, IIBF-certified, capacity) → greedy rank → OR-Tools min-cost assignment with capacity (AS1). Bulk reassignment screen

**In the demo:** Real

**External services:** [[Integration - Maps and Distance]]

**Options considered:**

1. **Hard filters (pin code, bucket, IIBF, capacity) + greedy rank-and-assign:**
   - *Pros:* Pure Python + PostGIS distance SQL with zero solver dependency, fast, and enforces `AS1` filters and capacity caps [[Research Report#6a. Implementation options for the open decisions|Research Report §6a]][[Research Report#7g. Cut list (depth only, no must is cut)|§7g]].
   - *Cons:* Sequential greedy choices can create uneven workloads or higher travel distance across adjacent clusters [[Research Report#6a. Implementation options for the open decisions|Research Report §6a]].
2. **Hard filters + Google OR-Tools min-cost flow optimiser (with greedy fallback):**
   - *Pros:* Globally optimises workload balance, road distance (self-hosted OSRM Western India extract or Haversine fallback), and risk × performance cost [[Research Report#6a. Implementation options for the open decisions|Research Report §6a]][[Research Report#^src-67|67]].
   - *Cons:* Native `ortools-linux-aarch64` artifact lacks official ARM Java docs (`K19`), requiring an early smoke test and greedy fallback [[04 Stress Test]].
3. **Manual manager assignment on web or spreadsheets:**
   - *Pros:* Zero optimisation logic needed.
   - *Cons:* Fails automated proximity/performance/risk balancing and retains slow manual bottlenecks [[Manual Spreadsheets and WhatsApp]][[Sources#^src-141|141]].

Sources: [[Research Report#6a. Implementation options for the open decisions|Research Report §6a]], [[Research Report#7g. Cut list (depth only, no must is cut)|§7g]], [[04 Stress Test]] #19/`K19`, [[Assumptions#AS1 Allocation basis|AS1]], [[Research Report#^src-67|67]].

**Decision:** not yet recorded in [[Decision Log]].

## 9. Dependencies

_What this needs from other requirements, and what needs this._

- Related requirements: [[R02 Risk Scoring and Ranked Queue|R2]] · [[R03 Channel Decision|R3]] · [[R05 Agent Mobile App|R5]] · [[R17 Role Permissions|R17]]
- Draft features that carry it:
  - F4 Allocation and reassignment ([[01 Product Brief#Features|Product Brief › Features]])
  - F15 Compliance Guard + evidence pack (D1) ([[01 Product Brief#Features|Product Brief › Features]])

## 10. Acceptance criteria

_What a judge can see that proves it works. Each line must be testable._

> **Derived by AI on 2026-12-05 from the decided rules; accepted when the note was locked on 2026-12-05.** (Input to [[PRD]] and [[Traceability Matrix]].) Each line checks the proposed rules in §3 and changes when they change. The ID (`R04-AC1` …) is proposed as the test ID in [[Test Plan]] and [[Traceability Matrix]]. **Live**: shown in the demo; **Test**: automated test; **Slide**: shown as evidence, not run. These replace the draft lines copied from [[01 Product Brief]].

1. **R04-AC1** (Live) "Run allocation" proposes assignments only to agents who pass every hard filter (branch, bucket skill, certificate rule, capacity); nothing is active until the L2 manager confirms (R04-BR3, R04-BR8).
2. **R04-AC2** (Test) On fixed fixtures, the greedy method gives the expected agent for each case, taking cases in queue order, and no agent ends above capacity (R04-BR4, R04-BR5, R04-BR7).
3. **R04-AC3** (Test) An agent without a valid certificate and outside the grace period is never proposed; a manual reassign to them returns `422` naming the failed filter; a case with no eligible agent lands in "Needs attention" with that filter (R04-BR3, R04-BR10).
4. **R04-AC4** (Test) A case whose pin code no branch owns appears in the "Unmapped pin code" list (R04-BR2).
5. **R04-AC5** (Live) On confirm, the borrower gets the agent notice and the agent sees "visitable from" = notice time + 24 h; a first visit before then is refused (R04-BR9, [[R06 Visit and Location Tracking|R6]]-BR7).
6. **R04-AC6** (Live) Reassigning a case the losing agent acted on offline: their push returns `REJECTED_REASSIGNED`, their copy turns read-only with the banner, their notes and visits appear for the new owner, and the borrower gets a fresh notice with a new "visitable from" (R04-BR12, R04-BR13).
7. **R04-AC7** (Test) Deactivating an agent, or their certificate ending, returns their cases to unassigned; a case with no field activity for 7 days is suggested to the L2 manager, not moved (R04-BR11).
8. **R04-AC8** (Test) Two managers reassigning the same case at once: the second gets `409` (R04-BR14).

## 11. Open questions

_Anything unanswered. Tick when answered and move the answer into the section above._

- [x] How do pin codes map to agents and branches?
  - **Decided 2026-12-05:** accepted as proposed. R04-BR2 to R04-BR4. Also answers the agent-location question in [[Integration - Maps and Distance#9. Open questions]].
- [x] What is an agent's capacity, and how is "performance" measured for allocation?
  - **Decided 2026-12-05:** accepted as proposed. R04-BR5, R04-BR6. Field interviews (`OQ-06`) would test the default of 25.
- [x] What triggers reassignment, and what does the agent losing the case see?
  - **Decided 2026-12-05:** accepted as proposed. R04-BR11 to R04-BR13.
- [x] Does R4 v1 include the [[Compliance Rules Register#CR-14 Microfinance designated-place collection|CR-14]] microfinance designated-place miss gate before allocating home visits (`OQ-16` in [[Open Questions]])?
  - **Decided 2026-12-05:** accepted as proposed: yes, as R15-BR6 (the `OQ-16` answer lives in [[R15 Audit and Compliance#11. Open questions|R15 §11]]).

Vault-wide questions live in [[Open Questions]].

## Sources

- [[Research Report#7a. Requirements coverage (Prescribed mode)|Research Report §7a]]
- [[Brief#Scope (confirmed by owner, 2026-11-09)|Brief › Scope]]
