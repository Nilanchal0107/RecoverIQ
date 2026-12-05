---
type: quality-requirement
id: R22
priority: must
status: locked
owner: AI
updated: 2026-12-06
tags: [requirement]
---

# R22 Mobile-First Auditable Scalable

> **Status: researching (drafted by AI, pending teammate review).** Pre-filled on 2026-11-13 from the frozen [[Research Report]]. The "current plan" below is a draft until this note is `locked`. How to fill it in: [[Conventions]].

## 1. What the problem statement says

> "mobile-first, auditable, compliance-aware, and scalable from a branch pilot to a multi-region, multi-portfolio rollout" (Business Req.)

Source: [[Brief#Scope (confirmed by owner, 2026-11-09)|Brief › Scope]], verbatim text in [[Original-Problem-Statement]].

**Our reading:** Four qualities the whole product must show: it is designed for the phone first, every action can be audited, compliance is built in, and it can grow from one branch [[G8 Business and Market Words#Pilot and Rollout|pilot]] to many regions and loan [[G1 Money and Loans#Portfolio|portfolios]] [[Original-Problem-Statement]]. **Why it matters:** these are the buyer's acceptance tests. A lender will not adopt a tool that works for one branch but must be rebuilt for the next, and the 2027 RBI rules make provable conduct a duty [[Research Report#^src-1|1]]. "Mobile-first" matters because the field is where work happens and current apps fail there [[Research Report#Low-star review themes (field-agent apps)|Research Report §4 review themes]]. This note is about the qualities; the functions that deliver them are [[R05 Agent Mobile App|R5]], [[R15 Audit and Compliance|R15]] and others (section 3). **Not settled here:** scale in numbers, the organisation hierarchy, and which parts are built versus shown as a plan (section 6).

## 2. What it means in practice

_Turn the wording into something measurable or checkable._

- **Mobile-first on constrained field devices:** Field execution runs in an offline-first Android app ([[R05 Agent Mobile App|R5]], [[R07 Offline Capability|R7]], [[Differentiator Register#D5 Field-Proof App|D5]]) targeting low-cost phones (`~₹8k` design assumption in [[02 UX Brief#Personas recap (UX traits)|02 UX Brief]], relevant as H1 2026 sub-₹10,000 phone price hikes `+32%` keep older devices in field service longer [[Sources#^src-164|164]]), with device-bound unlock (no OTP loops), foreground check-in GPS ([[R06 Visit and Location Tracking|R6]]), off-device AI processing (`[[04 Stress Test]]` #13), and Hindi/Marathi/English UI (`98%` Indic internet content usage [[Sources#^src-170|170]])—avoiding the slowness, phone heating, battery drain, and ANRs seen in `CG Collect`, `mCollect Prime`, `IDFC SmartCollect`, and `Vymo` reviews [[Research Report#^src-22|22]][[Research Report#^src-25|25]][[Research Report#^src-26|26]][[Sources#^src-118|118]][[Field App Review Themes]].
- **Auditable and compliance-aware by architecture:** Every outbound action passes through the pre-action + sync Compliance Guard ([[Differentiator Register#D1 Compliance Guard|D1]], [[R15 Audit and Compliance|R15]]) enforcing RBI's **1 Jan 2027** directions [[Research Report#^src-1|1]][[Research Report#^src-2|2]], TRAI `1600`/DLT rules [[Research Report#^src-11|11]][[Research Report#^src-12|12]], India data residency (`[[Compliance Rules Register#CR-09 Data stored in India|CR-09]]`) [[Research Report#^src-8|8]], and DPDP retention/erasure (`[[Compliance Rules Register#CR-21 DPDP purpose notice, erasure and 90-day rights SLA|CR-21]]`) [[Research Report#^src-9|9]][[Sources#^src-173|173]]; emits tamper-evident hash-chained `AuditEvent` rows (`E22`) with tombstone-safe purges ([[04 Stress Test]] #17); and exports `PDF`/`JSON`/`CSV` evidence and exit packs supporting `[[Compliance Rules Register#CR-13 Published recovery agency list|CR-13]]` (`7`-day agency website updates [[Sources#^src-172|172]]) and `[[Compliance Rules Register#CR-24 RBI outsourcing due-diligence and exit portability|CR-24]]` ([[Sources#^src-168|168]]).
- **Scalable branch pilot → multi-region, multi-portfolio by configuration:** Tenant and org hierarchy (`lender → portfolio → region → branch`, `E1`–`E3`) plus rule rows (`E21`, `E24`) let [[P6 Lender as Buyer|P6]] add branches, states (with state rule overlays [[Sources#^src-176|176]]), and products (`PL`, `TW`, `MFI` with distinct contact windows [[Research Report#^src-17|17]]) via configuration alone on stateless backend services hosted in India ([[Research Report#9. Business and impact case|Research Report §9]]).
- **Checkable scale boundaries (open in §6):** Prototype demo scale is `2,000` cases and `10` agents (`< 2 s` queue load target in [[03 Technical Brief#Non-functional requirements|03 Technical Brief]]); scaling to `10k–100k+` cases requires addressing single-writer hash-chain contention, laptop-CPU AI bottlenecks, per-lender PostgreSQL partitioning, and per-message WhatsApp/DLT costs (`[[04 Stress Test]]` Scale test).

## 3. Which functions carry it

_The requirements and features that together deliver this quality._

- Related requirements: [[R15 Audit and Compliance|R15]] · [[R23 Prototype and Pilot-to-Scale|R23]]
- Draft features that carry it:
  - F1 Case intake ([[01 Product Brief#Features|Product Brief › Features]])
  - F15 Compliance Guard + evidence pack (D1) ([[01 Product Brief#Features|Product Brief › Features]])
  - F16 Hash-chained audit log ([[01 Product Brief#Features|Product Brief › Features]])
  - F22 Multi-tenant hierarchy + deployment ([[01 Product Brief#Features|Product Brief › Features]])

## 4. How we prove it to judges

_What is shown live, what is shown on a slide._

> **Derived by AI on 2026-12-05 from the decided rules; accepted when the note was locked on 2026-12-06.** (Input to [[PRD]] and [[Traceability Matrix]].) Each line checks the proposed rules in §5 and changes when they change. The ID (`R22-AC1` …) is proposed as the test ID in [[Test Plan]] and [[Traceability Matrix]]. **Live**: shown in the demo; **Test**: automated test; **Slide**: shown as evidence, not run. These replace the draft lines copied from [[01 Product Brief]].

1. **R22-AC1** (Test) With 50,000 synthetic cases on the Azure VM, the queue loads in under 2 s at p95 (R22-BR1).
2. **R22-AC2** (Live) A second portfolio is added by configuration only (rule rows, no code change and no deploy), and its cases follow its own contact window (R22-BR2, R22-BR3).
3. **R22-AC3** (Test) An empty second lender sees none of the first lender's data through any endpoint (R22-BR3).
4. **R22-AC4** (Live) The demo path's agent steps run on the team's lowest-spec Android phone ([[R05 Agent Mobile App|R5]], [[R07 Offline Capability|R7]]).
5. **R22-AC5** (Slide) The slide-only items in R22-BR3 are shown as the scale plan, not as built.

## 5. Approach

_What we plan to do and why._

**Current plan (draft, from [[Research Report#7a. Requirements coverage (Prescribed mode)|Research Report §7a]]):**

Lender → portfolio → region → branch hierarchy in the data model from day 1; stateless FastAPI service; scale path in [[Research Report#9. Business and impact case|§9]]

**In the demo:** Real (model) + slide (scale)

**External services:** [[Integration - Hosting]]

**Options considered:** _To research._

**Decision:** not yet recorded in [[Decision Log]].

**Proposed rules:**

> **Decided by the owner on 2026-12-06 (wave 4 grilling sitting, [[Decision Log]]).** Every rule below was accepted with a change (R22-BR1), the rest as written. Numbers marked "a starting point, not sourced" are now decisions; field interviews (`OQ-06`) may revise them through the change process in [[Conventions]] §4.

1. **R22-BR1 Scale in numbers.**

   | | Demo | Pilot-lender design target |
   |---|---|---|
   | Lenders | 1 (plus 1 empty, to show isolation) | 1 |
   | Portfolios | 2 (one `MFI`) | 3 |
   | Regions · branches | 2 · 4 | 5 · 50 |
   | Agents | 10 | 300 |
   | Open cases | 2,000 | 50,000 |
   | Nudges per day | ~300 | ~20,000 |

   The target is a starting point, not sourced; it should be checked in a lender conversation (`OQ-04`, `OQ-06`). Proof: load 50,000 synthetic cases on the Azure VM ([[Integration - Hosting]]) and measure the queue at **< 2 s** p95 ([[03 Technical Brief#Non-functional requirements|03 Technical Brief]]); the result is recorded with its date and the VM size (decided 2026-12-06). Beyond one lender: the path in [[Research Report#9. Business and impact case|Research Report §9]].
2. **R22-BR2 Hierarchy.** The org tree is Lender → Region → Branch, with pin codes owned by branches ([[R17 Role Permissions|R17]]-BR3, [[R04 Allocation|R4]]-BR2). Portfolio (`PL`, `TW`, `MFI` …) is **not a tree level**: it is an attribute of the loan, and rule rows (contact window, default rule, track threshold) attach to it. This corrects the "lender → portfolio → region → branch" wording in §2, which would make a branch that serves two products appear twice.
3. **R22-BR3 Built versus shown as a plan.** Built: all 23 musts at minimal depth (`S3`), a second portfolio added by configuration only, `lender_id` isolation with an empty second lender, the audit chain, the offline app. Slide only: multi-lender onboarding, DLT/WABA/1600-series production channels, partitioning and high availability, the due-diligence pack beyond its draft ([[R16 Security and Privacy|R16]]-BR6).

## 6. Open questions

_Anything unanswered. Tick when answered and move the answer into the section above._

- [x] What does "scale" mean in numbers (cases, agents, lenders, regions)?
  - **Decided 2026-12-06:** accepted: R22-BR1.
- [x] What is the organisation hierarchy a lender is modelled with?
  - **Decided 2026-12-06:** accepted: R22-BR2.
- [x] Which parts are built, and which are shown as a plan?
  - **Decided 2026-12-06:** accepted: R22-BR3.

Vault-wide questions live in [[Open Questions]].

## Sources

- [[Research Report#7a. Requirements coverage (Prescribed mode)|Research Report §7a]]
- [[Brief#Scope (confirmed by owner, 2026-11-09)|Brief › Scope]]
