---
type: requirement
id: R14
priority: must
status: locked
owner: AI
updated: 2026-12-06
tags: [requirement]
---

# R14 Learning Loop

> **Status: researching (drafted by AI, pending teammate review).** Pre-filled on 2026-11-13 from the frozen [[Research Report]]. The "current plan" below is a draft until this note is `locked`. How to fill it in: [[Conventions]].

## 1. What the problem statement says

> "feed outcomes back into risk scores and next-best actions while remaining explainable and subject to manager review" (Core)

Source: [[Brief#Scope (confirmed by owner, 2026-11-09)|Brief › Scope]], verbatim text in [[Original-Problem-Statement]].

**Our reading:** What actually happens on cases (paid, promise kept, promise broken, no contact) is fed back to improve the risk score and the suggested [[G4 Collecting the Money#Next-Best Action|next-best action]], while staying explainable and with a manager reviewing changes before they take effect [[Original-Problem-Statement]]. **Why it matters:** a score that never learns from results drifts away from reality. Manager review keeps people accountable for what the system recommends. Measuring whether contact actually helped needs a comparison group; a small random [[G4 Collecting the Money#Uplift and Hold-Out Group|hold-out]] is the cheapest credible method in the literature [[Research Report#^src-43|43]]; see [[Uplift Modelling]]. With synthetic data no real lift can be claimed, only the mechanism [[Research Report#7a. Requirements coverage (Prescribed mode)|Research Report §7a]]. **Not settled here:** which outcomes feed back, how often, and what the manager approves (section 11).

## 2. Users, trigger, inputs, outputs

_Who uses it, what starts it, what goes in, what comes out._

- **Personas:** [[P3 Level-1 Manager|P3]] inspects proposed weight/model updates with before/after evidence and explicitly approves or rejects activation (`S8`, `O19`–`O20`, `F14`); [[P4 Executive|P4]] and [[P6 Lender as Buyer|P6]] evaluate pilot cure/PTP lift honestly against the 5% random hold-out (`[[Research Report#9. Business and impact case|Research Report §9]]`).
- **Trigger:** Scheduled nightly learning job (`O36`) compares predicted risk/next-best-action outcomes against actual confirmed events, and `P3` triggers review/decision on `S8` (`O20` in [[04 API & Data Brief#Operations|04 API & Data Brief]]).
- **Inputs:** Historical predicted `Score` records (`E9`), confirmed `Payment` and `PromiseToPay` outcomes (`E16`, `E14`), `ContactAttempt` outcomes (`E11`), 5% hold-out assignment flag, and current active `ModelVersion` (`E25`).
- **Outputs:** Proposed `LearningProposal` (`E25`, `PROPOSED`) showing plain-language feature weight deltas and validation metrics (`O19`), updated `ACTIVE` model/weights only after `P3` approval (`O20`, `403 below L1`), and an `AuditEvent` (`E22`) ([[Feature Catalogue|F14]], [[04 API & Data Brief#Entities (key fields)|04 API & Data Brief › E25]]).

## 3. Business rules

_Number each rule `R14-BR1`, `R14-BR2`, … One rule per line, with exact values._

> **Decided by the owner on 2026-12-06 (wave 4 grilling sitting, [[Decision Log]]).** Every rule below was accepted with a change (R14-BR3), the rest as written. Numbers marked "a starting point, not sourced" are now decisions; field interviews (`OQ-06`) may revise them through the change process in [[Conventions]] §4.

1. **R14-BR1 Outcome label.** Each score row ([[R02 Risk Scoring and Ranked Queue|R2]]-BR6) is labelled **30 days** after it was written: good if, in those days, a confirmed payment of at least one EMI was made, the case reached `PAID`, or a promise was `KEPT`; bad otherwise. Cases in a dispute during the window are left out (a starting point, not sourced).
2. **R14-BR2 What feeds back, and how often.** A nightly job (`O36`) writes the labels. Once a week (Sunday night), if at least **200** new labelled cases exist since the last proposal (a starting point, not sourced), it makes a proposal of one of two kinds:
   - *Scorecard weights* ([[R02 Risk Scoring and Ranked Queue|R2]]-BR2): for each input, the observed bad rate with and without it, and new points that fit it.
   - *Track threshold* ([[R03 Channel Decision|R3]]-BR2): the good rate per score band and track, and a suggested threshold.
   A v2 model ([[R02 Risk Scoring and Ranked Queue|R2]]-BR8) goes through the same proposal and approval. The job never changes anything live.
3. **R14-BR3 Hold-out.** **5 %** of cases, chosen at creation by `hash(case_id) mod 100 < 5`, permanent per case, receive no `REMINDER` nudges ([[R08 Digital Nudges|R8]]-BR4) [[Research Report#^src-43|43]]. They still receive `OVERDUE_NOTICE` (it carries the [[Compliance Rules Register#CR-16 Penal charge transparency and no capitalisation|CR-16]] charge breakdown), `PTP_DUE`, `AGENT_ASSIGNED` and `PAYMENT_RECEIVED`, still move to `FIELD` on day 14 ([[R03 Channel Decision|R3]]-BR3), and are worked in the field if routed there (decided 2026-12-06). The hold-out measures what the reminder cadence adds, nothing else.
4. **R14-BR4 What the manager reviews.** A proposal screen shows: current and proposed values side by side; a plain sentence per change ("Bounced EMIs predicted non-payment more than expected: 62 % bad vs 48 %"); validation on the most recent 20 % of labelled cases (AUC and the bad rate per band, current vs proposed); how many open cases would change band and track; and a fairness check: the share of High cases per state, flagged if any state moves by more than **10** points ([[R02 Risk Scoring and Ranked Queue|R2]]-BR3, a starting point, not sourced).
5. **R14-BR5 Approval.** Only an L1 manager approves or rejects, with a reason (`O20`). Approval takes effect at the next scoring run; the previous version is kept, and rollback is a new proposal that restores it. An L1 may draft weights by hand, but a different L1 or the Executive must approve that draft (maker-checker). Every step is an audit event ([[R15 Audit and Compliance|R15]]-BR1). A proposal not decided in **14 days** expires.
6. **R14-BR6 Showing it without real outcomes** (`S4` in [[Open Questions]]):
   - Backtest the v1 scorecard and the v2 model on Home Credit's real instalment history and report the AUC, once `OQ-01` clears ([[Integration - Risk Model Training Data]]).
   - In the demo, outcomes come from the synthetic generator, labelled as simulated; "Run learning job now" (demo mode only) makes a proposal, the L1 approves it, and the queue reorders live.
   - The hold-out is shown as a mechanism with its counts. No lift figure is claimed from simulated outcomes ([[04 Stress Test]] #7).

## 4. States and transitions

_The statuses this function owns and what moves a record between them. Write "Not applicable" if none._

Proposed (see the banner in §3).

- Proposal / model version (`E25`): `PROPOSED → APPROVED → ACTIVE → RETIRED`; `PROPOSED → REJECTED | EXPIRED` (R14-BR5). One `ACTIVE` version per portfolio and kind.

## 5. Edge cases and failures

_What can go wrong, and what the system does in each case._

1. **Circular uplift claims on synthetic data:** If the synthetic generator drives payment outcomes and the hold-out measures lift on those simulated outcomes, the reported lift merely mirrors the generator's coefficients ([[04 Stress Test]] #7); demo must show the **mechanism only** (`S4` in [[Open Questions]]) plus a real backtest on `Home Credit` instalment history [[Research Report#^src-70|70]].
2. **Unverified vendor lift claims lacking control groups:** Commercial tools publish headline lifts (`Spocto` 60%, `DPDzero` 22%, `Gnani` 63%) without randomised hold-out controls [[02 Landscape and Prior Art#6. Could not verify / open items|02 Landscape and Prior Art §6]]; omitting a permanent hold-out makes self-cure indistinguishable from outreach impact [[Research Report#^src-43|43]].
3. **Silent model drift or auto-promotion without manager sign-off:** Allowing nightly retraining to overwrite scoring weights automatically breaches `R14` ("subject to manager review" [[Original-Problem-Statement]]); `O20` must hard-enforce `L1` approval before `ACTIVE` state transition ([[04 API & Data Brief#Operations|04 API & Data Brief › O20]]).
4. **Proxy-bias features or origination-label leakage:** Automated retraining can re-introduce location/pin-code proxy features (`K20`) or train on origination-only labels (`L&T` [[Research Report#^src-69|69]]) unless feature allow-lists exclude location and enforce instalment-behaviour features ([[04 Stress Test]] #8/#20).
5. **Back-loaded CPU/schedule collision:** Running heavy retraining alongside live STT on laptop CPUs risks slow jobs and schedule slip before the 7 Dec gate ([[04 Stress Test]] #5/#13).

## 6. Compliance rules that apply

_Link each rule in the [[Compliance Rules Register]] and say how this function obeys it._

None directly named in [[Compliance Rules Register]] (third-party dataset/model attribution falls under [[Compliance Rules Register#CR-23 Hackathon originality, IP and third-party attribution|CR-23]] and location proxy exclusion supports fair-practice governance in [[R15 Audit and Compliance|R15]]).

## 7. How competitors do it

_Link notes in `03-competitors`. See [[Competitor Matrix]]._

- [[Manual Spreadsheets and WhatsApp]]: **no** — Zero automated outcome feedback into scoring.
- [[Credgenics]]: **partly** — ML models adapt from interaction and payment outcomes (vendor claim) [[Sources#^src-101|101]]; manager-approved weight governance is `unknown`.
- [[Mobicule mCollect]]: **unknown** — Claims adaptive AI strategies [[Sources#^src-125|125]]; explainable manager-approved model retraining is undocumented.
- [[Bank In-House Apps]]: **no** — No ML feedback/retraining loop documented.
- [[DPDzero]]: **unknown** — Uses portfolio insights to refine strategies [[Sources#^src-108|108]]; explainable manager-approved weight updates are undocumented.
- [[Vymo CollectIQ]]: **unknown** — Markets ML next-best-action nudges [[Sources#^src-117|117]]; explainable manager-approved model retraining is undocumented.
- [[Spocto X]]: **partly** — Markets adaptive/agentic ML optimization (vendor claim) [[Sources#^src-110|110]][[Sources#^src-111|111]]; manager-approval gate over model changes is `unknown`.
- [[Channel Vendors]]: **partly** — Bot/campaign A/B optimization, not explainable loan-risk score retraining.
- [[Enterprise Collections Suites]]: **partly** — CreditNirvana markets adaptive AI optimization (vendor claim) [[Sources#^src-137|137]][[Sources#^src-138|138]]; manager-reviewed weight governance is `unknown`.

See [[Competitor Matrix]].

## 8. Options and chosen approach

_What we considered, what we chose, and why._

**Current plan (draft, from [[Research Report#7a. Requirements coverage (Prescribed mode)|Research Report §7a]]):**

Nightly job compares predicted and actual outcomes → proposes new scorecard weights / retrained model → **manager approves before activation**; a 5% random hold-out is the lift-measurement design [[Research Report#^src-43|43]]. Demo shows the **mechanism only**; no lift number is claimed from simulated data. Backtest the score on Home Credit's real instalment-payment history [[Research Report#^src-70|70]]

**In the demo:** Real mechanism; outcomes simulated (stated)

**External services:** [[Integration - Risk Model Training Data]]

**Options considered:**

1. **Nightly predicted-vs-actual weight/retrain proposals + L1 manager approval (`O20`) + 5% random hold-out (`S4` mechanism-only):**
   - *Pros:* Meets `R14` literally (explainable proposals, explicit manager gate, no silent auto-promotion), builds Tala's proven 5% permanent hold-out design [[Research Report#^src-43|43]], and avoids fake synthetic lift claims (`K5`) [[04 Stress Test]].
   - *Cons:* Without live production treatment outcomes, true uplift cannot be demonstrated during the hackathon (requires Home Credit backtesting [[Research Report#^src-70|70]] and pilot evaluation [[Research Report#9. Business and impact case|Research Report §9]]).
2. **Full uplift / deep-RL targeting (`D3` in full):**
   - *Pros:* Directly targets persuadable borrowers (`Tala` top 10% uplift captured >50% incremental revenue [[Research Report#^src-43|43]]; `Yang et al.` cut harsh actions 49–60% [[Research Report#^src-41|41]]).
   - *Cons:* Scored lowest (`3.33/5`) due to high effort and lack of real historical treatment/control data [[Research Report#6c. Weighted scoring (top 6)|Research Report §6c]], moved to stretch/cut list [[Research Report#7g. Cut list (depth only, no must is cut)|§7g]].
3. **Silent automatic online model retraining (no human review):**
   - *Pros:* Zero manager review workflow to build.
   - *Cons:* Directly violates `R14`'s requirement to stay *"explainable and subject to manager review"* [[Original-Problem-Statement]] and breaks regulatory auditability for `P3` [[P3 Level-1 Manager]].

Sources: [[Research Report#6c. Weighted scoring (top 6)|Research Report §6c]], [[Research Report#7a. Requirements coverage (Prescribed mode)|§7a]], [[Research Report#7g. Cut list (depth only, no must is cut)|§7g]], [[04 Stress Test]] #7/#8, [[Differentiator Register#D3 Uplift Targeting|D3]], [[Research Report#^src-41|41]][[Research Report#^src-43|43]][[Research Report#^src-70|70]].

**Decision:** not yet recorded in [[Decision Log]].

## 9. Dependencies

_What this needs from other requirements, and what needs this._

- Related requirements: [[R02 Risk Scoring and Ranked Queue|R2]] · [[R24 AI-Driven Approach|R24]]
- Draft features that carry it:
  - F14 Learning loop ([[01 Product Brief#Features|Product Brief › Features]])

## 10. Acceptance criteria

_What a judge can see that proves it works. Each line must be testable._

> **Derived by AI on 2026-12-05 from the decided rules; accepted when the note was locked on 2026-12-06.** (Input to [[PRD]] and [[Traceability Matrix]].) Each line checks the proposed rules in §3 and changes when they change. The ID (`R14-AC1` …) is proposed as the test ID in [[Test Plan]] and [[Traceability Matrix]]. **Live**: shown in the demo; **Test**: automated test; **Slide**: shown as evidence, not run. These replace the draft lines copied from [[01 Product Brief]].

1. **R14-AC1** (Test) Each score row gets its good or bad label 30 days after it was written; cases in a dispute during the window are left out (R14-BR1).
2. **R14-AC2** (Test) The learning job only creates proposals; no weight, threshold or model changes live until an L1 manager approves (R14-BR2, R14-BR5).
3. **R14-AC3** (Live) "Run learning job now" makes a proposal showing current and proposed values, a sentence per change, validation, how many cases change band and track, and the per-state fairness check; the L1 manager approves and the queue reorders (R14-BR4, R14-BR6).
4. **R14-AC4** (Test) Approval by anyone below L1 returns `403`; hand-drafted weights need a different L1 or the Executive to approve; an undecided proposal expires after 14 days; every step is an audit event (R14-BR5).
5. **R14-AC5** (Test) Cases with `hash(case_id) mod 100 < 5` get no `REMINDER` nudge but still get `OVERDUE_NOTICE`, `PTP_DUE`, `AGENT_ASSIGNED` and `PAYMENT_RECEIVED`; on the seed data the share is close to 5 % (R14-BR3).
6. **R14-AC6** (Slide) The hold-out is shown as a mechanism with its counts, and no lift figure is claimed from simulated outcomes (R14-BR6).

## 11. Open questions

_Anything unanswered. Tick when answered and move the answer into the section above._

- [x] Which outcomes feed back into scoring, and how often?
  - **Decided 2026-12-06:** accepted: R14-BR1 to R14-BR3.
- [x] What exactly does a manager review and approve?
  - **Decided 2026-12-06:** accepted: R14-BR4, R14-BR5.
- [x] How do we show the loop working without real outcome data?
  - **Decided 2026-12-06:** accepted: R14-BR6.

Vault-wide questions live in [[Open Questions]].

## Sources

- [[Research Report#7a. Requirements coverage (Prescribed mode)|Research Report §7a]]
- [[Brief#Scope (confirmed by owner, 2026-11-09)|Brief › Scope]]
