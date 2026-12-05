---
type: requirement
id: R18
priority: must
status: locked
owner: AI
updated: 2026-12-06
tags: [requirement]
---

# R18 Default Classification

> **Status: researching (drafted by AI, pending teammate review).** Pre-filled on 2026-11-13 from the frozen [[Research Report]]. The "current plan" below is a draft until this note is `locked`. How to fill it in: [[Conventions]].

## 1. What the problem statement says

> "A borrower with more amount of missed EMIs is flagged as a default, and the rule is configurable" (Essentials)

Source: [[Brief#Scope (confirmed by owner, 2026-11-09)|Brief › Scope]], verbatim text in [[Original-Problem-Statement]].

**Our reading:** A borrower who has missed enough [[G1 Money and Loans#EMI (Equated Monthly Instalment)|EMIs]] is flagged as a default, and the lender can change the rule that decides it [[Original-Problem-Statement]]. See [[G3 When Payments Stop#Default and Default Classification|default classification]]. **Why it matters:** lenders set their own thresholds for treating an account as a default, separate from the RBI's fixed [[G3 When Payments Stop#SMA (Special Mention Account)|SMA]] and [[G3 When Payments Stop#NPA (Non-Performing Asset)|NPA]] tags (NPA past 90 DPD) [[Research Report#^src-5|5]]; the research reads the requirement as "the lender's own configurable DPD or missed-EMI threshold" [[Research Report#2. Domain in 60 seconds|Research Report §2]]. A configurable rule lets one product serve lenders with different policies. The statement's wording ("more amount of missed EMIs") is loose: it does not say whether count, amount or DPD is the measure. See [[Days Past Due and Delinquency Buckets]]. **Not settled here:** the default rule, what the flag changes, and its relation to SMA/NPA (section 11).

## 2. Users, trigger, inputs, outputs

_Who uses it, what starts it, what goes in, what comes out._

- **Personas:** [[P3 Level-1 Manager|P3]] configures and versions portfolio default rules (`S8`, `O21`, `F18`); [[P2 Level-2 Manager|P2]] and [[P1 Field Recovery Agent|P1]] see resulting `default_flag` badges on queues and cases (`S3`, `S4`, `S14`); [[P4 Executive|P4]] views portfolio default summaries (`S2`).
- **Trigger:** `L1` manager edits the portfolio default rule (`O21` on `S8`), or case intake (`R1`) / daily DPD aging / payment updates re-evaluate open cases (`O26`, `O33` in [[04 API & Data Brief#Operations|04 API & Data Brief]]).
- **Inputs:** Portfolio `DefaultRule` JSON expression (`E24`, e.g. `missed_emis_gte`, `dpd_gt`), `LoanAccount` `missed_emis` and overdue amount (`E7`), and `Case` `dpd` (`E8`).
- **Outputs:** New versioned `DefaultRule` (`E24`), updated `Case.default_flag` (`E8`), reclassified case count (`O21`), and an `AuditEvent` (`E22`) ([[Feature Catalogue|F18]], [[04 API & Data Brief#Entities (key fields)|04 API & Data Brief › E8, E24]]).

## 3. Business rules

_Number each rule `R18-BR1`, `R18-BR2`, … One rule per line, with exact values._

> **Decided by the owner on 2026-12-06 (wave 4 grilling sitting, [[Decision Log]]).** Every rule below was accepted with a change (R18-BR4), the rest as written. Numbers marked "a starting point, not sourced" are now decisions; field interviews (`OQ-06`) may revise them through the change process in [[Conventions]] §4.

1. **R18-BR1 Two separate tags.** (a) The **RBI asset tag**, fixed and not configurable: SMA-0 up to 30 days overdue, SMA-1 more than 30 and up to 60, SMA-2 more than 60 and up to 90 [[Sources#^src-214|214]], NPA beyond 90 [[Research Report#^src-5|5]]. "Overdue" means principal, interest or any other amount wholly or partly overdue [[Sources#^src-214|214]]. The RBI circular applies to banks, co-operative banks and all NBFCs; for NBFCs it says the 90-day references are read with their applicable norms [[Sources#^src-214|214]]. (b) The lender's **`default_flag`**, set by the configurable rule (R18-BR4). Both are shown, never merged.
2. **R18-BR2 Day count.** RBI flags an account overdue in the day-end process **for the due date**: a loan due 31 Mar 2021 and not paid by that day-end is overdue from 31 Mar, becomes SMA-1 at the day-end of 30 Apr, SMA-2 on 30 May and NPA on 29 Jun [[Sources#^src-214|214]]. So the due date itself is day 1: `dpd = as_of_date − oldest_unpaid_due_date + 1`. This **changes** the formula in [[R01 Case Intake|R1]]-BR4 (which gives 30, i.e. SMA-0, on 30 Apr); the owner decides both together. The nightly ageing job runs after midnight for the day just ended.
3. **R18-BR3 NPA upgrade.** An NPA account returns to standard only when the entire arrears of interest and principal are paid [[Sources#^src-214|214]]. A partial payment that lowers DPD does not lift the NPA tag; it is re-checked after each confirmed payment ([[R10 Payment Confirmation|R10]]-BR1).
4. **R18-BR4 Default rule.** Per portfolio, versioned (`E24`). The flag is set if **any** enabled condition is true:

   | Parameter | Default | Allowed values |
   |---|---|---|
   | `missed_emis_gte` | 3, on | 1–24 |
   | `dpd_gt` | 90, on | 1–720 |
   | `overdue_amount_gte` (₹) | off | ≥ 1 |

   Defaults follow the current plan (§8); the bounds are a starting point, not sourced. A missed EMI is an instalment with any unpaid amount after its due date's day-end. Only the L1 manager edits the rule ([[R17 Role Permissions|R17]]); values outside the bounds return `422`. Before saving, the screen previews the impact ("N cases would set the flag, M would clear it, K would move to `FIELD`") and the L1 confirms (decided 2026-12-06). A change then takes effect at once: one job re-evaluates every open case in the portfolio and reports how many changed. Each case stores the rule version that set or cleared its flag; each edit is an audit event.
5. **R18-BR5 What the flag changes.** A "Default" badge on the case and in queues; the case goes to the `FIELD` track ([[R03 Channel Decision|R3]]-BR2); it is counted on dashboards ([[R12 Dashboards|R12]]). It is **not** a score input, because DPD and missed EMIs already are ([[R02 Risk Scoring and Ranked Queue|R2]]-BR2). The flag clears by itself when no condition is true any more, logged like setting it.

## 4. States and transitions

_The statuses this function owns and what moves a record between them. Write "Not applicable" if none._

Proposed (see the banner in §3).

- `default_flag`: `false ↔ true`, moved only by the rule job (R18-BR4, R18-BR5).
- RBI tag: `STANDARD → SMA-0 → SMA-1 → SMA-2 → NPA` by DPD; `NPA → STANDARD` only on full payment of arrears (R18-BR2, R18-BR3).

## 5. Edge cases and failures

_What can go wrong, and what the system does in each case._

1. **Ambiguous `"more amount of missed EMIs"` phrasing:** The problem statement does not specify whether missed-EMI count, rupee overdue amount, or DPD triggers default, requiring a flexible configurable rule expression ([[R18 Default Classification]] §1; open in §11).
2. **Conflating internal default flag with RBI statutory SMA/NPA classification:** RBI's fixed asset-classification bands (`SMA-0/1/2`, `NPA` past 90 DPD) are regulatory definitions [[Research Report#^src-5|5]] that must stay separate from a lender's configurable internal `default_flag` ([[Days Past Due and Delinquency Buckets]]).
3. **Unversioned rule edits erasing audit history:** Overwriting a portfolio default rule in place makes past classifications unexplainable during audits; every edit (`O21`) must store a versioned `DefaultRule` (`E24`) and emit an `AuditEvent` ([[04 API & Data Brief#Entities (key fields)|04 API & Data Brief › E24]]).
4. **Invalid rule expression (`422`) or missing bulk reclassification:** Submitting malformed thresholds or failing to recompute open cases leaves inconsistent flags across the portfolio ([[04 API & Data Brief#Operations|04 API & Data Brief › O21]]; [[Feature Catalogue|F18]]).
5. **Static upstream CBS dependency in legacy bank apps:** `Canara Loan Recovery` and manual spreadsheets rely entirely on fixed upstream CBS export tags with zero configurable rule UI [[Bank In-House Apps]][[Research Report#^src-27|27]][[Manual Spreadsheets and WhatsApp]].

## 6. Compliance rules that apply

_Link each rule in the [[Compliance Rules Register]] and say how this function obeys it._

None directly named in [[Compliance Rules Register]] (regulatory `SMA`/`NPA` asset classification [[Research Report#^src-5|5]] stays distinct from the lender's configurable default flag, while rule edits are audited under [[R15 Audit and Compliance|R15]]).

## 7. How competitors do it

_Link notes in `03-competitors`. See [[Competitor Matrix]]._

- [[Manual Spreadsheets and WhatsApp]]: **no** — Relies on upstream export filtering rather than configurable missed-EMI rules.
- [[Credgenics]]: **unknown** — Handles delinquency buckets, but a configurable missed-EMI default rule UI is undocumented.
- [[Mobicule mCollect]]: **unknown** — Manages delinquency buckets and OTS/repossession [[Sources#^src-121|121]]; configurable missed-EMI default rule UI is undocumented.
- [[Bank In-House Apps]]: **no** — Consumes static core-banking SMA/NPA tags rather than configurable missed-EMI rules [[Research Report#^src-27|27]].
- [[DPDzero]]: **unknown** — Segments standard DPD bands (0–30, 31–90, 90+) [[Sources#^src-108|108]]; user-configurable default rules are undocumented.
- [[Vymo CollectIQ]]: **unknown** — Supports pre-delinquency and recovery stages [[Sources#^src-117|117]]; configurable missed-EMI default rule UI is undocumented.
- [[Spocto X]]: **unknown** — Operates across SMA/NPA portfolios [[Research Report#^src-30|30]]; configurable missed-EMI rules are undocumented.
- [[Channel Vendors]]: **no** — Does not classify loan defaults.
- [[Enterprise Collections Suites]]: **yes** — Configurable rule-engine classification queues tied to institutional policy (vendor claim) [[Sources#^src-135|135]][[Sources#^src-136|136]].

See [[Competitor Matrix]].

## 8. Options and chosen approach

_What we considered, what we chose, and why._

**Current plan (draft, from [[Research Report#7a. Requirements coverage (Prescribed mode)|Research Report §7a]]):**

Rule config (for example "≥ 3 missed EMIs OR DPD > 90") editable by L1, versioned in the audit log

**In the demo:** Real

**Options considered:**

1. **Versioned JSON threshold config (`E24`) editable by L1 (`O21`) + immediate case reclassification:**
   - *Pros:* Supports count (`missed_emis_gte`), DPD (`dpd_gt`), or amount parameters across different lender products without code deploys, keeps an immutable version history (`E22`), and takes minimal effort as a high-value early build ([[04 Stress Test]] #5; [[Enterprise Collections Suites]] rule-engine pattern).
   - *Cons:* Must validate expressions safely (`422`) and clarify whether reclassification triggers scoring/channel re-evaluation (open in §11).
2. **Hard-coded RBI `> 90 DPD` (NPA) threshold only:**
   - *Pros:* Zero configuration UI required.
   - *Cons:* Fails the explicit requirement that *"the rule is configurable"* and ignores missed-EMI counts [[Original-Problem-Statement]].
3. **Full general-purpose DSL / Drools rule engine:**
   - *Pros:* Arbitrary boolean rule composition for large banks.
   - *Cons:* Heavy authoring and debugging complexity unnecessary for missed-EMI / DPD classification thresholds [[04 API & Data Brief#Entities (key fields)|04 API & Data Brief › E24]].

Sources: [[Research Report#7a. Requirements coverage (Prescribed mode)|Research Report §7a]], [[04 Stress Test]] #5, [[04 API & Data Brief#Entities (key fields)|04 API & Data Brief › E24]], [[Days Past Due and Delinquency Buckets]], [[Research Report#^src-5|5]].

**Decision:** not yet recorded in [[Decision Log]].

## 9. Dependencies

_What this needs from other requirements, and what needs this._

- Related requirements: [[R01 Case Intake|R1]] · [[R02 Risk Scoring and Ranked Queue|R2]]
- Draft features that carry it:
  - F18 Default classification rule ([[01 Product Brief#Features|Product Brief › Features]])

## 10. Acceptance criteria

_What a judge can see that proves it works. Each line must be testable._

> **Derived by AI on 2026-12-05 from the decided rules; accepted when the note was locked on 2026-12-06.** (Input to [[PRD]] and [[Traceability Matrix]].) Each line checks the proposed rules in §3 and changes when they change. The ID (`R18-AC1` …) is proposed as the test ID in [[Test Plan]] and [[Traceability Matrix]]. **Live**: shown in the demo; **Test**: automated test; **Slide**: shown as evidence, not run. These replace the draft lines copied from [[01 Product Brief]].

1. **R18-AC1** (Test) On fixtures that include RBI's own example (due 31 Mar: SMA-1 at the day-end of 30 Apr, SMA-2 on 30 May, NPA on 29 Jun), the asset tag matches day for day (R18-BR1, R18-BR2).
2. **R18-AC2** (Test) A partial payment on an NPA account does not lift the NPA tag; paying all arrears does (R18-BR3).
3. **R18-AC3** (Live) The L1 manager edits the default rule and sees the impact preview before confirming; one job re-evaluates every open case in the portfolio and reports how many changed; each case stores the rule version that set or cleared its flag; the edit is an audit event (R18-BR4).
4. **R18-AC4** (Test) Values outside the bounds return `422`; an edit by anyone but an L1 manager returns `403` (R18-BR4).
5. **R18-AC5** (Test) A set flag shows the "Default" badge and puts the case on `FIELD`, does not change its score, and clears itself (logged) when no condition holds; the asset tag and the flag are shown separately (R18-BR1, R18-BR5).

## 11. Open questions

_Anything unanswered. Tick when answered and move the answer into the section above._

- [x] What is the rule's default value, and which parameters are configurable?
  - **Decided 2026-12-06:** accepted: R18-BR4.
- [x] What changes for a case once the borrower is flagged as a default?
  - **Decided 2026-12-06:** accepted: R18-BR5.
- [x] How does this flag relate to the RBI SMA and NPA classification?
  - **Decided 2026-12-06:** accepted: R18-BR1 to R18-BR3 (sourced; answers `OQ-18`).

Vault-wide questions live in [[Open Questions]].

## Sources

- [[Research Report#7a. Requirements coverage (Prescribed mode)|Research Report §7a]]
- [[Brief#Scope (confirmed by owner, 2026-11-09)|Brief › Scope]]
