---
type: requirement
id: R07
priority: must
status: locked
owner: AI
updated: 2026-12-07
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

> **Decided by the owner on 2026-12-05 (wave 3 grilling sitting, [[Decision Log]]).** Every rule below was accepted as written. Numbers marked "a starting point, not sourced" are now decisions; field interviews (`OQ-06`) may revise them through the change process in [[Conventions]] §4.

1. **R07-BR1 Works offline.** Read the worklist and any cached case; check in a visit ([[R06 Visit and Location Tracking|R6]]); log an outcome ([[R05 Agent Mobile App|R5]]-BR7); record a promise or a dispute; record a cash payment and show its provisional receipt on screen ([[R09 Payment Collection and Receipt|R9]]-BR5); text and voice notes ([[R20 Borrower Note Capture|R20]]); record microfinance meeting attendance ([[R15 Audit and Compliance|R15]]-BR6); set a "call when online" reminder.
2. **R07-BR2 Needs a connection.** Bridged calls; creating a payment link or QR ([[R09 Payment Collection and Receipt|R9]]-BR2); first login and device registration ([[R17 Role Permissions|R17]]-BR6); receiving new allocations and status changes. These buttons are shown greyed with "Needs network", never hidden.
3. **R07-BR3 What is cached.** Only cases in the agent's scope ([[R17 Role Permissions|R17]]-BR3), at most the agent's capacity (default 25, [[R04 Allocation|R4]]-BR5), each with its full timeline. Recordings and other people's voice notes are not downloaded; they play only when online. A case no longer allocated is removed at the first pull after all its outbox items are resolved; until then it stays read-only ([[R04 Allocation|R4]]-BR13).
4. **R07-BR4 Protection on the phone.** The database is encrypted with SQLCipher; its random key is created at registration and kept in `expo-secure-store`, which encrypts it with the Android Keystore ([[Sources#^src-185|185]], [[Sources#^src-186|186]]). If `PRAGMA cipher_version` returns nothing, the app refuses to store case data ([[Sources#^src-185|185]]). The cache holds masked fields only; no raw phone number ([[R17 Role Permissions|R17]]-BR2). The key is **not** bound to biometrics: on Android a biometric-bound key is invalidated when biometrics change ([[Sources#^src-186|186]]), which would lock away unsent work; the app PIN guards the screen instead ([[R17 Role Permissions|R17]]-BR6). Lost phone: adopt the `OQ-17` revoke proposal ([[Integration - Offline Sync#9. Open questions]]): on its next contact a revoked device deletes its database and key; its unsent actions are lost, by design.
5. **R07-BR5 Outbox.** Each action writes its local record and its outbox row in one local transaction (`withTransactionAsync`, [[Sources#^src-185|185]]). The row holds a client UUID (also the idempotency key), action type, payload, `device_time`, `gps_time` and uptime. Rows are pushed in capture order, up to **50** per request (a starting point, not sourced). The server answers per row: `APPLIED`, `DUPLICATE` (already applied; treated as success), `FLAGGED_VIOLATION` (applied and escalated, [[R15 Audit and Compliance|R15]]-BR5), `REJECTED_REASSIGNED` ([[R04 Allocation|R4]]-BR13) or `REJECTED_INVALID` (with reason). A network error or `5xx` retries the same rows with backoff (5 s, 30 s, 2 min, then every 5 min while online; a starting point, not sourced). A rejected row stays visible under "Failed" with its reason; nothing is dropped silently.
6. **R07-BR6 Conflict policy.**
   - *Server-owned* (case status, amounts, allocation, score, borrower details): the server always wins; a pull overwrites the phone.
   - *Phone-created* (visits, outcomes, promises, disputes, cash, notes): append-only events, applied once each, never overwriting case fields ([[R21 Shared Case Record|R21]]-BR11). So per-row results replace the whole-push rejection of the WatermelonDB pattern ([[Research Report#^src-63|63]]): an event cannot conflict with a field it never writes.
   - *Two devices:* only one active device per agent ([[R17 Role Permissions|R17]]-BR6). Registering a new phone revokes the old one; L2 is warned when the old device still had unsent rows at its last contact.
   - *Reassigned while offline:* [[R04 Allocation|R4]]-BR13.
7. **R07-BR7 Pull.** Triggers as [[R21 Shared Case Record|R21]]-BR8. The cursor is the server timestamp of the last pull. A cursor older than **30 days**, or a schema change, returns `410` and the app does a full resync after pushing its outbox (a starting point, not sourced).
8. **R07-BR8 Audio.** A voice note's JSON event is pushed first; the audio file follows separately, keyed by its SHA-256, after the JSON queue is empty. Size limits belong to [[R20 Borrower Note Capture|R20]] (wave 4).
9. **R07-BR9 Visible state.** The sync screen shows counts of pending, sent and failed rows; the worklist shows "Last synced hh:mm" ([[R21 Shared Case Record|R21]]-BR8); a case with unsent rows carries a badge ([[R05 Agent Mobile App|R5]]-BR2) ([[Differentiator Register#D5 Field-Proof App|D5]]).
10. **R07-BR10 Register (`OQ-17` sub-question).** List R7 under "Applies to" in [[Compliance Rules Register#CR-01 Contact window|CR-01]], [[Compliance Rules Register#CR-03 Pre-visit notice|CR-03]] and [[Compliance Rules Register#CR-10 Masking, logs and breach reporting|CR-10]]: the phone runs the first two offline and holds data the third protects. Decided 2026-12-05; done in the register.
11. **R07-BR11 Sync speed.** 20 queued changes are pushed and applied in under **5 s** on a 4G connection (from the frozen [[03 Technical Brief]]; a starting point, not sourced; decided 2026-12-07).

## 4. States and transitions

_The statuses this function owns and what moves a record between them. Write "Not applicable" if none._

Proposed (see the banner in §3). Outbox row: `PENDING → SENDING → APPLIED | DUPLICATE | FLAGGED_VIOLATION | REJECTED_REASSIGNED | REJECTED_INVALID`; a network error returns `SENDING → PENDING`. Device: `REGISTERED → REVOKED` ([[R17 Role Permissions|R17]] §4).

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

> **Derived by AI on 2026-12-05 from the decided rules; accepted when the note was locked on 2026-12-05.** Each line checks the proposed rules in §3 and changes when they change. The ID (`R07-AC1` …) is proposed as the test ID in [[Test Plan]] and [[Traceability Matrix]]. **Live**: shown in the demo; **Test**: automated test; **Slide**: shown as evidence, not run. These replace the draft lines copied from [[01 Product Brief]].

1. **R07-AC1** (Live) In airplane mode the agent can do every action in R07-BR1; each action in R07-BR2 shows greyed with "Needs network" (R07-BR1, R07-BR2).
2. **R07-AC2** (Live) After reconnecting, the outbox pushes in capture order and the server holds each action exactly once; pushing the same rows again returns `DUPLICATE` and creates nothing (R07-BR5).
3. **R07-AC3** (Test) A rejected row stays under "Failed" with its reason; a network error or `5xx` retries the same rows with the stated backoff; no row is dropped (R07-BR5).
4. **R07-AC4** (Test) A pull overwrites server-owned fields on the phone; a phone-created event never overwrites a case field; registering a second device revokes the first (R07-BR6).
5. **R07-AC5** (Test) The local database is SQLCipher-encrypted (`PRAGMA cipher_version` is not empty) and holds no raw phone number; a revoked device deletes its database and key on its next contact (R07-BR4).
6. **R07-AC6** (Test) A cursor older than 30 days returns `410`, and the app pushes its outbox then resyncs in full; a voice note's JSON is pushed before its audio (R07-BR7, R07-BR8).
7. **R07-AC7** (Live) The sync screen shows pending, sent and failed counts; the worklist shows "Last synced hh:mm"; a case with unsent rows carries a badge (R07-BR9).
8. **R07-AC8** (Test) With 20 changes queued in airplane mode, reconnecting on 4G pushes and applies all of them in under 5 s (R07-BR11).

## 11. Open questions

_Anything unanswered. Tick when answered and move the answer into the section above._

- [x] Which actions work offline, and which need a connection?
  - **Decided 2026-12-05:** accepted as proposed: R07-BR1, R07-BR2.
- [x] How are conflicts resolved (two devices, or a case reassigned while the agent is offline)?
  - **Decided 2026-12-05:** accepted as proposed: R07-BR6, and R07-BR5 for retries.
- [x] How much data is cached on the phone, and how is it protected if the phone is lost?
  - **Decided 2026-12-05:** accepted as proposed: R07-BR3, R07-BR4.
- [x] Should [[Compliance Rules Register]] explicitly list R7 under CR-01, CR-03, and CR-10 for offline rule checks and local SQLite PII caching (`OQ-17` in [[Open Questions]])?
  - **Decided 2026-12-05:** accepted as proposed: yes, R07-BR10.

Vault-wide questions live in [[Open Questions]].

## Sources

- [[Research Report#7a. Requirements coverage (Prescribed mode)|Research Report §7a]]
- [[Brief#Scope (confirmed by owner, 2026-11-09)|Brief › Scope]]
