---
type: quality-requirement
id: R21
priority: must
status: locked
owner: AI
updated: 2026-12-16
tags: [requirement]
---

# R21 Shared Case Record

> **Status: researching (drafted by AI, pending teammate review).** Pre-filled on 2026-11-13 from the frozen [[Research Report]]. The "current plan" below is a draft until this note is `locked`. How to fill it in: [[Conventions]].

## 1. What the problem statement says

> "single shared case record that both agents and managers can retrieve from separate sessions, with consistent status" (Streamlined Recovery)

Source: [[Brief#Scope (confirmed by owner, 2026-11-09)|Brief › Scope]], verbatim text in [[Original-Problem-Statement]].

**Our reading:** There is one record per case, and every session (an agent on a phone, a manager on the web, an executive dashboard) reads the same record and sees the same status. A case is never shown as paid or closed until the payment system confirms it [[Original-Problem-Statement]]. See [[G4 Collecting the Money#Case|case]]. **Why it matters:** the statement's core promise is "one case, one trail": the case "belongs to the portfolio, not to a device or an agent", so any channel can act on it [[Original-Problem-Statement]]. The root cause the research found is case data, field activity, contact and payments living in separate systems, so status is never trustworthy [[Research Report#1. Problem decoded|Research Report §1]]; stale payment and PTP status is a common agent complaint [[Research Report#Low-star review themes (field-agent apps)|Research Report §4 review themes]]. This is a quality the whole system must have, carried by [[R07 Offline Capability|R7]] and [[R10 Payment Confirmation|R10]] among others. **Not settled here:** the status list, update speed across sessions, and simultaneous edits (section 6).

## 2. What it means in practice

_Turn the wording into something measurable or checkable._

- **One canonical case record per loan account:** Every role — [[P1 Field Recovery Agent|P1]] (mobile `S14`–`S15`), [[P2 Level-2 Manager|P2]] (`S3`–`S6`), [[P3 Level-1 Manager|P3]], and [[P4 Executive|P4]] (`S2`) — reads and acts on the same `Case` (`E8`) tied 1:1 to an open `LoanAccount` (`E7`), eliminating diverging agency Excel sheets [[Manual Spreadsheets and WhatsApp]][[Sources#^src-139|139]][[Sources#^src-141|141]] and split `SWL`/`SMA`/`NPA` tabs (`Canara Loan Recovery` [[Research Report#^src-27|27]], [[Field App Review Themes]]).
- **Consistent server-enforced status across sessions:** Case status (`PAID` via [[R10 Payment Confirmation|R10]], `BROKEN` PTP via [[R11 Promise-to-Pay and Escalation|R11]], channel updates via [[R03 Channel Decision|R3]]) changes exclusively through server commands (`O4`, `O10`, `O30`, `O33` in [[04 API & Data Brief#Operations|04 API & Data Brief]]) and pushes live updates (`SSE` / sync pull), preventing stale dispositions and balances reported in `Collections PWR` (*"not moving into PTP after dispo. payment status not updating live"* [[Sources#^src-127|127]]), `IDFC SmartCollect` [[Research Report#^src-26|26]], and `CF Collections` [[Sources#^src-128|128]].
- **Conflict-safe concurrency and offline reassignment parity:** Concurrent manager web edits use optimistic `version` locking (`409` on conflict, `[[04 Stress Test]]` Edge cases); offline agent actions queue idempotently (`O30`, [[R07 Offline Capability|R7]]); and if a case is reassigned while an agent is offline, `/sync/push` returns `REJECTED_REASSIGNED`, flips the stale mobile copy read-only, and preserves captured notes for the new owner ([[04 Stress Test]] #14).
- **Measurable target latencies (draft):** Draft non-functional targets in [[03 Technical Brief#Non-functional requirements|03 Technical Brief]] set `webhook → PAID` visibility `< 5 s` and syncing `20` offline changes `< 5 s` on 4G (exact status list, sync SLA, and simultaneous-edit rules remain open in §6).

## 3. Which functions carry it

_The requirements and features that together deliver this quality._

- Related requirements: [[R05 Agent Mobile App|R5]] · [[R07 Offline Capability|R7]] · [[R10 Payment Confirmation|R10]]
- Draft features that carry it:
  - F5 Agent worklist and case timeline ([[01 Product Brief#Features|Product Brief › Features]])
  - F7 Offline outbox sync (D5) ([[01 Product Brief#Features|Product Brief › Features]])

## 4. How we prove it to judges

_What is shown live, what is shown on a slide._

> **Derived by AI on 2026-12-05 from the decided rules; accepted when the note was locked on 2026-12-05.** (Input to [[PRD]] and [[Traceability Matrix]].) Each line checks the proposed rules in §5 and changes when they change. The ID (`R21-AC1` …) is proposed as the test ID in [[Test Plan]] and [[Traceability Matrix]]. **Live**: shown in the demo; **Test**: automated test; **Slide**: shown as evidence, not run. These replace the draft lines copied from [[01 Product Brief]].

1. **R21-AC1** (Live) A payment confirmed while a manager has the case open changes its status on the web within 2 s of commit, without reload; webhook to `PAID` takes under 5 s end to end (R21-BR7).
2. **R21-AC2** (Live) The agent app shows the same status after its next pull: on open, on reconnect, after a push, every 60 s while online, and on pull-to-refresh (R21-BR8).
3. **R21-AC3** (Test) Each transition in R21-BR2 happens only by its listed cause and actor; no endpoint sets status directly (R21-BR1, R21-BR2).
4. **R21-AC4** (Test) A `PAID` or `CLOSED` case cannot be left by any user action (R21-BR5).
5. **R21-AC5** (Test) Re-importing a `PAID` account that is overdue again reopens the same case as `OPEN` with its history; a second case is never created (R21-BR6).
6. **R21-AC6** (Test) A manager write with a stale `version` returns `409`; a system transition bumps the version, so a pending manager edit then gets `409` (R21-BR9, R21-BR10).
7. **R21-AC7** (Test) A promise pushed from the phone after the case became `PAID` is stored on the timeline and the status stays `PAID` (R21-BR11).

## 5. Approach

_What we plan to do and why._

**Current plan (draft, from [[Research Report#7a. Requirements coverage (Prescribed mode)|Research Report §7a]]):**

One `case` row is the truth; status changes only through server commands; app and web subscribe to updates (polling or SSE)

**In the demo:** Real

**Decided by the owner on 2026-12-05 (wave 2 grilling sitting, [[Decision Log]]).** Every rule below was accepted as written. Numbers marked "a starting point, not sourced" are now decisions; field interviews (`OQ-06`) may revise them through the change process in [[Conventions]] §4.

*Statuses and who changes them*

1. **R21-BR1 Statuses** (`E8`): `OPEN`, `IN_PROGRESS`, `PTP`, `DISPUTED`, `PAID`, `CLOSED`. Status changes only by server command; no screen edits it directly.
2. **R21-BR2 Transitions.**

   | From → to | Caused by | Who |
   |---|---|---|
   | (new) → `OPEN` | Intake creates the case ([[R01 Case Intake\|R1]]) | System |
   | `OPEN` → `IN_PROGRESS` | First delivered nudge, answered call or logged visit | System |
   | `OPEN`/`IN_PROGRESS` → `PTP` | Promise recorded | Agent (sync) or L2 |
   | `PTP` → `IN_PROGRESS` | Promise broken or cancelled ([[R11 Promise-to-Pay and Escalation\|R11]]); or kept or partly kept while the case is not `PAID` (decided 2026-12-07) | System job, L2 |
   | any open status → `DISPUTED` | Dispute raised | Agent (sync) or L2 |
   | `DISPUTED` → status before it, or `PTP` if a promise recorded during the dispute is still open (decided 2026-12-07) | Dispute resolved | Dispute owner ([[Assumptions#AS5 Promise-to-pay routing|AS5]]) |
   | any open status → `PAID` | Confirmed payments cover the overdue amount (webhook, poll or cash deposit confirmation, [[R10 Payment Confirmation\|R10]]) | System only |
   | any open status → `CLOSED` | `CURED_PER_LENDER_FILE` ([[R01 Case Intake\|R1]]-BR6), or `SETTLED` / `WRITTEN_OFF` | System; L1 for settled or written off |
   | `PAID`/`CLOSED` → `OPEN` | A later import shows the account overdue again (R21-BR6) | System |

3. **R21-BR3 Partial payment.** A confirmed payment below the overdue amount leaves the status unchanged and lowers the overdue amount; a promise becomes `PARTIALLY_KEPT` ([[R11 Promise-to-Pay and Escalation|R11]]).
4. **R21-BR4 Cash.** A provisional cash payment does not change status; it pauses nudges until deposit is confirmed ([[R10 Payment Confirmation|R10]]).
5. **R21-BR5 Precedence.** `PAID` and `CLOSED` are never left by an agent or manager action; only R21-BR6 reopens them. A payment confirmed on a `PAID` or `CLOSED` case is posted (`CONFIRMED`, FINAL receipt) without changing the status, and the case is flagged to the L2 manager. A confirmed total above the overdue amount floors it at 0 and flags the excess to the L2 manager for a refund (decided 2026-12-07). The flag is a banner on the case page and a list on W08, "Paid too much: refund in the lender's books". It has no escalation and no refund status (decided 2026-12-16, [[R10 Payment Confirmation|R10]]-BR7). On a `PAID` or `CLOSED` case the full payment counts as excess.
6. **R21-BR6 Reopen, not duplicate.** An account that becomes overdue again reopens its one case (`OPEN`, new DPD, history kept, `track = UNROUTED` so the new score routes it again; decided 2026-12-07), so there is never a second case per account ([[Original-Problem-Statement]]). This makes `E8`'s constraint "one case per account", not "one open case per account".

*Speed across sessions*

7. **R21-BR7 Web.** Every status change publishes an event after its transaction commits; web sessions showing the case receive it over SSE (`O10`) and update without reload. Target: visible within **2 s** of commit, and webhook → `PAID` visible within 5 s end to end ([[03 Technical Brief#Non-functional requirements|03 Technical Brief]]).
8. **R21-BR8 Mobile.** The app pulls changes when it opens, when the network returns, after every push, every **60 s** while open and online, and on pull-to-refresh; background sync is best effort only ([[Research Report#^src-82|82]]). The worklist shows "Last synced hh:mm".

*Two people at once*

9. **R21-BR9 Manager edits.** Every write carries the case `version`; a stale write gets `409`, and the screen reloads and shows what changed. Two managers reassigning at once: the second gets `409`.
10. **R21-BR10 System wins.** System transitions (payment confirmed, promise broken) always apply and bump the version, so a manager's pending edit then gets `409`.
11. **R21-BR11 Offline agent actions.** Visits, notes, promises, cash and contact records from the phone are append-only events, applied once each (idempotency key) and in the order they happened. They never overwrite case fields. If the status change an event implies is no longer allowed when it arrives (for example a promise recorded offline after the case became `PAID`), the event is stored in the timeline and the status stays. A push for a case reassigned meanwhile follows [[R04 Allocation|R4]]-BR13. Per-field mobile conflict detail belongs to [[R07 Offline Capability|R7]] (wave 3).

**Options considered:**

1. **SSE for web + pull sync for mobile, fed by PostgreSQL `NOTIFY` (proposed):** FastAPI has built-in SSE (`fastapi.sse.EventSourceResponse`, added in 0.135.0, with a keep-alive ping every 15 s and `Last-Event-ID` resume) [[Sources#^src-207|207]]. `NOTIFY` delivers only after the sending transaction commits, so a session never sees an uncommitted status; payloads must stay under 8000 bytes, so the event carries only `case_id`, `status` and `version` [[Sources#^src-205|205]].
   - *Pros:* one extra library-free endpoint; works through the same API process; no new service.
   - *Cons:* SSE is one-way (fine: writes go through normal commands); the app still relies on polling when in the foreground.
2. **Polling only (web every few seconds):** simplest, but slower and heavier on the small VM, and misses the 5 s target only narrowly at best.
3. **WebSockets or a push service (FCM):** two-way or real-time on phones, but adds a protocol or an outside service for no requirement we have.

**Decision:** not yet recorded in [[Decision Log]].

## 6. Open questions

_Anything unanswered. Tick when answered and move the answer into the section above._

- [x] What are the case statuses, and who or what may change each?
  - **Decided 2026-12-05:** accepted as proposed. R21-BR1 to R21-BR6 (§5).
- [x] How quickly must a change appear in other sessions?
  - **Decided 2026-12-05:** accepted as proposed. R21-BR7, R21-BR8 and option 1 (§5).
- [x] What happens when two people act on the same case at once?
  - **Decided 2026-12-05:** accepted as proposed. R21-BR9 to R21-BR11 (§5).

Vault-wide questions live in [[Open Questions]].

## Sources

- [[Research Report#7a. Requirements coverage (Prescribed mode)|Research Report §7a]]
- [[Brief#Scope (confirmed by owner, 2026-11-09)|Brief › Scope]]
