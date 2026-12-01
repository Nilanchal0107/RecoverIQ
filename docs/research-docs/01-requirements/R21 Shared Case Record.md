---
type: quality-requirement
id: R21
priority: must
status: researching
owner: AI
updated: 2026-12-01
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

- Draft from F5: Same status in the app and on the web within one sync · timeline shows calls, visits, nudges, payments, PTPs
- Draft from F7: Airplane-mode actions sync with no duplicates after reconnect · retrying a push doesn't duplicate · a reassigned case becomes read-only

_To research._

## 5. Approach

_What we plan to do and why._

**Current plan (draft, from [[Research Report#7a. Requirements coverage (Prescribed mode)|Research Report §7a]]):**

One `case` row is the truth; status changes only through server commands; app and web subscribe to updates (polling or SSE)

**In the demo:** Real

**Options considered:** _To research._

**Decision:** not yet recorded in [[Decision Log]].

## 6. Open questions

_Anything unanswered. Tick when answered and move the answer into the section above._

- [ ] What are the case statuses, and who or what may change each?
- [ ] How quickly must a change appear in other sessions?
- [ ] What happens when two people act on the same case at once?

Vault-wide questions live in [[Open Questions]].

## Sources

- [[Research Report#7a. Requirements coverage (Prescribed mode)|Research Report §7a]]
- [[Brief#Scope (confirmed by owner, 2026-11-09)|Brief › Scope]]
