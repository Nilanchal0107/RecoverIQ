---
type: requirement
id: R13
priority: must
status: locked
owner: AI
updated: 2026-12-07
tags: [requirement]
---

# R13 Agent Leaderboard

> **Status: researching (drafted by AI, pending teammate review).** Pre-filled on 2026-11-13 from the frozen [[Research Report]]. The "current plan" below is a draft until this note is `locked`. How to fill it in: [[Conventions]].

## 1. What the problem statement says

> "leaderboard and progress view for agents, with no fabricated rankings" (Core)

Source: [[Brief#Scope (confirmed by owner, 2026-11-09)|Brief › Scope]], verbatim text in [[Original-Problem-Statement]].

**Our reading:** Agents can see how they rank against peers and their own progress, and the ranking must be real: computed from actual recorded outcomes, not invented or padded [[Original-Problem-Statement]]. See [[G6 Measuring Collections#Agent Performance and Fair Leaderboards|fair leaderboards]]. **Why it matters:** rankings drive agent behaviour. Ranking on raw rupees collected rewards picking easy cases and pressuring borrowers; research shows recovery can be optimised with 49–60% fewer harsh actions [[Research Report#^src-41|41]], and harsh methods are banned ([[Compliance Rules Register#CR-06 No harsh methods|CR-06]]). "No fabricated rankings" also rules out demo-style fake data on the board [[Original-Problem-Statement]]. **Not settled here:** the ranking metric, difficulty adjustment, period and peer group, and how a ranking is proven (section 11).

## 2. Users, trigger, inputs, outputs

_Who uses it, what starts it, what goes in, what comes out._

- **Personas:** [[P1 Field Recovery Agent|P1]] views their own rank, adjusted score, and progress history (`S22`, `F13`); [[P2 Level-2 Manager|P2]] inspects team rankings and drills down to underlying confirmed events (`S10`); [[P4 Executive|P4]] compares agency/branch performance (`S10`).
- **Trigger:** Agent opens `My progress` (`S22`) or manager opens `Leaderboard` (`S10`) and selects scope/period (`O23` in [[04 API & Data Brief#Operations|04 API & Data Brief]]).
- **Inputs:** Scoped `AgentProfile` records (`E5`), confirmed `Payment` ledger entries (`E16`, difficulty-weighted by bucket/DPD), verified `ContactAttempt` / `Visit` / `AuditEvent` records (`E11`, `E12`, `E22`), and harsh-action / borrower-complaint flags (`CR-06`).
- **Outputs:** Ranked agent table (`S10`, `S22`) with difficulty-adjusted recovery score, harsh-action penalty counts, and clickable links to every confirmed ledger/compliance event behind the rank ([[Feature Catalogue|F13]], [[Differentiator Register#D4 Fair Leaderboard|D4]]).

## 3. Business rules

_Number each rule `R13-BR1`, `R13-BR2`, … One rule per line, with exact values._

> **Decided by the owner on 2026-12-06 (wave 4 grilling sitting, [[Decision Log]]).** Every rule below was accepted with a change (R13-BR1), the rest as written. Numbers marked "a starting point, not sourced" are now decisions; field interviews (`OQ-06`) may revise them through the change process in [[Conventions]] §4.

1. **R13-BR1 Ranking metric: fair score.** For each case allocated to the agent in the period: recovery ratio `r` = confirmed amount credited to the agent on that case ÷ overdue amount when allocated (capped at 1), times a difficulty weight for the bucket at allocation: SMA-0 **1.0**, SMA-1 **1.3**, SMA-2 **1.6**, NPA **2.0** (a starting point, not sourced); `STANDARD` **1.0** (decided 2026-12-07). An L1 manager edits the weights and penalties as versioned settings (decided 2026-12-07). Fair score = 100 × Σ(`r` × weight) ÷ number of cases allocated, where a case counts (in the sum and the divisor) only once it has been allocated to the agent for at least **7 days** in the period or has been paid, so fresh allocations late in the month do not drag a score down (decided 2026-12-06), minus penalties: **5** per `FLAGGED_VIOLATION` ([[R15 Audit and Compliance|R15]]-BR5) and **10** per `AGENT_CONDUCT` dispute resolved for the borrower ([[R11 Promise-to-Pay and Escalation|R11]]-BR8). Floor 0. Dividing by cases allocated makes it a rate, so a large caseload does not win by volume. Blocked attempts are not penalised: the Guard stopped them. Weights and penalties are a versioned config the L1 manager edits, each change audited.
2. **R13-BR2 Credit.** Only `CONFIRMED` payments ([[R10 Payment Confirmation|R10]]-BR1); provisional cash counts after the deposit is confirmed (§5 case 2). A payment is credited to the agent who held the `ACTIVE` allocation when the payment was started (link created or cash taken); a self-cure payment with no agent involved is credited to nobody.
3. **R13-BR3 Period and peer group.** Calendar month to date; last month shown as final. Peers: agents in the same branch (L2 team). An agent with fewer than **5** cases allocated in the period is listed as "not ranked (fewer than 5 cases)" (a starting point, not sourced). L1 may view a region list across branches; the difficulty weights make that comparison fair enough to show, not to reward.
4. **R13-BR4 What an agent sees.** Their own fair score, rank ("4 of 9"), weekly trend, and the events behind it. Other agents' names are not shown to agents, only the spread of scores, so the board does not become public pressure on the floor ([[Compliance Rules Register#CR-06 No harsh methods|CR-06]]). Managers, the Executive included, see names (decided 2026-12-07).
5. **R13-BR5 Proof that nothing is fabricated.**
   - No endpoint writes a rank or score; the board is a read-only query over confirmed payments, allocations and audit events, recomputed when opened.
   - Every row opens the list of payments and penalties behind it, with each event's audit hash ([[R15 Audit and Compliance|R15]]-BR3), so anyone can re-add the numbers.
   - The screen shows the weights version used. Same data and same version always give the same board.
   - Ties share a rank. In the demo, the scores come from the seeded synthetic cases and the actions taken during the demo, labelled synthetic ([[Compliance Rules Register#CR-23 Hackathon originality, IP and third-party attribution|CR-23]]).
6. **R13-BR6 Shown but not ranked.** Confirmed ₹, promise kept rate, verified visits and contacts per case appear as columns; only the fair score orders the list.

## 4. States and transitions

_The statuses this function owns and what moves a record between them. Write "Not applicable" if none._

Not applicable. The leaderboard is a computed view; the weights config is versioned (R13-BR1).

## 5. Edge cases and failures

_What can go wrong, and what the system does in each case._

1. **Raw-rupee leaderboards incentivising cherry-picking and coercion:** Ranking purely on rupees collected penalises agents assigned hard 90+ DPD buckets and pressures agents to breach RBI conduct rules (*"You won't be able to collect any money if someone follows RBI's rules"* [[Research Report#^src-19|19]]); Yang et al. (2023) show recovery can be optimised with 49–60% fewer harsh actions [[Research Report#^src-41|41]] ([[P1 Field Recovery Agent]], [[Differentiator Register#D4 Fair Leaderboard|D4]]).
2. **Unconfirmed cash entries inflating rankings or misattributing collections:** Counting agent-claimed cash before deposit confirmation enables rank gaming and mirrors `Collections PWR`'s disputed ₹39,000 cash attribution complaint [[Sources#^src-127|127]] ([[Field App Review Themes]]).
3. **Uninspectable or manually editable rankings violating `"no fabricated rankings"`:** Missing event drill-downs or allowing admin overrides breaks `R13`'s core ban on fabricated rankings [[Original-Problem-Statement]] and mirrors `unknown` transparency in commercial `Neeti`/vendor leaderboards [[Competitor Matrix]][[Mobicule mCollect]].
4. **Hard-bucket agents discouraged by zero-activity comparisons:** Comparing a 90+ DPD agent directly against a 1–30 DPD caller without difficulty weighting demotivates hard-bucket staff (`R13` §1).

## 6. Compliance rules that apply

_Link each rule in the [[Compliance Rules Register]] and say how this function obeys it._

- [[Compliance Rules Register#CR-06 No harsh methods|CR-06]]: Applies explicit score penalties for out-of-window violations, excessive contacts, or verified harsh-conduct/grievance flags rather than rewarding coercive recovery [[Research Report#^src-1|1]][[Research Report#^src-41|41]].
- [[Compliance Rules Register#CR-23 Hackathon originality, IP and third-party attribution|CR-23]]: Enforces the rulebook constraint prohibiting fabricated rankings—every demo score must compute solely from real confirmed ledger events on seeded synthetic cases [[Original-Problem-Statement]][[Rules]].

## 7. How competitors do it

_Link notes in `03-competitors`. See [[Competitor Matrix]]._

- [[Manual Spreadsheets and WhatsApp]]: **no** — Manual month-end counts unadjusted for bucket difficulty or complaints.
- [[Credgenics]]: **partly** — Agent performance benchmarking exists in manager views; difficulty adjustment and harsh-action penalties ([[Differentiator Register#D4 Fair Leaderboard|D4]]) are `unknown`.
- [[Mobicule mCollect]]: **yes** — `Neeti` includes live KPI leaderboards, badges, and streaks (vendor claim) [[Sources#^src-123|123]]; difficulty/harsh-action fairness adjustments ([[Differentiator Register#D4 Fair Leaderboard|D4]]) are `unknown`.
- [[Bank In-House Apps]]: **no** — No agent leaderboard documented in Play Store listings.
- [[DPDzero]]: **unknown** — Tracks advisor metrics [[Sources#^src-108|108]]; difficulty-adjusted fair agent leaderboard ([[Differentiator Register#D4 Fair Leaderboard|D4]]) is undocumented.
- [[Vymo CollectIQ]]: **unknown** — Tracks team performance KPIs [[Sources#^src-117|117]]; difficulty-adjusted fair leaderboard ([[Differentiator Register#D4 Fair Leaderboard|D4]]) is undocumented.
- [[Spocto X]]: **unknown** — Tracks agent productivity and deviations [[Sources#^src-112|112]]; fair difficulty-adjusted leaderboards ([[Differentiator Register#D4 Fair Leaderboard|D4]]) are undocumented.
- [[Channel Vendors]]: **no** — Call-center supervision only; no field-agent fair leaderboard.
- [[Enterprise Collections Suites]]: **unknown** — Tracks agency/agent performance [[Sources#^src-136|136]]; difficulty-adjusted fair agent leaderboards ([[Differentiator Register#D4 Fair Leaderboard|D4]]) are undocumented.

See [[Competitor Matrix]].

## 8. Options and chosen approach

_What we considered, what we chose, and why._

**Current plan (draft, from [[Research Report#7a. Requirements coverage (Prescribed mode)|Research Report §7a]]):**

Computed only from confirmed events; difficulty-adjusted recovery with a penalty for harsh actions and complaints (D4); every rank links to the events behind it

**In the demo:** Real

**Differentiators involved:** [[Differentiator Register#D4 Fair Leaderboard|D4]]

**Options considered:**

1. **Event-sourced difficulty-adjusted score with harsh-action penalties + clickable audit drill-down (`D4`):**
   - *Pros:* Guarantees `"no fabricated rankings"` (read-only query over confirmed `Payment` and `AuditEvent` rows), aligns incentives with RBI `CR-06` and Yang et al. (2023) [[Research Report#^src-41|41]], and stays cheap to implement as an audited SQL/service view ([[04 Stress Test]] #5).
   - *Cons:* Requires agreeing exact bucket difficulty weights and complaint-penalty values (open in §11).
2. **Simple gross-rupees-recovered leaderboard (with optional streaks/badges like `Mobicule Neeti`):**
   - *Pros:* Easy to explain and requires zero difficulty weighting [[Sources#^src-123|123]].
   - *Cons:* Rewards cherry-picking soft-bucket loans and encourages harsh conduct prohibited by `CR-06` [[Research Report#^src-1|1]][[Research Report#^src-41|41]].
3. **Self-reported agent activity ranking (visits + logged calls):**
   - *Pros:* Measures effort even before payments clear.
   - *Cons:* Easily gamed with fake call logs or inflated cash claims [[Sources#^src-127|127]].

Sources: [[Research Report#7a. Requirements coverage (Prescribed mode)|Research Report §7a]], [[Differentiator Register#D4 Fair Leaderboard|D4]], [[Collections Metrics]], [[04 Stress Test]] #5, [[Research Report#^src-41|41]], [[Sources#^src-123|123]].

**Decision:** not yet recorded in [[Decision Log]].

## 9. Dependencies

_What this needs from other requirements, and what needs this._

- Related requirements: [[R12 Dashboards|R12]] · [[R15 Audit and Compliance|R15]]
- Draft features that carry it:
  - F13 Fair leaderboard and progress (D4) ([[01 Product Brief#Features|Product Brief › Features]])

## 10. Acceptance criteria

_What a judge can see that proves it works. Each line must be testable._

> **Derived by AI on 2026-12-05 from the decided rules; accepted when the note was locked on 2026-12-06.** (Input to [[PRD]] and [[Traceability Matrix]].) Each line checks the proposed rules in §3 and changes when they change. The ID (`R13-AC1` …) is proposed as the test ID in [[Test Plan]] and [[Traceability Matrix]]. **Live**: shown in the demo; **Test**: automated test; **Slide**: shown as evidence, not run. These replace the draft lines copied from [[01 Product Brief]].

1. **R13-AC1** (Test) On fixtures, each agent's fair score equals the R13-BR1 formula worked by hand, with difficulty weights, penalties, the floor of 0 and the 7-day rule for counting a case (R13-BR1).
2. **R13-AC2** (Test) Only `CONFIRMED` payments count, credited to the agent who held the active allocation when the payment started; a self-cure payment is credited to nobody (R13-BR2).
3. **R13-AC3** (Live) Every row opens the payments and penalties behind it with each event's audit hash, and the screen shows the weights version used (R13-BR5).
4. **R13-AC4** (Test) No endpoint writes a rank or score, and the same data with the same weights version always gives the same board (R13-BR5).
5. **R13-AC5** (Live) An agent sees their own fair score, rank ("4 of 9"), trend and the spread of scores, but no other agent's name; managers see names (R13-BR4).
6. **R13-AC6** (Test) An agent with fewer than 5 cases in the period is listed as "not ranked" (R13-BR3).

## 11. Open questions

_Anything unanswered. Tick when answered and move the answer into the section above._

- [x] Which metric ranks agents, and how is case difficulty adjusted for?
  - **Decided 2026-12-06:** accepted: R13-BR1, R13-BR2.
- [x] Over what period and against which peer group is the ranking computed?
  - **Decided 2026-12-06:** accepted: R13-BR3.
- [x] What must we show to prove a ranking is not fabricated?
  - **Decided 2026-12-06:** accepted: R13-BR5.

Vault-wide questions live in [[Open Questions]].

## Sources

- [[Research Report#7a. Requirements coverage (Prescribed mode)|Research Report §7a]]
- [[Brief#Scope (confirmed by owner, 2026-11-09)|Brief › Scope]]
