---
type: technical-doc
doc: 8
status: locked
owner: AI
updated: 2026-12-16
tags: [technical]
---

# Business Rules Catalogue

> **Status: locked (written by AI on 2026-12-06 from the locked requirement notes and the locked [[Compliance Rules Register]]; §7 settled 2026-12-07). Locked by the owner on 2026-12-07 ([[Decision Log]]).** Any remaining **proposed** marker was accepted at lock (lock grilling Q56). Rules: [[Conventions]]. Each rule lives in its requirement note's §3 (or §5 for R21–R24). This note turns those rules into the exact steps and values code needs, with the rule ID beside each one. **If a value here differs from its rule, the rule wins; fix this note.** Interpretations no note decides are marked **proposed** and listed in §7.

**What it settles:** Scoring formula, allocation steps, caps and thresholds, with exact values.

**Written from:** Requirement notes, section 3 · [[Compliance Rules Register]]

**Related:** [[Data Model and Data Dictionary]] (field names below) · [[State Machines]] · [[Permissions Matrix]] · [[Event Catalogue]] (timed jobs)

## 1. How to cite

Cite the rule ID (`R04-BR4`, `CR-06`) in code comments, tests and commits, never this note's section. The index says where each family of rules is used here.

| Rule IDs | Topic | Used in |
|---|---|---|
| [[R01 Case Intake\|R01-BR1 – BR9]] | Intake keys, columns, DPD, re-import, cure, limits, synthetic flag | §5, §6 |
| [[R02 Risk Scoring and Ranked Queue\|R02-BR1 – BR8]] | Score meaning, scorecard, exclusions, bands, reasons, recalculation, queue order, model switch | §2 |
| [[R03 Channel Decision\|R03-BR1 – BR5]] | Tracks, split, moves, override | §3.1 |
| [[R04 Allocation\|R04-BR1 – BR14]] | Allocation filters, ranking, capacity, performance, confirm, notice, reassignment | §3.2 – §3.4 |
| [[R05 Agent Mobile App\|R05-BR1 – BR8]] | Worklist order, outcome codes, allowed actions | §3.5, [[Permissions Matrix]] |
| [[R06 Visit and Location Tracking\|R06-BR1 – BR9]] | GPS capture, accuracy bands, flags | §4, §6 |
| [[R07 Offline Capability\|R07-BR1 – BR10]] | Offline scope, outbox, conflict policy | [[Offline Sync Spec]] |
| [[R08 Digital Nudges\|R08-BR1 – BR8]] | Channel order, cadence, templates, stop conditions | §4.2 |
| [[R09 Payment Collection and Receipt\|R09-BR1 – BR6]] | Payment modes, links, cash, receipts | §4, §6 |
| [[R10 Payment Confirmation\|R10-BR1 – BR7]] | What sets `PAID`, webhook, poller, deposits | [[State Machines#2. Payment]] |
| [[R11 Promise-to-Pay and Escalation\|R11-BR1 – BR8]] | Promises, breach job, escalation, disputes | §5.3 – §5.5 |
| [[R12 Dashboards\|R12-BR1 – BR4]] | Metric formulas, refresh | §6 |
| [[R13 Agent Leaderboard\|R13-BR1 – BR6]] | Fair score | §5.6 |
| [[R14 Learning Loop\|R14-BR1 – BR6]] | Labels, proposals, hold-out, approval | §6 |
| [[R15 Audit and Compliance\|R15-BR1 – BR10]] | Logged actions, hard blocks, warnings, evidence pack | §4 |
| [[R16 Security and Privacy\|R16-BR1 – BR6]] | Masking, retention, encryption | [[Permissions Matrix]], [[Data Model and Data Dictionary#5. Retention]] |
| [[R17 Role Permissions\|R17-BR1 – BR6]] | Roles, scope, sessions | [[Permissions Matrix]] |
| [[R18 Default Classification\|R18-BR1 – BR5]] | Asset tag, DPD count, default rule | §5.1, §5.2 |
| [[R19 Sentiment View\|R19-BR1 – BR6]] | Sentiment signals and roll-up | §6 |
| [[R20 Borrower Note Capture\|R20-BR1 – BR8]] | Notes, consent, transcripts | §6 |
| [[R21 Shared Case Record\|R21-BR1 – BR11]] | Case statuses and concurrency | [[State Machines#1. Case]] |
| [[R22 Mobile-First Auditable Scalable\|R22-BR1 – BR3]] | Scale targets, hierarchy | [[Non-Functional Requirements]] |
| [[R23 Prototype and Pilot-to-Scale\|R23-BR1 – BR3]] | Demo path, pilot | [[Seed Data Spec]] |
| [[R24 AI-Driven Approach\|R24-BR1 – BR3]] | AI uses and fallbacks | §2.6 |
| `CR-01` – `CR-24` | Outside rules | §4 |

## 2. Risk scoring

### 2.1 Meaning and inputs

The score is the case's **risk of not paying without effort**: higher means work it sooner (R02-BR1).

| Input | Read from | Rule |
|---|---|---|
| `dpd` | `E8.dpd` | R02-BR2 |
| Bounces, last 6 months | `E7.bounce_count`, defined as the last 6 months ([[R01 Case Intake|R1]]-BR3) | R02-BR2 |
| Missed EMIs | `E7.missed_emis` | R02-BR2 |
| Broken promises, last 90 days | `E14` rows with `state = BROKEN` and `judged_at` in the last 90 days | R02-BR2 |
| Kept promises, last 90 days | `E14` rows with `state = KEPT` and `judged_at` in the last 90 days | R02-BR2 |
| Answered contact, last 14 days | An `E33` outcome with `who_reached` `BORROWER` or `GUARANTOR` in the last 14 days; a nudge reply does not count (§7 Q2) | R02-BR2 |

**Never inputs:** pin code, city, state, name, gender, language, or any other location or identity field (R02-BR3). Sentiment is not an input either ([[R19 Sentiment View|R19]]-BR4), and neither is `default_flag` ([[R18 Default Classification|R18]]-BR5).

### 2.2 v1 scorecard

Weights are stored as data in the active `E25` version of kind `SCORECARD`, not in code (R02-BR2). The seed version holds these values:

```text
dpd_points     = 10 if 1 ≤ dpd ≤ 30
                 20 if 31 ≤ dpd ≤ 60
                 30 if 61 ≤ dpd ≤ 90
                 40 if dpd > 90
                  0 if dpd = 0
bounce_points  = min(5 × bounces_6m, 15)
missed_points  = min(5 × missed_emis, 15)
ptp_points     = max(min(10 × broken_90d, 20) − 10 × kept_90d, 0)   # per kept promise, floored at 0 (§7 Q3)
silence_points = 10 if no answered contact in 14 days else 0

score = dpd_points + bounce_points + missed_points + ptp_points + silence_points   # 0–100
```

### 2.3 Bands

Integer 0–100 (R02-BR4):

| Band | Score |
|---|---|
| `HIGH` | ≥ 70 |
| `MEDIUM` | 40–69 |
| `LOW` | < 40 |

### 2.4 Reasons

Each score stores its top 3 contributing inputs, and at least 1, as `{code, params}`. They are rendered from fixed templates in the reader's language (English, Hindi, Marathi), each with its number. A reason never mentions place (R02-BR5).

| Code | Points from | Template (English, from the R02-BR5 examples) |
|---|---|---|
| `DPD` | `dpd_points` | "{dpd} days overdue" |
| `BOUNCES` | `bounce_points` | "{n} EMIs bounced in the last 6 months" |
| `MISSED` | `missed_points` | "{n} EMIs missed" |
| `BROKEN_PTP` | `ptp_points` | "Promise of ₹{amount} due {date} was broken" (the latest broken promise) |
| `NO_ANSWER` | `silence_points` | "No answer for 14 days" |

**Choosing them (§7 Q4):** order the inputs by points, highest first, and keep the first three with points above 0. On equal points, keep the table order above. Hindi and Marathi texts wait on the native-speaker check (`OQ-12`).

**Worked example:** DPD 67, 3 bounces, 2 missed EMIs, 1 broken promise, no answer for 14 days.
- Points: DPD 30, bounces 15, missed 10, promise 10, silence 10.
- Score: 75, band `HIGH`.
- Reasons: "67 days overdue", "3 EMIs bounced in the last 6 months", then one 10-point input. On equal points the table order picks "2 EMIs missed".

### 2.5 When the score is recalculated, and the queue

**A new `E9` row is written** when (R02-BR6):
- intake creates or updates the case;
- a payment is confirmed;
- a promise is created, kept or broken;
- a contact attempt gets an outcome;
- a visit is logged;
- the nightly DPD-ageing job runs.

The case points to the newest row; history is kept.

**Queue order** (R02-BR7): score descending, then `dpd` descending, then `overdue_amount` descending. `PAID` and `CLOSED` cases leave the queue.

### 2.6 Model switch

A `V2_MODEL` version scores cases only once it is `ACTIVE`, which needs `APPROVED` first ([[R14 Learning Loop|R14]]-BR5) and `OQ-01` cleared (R02-BR8). If the AI worker fails or is down, the v1 scorecard scores the case inside the API and the score shows "scored by rules" ([[R24 AI-Driven Approach|R24]]-BR1, BR2).

## 3. Channel and allocation

### 3.1 Track decision

Runs on every new score (R03-BR3).

1. **Leave both tracks:** if `status ∈ {PAID, CLOSED}`, the case is on no track (R03-BR5).
2. **Pinned:** if `track_pinned_until > now`, keep the track. Automatic moves are suspended (R03-BR4).
3. **Field condition:** `go_field = (score ≥ track_threshold) OR default_flag`, where `track_threshold` is the portfolio's active `E21 TRACK_THRESHOLD` (default 70) (R03-BR2). NPA reaches `FIELD` through the default rule's `dpd_gt 90`; there is no separate NPA condition ([[Decision Log]] 2026-12-06).
4. **From `UNROUTED`:** go to `FIELD` if `go_field`, else `DIGITAL`.
5. **From `DIGITAL`:** go to `FIELD` if any of these holds (R03-BR3):
   - `go_field`;
   - 14 days on `DIGITAL` (`now − track_since ≥ 14 days`) with no confirmed payment and no open promise in that time;
   - a second broken promise (R11-BR5);
   - the borrower has opted out of every channel enabled for the lender ([[R08 Digital Nudges|R8]]-BR6).
6. **From `FIELD`:** never moves back automatically (R03-BR3).

**Override:** an L2 (own branch) or L1 sets the track with a reason code. It pins the track for **30 days** or until a manager clears it. The write carries `version` (stale → `409`) and is audited (R03-BR4).

### 3.2 Allocation run

"Run allocation" proposes; nothing is active until an L2 or L1 confirms (R04-BR8). Method `GREEDY` (R04-BR7).

**Step 1. Cases.** Take the cases in the run's scope with `track = FIELD`, an open status and no `ACTIVE` allocation (R04-BR1), in queue order (§2.5). The riskiest go first (R04-BR4).
- A case with `branch_id` null goes to the "Unmapped pin code" list instead (R04-BR2).

**Step 2. Candidate agents.** `ACTIVE` agents of the case's branch (R04-BR2).

**Step 3. Hard filters.** All must pass (R04-BR3). They are applied in this order, so "the filter that emptied the pool" is well defined:

| # | Filter | Test | Rule |
|---|---|---|---|
| F1 | Branch | `agent.org_unit_id = case.branch_id` | R04-BR2 |
| F2 | Bucket skill | `case.asset_tag ∈ agent.skills` | R04-BR3, [[Assumptions#AS1 Allocation basis\|AS1]] |
| F3 | Certificate | `iibf_valid_until ≥ today` **or** (`engaged_before_effective_date` **and** `today < 2028-01-01`) | [[Compliance Rules Register#CR-04 Certified agents only\|CR-04]] |
| F4 | Capacity | `open_field_cases + proposed_in_this_run < capacity` | R04-BR5 |
| F5 | Microfinance | **Not an allocation filter.** The R15-BR6 gate blocks the home or workplace visit instead (R06-BR7), so the agent can record the meetings that open it (§7 Q5) | R04-BR3, [[R15 Audit and Compliance\|R15]]-BR6 |

**Step 4. Rank.** For each eligible agent (R04-BR4):

```text
distance_km = ST_Distance(agent.home_pincode.centroid, case.pincode.centroid) / 1000   # straight line
proximity   = 1 − min(distance_km, 20) / 20          # 0 if either centroid is missing (proposed)
performance = §3.3                                    # 0–1
spare       = 1 − open_field_cases / capacity
rank        = 0.5 × proximity + 0.3 × performance + 0.2 × spare
```

The last GPS fix is never used for distance (R04-BR4).

**Step 5. Assign.** The case goes to the agent with the highest `rank`. **Tie-break (§7 Q6):** fewer open field cases, then the lower user ID, so a run on fixed fixtures always gives the same answer (R04-AC2). The agent's `proposed_in_this_run` goes up by one.

**Step 6. Infeasible.** If no agent passes, the case stays unassigned in "Needs attention", with the first filter at which the pool became empty. A manual reassign to an ineligible agent returns `422` naming the failed filter (R04-BR10).

**Step 7. Confirm.** On confirm (bulk allowed) each allocation becomes `ACTIVE` and the borrower is sent `AGENT_ASSIGNED` by SMS or email (R04-BR9):
- `visitable_from = notice_sent_at + 24 h`.
- With no phone or email, a letter is posted: the L2 enters the posting date, and `visitable_from = posted_on + 3 days`.

### 3.3 Performance (for allocation)

`performance = (cases paid + promises kept) ÷ cases allocated`, counted over the agent's last 60 days. An agent with fewer than 10 cases allocated in that time gets 0.5 (R04-BR6).

- **Cap (§7 Q6):** cap at 1, because one case can have several kept promises (§7 Q6).
- **Not the fair score:** allocation does not use the leaderboard's fair score in v1 ([[Decision Log]] 2026-12-06).

### 3.4 Reassignment and load balancing

**Load balancing** comes from two places: the capacity hard filter (F4), and the 20 % spare-capacity weight in the rank (R04-BR4, BR5). Capacity defaults to 25 and is edited per agent by the L2.

**Reassignment triggers** (R04-BR11):

| Trigger | Effect |
|---|---|
| (a) L2 or L1 moves cases | Reason required |
| (b) Agent deactivated, or their certificate or grace period ends | Their cases return to unassigned and are re-allocated |
| (c) Capacity lowered below the current load | The newest cases are proposed for re-allocation |
| (d) No field activity on an allocated case for 7 days | Suggested to the L2; not moved |

**New owner:** a fresh `AGENT_ASSIGNED` notice, and `visitable_from` is reset (R04-BR12).

**Losing agent:** the case leaves their worklist on the next sync. Offline actions on it get `REJECTED_REASSIGNED`, and their copy turns read-only with the banner "Reassigned by your manager on <date>". Notes and visits captured before the reassignment stay and are shown to the new owner. The losing agent is not told who the new owner is (R04-BR13).

**Concurrency:** every allocation change checks the case `version`; a stale write gets `409` (R04-BR14).

### 3.5 Agent worklist order

Queue order (§2.5), with these exceptions (R05-BR3):
- **Top:** promises due today, and promises broken since the last sync.
- **Bottom:** cases not yet visitable, with the chip shown.

"Nearest first" is a toggle, not the default.

## 4. Contact limits

### 4.1 Where each rule is enforced

**Enforcement points** ([[R15 Audit and Compliance|R15]]-BR5, BR7; [[Architecture#5. Cross-cutting concerns]]):

| Point | What happens |
|---|---|
| **Phone** | The agent app checks offline against the cached `E21` rows and refuses |
| **Guard** | The server's Compliance Guard checks before every outbound action: nudge, call, visit and allocation. It writes `ALLOW`/`BLOCK` with the rule IDs, and is audited |
| **Sync** | Re-check on push, using `gps_time`; a breach is applied as `FLAGGED_VIOLATION` with an escalation to L2 |
| **Send** | The nudge send loop re-checks the stop conditions at send time |
| **Design** | Met by how the system is built; no runtime check |

**Results:** **Block** = refused (online: `422` with the rule ID). **Warn** = allowed, shown and logged.

| Rule | Check | Where | Result | Values | Carried by |
|---|---|---|---|---|---|
| [[Compliance Rules Register#CR-01 Contact window\|CR-01]] Contact window | Contact (call, visit, nudge) only inside the window, by `gps_time` (else `device_time`) | Phone, Guard, Sync | Block. A scheduled nudge is `DEFERRED` to the next opening; a manual send is blocked. `PAYMENT_RECEIVED` is exempt (R08-BR3) | 08:00–19:00 India time; `MFI` 09:00–18:00 ([[Assumptions#AS9 Microfinance contact hours\|AS9]]) | R15-BR5, R06-BR6, R08-BR3 |
| [[Compliance Rules Register#CR-02 Call recording and retention\|CR-02]] Call recording | Calls only through the bridge, with the recording notice; the phone never holds the number | Guard, Design | Block (no dialer path) | Keep 6 months; `legal_hold` suspends | R15-BR5, R16-BR2 |
| [[Compliance Rules Register#CR-03 Pre-visit notice\|CR-03]] Pre-visit notice | A visit before the current allocation's `visitable_from` | Phone, Guard, Sync | Block | +24 h after the SMS or email; +3 days after posting | R04-BR9, R06-BR7 |
| [[Compliance Rules Register#CR-04 Certified agents only\|CR-04]] Certified agents | Filter F3 on allocation; cases return when a certificate ends | Guard (allocation) | Block; **Warn** when the grace period ends within 30 days | Grace deadline 2028-01-01 | R04-BR3, BR11, R15-BR7 |
| [[Compliance Rules Register#CR-05 Prompt receipt\|CR-05]] Receipt | PROVISIONAL receipt at once for cash; FINAL on confirmation | Design | — | — | R09-BR5 |
| [[Compliance Rules Register#CR-06 No harsh methods\|CR-06]] No harsh methods | Template-only messages; per-borrower caps across all loans and channels | Guard, Send | Block; **Warn** when the next contact would reach a cap | 3 a day, 10 a week (per portfolio); counting in §4.3 | R15-BR5, R08-BR2 |
| [[Compliance Rules Register#CR-07 Grievance mechanism\|CR-07]] Grievance | GRO footer on every template; no nudge while a dispute is open | Design (template check on save), Guard, Send | Block | — | R08-BR5, R08-BR6, R11-BR7 |
| [[Compliance Rules Register#CR-08 Repayment direct to the lender\|CR-08]] Repayment to lender | Links on the lender's own account; `PAID` only from webhook, poller or deposit confirmation | Design | — | — | R09-BR2, R10-BR1 |
| [[Compliance Rules Register#CR-09 Data stored in India\|CR-09]] Data in India | India-region host; AI in-house; no unmasked data offshore | Design | — | Central India | [[Architecture]] |
| [[Compliance Rules Register#CR-10 Masking, logs and breach reporting\|CR-10]] Masking and logs | Masking per role; logged unmask; encryption; retention | Design, API | — | Logs ≥ 1 year | [[Permissions Matrix]] |
| [[Compliance Rules Register#CR-11 SMS template registration\|CR-11]] SMS templates | Templates carry DLT fields; in the prototype, SMS only to the team allow-list | Guard | Block (off the allow-list) | Header `-S`/`-T` | R08-BR5, R08-BR8 |
| [[Compliance Rules Register#CR-12 WhatsApp debt-collection ban\|CR-12]] WhatsApp | Lender switch on, borrower opted in, `UTILITY` template | Guard | Block | Off by default; demo tenant on | R08-BR1, R15-BR5 |
| [[Compliance Rules Register#CR-13 Published recovery agency list\|CR-13]] Agency list | Reminder when an agency change is 7 days old | Daily job | Reminder | 7 calendar days | R15-BR10 |
| [[Compliance Rules Register#CR-14 Microfinance designated-place collection\|CR-14]] Microfinance place | Home or workplace visit only after the borrower's last 2 meetings were both missed | Phone, Guard, Sync | Block | 2 successive misses | R15-BR6, R06-BR7 |
| [[Compliance Rules Register#CR-15 Vernacular borrower communication\|CR-15]] Language | Template in the borrower's `preferred_language`, else the lender default | Send | — | `en`, `hi`, `mr` | R08-BR5 |
| [[Compliance Rules Register#CR-16 Penal charge transparency and no capitalisation\|CR-16]] Penal charges | Kept separate at intake; shown separately in `OVERDUE_NOTICE`, the case screen and receipts | Design | — | — | R01-BR3, R08-BR5, R09-BR4 |
| [[Compliance Rules Register#CR-17 Agent ID, authorisation and customer confidentiality\|CR-17]] Agent ID | ID card and authorisation letter on M14; `OTHER_PERSON` outcome discloses nothing | Design | — | — | R05-BR4, R05-BR7 |
| [[Compliance Rules Register#CR-18 State coercive-recovery overlays\|CR-18]] State overlays | Borrower `state` has an anti-coercion law (Tamil Nadu) | Phone, web | **Warn** (banner); nudges not blocked | — | R15-BR7, R08-BR7 |
| [[Compliance Rules Register#CR-19 Statutory cash-receipt limit\|CR-19]] Cash limit | Cash per payment, and per borrower per day across all agents | Phone (what it knows; with a network, `O107` too), Guard, Sync | Block; by sync, kept and `FLAGGED_VIOLATION` | Refused at ₹2,00,000 or more | R09-BR3 |
| [[Compliance Rules Register#CR-20 Digital-lending pre-contact agent disclosure and data minimisation\|CR-20]] Agent disclosure | Any first call or visit before `AGENT_ASSIGNED` was sent; the app asks only for camera, microphone and foreground GPS | Phone, Guard, Sync; Design | Block | — | R15-BR5, R08-BR7 |
| [[Compliance Rules Register#CR-21 DPDP purpose notice, erasure and 90-day rights SLA\|CR-21]] Erasure | Daily purge with tombstones; 48-hour pre-erasure notice not built | Daily job | — | — | R16-BR2, R15-BR4 |
| [[Compliance Rules Register#CR-22 TRAI 1600-series BFSI calling and UCC enforcement\|CR-22]] 1600-series | Mock bridge in the demo; the lender's `1600` provider in production | Design | — | — | [[Integration - Telephony]] |
| [[Compliance Rules Register#CR-23 Hackathon originality, IP and third-party attribution\|CR-23]] Honesty | Synthetic badge; no endpoint writes a rank | Design | — | — | R01-BR9, R13-BR5 |
| [[Compliance Rules Register#CR-24 RBI outsourcing due-diligence and exit portability\|CR-24]] Exit | `lender_id` isolation; evidence and exit exports | Design | — | PDF, JSON, CSV | R15-BR8, R16-BR6 |

### 4.2 Nudge cadence and stops

On the `DIGITAL` track (R08-BR4), one channel per step, in the order SMS → email; WhatsApp goes first only when the lender switch is on and the borrower opted in (R08-BR1):

| Day on `DIGITAL` | Template | Hold-out cases |
|---|---|---|
| 0 | `OVERDUE_NOTICE` | sent |
| 3, 7, 14 | `REMINDER` | **not sent** (R14-BR3) |
| Day before a promise is due | `PTP_DUE` | sent |
| 14, with no payment and no promise | Case moves to `FIELD` | moves too |

A step whose channel is off, fails or returns `503` goes to the next allowed channel. It is never sent on two (R08-BR1).

**Stop conditions**, checked at send time (R08-BR6):

| Condition | Effect |
|---|---|
| Case `PAID` or `CLOSED` | Everything stops; queued steps `CANCELLED`; only `PAYMENT_RECEIVED` goes |
| Open promise | Cadence paused until judged; only `PTP_DUE` goes |
| Provisional cash awaiting deposit | Cadence paused |
| Open dispute | Everything stops; only `PAYMENT_RECEIVED` goes |
| Opt-out on a channel | That channel stops; others continue; all enabled channels → `FIELD` |
| Case moved to `FIELD` | Cadence stops; `AGENT_ASSIGNED`, `PTP_DUE`, `PAYMENT_RECEIVED` still go |

**Demo sending:** real sends only to team phones and addresses; every other message is `SIMULATED` and shown in the demo inbox W18 (R08-BR8).

### 4.3 Counting for the caps

- **What is counted:** per borrower (`E8.borrower_id`), across all their loans and channels (R08-BR2, R15-BR5). A `BLOCKED` attempt does not count (R08-BR2).
- **Day:** the India calendar day. **Week:** the last 7 days, rolling (§7 Q7).
- **Which contacts count (§7 Q8):** every nudge `SENT`, `DELIVERED`, `READ` or `SIMULATED`, and every call `STARTED`. Required notices and receipts (`AGENT_ASSIGNED`, `PAYMENT_RECEIVED`) count, but are never blocked by a cap: blocking them would stop a lawful visit or a receipt.

## 5. Classification and escalation

### 5.1 DPD and asset tag

- **DPD:** `dpd = as_of_date − oldest_unpaid_due_date + 1` in whole days, India time. The due date is day 1 (R01-BR4, R18-BR2). The nightly ageing job runs after midnight for the day just ended.
- **Asset tag** (R01-BR4, R18-BR1):

| `dpd` | `asset_tag` |
|---|---|
| 0 | `STANDARD` |
| 1–30 | `SMA_0` |
| 31–60 | `SMA_1` |
| 61–90 | `SMA_2` |
| > 90 | `NPA` |

- **NPA upgrade:** an `NPA` case returns to `STANDARD` only when the entire arrears of interest and principal are paid. It is re-checked after each confirmed payment; a partial payment that lowers DPD does not lift `NPA` (R18-BR3).

### 5.2 Default rule

Per portfolio, versioned (`E24`). The flag is set if **any** enabled condition is true (R18-BR4):

| Parameter | Default | Allowed |
|---|---|---|
| `missed_emis_gte` | 3, on | 1–24 |
| `dpd_gt` | 90, on | 1–720 |
| `overdue_amount_gte` (₹) | off | ≥ 1 |

- **Missed EMI:** an instalment with any unpaid amount after its due date's day-end.
- **Saving:** out-of-bounds values return `422`. Before saving, the screen previews how many cases would set the flag, clear it, and move to `FIELD`; the L1 confirms. Then one job re-evaluates every open case in the portfolio. Each case stores the version that set or cleared its flag (R18-BR4).
- **Effects:** a "Default" badge, the `FIELD` track (§3.1), and a dashboard count. Not a score input. The flag clears by itself when no condition holds (R18-BR5).

### 5.3 Promises

| Rule | Value | ID |
|---|---|---|
| Amount | ₹1 to the overdue amount | R11-BR1 |
| Due date | today to today + 30 days | R11-BR1 |
| Open promises per case | 1; a new one cancels the old ("replaced") | R11-BR1 |
| Counted payments | `CONFIRMED`, between creation and the deadline | R11-BR2 |
| Deadline | 23:59 India time on the day after the due date | R11-BR2 |
| Provisional cash pending | Promise not judged until the deposit is decided | R11-BR2 |
| `KEPT` | Counted ≥ 99 % of the amount (at any time), or the case is `PAID` | R11-BR3 |
| `PARTIALLY_KEPT` | At the deadline: some paid, under 99 % | R11-BR3 |
| `BROKEN` | At the deadline: nothing paid | R11-BR3 |
| Breach job | Every hour; uses simulated time in demo mode | R11-BR4 |

### 5.4 Escalations

Each escalation carries its reason, next action, owner and due time (R11-BR6).

| Cause | Trigger | First owner | Rule |
|---|---|---|---|
| `TASK_OVERDUE` | The agent's follow-up task (call within 1 day after a broken promise) not done, or a promise broke and no agent can do the task | L2 of the branch | R11-BR5 |
| `PTP_BROKEN_REPEAT` | Second `BROKEN` promise on the case within 60 days | L2; next action "review the case" | R11-BR5 |
| `LATE_VIOLATION` | Offline action broke a hard block (`FLAGGED_VIOLATION`) | L2 | R15-BR5 |
| `FLAGGED_VISIT` | Visit from a mock location | L2 | R06-BR4 |
| `DEPOSIT_OVERDUE` | Cash not confirmed by 12:00 the next working day | L2 | R10-BR5 |
| `DEPOSIT_REJECTED` | L2 rejected a cash deposit | L1 | R10-BR5 |
| `CURE_HELD` (**proposed** name) | Import says cured, but provisional cash or an open dispute holds the case open | L2 | R01-BR6 |

- **Ageing:** not actioned within **3 days** → moves to the L1 manager (R11-BR6).
- **Partly kept:** a `PARTIALLY_KEPT` promise creates a follow-up task for the rest, with no escalation (R11-BR5).
- **Other flagged visits:** `FAR`, `CLOCK_MISMATCH` and `NO_FIX` go to the L2 review queue (W09), not to escalations (R06-BR9).

### 5.5 Disputes

| Type | Default owner (per-lender setting) | Rule |
|---|---|---|
| `PAID_CLAIM` | L2 of the branch | R11-BR8 |
| `AMOUNT_WRONG` | L2 of the branch | R11-BR8 |
| `NOT_MY_LOAN` | L1 of the region | R11-BR8 |
| `AGENT_CONDUCT` | L1 of the region | R11-BR8 |
| `OTHER` | L2 of the branch | R11-BR8 |

- **Resolution:** target 7 days; open longer moves up one level (R11-BR8).
- **While open:** nudges stop. Calls and visits stay allowed with a "Dispute open" banner, except `AGENT_CONDUCT`, where the case's agent may not contact the borrower (R11-BR7).

### 5.6 Fair score (leaderboard)

For agent `a` over the period, calendar month to date (R13-BR1 – BR3):

```text
counted cases = cases allocated to a in the period, allocated ≥ 7 days in the period OR paid
r(case)       = min(confirmed ₹ credited to a on the case ÷ overdue when allocated, 1)
w(bucket)     = SMA_0 1.0 · SMA_1 1.3 · SMA_2 1.6 · NPA 2.0     # bucket at allocation
fair_score    = max(0, 100 × Σ r × w ÷ |counted cases|
                       − 5 × FLAGGED_VIOLATION count
                       − 10 × AGENT_CONDUCT disputes resolved for the borrower)
```

- **Credit:** only `CONFIRMED` payments. A payment goes to the agent who held the `ACTIVE` allocation when it was started (link created or cash taken); a self-cure payment goes to nobody (R13-BR2).
- **Peers:** the same branch. Fewer than 5 counted cases → "not ranked". Ties share a rank (R13-BR3, BR5).
- **`STANDARD`:** weight 1.0 (§7 Q9).

## 6. Configurable values

### 6.1 Settings a user can change

Each change is a new version and an audit event ([[Data Model and Data Dictionary#1. Conventions]]). Ranges and owners were decided by the owner on 2026-12-07 (§7 Q10, Q11).

| Setting | Default | Range | Scope | Who may change it | Source |
|---|---|---|---|---|---|
| Contact window | 08:00–19:00; `MFI` 09:00–18:00 | Narrow only, inside 08:00–19:00 (CR-01 is the legal maximum) | Portfolio (`E21`) | L1 | CR-01, R15-BR5, AS9 |
| Contact caps | 3 a day, 10 a week | 1–3 a day, 1–10 a week; lower only | Portfolio (`E21`) | L1 | R15-BR5, CR-06 |
| Track threshold | 70 | Integer 0–100 | Portfolio (`E21`) | L1 | R03-BR2 |
| Default rule | §5.2 | §5.2 | Portfolio (`E24`) | L1 | R18-BR4 |
| Scorecard weights | §2.2 | Integers ≥ 0; a change still needs approval (R14-BR5) | Portfolio (`E25`) | Approved by L1 (hand draft: a different L1 or the Executive) | R02-BR2, R14-BR5 |
| Fair-score weights and penalties | §5.6 | Weights 0.0–5.0; penalties 0–100 | Lender (`E40`) | L1 | R13-BR1 |
| Agent capacity | 25 | ≥ 0 | Agent (`E5`) | L2 | R04-BR5 |
| Channel switches | SMS on, email on, WhatsApp off (demo tenant on) | on / off | Lender (`E40`) | Any L1 (lender-wide, audited; §7 Q11) | R08-BR1, CR-12 |
| Unit costs | none (metric shows "Set unit costs") | ≥ 0 | Lender (`E40`) | Any L1 (lender-wide, audited; §7 Q10) | R12-BR1 |
| Dispute owners | §5.5 | L2 or L1 per type | Lender (`E40`) | Any L1 (lender-wide, audited; §7 Q10) | R11-BR8, AS5 |
| Far-visit distance | 5 km | 1–50 km | Lender (`E40`) | Any L1 (lender-wide, audited; §7 Q10) | R06-BR5 |
| Cash limit | Refused at ₹2,00,000 or more | Whole rupees, from ₹1 to the statutory limit | Lender (`E40`) | L1 (W19) | CR-19 |
| Retention periods | R16-BR2 table | longer only | Lender (`E40`) | Any L1 (lender-wide, audited; §7 Q10) | R16-BR2 |
| Role ranks | `AGENT 1`, `L2 2`, `L1 3`, `EXEC 4` | Fixed in v1 (no edit screen) | Lender (`E40`) | Nobody in v1 | R17-BR1, AS2 |
| Message templates | per key × channel × language | must keep the GRO footer and typed variables | Lender (`E28`) | Any L1 (lender-wide, audited; §7 Q10) | R08-BR5 |
| Simulated time | none | demo mode only | Lender (`E1`) | L1 | R17-BR2, R23-AC3 |

**Demo unit costs** ([[Decision Log]] 2026-12-06): WhatsApp ₹0.115, SMS ₹0.25, email ₹0, call ₹1 a minute and visit ₹150. The call and visit costs are labelled "demo value, unsourced". Product defaults wait on `OQ-09`.

### 6.2 Fixed values

These are decisions in the locked notes, held as constants in one configuration module, not edited from a screen. Changing one goes through [[Conventions]] §4. Most are marked "a starting point, not sourced" in their notes and may change after field interviews (`OQ-06`, [[Assumptions#AS7 Field practice|AS7]]).

| Area | Value | Rule |
|---|---|---|
| Intake | 10 MB, 50,000 rows, UTF-8 | R01-BR8 |
| Score bands | High ≥ 70, Medium 40–69, Low < 40 | R02-BR4 |
| Self-cure, pin | 14 days on `DIGITAL`; override pinned 30 days | R03-BR3, BR4 |
| Allocation | Weights 0.5 / 0.3 / 0.2; distance cap 20 km; performance over 60 days, under 10 cases → 0.5; no-activity suggestion after 7 days | R04-BR4, BR6, BR11 |
| Pre-visit notice | +24 h digital; +3 days postal | R04-BR9, CR-03 |
| Certificate | Grace deadline 2028-01-01; warning 30 days before | CR-04, R15-BR7 |
| GPS | Fix wait 20 s; last known ≤ 10 min; bands ≤ 50 m / 51–200 m / > 200 m; clock mismatch > 5 min; double check-in 15 min | R06-BR1 – BR8 |
| Sync | 50 rows per push; backoff 5 s, 30 s, 2 min, then 5 min; cursor 30 days; pull every 60 s while open | R07-BR5, BR7, R21-BR8 |
| Links | QR link expires in 24 h; nudge link and manager link in 7 days; minimum 15 min; `accept_partial = false` | R09-BR2 |
| Confirmation | Poller every 5 min until a day past `expire_by`; webhook answered in 5 s; deposit by 12:00 the next working day (Monday to Saturday; no holiday list in v1, §7 Q12) | R10-BR2, BR4, BR5 |
| Rule effective dates | The Guard enforces every configured rule regardless of its effective date (CR-01 to CR-07 start 2027-01-01); the rule screen shows each date (§7 Q14) | [[Compliance Rules Register]] |
| Promises | §5.3 | R11-BR1 – BR4 |
| Escalation | Agent task 1 day; repeat window 60 days; ageing 3 days; disputes 7 days | R11-BR5, BR6, BR8 |
| Nudges | Cadence days 0, 3, 7, 14 | R08-BR4 |
| Dashboards | Live within 5 s; period metrics every 5 min | R12-BR3 |
| Live case updates | Web within 2 s of commit; webhook → `PAID` within 5 s | R21-BR7 |
| Leaderboard | Case counts after 7 days; at least 5 cases to rank | R13-BR1, BR3 |
| Learning | Label after 30 days; proposal at ≥ 200 new labels, weekly (Sunday night); hold-out 5 %; validation on the latest 20 %; fairness flag at 10 points per state; expiry 14 days | R14-BR1 – BR5 |
| Sentiment | Confidence < 0.6 → 0; 90-day window, 30-day half-life; bands ±0.33; `n` < 10 greyed; watch-list at +10 points over 30 days | R19-BR1 – BR4 |
| Notes | 2 min, under 2 MB; 3 transcription retries; corrections within 7 days | R20-BR3, BR6, BR7 |
| Sessions | Web access 15 min, refresh 12 h; agent refresh 30 days | R17-BR6 |
| Retention | R16-BR2 table | R16-BR2 |

## 7. Open questions

- [x] **Q1 Bounces in the last 6 months:** the import gives `bounce_count` with no dates. See [[Data Model and Data Dictionary#6. Open questions]] Q6.
  - **Decided 2026-12-07:** `bounce_count` is defined as bounces in the last 6 months in [[R01 Case Intake|R1]]-BR3.
- [x] **Q2 "Answered contact":** R02-BR2 does not define it. Proposed in §2.1: a call or visit outcome that reached the borrower or guarantor. A nudge reply could also count.
  - **Decided 2026-12-07:** a call or visit outcome that reached the borrower or guarantor; a nudge reply does not count.
- [x] **Q3 Kept promises in the scorecard:** "a kept promise in the same period takes off 10" can mean once, or per kept promise. §2.2 proposes per kept promise, floored at 0.
  - **Decided 2026-12-07:** 10 off per kept promise, floored at 0.
- [x] **Q4 Reason order on equal points:** proposed in §2.4. A case with `dpd = 0` scores 0 and has no reason, against R02-BR5's "at least 1"; such a case is normally closed by R01-BR6 first.
  - **Decided 2026-12-07:** §2.4 accepted; a `dpd = 0` case gets no reason.
- [x] **Q5 Microfinance gate in allocation:** R04-BR3 lists the CR-14 gate as an allocation filter, but the agent needs the case allocated to record the meetings (M11) that open the gate. Proposed: allocate as normal; the gate blocks the home or workplace **visit** (R06-BR7, R15-BR6). Owner to confirm in [[R04 Allocation]].
  - **Decided 2026-12-07:** the gate blocks the visit, not the allocation; recorded in [[R04 Allocation|R4]]-BR3.
- [x] **Q6 Performance cap and tie-break:** §3.3 caps performance at 1; §3.2 step 5 proposes a deterministic tie-break.
  - **Decided 2026-12-07:** cap at 1; tie-break as in §3.2 step 5.
- [x] **Q7 Cap week:** a rolling 7 days or a calendar week? Proposed: rolling.
  - **Decided 2026-12-07:** rolling 7 days.
- [x] **Q8 What counts toward the caps:** R15-BR5 and R08-BR2 do not say whether calls, required notices and receipts count, or whether a cap may block a required notice. Proposal in §4.3.
  - **Decided 2026-12-07:** §4.3 accepted: required notices and receipts count but are never blocked by a cap.
- [x] **Q9 Fair-score weight for `STANDARD`:** R13-BR1 gives weights for SMA-0 to NPA only. A case allocated at `STANDARD` is rare (DPD 0 is normally cured). Proposed: weight 1.0.
  - **Decided 2026-12-07:** 1.0.
- [x] **Q10 Ranges and owners:** most settings in §6.1 have no allowed range. Lender-wide settings have no named owner (also [[User Flows and Screen Inventory#6. Open questions]], W19). Owner to decide. Proposed: L1 for portfolio rules; never EXEC, which is read-only (R17-BR2).
  - **Decided 2026-12-07:** ranges as in §6.1; lender-wide settings belong to any L1 manager, audited; role ranks fixed in v1.
- [x] **Q11 Lender-wide switch edited by a regional L1:** channel switches are per lender (R08-BR1), but L1 is scoped to a region (R17-BR3). Which L1 may change a lender-wide value?
  - **Decided 2026-12-07:** any L1 manager; every change is an audit event ([[R15 Audit and Compliance|R15]]).
- [x] **Q12 Working day:** the deposit deadline (R10-BR5) needs a working-day calendar. No note defines one. Proposed: Monday to Saturday, with no holiday list in v1.
  - **Decided 2026-12-07:** Monday to Saturday, no holiday list in v1.
- [x] **Q13 Window exception:** CR-01 allows contact outside the window when the borrower asks. R15-BR5 says "unless a consented borrower request is logged", but no screen or field records that request, and R05-BR7's `CALLBACK` must be inside the window. Proposed: no exception path in v1.
  - **Decided 2026-12-07:** no exception path in v1; the window is always enforced. Recorded in [[R15 Audit and Compliance|R15]]-BR5.
- [x] **Q14 Effective dates:** CR-01 to CR-07 and others take effect on 2027-01-01, after the 21 Dec demo. Proposed: the Guard enforces the configured rules regardless of date, and the effective date is shown on the rule screen.
  - **Decided 2026-12-07:** the Guard enforces the configured rules regardless of date; the rule screen shows each effective date.

Vault-wide questions go in [[Open Questions]].
