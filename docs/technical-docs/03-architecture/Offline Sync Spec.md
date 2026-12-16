---
type: technical-doc
doc: 12
status: locked
owner: AI
updated: 2026-12-16
tags: [technical]
---

# Offline Sync Spec

> **Status: locked (written by AI on 2026-12-06 from locked notes; §7 settled 2026-12-07). Locked by the owner on 2026-12-07 ([[Decision Log]]).** Any remaining **proposed** marker was accepted at lock (lock grilling Q56). Rules: [[Conventions]]. The behaviour comes from [[R07 Offline Capability]] (locked) and [[Integration - Offline Sync]] (locked). Numbers marked "a starting point, not sourced" are decisions in those notes. Where this spec and R7 disagree, R7 wins.

**What it settles:** What is cached, how the queue behaves and how conflicts resolve.

**Written from:** [[R07 Offline Capability]] · [[Integration - Offline Sync]] · [[R21 Shared Case Record]] · [[R04 Allocation]] · [[R06 Visit and Location Tracking]] · [[R15 Audit and Compliance]] · [[R17 Role Permissions]] · [[R20 Borrower Note Capture]]

**Related:** [[Architecture]] · [[Event Catalogue]] · [[User Flows and Screen Inventory]] (screens `M01`–`M15`)

## 1. Cached data

