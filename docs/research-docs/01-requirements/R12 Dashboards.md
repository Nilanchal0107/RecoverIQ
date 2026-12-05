---
type: requirement
id: R12
priority: must
status: locked
owner: AI
updated: 2026-12-06
tags: [requirement]
---

# R12 Dashboards

> **Status: researching (drafted by AI, pending teammate review).** Pre-filled on 2026-11-13 from the frozen [[Research Report]]. The "current plan" below is a draft until this note is `locked`. How to fill it in: [[Conventions]].

## 1. What the problem statement says

> "role-restricted dashboards showing collection rate, ageing, cost per recovery, agent performance, and live field activity" (Core)

Source: [[Brief#Scope (confirmed by owner, 2026-11-09)|Brief › Scope]], verbatim text in [[Original-Problem-Statement]].

**Our reading:** Live screens for managers and executives showing [[G6 Measuring Collections#Collection Efficiency|collection rate]], [[G3 When Payments Stop#Ageing|ageing]], cost per recovery, agent performance and today's field activity, with each role seeing only its own scope [[Original-Problem-Statement]]. See [[Collections Metrics]]. **Why it matters:** the third pillar of the statement is "one live view of recovery" for managers and executives [[Original-Problem-Statement]]; today that view is assembled from spreadsheets and WhatsApp after the fact [[Research Report#1. Problem decoded|Research Report §1]]. These are the measures a collections team already runs on [[Research Report#2. Domain in 60 seconds|Research Report §2]], so using them correctly shows domain understanding to judges. **Not settled here:** formulas, role scopes, and refresh rate (section 11). Who sees what depends on [[R17 Role Permissions|R17]].

## 2. Users, trigger, inputs, outputs

_Who uses it, what starts it, what goes in, what comes out._

- **Personas:** [[P2 Level-2 Manager|P2]] views branch/team KPIs and live check-ins (`S2`, `F12`); [[P3 Level-1 Manager|P3]] inspects regional collections, agency performance, and compliance exceptions; [[P4 Executive|P4]] monitors multi-region portfolio health (`S2`); [[P6 Lender as Buyer|P6]] evaluates measurable recovery ROI.
- **Trigger:** User opens `S2` after web login (`O1`), adjusts scope filters (`lender`, `portfolio`, `region`, `branch`, `O42`), or receives live case/payment updates (`O2` in [[04 API & Data Brief#Operations|04 API & Data Brief]]).
- **Inputs:** Scoped `Case` ageing buckets (`E8`), confirmed `Payment` ledger totals (`E16`), logged `ContactAttempt` and `Visit` activity (`E11`, `E12`), configurable per-action unit cost defaults (`A8` / `OQ-09`), and agent performance aggregates (`E5`).
- **Outputs:** Role-scoped views of collection rate, bucket ageing (`SMA-0/1/2`, `NPA`), cost per recovery, agent performance summaries, live map of today's field check-ins (`Leaflet` + OSM), and explicit `"synthetic data"` demo badges (`S2`) ([[Feature Catalogue|F12]], [[02 UX Brief#Screen inventory|02 UX Brief › S2]]).

## 3. Business rules

_Number each rule `R12-BR1`, `R12-BR2`, … One rule per line, with exact values._

> **Decided by the owner on 2026-12-06 (wave 4 grilling sitting, [[Decision Log]]).** Every rule below was accepted with a change (R12-BR1), the rest as written. Numbers marked "a starting point, not sourced" are now decisions; field interviews (`OQ-06`) may revise them through the change process in [[Conventions]] §4.

1. **R12-BR1 Formulas.** Period: month to date by default; any date range can be chosen. Money counts only `CONFIRMED` payments ([[R10 Payment Confirmation|R10]]-BR1). Definitions follow [[Collections Metrics]].

   | Metric | Formula |
   |---|---|
   | Collection rate | Confirmed amount collected in the period ÷ (overdue amount at the start of the period + EMIs falling due in the period), for cases in scope |
   | Resolution rate | Cases that reached `PAID`, or closed as `SETTLED`, or moved to a better bucket in the period ÷ cases open at any time in the period |
   | Ageing | Overdue amount and case count per bucket SMA-0, SMA-1, SMA-2, NPA ([[R18 Default Classification\|R18]]-BR1), now; plus roll rate: share of cases in a worse bucket than 30 days ago |
   | Cost per recovery | (Σ nudges × unit cost of their channel + Σ bridged call minutes × unit cost per minute + Σ visits × unit cost per visit) ÷ confirmed amount recovered, shown as ₹ per ₹100 recovered |
   | Agent performance | The R13 numbers for agents in scope ([[R13 Agent Leaderboard\|R13]]-BR1) |
   | Live field activity | Today's verified check-ins as pins (borrower masked), each agent's last check-in time, and counts of visits, calls and payments today |

   Unit costs are set per lender. There is no product default until `OQ-09` is answered: the metric shows "Set unit costs" until a value exists. The demo tenant's message and call costs come from published list prices cited in [[Sources]] (to be researched); the field-visit cost is labelled "demo value, unsourced" (decided 2026-12-06).
2. **R12-BR2 Who sees what** (scope from [[R17 Role Permissions|R17]]-BR3, masking from [[R16 Security and Privacy|R16]]-BR1):
   - Agent: no dashboard; their own progress screen ([[R13 Agent Leaderboard|R13]]-BR4).
   - L2: branch dashboard with all metrics and the live map of their agents.
   - L1: region dashboard, broken down by branch; the map shows their branches' check-ins.
   - Executive: whole lender, broken down by region and portfolio; the map shows counts per branch, not individual pins.
3. **R12-BR3 How live.** Live field activity and today's counts update by server-sent events as each event reaches the server ([[Sources#^src-207|207]]); target on screen within **5 s**. Offline visits appear when the phone syncs ([[R21 Shared Case Record|R21]]-BR8). Period metrics are recomputed every **5 minutes** and on "refresh", and show "as of hh:mm". Both numbers are a starting point, not sourced.
4. **R12-BR4 Drill-down and labels.** Every number opens the list of cases or events behind it. A demo tenant shows a "Synthetic data" banner on every dashboard ([[Assumptions#AS6 Data|AS6]]; `S4` in [[Open Questions]]).

## 4. States and transitions

_The statuses this function owns and what moves a record between them. Write "Not applicable" if none._

Not applicable. Dashboards read data; they own no statuses.

## 5. Edge cases and failures

_What can go wrong, and what the system does in each case._

1. **Lagging MIS hiding regional delinquency spikes:** Static monthly MIS decks delay action when a portfolio spikes—such as MFI PAR 31–180 tripling from `2.1%` to `6.4%` in 2024 [[Research Report#^src-6|6]]—and `Canara Loan Recovery` reviews complain *"real-time recovery is not visible"* [[Research Report#^src-27|27]] ([[P4 Executive]], [[Field App Review Themes]]).
2. **Stale payment status distorting dashboard numbers:** `IDFC SmartCollect` and `Collections PWR` reviews document stale payment balances and slow syncs [[Research Report#^src-26|26]][[Sources#^src-127|127]]; dashboard collection rate must aggregate strictly from confirmed ledger posts (`R10`).
3. **Out-of-scope tenant/branch data leakage (`403`):** Without strict server-side role and org-unit scoping (`O2`), a branch manager (`P2`) could inspect another branch's cases or an executive (`P4`) could view unmasked PII ([[04 API & Data Brief#Operations|04 API & Data Brief › O2, Auth and roles]]).
4. **Unvalidated `"cost per recovery"` unit-cost assumptions:** Computing cost per recovery depends on assumed per-action costs (SMS, WhatsApp, tele-call, field visit) where exact lender rates are unverified (`A8` in [[01 Product Brief#Assumptions and open questions|01 Product Brief]]; `OQ-09` in [[Open Questions]]); formulas must stay transparent and configurable.
5. **Synthetic demo metrics mistaken for real lender results:** Showing 2,000 synthetic cases without clear `"synthetic data"` labels risks failing judge honesty scrutiny ([[04 Stress Test]] #7/#9; `S4` in [[Open Questions]]).
6. **Map tile scraping / rate-limit blocks:** Prefetching or caching OpenStreetMap tiles for the live field map violates OSM's tile usage policy [[Research Report#^src-66|66]] ([[03 Data and APIs#8. Maps / geo|03 Data and APIs §8]]).

## 6. Compliance rules that apply

_Link each rule in the [[Compliance Rules Register]] and say how this function obeys it._

None directly named in [[Compliance Rules Register]] (role scoping and data masking on dashboards are governed through [[R17 Role Permissions|R17]] and [[Compliance Rules Register#CR-10 Masking, logs and breach reporting|CR-10]]).

## 7. How competitors do it

_Link notes in `03-competitors`. See [[Competitor Matrix]]._

- [[Manual Spreadsheets and WhatsApp]]: **no** — Delayed manual tallying; no live collection rate, ageing, or cost-per-recovery visibility [[Research Report#^src-28|28]].
- [[Credgenics]]: **yes** — Centralized dashboards for portfolio metrics and touchpoint analytics (vendor claim) [[Sources#^src-101|101]].
- [[Mobicule mCollect]]: **yes** — Live KPI, attendance, and field-location dashboards (`Neeti`) (vendor claim) [[Sources#^src-123|123]].
- [[Bank In-House Apps]]: **partly** — Supervisor monitoring exists in `IDBI`/`Canara` descriptions [[Sources#^src-126|126]], but `Canara` agents note real-time recovery is not visible [[Research Report#^src-27|27]].
- [[DPDzero]]: **yes** — Centralized dashboards tracking collection efficiency, flow rates, and portfolio health (vendor claim) [[Sources#^src-108|108]].
- [[Vymo CollectIQ]]: **yes** — Supervisor and CXO dashboards tracking recovery rates and field visibility (vendor claim) [[Research Report#^src-29|29]][[Sources#^src-117|117]].
- [[Spocto X]]: **yes** — Centralized dashboards track agency performance, calls, and field visits (vendor claim) [[Sources#^src-111|111]][[Sources#^src-112|112]].
- [[Channel Vendors]]: **partly** — Shows connectivity, call, and delivery analytics [[Sources#^src-129|129]]; lacks ageing, field activity, and cost-per-recovery BI.
- [[Enterprise Collections Suites]]: **yes** — Enterprise portfolio, agency, ageing, and forecasting dashboards (vendor claim) [[Sources#^src-135|135]][[Sources#^src-137|137]].

See [[Competitor Matrix]].

## 8. Options and chosen approach

_What we considered, what we chose, and why._

**Current plan (draft, from [[Research Report#7a. Requirements coverage (Prescribed mode)|Research Report §7a]]):**

React web app; metric definitions from [[Collections Metrics]]; cost per recovery = logged effort cost ÷ recovered (assumption: unit costs configurable); live map of today's check-ins

**In the demo:** Real

**Options considered:**

1. **Custom React + Vite + Recharts + Leaflet (OSM live tiles) backed by FastAPI scoped aggregation queries (`O2`):**
   - *Pros:* Full control over 4-tier RBAC scoping (`R17`), metric definitions from [[Collections Metrics]], live event updates, and lightweight UI matching team React skills [[Research Report#7c. Architecture|Research Report §7c]][[Research Report#^src-66|66]].
   - *Cons:* Team builds charts, filter trees, and map components manually rather than using an off-the-shelf BI embed.
2. **Embedded external BI tool (Metabase / Power BI / Superset):**
   - *Pros:* Rich pre-built chart widgets (like `priyanka-insights` Power BI repo [[Past Hackathon and Open-Source Projects]]).
   - *Cons:* Hard to enforce dynamic multi-tier `lender → portfolio → region → branch` RBAC (`R17`), live SSE updates (`R21`), and interactive action links back into RecoverIQ case queues within ₹0 hosting constraints.
3. **Server-rendered static reports / scheduled CSV email summaries:**
   - *Pros:* Lowest frontend build effort.
   - *Cons:* Fails the requirement for live field-activity and real-time recovery visibility [[Original-Problem-Statement]].

Sources: [[Research Report#7a. Requirements coverage (Prescribed mode)|Research Report §7a]], [[Research Report#7c. Architecture|§7c]], [[Collections Metrics]], [[Past Hackathon and Open-Source Projects]], [[Research Report#^src-66|66]].

**Decision:** not yet recorded in [[Decision Log]].

## 9. Dependencies

_What this needs from other requirements, and what needs this._

- Related requirements: [[R13 Agent Leaderboard|R13]] · [[R17 Role Permissions|R17]] · [[R19 Sentiment View|R19]]
- Draft features that carry it:
  - F12 Role dashboards ([[01 Product Brief#Features|Product Brief › Features]])

## 10. Acceptance criteria

_What a judge can see that proves it works. Each line must be testable._

> **Derived by AI on 2026-12-05 from the decided rules; accepted when the note was locked on 2026-12-06.** (Input to [[PRD]] and [[Traceability Matrix]].) Each line checks the proposed rules in §3 and changes when they change. The ID (`R12-AC1` …) is proposed as the test ID in [[Test Plan]] and [[Traceability Matrix]]. **Live**: shown in the demo; **Test**: automated test; **Slide**: shown as evidence, not run. These replace the draft lines copied from [[01 Product Brief]].

1. **R12-AC1** (Test) On fixture data each metric equals the value worked out by hand from [[Collections Metrics]], counting only `CONFIRMED` payments (R12-BR1). Cost per recovery uses the demo tenant's unit costs; product defaults wait on `OQ-09`.
2. **R12-AC2** (Live) L2 sees only their branch, L1 their region broken down by branch, and the Executive the whole lender by region and portfolio with branch counts instead of pins; an out-of-scope filter returns `403` (R12-BR2).
3. **R12-AC3** (Live) A synced check-in appears on the live map within 5 s; period metrics show "as of hh:mm" and refresh every 5 minutes and on "refresh" (R12-BR3).
4. **R12-AC4** (Live) Every number opens the cases or events behind it, and the demo tenant shows the "Synthetic data" banner on every dashboard (R12-BR4).

## 11. Open questions

_Anything unanswered. Tick when answered and move the answer into the section above._

- [x] What is the exact formula for each metric (collection rate, ageing, cost per recovery)?
  - **Decided 2026-12-06:** accepted: R12-BR1 (unit-cost defaults wait for `OQ-09`).
- [x] Which role sees which dashboard, at which scope (own team, branch, region, all)?
  - **Decided 2026-12-06:** accepted: R12-BR2.
- [x] How live is "live" (refresh interval)?
  - **Decided 2026-12-06:** accepted: R12-BR3.

Vault-wide questions live in [[Open Questions]].

## Sources

- [[Research Report#7a. Requirements coverage (Prescribed mode)|Research Report §7a]]
- [[Brief#Scope (confirmed by owner, 2026-11-09)|Brief › Scope]]
