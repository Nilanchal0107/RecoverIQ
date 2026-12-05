---
type: requirement
id: R07
priority: must
status: researching
owner: AI
updated: 2026-12-01
tags: [requirement]
---

# R07 Offline Capability

> **Status: researching (drafted by AI, pending teammate review).** Pre-filled on 2026-11-13 from the frozen [[Research Report]]. The "current plan" below is a draft until this note is `locked`. How to fill it in: [[Conventions]].

## 1. What the problem statement says

> "safe offline synchronisation for weak connectivity" (Core); "data is cached and syncs safely when the signal returns" (Essentials)

Source: [[Brief#Scope (confirmed by owner, 2026-11-09)|Brief › Scope]], verbatim text in [[Original-Problem-Statement]].

**Our reading:** The agent app keeps working when the signal is weak or gone: it caches the data it needs, records what the agent does, and sends it to the server safely when the signal returns [[Original-Problem-Statement]]. "Safely" means nothing is lost and nothing is applied twice. See [[Offline-First Sync]]. **Why it matters:** field agents work in basements, shops and villages with poor signal, and daily sync failures are among the most common complaints about existing apps [[Research Report#^src-24|24]] ([[Research Report#Low-star review themes (field-agent apps)|Research Report §4 review themes]]). A visit log lost to a dead zone is the second "bleeding point" in the research [[Research Report#1. Problem decoded|Research Report §1]]. **Not settled here:** which actions work offline, conflict handling (including reassignment while offline), and on-phone data protection (section 11).

## 2. Users, trigger, inputs, outputs

_Who uses it, what starts it, what goes in, what comes out._

- **Personas:** [[P1 Field Recovery Agent|P1]] works assigned cases in dead zones (`S14`–`S21`, `F7`); [[P2 Level-2 Manager|P2]] sees synced updates and conflict/violation flags on the shared case view (`S4`, `S6`).
- **Trigger:** Agent opens the app offline (reads SQLite cache), saves an offline visit, note, PTP, provisional cash receipt, or call reminder to the outbox, or reconnects (NetInfo foreground reconnect, manual "Sync now" on `S21`, or ≥ 15-minute Android WorkManager task [[Research Report#^src-82|82]]).
- **Inputs:** Server delta payload (`E8`–`E14`, `E21`, `E28`) and cursor from `/sync/pull` (`O28`); queued client mutations (`[{idempotency_key, type, payload}]`) and separate audio uploads (`O30`, `O31` in [[04 API & Data Brief#Operations|04 API & Data Brief]]).
- **Outputs:** Visible outbox counts (`pending`, `sent`, `failed`) on `S21`, per-change sync results (`APPLIED`, `DUPLICATE`, `REJECTED_REASSIGNED`, `FLAGGED_VIOLATION`) (`E23`), updated SQLite cache/cursor, read-only local state on reassigned cases, and synced case events ([[R21 Shared Case Record|R21]], [[Feature Catalogue|F7]], [[04 Stress Test]] #14).

## 3. Business rules

_Number each rule `R07-BR1`, `R07-BR2`, … One rule per line, with exact values._

_To research._

## 4. States and transitions

_The statuses this function owns and what moves a record between them. Write "Not applicable" if none._

_To research._

## 5. Edge cases and failures

_What can go wrong, and what the system does in each case._

1. **Daily sync failures and stale payment/PTP states:** `mCollect Bank` (1★ Aug 2025) reports *"everyday get issue at the time of sync"* [[Research Report#^src-24|24]], `Collections PWR` flags *"not moving into PTP after dispo. payment status not updating live"* [[Sources#^src-127|127]], and `CG Collect`/`Vymo` draw weak-signal sync-lag reviews [[Sources#^src-104|104]][[Sources#^src-118|118]] ([[Field App Review Themes]]).
2. **Android WorkManager 15-minute background floor:** Expo `BackgroundTask` enforces a minimum `15`-minute interval on Android with no exact timing guarantee [[Research Report#^src-82|82]], so immediate sync works only in the foreground on reconnect ([[04 Stress Test]] #14).
3. **Case reassigned while agent works offline:** If `P2` reassigns a case while Agent A is offline logging a visit or voice note, `/sync/push` rejects mutating ownership (`REJECTED_REASSIGNED`), flips Agent A's copy read-only, and keeps/routes captured notes to the new owner ([[04 Stress Test]] #14; [[04 API & Data Brief#Edge cases|04 API & Data Brief]]).
4. **Push timeouts duplicating writes or audio blobs blocking sync:** Retrying a timed-out `/sync/push` duplicates rows without client UUIDs + `UNIQUE(idempotency_key)` (`E23`), while large audio recordings block quick JSON status sync unless uploaded separately with a content-hash idempotency key ([[04 Stress Test]] #14).
5. **Expired pull cursors and OS-killed processes:** Extended offline gaps expire incremental cursors (`410 cursor expired → full resync`, `O28`) [[04 API & Data Brief#Operations|04 API & Data Brief › O28]], and OS kills on low-RAM ₹8k handsets lose unsaved work unless persisted in SQLite.
6. **Offline compliance bypass and OSM offline tile ban:** User-editable phone clocks let agents fake timestamps offline unless stamped with GPS time and re-checked on sync ([[04 Stress Test]] #3); bulk-caching OSM map tiles offline violates OSM tile usage policy [[Research Report#^src-66|66]].

## 6. Compliance rules that apply

_Link each rule in the [[Compliance Rules Register]] and say how this function obeys it._

None directly named in [[Compliance Rules Register]] (offline execution carries replicated [[Compliance Rules Register#CR-01 Contact window|CR-01]] and [[Compliance Rules Register#CR-03 Pre-visit notice|CR-03]] checks and server re-checks on sync via [[R06 Visit and Location Tracking|R6]] and [[R15 Audit and Compliance|R15]], while local device storage must respect [[Compliance Rules Register#CR-10 Masking, logs and breach reporting|CR-10]] data protection).

## 7. How competitors do it

_Link notes in `03-competitors`. See [[Competitor Matrix]]._

- [[Manual Spreadsheets and WhatsApp]]: **partly** — Local spreadsheet copies open offline, but cause conflicting versions with zero conflict-safe sync.
- [[Credgenics]]: **partly** — Advertises offline visit/PTP/collection logging with sync on reconnect (vendor claim) [[Sources#^src-104|104]], though Play reviews cite sync/login friction [[Research Report#^src-22|22]].
- [[Mobicule mCollect]]: **partly** — Markets encrypted offline-first local storage and auto-sync (vendor claim) [[Sources#^src-122|122]], but Play Store reviews report daily sync errors and ANRs [[Research Report#^src-24|24]][[Research Report#^src-25|25]].
- [[Bank In-House Apps]]: **partly** — Weak connectivity causes loading hangs, failed calling prompts, and stale state in Play reviews [[Research Report#^src-26|26]][[Research Report#^src-27|27]][[Sources#^src-127|127]].
- [[DPDzero]]: **unknown** — No public documentation on offline field-app caching or sync.
- [[Vymo CollectIQ]]: **partly** — Caches localized updates for field work (vendor claim), though real-time core sync requires connectivity and reviews cite slow sync on poor networks [[Sources#^src-118|118]].
- [[Spocto X]]: **unknown** — Offline caching and conflict-safe sync are not publicly documented for `Field Plus`.
- [[Channel Vendors]]: **no** — Cloud-hosted communication APIs only; no offline mobile persistence.
- [[Enterprise Collections Suites]]: **partly** — Nucleus documents offline caching/sync on its mobile app (vendor claim) [[Sources#^src-136|136]]; CreditNirvana offline mobile sync is `unknown`, and neither has public Play Store agent reviews.

See [[Competitor Matrix]].

## 8. Options and chosen approach

_What we considered, what we chose, and why._

**Current plan (draft, from [[Research Report#7a. Requirements coverage (Prescribed mode)|Research Report §7a]]):**

SQLite cache + outbox with client UUIDs and idempotency keys → `/sync/push` (one transaction, deduplicated) and `/sync/pull` (since cursor). Visible sync state (D5). Syncs immediately when the app is open or the network returns; background sync runs no more often than every 15 min (Android/Expo floor [[Research Report#^src-82|82]]). Case reassigned while the agent is offline: the server rejects later actions on it with "reassigned", the agent's local copy is marked read-only, and any captured notes are kept and routed to the new owner

**In the demo:** Real (airplane-mode demo)

**Differentiators involved:** [[Differentiator Register#D5 Field-Proof App|D5]]

**External services:** [[Integration - Offline Sync]]

**Options considered:**

1. **Custom `expo-sqlite` cache + visible outbox with transactional `/sync/push` & `/sync/pull`:**
   - *Pros:* Full control over idempotency keys, partial per-item results (`REJECTED_REASSIGNED`, `FLAGGED_VIOLATION`), separate audio uploads, and visible outbox UI (`D5`) over FastAPI + PostgreSQL, matching Google's offline-first pattern [[Research Report#6a. Implementation options for the open decisions|Research Report §6a]][[Research Report#^src-62|62]][[Research Report#^src-63|63]].
   - *Cons:* Team owns cursor invalidation, retry backoff, and outbox conflict testing directly.
2. **PowerSync Open Edition (self-hosted PostgreSQL sync):**
   - *Pros:* Free self-hosted sync engine with PostgreSQL support that still routes writes through the FastAPI core [[Research Report#^src-65|65]][[03 Data and APIs#7. Offline-first sync|03 Data and APIs §7]].
   - *Cons:* Adds another runtime container to maintain on the free VM and obscures custom outbox/reassignment semantics [[Research Report#6a. Implementation options for the open decisions|Research Report §6a]].
3. **WatermelonDB sync adapter vs Realm / Atlas Device Sync:**
   - *Pros:* WatermelonDB defines a clean transactional pull/push sync protocol for React Native [[Research Report#^src-63|63]].
   - *Cons:* Realm / Atlas Device Sync reached end of life on 30 Sep 2025 and cannot be used [[Research Report#^src-64|64]]; WatermelonDB adds ORM weight unnecessary for flat outbox tables.

Sources: [[Research Report#6a. Implementation options for the open decisions|Research Report §6a]], [[Research Report#7a. Requirements coverage (Prescribed mode)|§7a]], [[Research Report#^src-62|62]]–[[Research Report#^src-65|65]], [[Research Report#^src-82|82]], [[03 Data and APIs#7. Offline-first sync|03 Data and APIs §7]], [[04 Stress Test]] #14.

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
- [ ] Should [[Compliance Rules Register]] explicitly list R7 under CR-01, CR-03, and CR-10 for offline rule checks and local SQLite PII caching (`OQ-17` in [[Open Questions]])?

Vault-wide questions live in [[Open Questions]].

## Sources

- [[Research Report#7a. Requirements coverage (Prescribed mode)|Research Report §7a]]
- [[Brief#Scope (confirmed by owner, 2026-11-09)|Brief › Scope]]
