---
type: requirement
id: R13
priority: must
status: researching
owner: AI
updated: 2026-12-01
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

_To research._

## 4. States and transitions

_The statuses this function owns and what moves a record between them. Write "Not applicable" if none._

_To research._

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

- Draft from F13: Every rank links to the confirmed events behind it · no manual rank edits possible

_To research._

## 11. Open questions

_Anything unanswered. Tick when answered and move the answer into the section above._

- [ ] Which metric ranks agents, and how is case difficulty adjusted for?
- [ ] Over what period and against which peer group is the ranking computed?
- [ ] What must we show to prove a ranking is not fabricated?

Vault-wide questions live in [[Open Questions]].

## Sources

- [[Research Report#7a. Requirements coverage (Prescribed mode)|Research Report §7a]]
- [[Brief#Scope (confirmed by owner, 2026-11-09)|Brief › Scope]]
