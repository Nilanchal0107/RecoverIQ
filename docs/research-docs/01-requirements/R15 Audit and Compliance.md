---
type: requirement
id: R15
priority: must
status: locked
owner: AI
updated: 2026-12-07
tags: [requirement]
---

# R15 Audit and Compliance

> **Status: researching (drafted by AI, pending teammate review).** Pre-filled on 2026-11-13 from the frozen [[Research Report]]. The "current plan" below is a draft until this note is `locked`. How to fill it in: [[Conventions]].

## 1. What the problem statement says

> "log every action and enforce contact-time and fairpractice rules" (Core)

Source: [[Brief#Scope (confirmed by owner, 2026-11-09)|Brief › Scope]], verbatim text in [[Original-Problem-Statement]].

**Our reading:** Every action on a case is recorded, and the system itself stops actions that break contact-time or fair-practice rules rather than relying on people to remember them [[Original-Problem-Statement]]. See [[G7 Rules That Protect Borrowers#Audit Trail and Evidence Pack|audit trail]] and [[G7 Rules That Protect Borrowers#Fair Practices Code|Fair Practices Code]]. **Why it matters:** the statement says compliance is currently "difficult to prove" [[Original-Problem-Statement]]. The RBI recovery directions take effect on 1 Jan 2027 [[Research Report#^src-1|1]][[Research Report#^src-2|2]][[Research Report#^src-3|3]]: contact only 08:00–19:00 ([[Compliance Rules Register#CR-01 Contact window|CR-01]]), recorded calls kept six months ([[Compliance Rules Register#CR-02 Call recording and retention|CR-02]]), notice before the first visit ([[Compliance Rules Register#CR-03 Pre-visit notice|CR-03]]), no harsh methods ([[Compliance Rules Register#CR-06 No harsh methods|CR-06]]). Karnataka and Tamil Nadu have also criminalised coercive recovery [[Research Report#^src-14|14]][[Research Report#^src-15|15]]. A log that can be edited proves nothing, so it must be trustworthy, not just present. **Not settled here:** what is logged, which rules block vs warn, and evidence-pack contents (section 11). Rule texts live in the [[Compliance Rules Register]]; see [[RBI Recovery Rules 2026]].

## 2. Users, trigger, inputs, outputs

_Who uses it, what starts it, what goes in, what comes out._

- **Personas:** [[P3 Level-1 Manager|P3]] configures rules (`S7`, `O17`), verifies hash chains (`S11`, `O25`), and reviews late compliance violations; [[P2 Level-2 Manager|P2]] inspects blocked actions and downloads 1-click case evidence packs (`S4`, `O8`); [[P1 Field Recovery Agent|P1]] executes actions checked by local rules (`S16`, `S17`) and sees `"visitable from"` / rule-block reasons; [[P4 Executive|P4]] spot-checks audit verification read-only; [[P5 Borrower|P5]] and [[P6 Lender as Buyer|P6]] benefit from pre-action protection and audit-ready proof.
- **Trigger:** Every outbound action (nudge `O6`, bridged call `O29`, visit check-in `O30`, field allocation `O11`), compliance rule edit (`O17`), state change (`AuditEvent`), chain verify request (`O25`), or evidence-pack export (`O8` in [[04 API & Data Brief#Operations|04 API & Data Brief]]).
- **Inputs:** Portfolio `ComplianceRule` rows (`E21`), action payload (`case_id`, borrower ID, agent profile `E5`, timestamp / `gps_time`, channel, message template `E28`), and optional call/visit consent audio (`E27`).
- **Outputs:** Pre-action `ALLOW` / `BLOCK` decision with exact RBI paragraph reference, `FLAGGED_VIOLATION` + `Escalation` (`E20`) on late offline violations, append-only hash-chained `AuditEvent` (`E22`), `Recording` metadata (`E27`), hash verification result (`O25`), and downloadable PDF/JSON case evidence pack (`O8`) ([[Feature Catalogue|F15–F16, F21]], [[Differentiator Register#D1 Compliance Guard|D1]]).

## 3. Business rules

_Number each rule `R15-BR1`, `R15-BR2`, … One rule per line, with exact values._

> **Decided by the owner on 2026-12-05 (wave 2 grilling sitting, [[Decision Log]]).** Every rule below was accepted as written. Numbers marked "a starting point, not sourced" are now decisions; field interviews (`OQ-06`) may revise them through the change process in [[Conventions]] §4.

**What is logged**

1. **R15-BR1 Logged actions.** One audit event per: every state-changing command (all writes in [[04 API & Data Brief#Entities (key fields)|04 API & Data Brief]] › Operations, including each change in a sync push and each scheduler job's changes); every login, failed login, logout and device registration or revoke; every Compliance Guard decision on an outbound contact, `ALLOW` and `BLOCK`; every unmask, with its reason; every evidence-pack or audit export; every rule, role or channel change. Plain reads of masked data are not logged. Reason: covers what [[Compliance Rules Register#CR-10 Masking, logs and breach reporting|CR-10]] asks for without logging every page view.
2. **R15-BR2 Entry fields.** `seq`, `lender_id`, `real_time` (server, UTC), `device_time` and `gps_time` (mobile actions), `simulated_time` (demo only, [[04 Stress Test]] #10), `actor_id`, `actor_role`, `device_id`, `action`, `entity`, `entity_id`, `result` (`OK`, `BLOCKED`, `FLAGGED`, `REJECTED`), `rule_ids[]`, `reason`, `payload` (the change as JSON, holding IDs and masked values only, never raw PII), `payload_hash`, `prev_hash`, `hash`.
3. **R15-BR3 Chain.** One hash chain per lender. `hash = SHA-256(prev_hash ‖ payload_hash ‖ seq)` (`E22`). The event is written in the same database transaction as the change it records, and appends to one lender's chain are serialised with a transaction-level advisory lock, which PostgreSQL releases automatically at the end of the transaction [[Sources#^src-206|206]]. One chain per lender keeps lenders isolated and exportable ([[Compliance Rules Register#CR-24 RBI outsourcing due-diligence and exit portability|CR-24]]) and spreads the write load ([[04 Stress Test]] scale test).
4. **R15-BR4 Append-only.** The application's database user may only insert and read audit rows. A purge (retention, [[Compliance Rules Register#CR-21 DPDP purpose notice, erasure and 90-day rights SLA|CR-21]]) replaces `payload` with a tombstone and keeps `payload_hash`, so verification still passes.

**Blocks and warnings**

5. **R15-BR5 Hard blocks.** Refused online, refused on the phone when offline, and if it happened anyway it is accepted on sync as `FLAGGED_VIOLATION` with an escalation to the L2 manager:
   - contact outside the window ([[Compliance Rules Register#CR-01 Contact window|CR-01]]). CR-01 allows contact on a consented borrower request, but v1 records no such request, so the window is always enforced (decided 2026-12-07);
   - a first visit before `visitable_from` ([[Compliance Rules Register#CR-03 Pre-visit notice|CR-03]]), or any first contact before the agent notice ([[Compliance Rules Register#CR-20 Digital-lending pre-contact agent disclosure and data minimisation|CR-20]]);
   - allocation to an agent who fails the certificate rule ([[Compliance Rules Register#CR-04 Certified agents only|CR-04]]);
   - a call that does not go through the bridge with the recording notice ([[Compliance Rules Register#CR-02 Call recording and retention|CR-02]]);
   - cash at or above the limit ([[Compliance Rules Register#CR-19 Statutory cash-receipt limit|CR-19]]);
   - an outbound message that is not an approved template, or that breaks the per-borrower cap, counted across all loans and channels ([[Compliance Rules Register#CR-06 No harsh methods|CR-06]]). Proposed default caps: 3 per borrower per day, 10 per week, editable per portfolio (the law sets no number, [[Compliance Rules Register#CR-06 No harsh methods|CR-06]]);
   - a nudge while a dispute is open ([[Compliance Rules Register#CR-07 Grievance mechanism|CR-07]], [[Assumptions#AS5 Promise-to-pay routing|AS5]]);
   - WhatsApp without opt-in or with the channel switched off ([[Compliance Rules Register#CR-12 WhatsApp debt-collection ban|CR-12]]); in the prototype, an SMS to a number off the team allow-list ([[Compliance Rules Register#CR-11 SMS template registration|CR-11]]);
   - for microfinance, R15-BR6.
6. **R15-BR6 Microfinance gate (`OQ-16`).** For a portfolio with product `MFI`, a home or workplace visit is blocked until the borrower has missed **2** successive meetings at the designated place ([[Compliance Rules Register#CR-14 Microfinance designated-place collection|CR-14]]); the agent records attendance at each meeting.
7. **R15-BR7 Warnings** (allowed, shown, logged): certificate grace ending within 30 days; poor GPS accuracy or a visit far from the pin-code centroid ([[R06 Visit and Location Tracking|R6]]); GPS time and phone time disagree; the next contact would reach a cap; the case is in a state with an anti-coercion law ([[Compliance Rules Register#CR-18 State coercive-recovery overlays|CR-18]]), shown as a banner to the agent and manager.

**Evidence pack**

8. **R15-BR8 Contents.** For one case: case header (masked borrower, loan, lender, DPD history); allocation history with the result of each eligibility check; every contact attempt with time, channel, template, Guard result and rule; pre-visit notice sent time and delivery status; visits with GPS, accuracy, time check and flags; calls with time, duration and recording reference and `retain_until` (not the audio); notes and transcripts; promises; payments with gateway IDs and receipts; disputes and escalations; and the chain-verification result for the case's events, with the hashes needed to re-check them. Formats: PDF to read, JSON to check by machine ([[Compliance Rules Register#CR-24 RBI outsourcing due-diligence and exit portability|CR-24]]).
9. **R15-BR9 Who may export.** L2 (own branch), L1 (region), Executive (whole lender, masked only), following [[04 API & Data Brief#Auth and roles|04 API & Data Brief › Auth and roles]]; agents may not. Every export is itself an audit event. No unmasked pack in v1.

**Candidate additions (`OQ-16`)**

10. **R15-BR10 v1 depth.** [[Compliance Rules Register#CR-14 Microfinance designated-place collection|CR-14]]: in v1, as R15-BR6 (one counter and one check; the seed data already has an MFI portfolio, [[04 API & Data Brief#Entities (key fields)|04 API & Data Brief]] › Seed). [[Compliance Rules Register#CR-13 Published recovery agency list|CR-13]]: in v1 as an agency master table with a CSV export and a reminder when a change is 7 days old; no public web feed. [[Compliance Rules Register#CR-18 State coercive-recovery overlays|CR-18]]: in v1 as a state tag and warning (R15-BR7); no extra blocks beyond [[Compliance Rules Register#CR-06 No harsh methods|CR-06]], which already applies everywhere.

## 4. States and transitions

_The statuses this function owns and what moves a record between them. Write "Not applicable" if none._

Proposed (see the banner in §3).
- **Guard decision** (on `ContactAttempt`, `E11`): `ALLOW` or `BLOCK` at send time; a late offline action becomes `FLAGGED_VIOLATION` on sync, which opens an `Escalation` (`E20`, cause `LATE_VIOLATION`).
- **Recording** (`E27`): `KEPT → PURGED` when `retain_until` passes (tombstone); `KEPT → HELD` when `legal_hold` is set, back to `KEPT` when it is cleared.
- **Audit payload** (`E22`): `STORED → TOMBSTONED` (payload replaced, hash kept).

## 5. Edge cases and failures

_What can go wrong, and what the system does in each case._

1. **Ordinary Android apps unable to record recovery calls (`CR-02`):** Android 10 blocked microphone call-audio capture and Google Play banned Accessibility-API call recording in May 2022 [[Research Report#^src-80|80]], leaving personal-dialer workflows with zero call recordings unless calls route through a `TelephonyProvider` bridge (`F21`, pending `S2`) ([[04 Stress Test]] #1).
2. **Offline Compliance Guard bypass via user-editable phone clocks:** An offline agent can turn the device clock back to bypass local `08:00–19:00` checks unless rules replicate on pull, actions stamp GPS fix time + monotonic uptime, and `/sync/push` re-checks and flags `FLAGGED_VIOLATION` ([[04 Stress Test]] #3).
3. **Retention purges breaking the tamper-evident hash chain:** Deleting call recordings or borrower rows under `CR-02` / `CR-21` breaks consecutive hash verification unless purges replace payload contents with cryptographic tombstones preserving `payload_hash` ([[04 Stress Test]] #17).
4. **Demo clock tampering polluting hash-chained audit logs:** Shifting a global demo clock writes fake timestamps into `AuditEvent` rows; live contact-window blocks must be demoed by editing the rule live (`O17`), and PTP ageing must log `simulated_now` alongside real time (`O44`) ([[04 Stress Test]] #10).
5. **Per-account caps harassing multi-loan borrowers:** Counting frequency caps per loan rather than per borrower multiplies contacts on multi-loan borrowers (`6.6%` PAR 31–180 for MFI borrowers with `>3` lenders [[Sources#^src-165|165]]) ([[04 Stress Test]] #18).
6. **Over-strict IIBF filtering and unexplained 24 h visit blocks:** Ignoring the 1-year grace period removes existing NBFC agents, while hiding `"visitable from"` blocks same-day work without explanation ([[04 Stress Test]] #19).
7. **Concurrent single-writer hash chain bottleneck at scale:** Hashing sequential `prev_hash` links in one global table bottlenecks at 10k+ concurrent writes unless scoped or batched cleanly ([[04 Stress Test]] Scale test).

## 6. Compliance rules that apply

_Link each rule in the [[Compliance Rules Register]] and say how this function obeys it._

- [[Compliance Rules Register#CR-01 Contact window|CR-01]]: Compliance Guard blocks outbound calls, nudges, and visits outside active portfolio hours online and flags sync-time violations offline [[Research Report#^src-1|1]][[04 Stress Test]].
- [[Compliance Rules Register#CR-02 Call recording and retention|CR-02]]: Routes recovery calls through `TelephonyProvider` (`F21`) with consent notification, call-count logging, retention tracking, and `legal_hold` suspension [[Research Report#^src-1|1]][[04 Stress Test]].
- [[Compliance Rules Register#CR-03 Pre-visit notice|CR-03]]: Enforces prior agency notice dispatch at allocation and blocks first-visit check-in before `"visitable from"` [[Research Report#^src-1|1]][[04 Stress Test]].
- [[Compliance Rules Register#CR-04 Certified agents only|CR-04]]: Blocks uncertified agent assignments while tracking legacy NBFC grace expiry dates [[Research Report#^src-1|1]][[04 Stress Test]].
- [[Compliance Rules Register#CR-06 No harsh methods|CR-06]]: Enforces template-only messages, identifiable bridge caller IDs, and per-borrower cross-loan frequency caps [[Research Report#^src-1|1]][[04 Stress Test]].
- [[Compliance Rules Register#CR-07 Grievance mechanism|CR-07]]: Enforces mandatory GRO footers on outbound templates and pauses nudges while disputes stay `OPEN` [[Research Report#^src-1|1]][[Assumptions#AS5 Promise-to-pay routing|AS5]].
- [[Compliance Rules Register#CR-10 Masking, logs and breach reporting|CR-10]]: Preserves hash-chained processing/audit logs beyond the minimum statutory period and audits PII unmasking [[Research Report#^src-9|9]][[Sources#^src-173|173]].
- [[Compliance Rules Register#CR-13 Published recovery agency list|CR-13]]: Requires maintaining agency master metadata and timely updates for the lender's public agency list [[Sources#^src-172|172]][[Feature Catalogue]].
- [[Compliance Rules Register#CR-14 Microfinance designated-place collection|CR-14]]: Enforces MFI designated-place rules and consecutive-miss checks before home/work visits [[Sources#^src-172|172]][[Feature Catalogue]].
- [[Compliance Rules Register#CR-17 Agent ID, authorisation and customer confidentiality|CR-17]]: Audits agent authorisation/ID prerequisites and prohibits third-party contact flows [[Research Report#^src-17|17]].
- [[Compliance Rules Register#CR-18 State coercive-recovery overlays|CR-18]]: Evaluates borrower-state overlays (such as Tamil Nadu strict anti-coercion tagging) inside the Guard rule table [[Sources#^src-176|176]].
- [[Compliance Rules Register#CR-19 Statutory cash-receipt limit|CR-19]]: Logs and hard-enforces the statutory cash-receipt ceiling across app and API [[Sources#^src-175|175]][[04 Stress Test]].
- [[Compliance Rules Register#CR-21 DPDP purpose notice, erasure and 90-day rights SLA|CR-21]]: Retains tombstones when statutory/DPDP erasure purges payloads so hash verification stays intact and tracks rights SLAs [[Sources#^src-173|173]][[04 Stress Test]].
- [[Compliance Rules Register#CR-22 TRAI 1600-series BFSI calling and UCC enforcement|CR-22]]: Logs production `1600`-series CLI/provider identity on bridged calls alongside RBI contact-window checks [[Research Report#^src-11|11]][[Sources#^src-174|174]].
- [[Compliance Rules Register#CR-24 RBI outsourcing due-diligence and exit portability|CR-24]]: Exports tamper-evident evidence packs and audit logs (`PDF`/`JSON`/`CSV`) supporting RBI inspection rights and vendor exit portability [[Sources#^src-168|168]].

## 7. How competitors do it

_Link notes in `03-competitors`. See [[Competitor Matrix]]._

- [[Manual Spreadsheets and WhatsApp]]: **no** — Cannot prove 08:00–19:00 contact window ([[Compliance Rules Register#CR-01 Contact window|CR-01]]), 6-month call recordings ([[Compliance Rules Register#CR-02 Call recording and retention|CR-02]]), or 24 h visit notice ([[Compliance Rules Register#CR-03 Pre-visit notice|CR-03]]).
- [[Credgenics]]: **partly** — Logs visits, communications, and user policies (vendor claim) [[Sources#^src-104|104]]; automated 24 h pre-visit lock ([[Compliance Rules Register#CR-03 Pre-visit notice|CR-03]]) and hash-chained evidence packs are `unknown`.
- [[Mobicule mCollect]]: **yes** — Markets audit trails, cash limits, and RBI/TRAI/DPDP alignment (vendor claim) [[Sources#^src-120|120]][[Sources#^src-122|122]]; 24 h pre-visit lock ([[Compliance Rules Register#CR-03 Pre-visit notice|CR-03]]) is `unknown`.
- [[Bank In-House Apps]]: **partly** — Captures geo-tags, OTPs, and visit reports [[Research Report#^src-26|26]][[Sources#^src-126|126]]; automated Jan 2027 RBI window blocks ([[Compliance Rules Register#CR-01 Contact window|CR-01]]), 24 h notices ([[Compliance Rules Register#CR-03 Pre-visit notice|CR-03]]), and evidence packs are `no` / `unknown`.
- [[DPDzero]]: **yes** — Pre-send enforcement of calling hours, global frequency caps, DNC, TRAI 160-series, and immutable call/transcript logs (vendor claim) [[Sources#^src-108|108]]; 24 h pre-visit notice lock is `unknown`.
- [[Vymo CollectIQ]]: **partly** — Auto-logs activities and tracks live compliance (vendor claim) [[Sources#^src-117|117]]; RBI 2026 rules (08:00–19:00 block, 24 h notice, 6-month call recording) are `unknown`.
- [[Spocto X]]: **yes** — `Vigil` + `YuCI` transcribe calls, flag compliance breaches in real time, and retain audit logs (vendor claim) [[Sources#^src-113|113]][[Sources#^src-114|114]]; 24 h pre-visit lock ([[Compliance Rules Register#CR-03 Pre-visit notice|CR-03]]) is `unknown`.
- [[Channel Vendors]]: **partly** — `Exotel` offers calling-hour, DND, and consent checks + call recording (vendor claim) [[Sources#^src-132|132]]; lacks 24 h visit notice ([[Compliance Rules Register#CR-03 Pre-visit notice|CR-03]]), IIBF gating ([[Compliance Rules Register#CR-04 Certified agents only|CR-04]]), and field evidence packs.
- [[Enterprise Collections Suites]]: **yes** — Enterprise credit-policy rule engines, RBI compliance guardrails, and audit trails (vendor claim) [[Sources#^src-135|135]][[Sources#^src-138|138]]; Jan 2027 24 h pre-visit lock is `unknown`.

See [[Competitor Matrix]].

## 8. Options and chosen approach

_What we considered, what we chose, and why._

**Current plan (draft, from [[Research Report#7a. Requirements coverage (Prescribed mode)|Research Report §7a]]):**

Append-only, hash-chained audit log (tamper-evident; retention purges leave a tombstone with its hash, so the chain survives). **Compliance Guard (D1)**:
• blocks out-of-window contact;
• enforces 24 h notice before the first visit and shows a "visitable from" time;
• allocates only IIBF-certified agents, honouring the 1-year grace for existing agents;
• adds the grievance footer [[Research Report#^src-1|1]].
**Enforced online, verified on sync:** the rule table ships to the phone and is checked locally, actions carry the GPS fix time (harder to fake than the phone clock), and the server re-checks everything on sync and flags late violations.
**Calls (para 100P):** agents call through an in-app `TelephonyProvider`. The number is never shown to the agent. In the demo, a mock bridge stores a consented recording with a 6-month retention timer. In production the slot takes the lender's 1600-series click-to-call provider [[Research Report#^src-11|11]]. Ordinary Android apps cannot record calls themselves [[Research Report#^src-80|80]]. In-person visits can be recorded with consent through the app microphone

**In the demo:** Real

**Differentiators involved:** [[Differentiator Register#D1 Compliance Guard|D1]]

**Options considered:**

1. **Pre-action Compliance Guard (`D1`) with data-driven rules (`E21`), device rule replication + GPS-time verification, `TelephonyProvider` bridge (`F21`), and tombstone-safe hash-chained `AuditEvent` log (`E22`):**
   - *Pros:* Prevents breaches before dispatch (not merely post-hoc alerts), proves "rules are data" live (`K7`), survives offline operation cleanly (`K2`), handles `CR-02` Android recording blocks honestly (`K1`), and exports verifiable 1-click evidence packs (`O8`) [[Research Report#7a. Requirements coverage (Prescribed mode)|Research Report §7a]][[04 Stress Test]].
   - *Cons:* Adds device rule sync + re-check logic, `TelephonyProvider` bridge abstraction (pending `S2`), and tombstone purge care (`K17`).
2. **Post-hoc audit log & compliance dashboard only (no pre-action blocking):**
   - *Pros:* Simpler CRUD implementation without blocking workflows or replicating rules to mobile.
   - *Cons:* Only detects RBI breaches after harassment occurs (same weakness as spreadsheets and post-hoc monitors [[P3 Level-1 Manager]]), forfeiting our #1 headline differentiator (`D1`, `4.67/5`) [[Research Report#6c. Weighted scoring (top 6)|Research Report §6c]].
3. **Hard-coded compliance constants + plain mutable SQL activity table:**
   - *Pros:* Fastest initial coding.
   - *Cons:* Cannot adapt to portfolio-specific rules (such as MFI `09:00–18:00` [[Research Report#^src-17|17]] or state overlays [[Sources#^src-176|176]]) without deploys, and mutable logs fail tamper-evidence scrutiny [[R15 Audit and Compliance]].

Sources: [[Research Report#6c. Weighted scoring (top 6)|Research Report §6c]], [[Research Report#7a. Requirements coverage (Prescribed mode)|§7a]], [[04 Stress Test]] #1/#3/#10/#17–#19, [[Differentiator Register#D1 Compliance Guard|D1]], [[Research Report#^src-1|1]][[Research Report#^src-17|17]][[Research Report#^src-80|80]].

**Decision:** not yet recorded in [[Decision Log]].

## 9. Dependencies

_What this needs from other requirements, and what needs this._

- Related requirements: [[R06 Visit and Location Tracking|R6]] · [[R08 Digital Nudges|R8]] · [[R16 Security and Privacy|R16]]
- Draft features that carry it:
  - F15 Compliance Guard + evidence pack (D1) ([[01 Product Brief#Features|Product Brief › Features]])
  - F16 Hash-chained audit log ([[01 Product Brief#Features|Product Brief › Features]])
  - F21 Telephony bridge ([[01 Product Brief#Features|Product Brief › Features]])

## 10. Acceptance criteria

_What a judge can see that proves it works. Each line must be testable._

> **Derived by AI on 2026-12-05 from the decided rules; accepted when the note was locked on 2026-12-05.** (Input to [[PRD]] and [[Traceability Matrix]].) Each line checks the proposed rules in §3 and changes when they change. The ID (`R15-AC1` …) is proposed as the test ID in [[Test Plan]] and [[Traceability Matrix]]. **Live**: shown in the demo; **Test**: automated test; **Slide**: shown as evidence, not run. These replace the draft lines copied from [[01 Product Brief]].

1. **R15-AC1** (Live) Each hard block in R15-BR5 is refused online with the rule ID shown; in the demo, editing the window end time blocks the next nudge (R15-BR5).
2. **R15-AC2** (Live) The same blocked action done offline is accepted on sync as `FLAGGED_VIOLATION` and escalated to the L2 manager (R15-BR5).
3. **R15-AC3** (Test) Every action listed in R15-BR1 writes exactly one audit event with the fields in R15-BR2, and no payload contains raw personal data (R15-BR1, R15-BR2).
4. **R15-AC4** (Live) Editing one audit row in the database makes "Verify chain" fail at that row's `seq`; a retention purge leaves the chain valid (R15-BR3, R15-BR4).
5. **R15-AC5** (Test) The application's database user cannot update or delete audit rows (R15-BR4).
6. **R15-AC6** (Live) The evidence pack for a case, as PDF and JSON, holds every item in R15-BR8 and its chain check passes; an agent cannot export one; each export is itself an audit event (R15-BR8, R15-BR9).
7. **R15-AC7** (Test) For a microfinance case, a home visit is refused until 2 missed meetings are recorded; each warning in R15-BR7 is shown and logged without blocking (R15-BR6, R15-BR7).
8. **R15-AC8** (Test) Every bridged call goes through the bridge with the recording notice and stores `retain_until`; the agent never sees the number. In the demo the bridge is the mock in [[Integration - Telephony]] (`S2` closed 2026-12-06) (R15-BR5).

## 11. Open questions

_Anything unanswered. Tick when answered and move the answer into the section above._

- [x] Which actions are logged, and what does each log entry contain?
  - **Decided 2026-12-05:** accepted as proposed. R15-BR1 to R15-BR4.
- [x] Which rules are hard blocks and which are warnings?
  - **Decided 2026-12-05:** accepted as proposed. R15-BR5 to R15-BR7.
- [x] What goes into an evidence pack, and who may export it?
  - **Decided 2026-12-05:** accepted as proposed. R15-BR8, R15-BR9.
- [x] Which candidate research additions (CR-13 7-day agency list export, CR-14 MFI designated-place miss tracking, CR-18 state coercive overlays) belong in R15 v1 vs later rollout?
  - **Decided 2026-12-05:** accepted as proposed. R15-BR10 (answers `OQ-16` for [[R04 Allocation|R4]] too).

Vault-wide questions live in [[Open Questions]].

## Sources

- [[Research Report#7a. Requirements coverage (Prescribed mode)|Research Report §7a]]
- [[Brief#Scope (confirmed by owner, 2026-11-09)|Brief › Scope]]
