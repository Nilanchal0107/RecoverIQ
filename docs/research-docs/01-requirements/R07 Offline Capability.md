---
type: requirement
id: R07
priority: must
status: stub
owner: 
updated: 2026-11-13
tags: [requirement]
---

# R07 Offline Capability

> **Status: stub. Do not build from this note yet.** Pre-filled on 2026-11-13 from the frozen [[Research Report]]. The "current plan" below is a draft until this note is `locked`. How to fill it in: [[Conventions]].

## 1. What the problem statement says

> "safe offline synchronisation for weak connectivity" (Core); "data is cached and syncs safely when the signal returns" (Essentials)

Source: [[Brief#Scope (confirmed by owner, 2026-11-09)|Brief › Scope]], verbatim text in [[Original-Problem-Statement]].

**Our reading:** _To research._

## 2. Users, trigger, inputs, outputs

_Who uses it, what starts it, what goes in, what comes out._

- Personas (from draft features): [[P1 Field Recovery Agent|P1]]

_To research._

## 3. Business rules

_Number each rule `R07-BR1`, `R07-BR2`, … One rule per line, with exact values._

_To research._

## 4. States and transitions

_The statuses this function owns and what moves a record between them. Write "Not applicable" if none._

_To research._

## 5. Edge cases and failures

_What can go wrong, and what the system does in each case._

_To research._

## 6. Compliance rules that apply

_Link each rule in the [[Compliance Rules Register]] and say how this function obeys it._

_To research._

## 7. How competitors do it

_Link notes in `03-competitors`. See [[Competitor Matrix]]._

_To research._

## 8. Options and chosen approach

_What we considered, what we chose, and why._

**Current plan (draft, from [[Research Report#7a. Requirements coverage (Prescribed mode)|Research Report §7a]]):**

SQLite cache + outbox with client UUIDs and idempotency keys → `/sync/push` (one transaction, deduplicated) and `/sync/pull` (since cursor). Visible sync state (D5). Syncs immediately when the app is open or the network returns; background sync runs no more often than every 15 min (Android/Expo floor [[Research Report#^src-82|82]]). Case reassigned while the agent is offline: the server rejects later actions on it with "reassigned", the agent's local copy is marked read-only, and any captured notes are kept and routed to the new owner

**In the demo:** Real (airplane-mode demo)

**Differentiators involved:** [[Differentiator Register#D5 Field-Proof App|D5]]

**External services:** [[Integration - Offline Sync]]

**Options considered:** _To research._

**Decision:** not yet recorded in [[Decision Log]].

## 9. Dependencies

_What this needs from other requirements, and what needs this._

- Related requirements: [[R05 Agent Mobile App|R5]] · [[R21 Shared Case Record|R21]]
- Draft features that carry it:
  - F7 Offline outbox sync (D5) ([[01 Product Brief#Features|Product Brief › Features]])

## 10. Acceptance criteria

_What a judge can see that proves it works. Each line must be testable._

- Draft from F7: Airplane-mode actions sync with no duplicates after reconnect · retrying a push doesn't duplicate · a reassigned case becomes read-only

_To research._

## 11. Open questions

_Anything unanswered. Tick when answered and move the answer into the section above._

- [ ] Which actions work offline, and which need a connection?
- [ ] How are conflicts resolved (two devices, or a case reassigned while the agent is offline)?
- [ ] How much data is cached on the phone, and how is it protected if the phone is lost?

Vault-wide questions live in [[Open Questions]].

## Sources

- [[Research Report#7a. Requirements coverage (Prescribed mode)|Research Report §7a]]
- [[Brief#Scope (confirmed by owner, 2026-11-09)|Brief › Scope]]