**Storage:**
- **Local database:** `expo-sqlite` with SQLCipher, in an Expo development build ([[Integration - Offline Sync]] §5).
- **UI source:** the local database is the source of truth for every screen. Screens read from it, never straight from the network ([[Research Report#^src-62|62]]).

| Data on the phone | Scope and limit | Kept until | Rule |
|---|---|---|---|
| Cases in the agent's scope, each with its full timeline | Active allocations, at most the agent's capacity (default 25) | The case is no longer allocated **and** all its outbox rows are resolved; until then it stays read-only | [[R07 Offline Capability\|R7]]-BR3, [[R04 Allocation\|R4]]-BR5, BR13 |
| Borrower fields | Masked forms only for the agent role; **no raw phone number** | With the case | R7-BR4, [[R16 Security and Privacy\|R16]]-BR1 |
| Score, reasons, band, track, status, amounts | Read-only copies of server-owned fields | Overwritten by each pull | R7-BR6 |
| Compliance rule table (contact window, notice, caps, microfinance gate) for the agent's portfolios | Current version | Overwritten by each pull | [[R07 Offline Capability\|R7]]-BR10, [[R15 Audit and Compliance\|R15]]-BR5 |
| Templates and app strings (English, Hindi, Marathi) | Shipped in the app | App update | [[R05 Agent Mobile App\|R5]]-BR8 |
| Agent's own ID card and authorisation letter | Own only | Next pull | R5-BR4 (gap `G4`) |
| Own voice notes not yet uploaded | Up to 2 min, under 2 MB each | Server confirms the SHA-256, then deleted | [[R20 Borrower Note Capture\|R20]]-BR3, BR5 |
| Outbox | Unsent rows | Resolved (see §2) | R7-BR5 |
| Sync cursor and device ID | One each | Revoke | R7-BR7 |
| **Not cached** | Call recordings; other people's voice notes (stream online only); map tiles (OSM policy) | | R7-BR3, [[Integration - Maps and Distance]] |

**Protection** ([[R07 Offline Capability|R7]]-BR4):

1. On device registration, the app generates a random database key and stores it with `expo-secure-store`, which encrypts it with the Android Keystore.
2. Every time the database opens, the app runs `PRAGMA key` first, then `PRAGMA cipher_version`. **If that returns nothing, SQLCipher is missing, so the app refuses to store case data.**
3. The key is **not** bound to biometrics. A biometric-bound key is invalidated when biometrics change, which would lock away unsent work. The app PIN guards the screen instead ([[R17 Role Permissions|R17]]-BR6).
4. **Revoked device:** on its next contact, the server answers "revoked" and the app deletes its database and key. Unsent actions are lost, by design. If the old device had unsent rows at its last contact, L2 is warned (R7-BR6).

## 2. Outbox queue

### Actions that can be queued

These are the R07-BR1 list; everything else needs network (§5).

| Action type | Creates | Screen |
|---|---|---|
| `VISIT_CHECKIN` | Visit with `lat`, `lng`, `accuracy_m`, `gps_time`, `device_time`, uptime, `fix_source`, `mocked` | M04 |
| `OUTCOME` | Contact outcome (who was reached, result) | M06 |
| `PROMISE` | Promise to pay (amount, due date, words) | M09 |
| `DISPUTE` | Dispute (type, note) | M10 |
| `CASH` | Provisional cash payment; provisional receipt shown on screen at once | M08 |
| `NOTE_TEXT` / `NOTE_VOICE` | Note; voice: JSON first, audio later (R7-BR8) | M07 |
| `MFI_MEETING` | Microfinance meeting attendance | M11 |
| `CALL_REMINDER` | "Call when online" reminder (phone-local; also pushed so managers see it) | M03 |

### Row

Each action writes its local record **and** its outbox row in one local transaction (`withTransactionAsync`, which keeps foreign keys enforced). A row holds:

- `client_uuid`, which is also the idempotency key;
- `action_type`, `case_id` and `payload`;
- `device_time`, `gps_time` and uptime, so the server can catch a phone clock that was turned back ([[R06 Visit and Location Tracking|R6]] §5);
- `status`.

### Row states (R7 §4)

```mermaid
stateDiagram-v2
  [*] --> PENDING
  PENDING --> SENDING
  SENDING --> PENDING: network error / 5xx
  SENDING --> APPLIED
  SENDING --> DUPLICATE: already applied (success)
  SENDING --> FLAGGED_VIOLATION: applied + escalated
  SENDING --> REJECTED_REASSIGNED
  SENDING --> REJECTED_INVALID
  APPLIED --> [*]
  DUPLICATE --> [*]
  FLAGGED_VIOLATION --> [*]
```

`REJECTED_*` rows stay under **Failed** on M12 with their reason. **No row is ever dropped silently** (R7-BR5).

### Ordering, batching and retries ([[R07 Offline Capability|R7]]-BR5)

- **Order:** rows are pushed in capture order, up to **50** per request.
- **Results:** the server answers per row.
- **Retries:** a network error or `5xx` resends the **same** rows (same UUIDs). The backoff is 5 s, 30 s, 2 min, then every 5 min while online (a starting point, not sourced).
- **Duplicates:** a repeated UUID returns `DUPLICATE` and creates nothing (R07-AC2).
- **Audio:** goes after the JSON queue is empty, as a separate upload keyed by the file's SHA-256 (R7-BR8). The JSON event must already exist on the server. When the server confirms the hash, the phone deletes the audio ([[R20 Borrower Note Capture|R20]]-BR5).
- **App killed mid-push:** rows still marked `SENDING` go back to `PENDING` on the next start. Resending is safe because of the idempotency key.

### Server side of a push

1. **Check the device** for each request: a revoked device gets "revoked" and nothing is applied.
2. **Apply each row in its own transaction, in order:**
   - **Unique key:** insert the UUID into the applied-keys table (UNIQUE). If it already exists, answer `DUPLICATE`.
   - **Reassignment:** if the case is no longer the agent's active allocation, answer `REJECTED_REASSIGNED`. Notes and visits captured **before** the reassignment are still stored and shown to the new owner. Cash taken before it is stored too ([[R04 Allocation|R4]]-BR13).
   - **Guard re-check:** check the Compliance Guard again using `gps_time`, not `device_time`. If the action broke a hard block, apply it, mark it `FLAGGED_VIOLATION` and open an escalation to L2 ([[R15 Audit and Compliance|R15]]-BR5).
   - **Append, don't overwrite:** apply the action as an append-only event. If the status change it implies is no longer allowed (for example the case is already `PAID`), store it in the timeline and leave the status alone ([[R21 Shared Case Record|R21]]-BR11).
   - **Audit:** write the audit event in the same transaction (R15-BR3).
3. **Publish** the resulting events after commit ([[Event Catalogue]]).

## 3. Pull and push

**When sync runs** ([[R21 Shared Case Record|R21]]-BR8, [[R07 Offline Capability|R7]]-BR7):

| Trigger | Push | Pull |
|---|---|---|
| App opens (comes to foreground) | ✓ | ✓ |
| Network returns (NetInfo `isConnected` becomes true) | ✓ | ✓ |
| A new outbox row while online | ✓ | ✓ (after the push) |
| Every 60 s while open and online | ✓ | ✓ |
| Pull-to-refresh, "Sync now" | ✓ | ✓ |
| `expo-background-task` (≥ 15 min, best effort, not when the app was killed) | ✓ | ✓ |

**Push always runs before pull**, so the pull already reflects the phone's own work.

**Pull** follows the WatermelonDB protocol shape ([[Integration - Offline Sync]] §6):

- **Request:** `{ lastPulledAt, schemaVersion }`.
- **Response:** `{ changes: { <table>: { created, updated, deleted } }, timestamp }`. The returned `timestamp` is the next `lastPulledAt`.
- **First sync:** `lastPulledAt` empty means everything in scope.
- **What it includes:**
  - changes to cases in scope, and newly allocated cases;
  - cases removed from scope, sent as `deleted`, or as read-only while outbox rows remain;
  - rule table and template version changes;
  - the device's revoke flag.
- **Expired cursor:** a cursor older than 30 days, or a schema change, returns `410`. The app then pushes its outbox and does a full resync.

**Change detection:** every synced table has a server `updated_at`, and deletes are kept as tombstones so a pull can report them. Moving out of scope (reassignment, case paid or closed) counts as a delete for that device.

**Visible state** (R7-BR9):
- M12 shows pending, sent and failed counts.
- The worklist shows "Last synced hh:mm".
- A case with unsent rows carries a badge.

## 4. Conflict resolution

| Conflict | Who wins | Rule |
|---|---|---|
| Server-owned field (status, amounts, allocation, score, borrower details) changed on the server while the phone was offline | **Server.** The pull overwrites the phone | [[R07 Offline Capability\|R7]]-BR6 |
| Phone-created event (visit, outcome, promise, dispute, cash, note) | **No conflict possible.** Events are appended once each and never write case fields | R7-BR6, [[R21 Shared Case Record\|R21]]-BR11 |
| Event implies a status change that is no longer allowed (promise after `PAID`) | **Status stays.** The event goes into the timeline | R21-BR11 (R21-AC7) |
| Case reassigned while the agent was offline | **New owner.** The push returns `REJECTED_REASSIGNED`, the copy turns read-only with the banner, and the work captured before the reassignment goes to the new owner | [[R04 Allocation\|R4]]-BR13 (R04-AC6) |
| Same agent, two phones | **Newest registration.** It revokes the old phone; the old phone wipes on contact; L2 is warned if unsent rows were left | R7-BR6, [[R17 Role Permissions\|R17]]-BR6 |
| Offline action broke a hard rule (clock turned back, window passed) | **Kept but flagged.** Applied as `FLAGGED_VIOLATION`, escalated to L2 | [[R15 Audit and Compliance\|R15]]-BR5 (R15-AC2) |
| Manager edit vs system transition on the web | **System.** The manager gets `409` | R21-BR10 (not a phone conflict; listed for completeness) |
| Same row pushed twice | **First one.** The second gets `DUPLICATE` | R7-BR5 |

This design replaces the whole-push rejection of the WatermelonDB pattern with per-row results (R7-BR6). An appended event never touches a field another writer owns, so a whole push never needs to be thrown away.

## 5. Actions blocked offline

These actions need a connection ([[R07 Offline Capability|R7]]-BR2). Their buttons are shown **greyed with "Needs network", never hidden**:

| Action | What the agent sees offline | Alternative offered |
|---|---|---|
| Bridged call (M05) | "Needs network" | Set a "Call when online" reminder |
| Create a payment link or QR (M08) | QR tab greyed | Record cash (provisional receipt) |
| First sign-in and device registration (M01) | "Connect to the internet to register this phone" | — (PIN unlock works offline once registered) |
| New allocations and status changes | Not received until the next pull | "Last synced hh:mm" shows how old the list is |
| Playing others' voice notes or recordings | "Available online" | — |

**Offline but still checked** ([[R15 Audit and Compliance|R15]]-BR5; [[R06 Visit and Location Tracking|R6]]-BR6, BR7):

- **Contact window and "visitable from":** checked on the phone against `gps_time` from the cached rule table, and refused locally with the rule ID.
- **Cash limit:** checked on the phone as well. `pull` sends the limit of the lender as `cash_limit`, in paise. With a network, the phone also calls `O107`.
- **Re-check:** the server checks all of these again on sync (§2).

## 6. Test scenarios

| # | Scenario | Steps | Expected | Criteria |
|---|---|---|---|---|
| T1 | Airplane mode | Turn on airplane mode; check in, log an outcome, record a promise, cash and a Hindi voice note | Every R07-BR1 action works; call and QR greyed "Needs network"; M12 shows 5 pending | R07-AC1, R20-AC1 |
| T2 | Reconnect | Turn airplane mode off | Rows push in capture order; the server holds each once; the manager's web view updates; "Last synced" updates | R07-AC2, R21-AC2 |
| T3 | Replay | Push the same rows again (test harness) | All `DUPLICATE`, nothing new | R07-AC2 |
| T4 | Server error | Make the API return `503` for two pushes | Same rows retried with backoff; none dropped | R07-AC3 |
| T5 | App killed mid-sync | Kill the app while a push of 50 rows is in flight; reopen | Rows in `SENDING` go back to `PENDING` and resend; server shows no duplicates | R07-AC2, R07-AC3 |
| T6 | Reassigned while offline | Agent A offline logs a visit; L2 reassigns the case to B; A reconnects | A gets `REJECTED_REASSIGNED`, copy read-only with banner; B sees A's visit; borrower gets a fresh notice | R04-AC6 |
| T7 | Clock turned back | Offline, set the phone clock 3 h back, contact at real 20:00 | Refused locally if `gps_time` is outside the window. Otherwise, on sync it is `FLAGGED_VIOLATION` and escalated to L2 | R15-AC2, R06-AC6 |
| T8 | Payment while promise queued | Case becomes `PAID` on the server; offline promise pushed later | Promise in timeline; status stays `PAID` | R21-AC7 |
| T9 | Old cursor | Set the cursor 31 days back | `410`; outbox pushed, then full resync | R07-AC6 |
| T10 | Voice note order | Record a note offline; reconnect | JSON applied before the audio upload; audio deleted from the phone after the hash is confirmed | R07-AC6, R20-AC6 |
| T11 | Lost phone | L1 revokes the device; the phone comes online | Database and key deleted; L2 warned if rows were unsent | R07-AC5 |
| T12 | Second phone | Register the agent on a second phone | First phone revoked | R07-AC4, R17-AC5 |
| T13 | Encryption | Inspect the database on a test phone | `PRAGMA cipher_version` not empty; no raw phone number in any table | R07-AC5 |
| T14 | Low-spec phone | Run T1, T2 on the team's lowest-spec Android | Completes; app stays responsive | R22-AC4 |

[[Test Plan]] turns these into runnable steps.

## 7. Open questions

- [x] **Change detection mechanism:** §3 proposes `updated_at` plus delete tombstones per synced table. No locked note decides it, so [[Data Model and Data Dictionary]] should confirm the fields.
  - **Decided 2026-12-07:** `updated_at` plus `deleted_at` on every pulled table, confirmed in [[Data Model and Data Dictionary]] §1.
- [x] **Applied-keys retention:** no note says how long applied idempotency keys are kept. They must outlive the longest possible retry; the 30-day cursor limit (R07-BR7) suggests at least 30 days. To be decided in [[Data Model and Data Dictionary]].
  - **Decided 2026-12-07:** kept as long as their case (`E23`), longer than any retry or the 30-day cursor ([[Data Model and Data Dictionary]]).

Vault-wide questions go in [[Open Questions]].
