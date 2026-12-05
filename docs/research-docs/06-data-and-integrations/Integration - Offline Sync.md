---
type: integration
status: researching
owner: AI
updated: 2026-12-05
tags: [integration]
---

# Integration - Offline Sync

> **Status: researching.** Wave 1 research of 2026-12-05 ([[Technical Research Plan]]). Facts below are sourced; anything marked **Proposal** waits for the owner. Not a specification until `locked`.

## 1. Snapshot

- **Need:** Offline sync ([[Research Report#7a. Requirements coverage (Prescribed mode)|R7]])
- **Free primary option:** `expo-sqlite` (with SQLCipher) local database + outbox + idempotent `/sync/push` and `/sync/pull`
- **Fallback:** PowerSync Open Edition
- **Catch:** Realm is end of life; SQLCipher and background tasks need an Expo **development build**, not Expo Go
- **Evidence:** [[Research Report#^src-62|62]]–[[Research Report#^src-65|65]] · [[Research Report#^src-82|82]] · [[Sources#^src-185|185]]–[[Sources#^src-189|189]]
- **Used by:** [[R07 Offline Capability|R7]] · [[R05 Agent Mobile App|R5]] · [[R16 Security and Privacy|R16]]

## 2. What we need from it

- The agent app keeps working with no network: today's cases readable, visits, notes, voice notes, promises and cash receipts recordable ([[R07 Offline Capability|R7]]).
- Every offline write reaches the server exactly once, in order, when the network returns.
- Case data on the phone is encrypted at rest, and a lost phone can be cut off (`OQ-17`, [[R16 Security and Privacy|R16]]).
- Changes made on the server (reassignment, payment confirmed) reach the phone on the next pull.

## 3. Chosen provider and why

**Proposal (owner to confirm):** build our own sync on `expo-sqlite`, following Google's offline-first pattern (local database is the truth for the UI; writes are queued) [[Research Report#^src-62|62]] and WatermelonDB's pull/push protocol shape [[Research Report#^src-63|63]].

- `expo-sqlite` runs on Android and iOS, has sync and async APIs, transactions, and works with Drizzle ORM [[Sources#^src-185|185]].
- It supports **SQLCipher** encryption through its config plugin [[Sources#^src-185|185]].
- `expo-secure-store` keeps small secrets in Android SharedPreferences encrypted with the Android Keystore [[Sources#^src-186|186]]: the place for the database key.
- Realm sync reached end of life on 30 Sep 2025 [[Research Report#^src-64|64]], so it is ruled out.
- PowerSync stays the fallback: its service is Apache-2.0 [[Sources#^src-189|189]], it supports PostgreSQL and has a React Native & Expo SDK [[Sources#^src-188|188]].

## 4. Limits, quotas and cost

| Item | Value | Source |
|---|---|---|
| Cost | ₹0 (open-source libraries) | [[Sources#^src-185\|185]][[Sources#^src-189\|189]] |
| Expo SDK in current docs | 58 | [[Sources#^src-185\|185]] |
| SQLCipher in Expo Go | Not supported; needs `npx expo prebuild` and a rebuild | [[Sources#^src-185\|185]] |
| Background task minimum interval | 15 min; default 12 h; iOS often ignores short intervals | [[Research Report#^src-82\|82]] |
| Background task when the user kills the app | Stopped until the app is opened again; on Android it also varies by phone maker | [[Research Report#^src-82\|82]] |
| Background task conditions | Runs only with enough battery (or charging) and network | [[Research Report#^src-82\|82]] |
| SecureStore value size | Expo enforces no limit; some iOS versions refused values above ~2048 bytes | [[Sources#^src-186\|186]] |
| SecureStore on uninstall (Android) | Data is not kept | [[Sources#^src-186\|186]] |

So background sync is a bonus, not the main path: sync must also run when the app comes to the foreground and when the network returns.

## 5. Account, keys and setup steps

_Steps only. Never put a key or password in the vault._

1. Add `expo-sqlite` with `"useSQLCipher": true` in its config plugin; run `npx expo prebuild` and use a development build [[Sources#^src-185|185]].
2. On first login, generate a random database key and store it with `expo-secure-store` [[Sources#^src-186|186]].
3. Open the database and run `PRAGMA key = '…'` first. Then run `PRAGMA cipher_version`: if it returns no row, SQLCipher is missing and `PRAGMA key` was silently ignored, so the app must refuse to store case data [[Sources#^src-185|185]].
4. Listen for connectivity with `NetInfo.addEventListener` (fields `isConnected`, `type`) to trigger a sync [[Sources#^src-187|187]].
5. Register an `expo-background-task` task (`defineTask` at module scope, `minimumInterval` ≥ 15 min) as an extra trigger [[Research Report#^src-82|82]].

## 6. Requests and responses we rely on

The server endpoints are ours. The protocol shape we copy from WatermelonDB [[Research Report#^src-63|63]]:

- **Pull:** request `{ lastPulledAt, schemaVersion, migration }`; response `{ changes, timestamp }`, where `changes` = `{ <table>: { created: [], updated: [], deleted: [ids] } }`. `lastPulledAt` null or 0 = first sync, return everything the user may see. The returned `timestamp` is the next `lastPulledAt`.
- **Push:** the server applies created, updated and deleted records in **one transaction**. If a pushed record was changed on the server after `lastPulledAt`, the server must reject the whole push and the client pulls again first. This is not last-write-wins.

**Proposal:** each outbox entry carries a client-generated idempotency key, and the server keeps the keys it has applied, so a retried push applies nothing twice (same pattern as payment webhooks in [[Integration - Payments]]).

Local transactions: `withTransactionAsync()` shares the connection (foreign keys enforced); `withExclusiveTransactionAsync()` uses a new connection where `PRAGMA foreign_keys` does not apply [[Sources#^src-185|185]]. Use `withTransactionAsync()` for "write record + write outbox entry".

## 7. Failure modes and fallback

| Failure | Handling |
|---|---|
| Push retried after a timeout | Idempotency key: server ignores entries already applied (Proposal) |
| Server changed a record the agent also edited offline | Server rejects the push; app pulls, then pushes again [[Research Report#^src-63\|63]]. Which side wins per field is a design decision (open question) |
| App killed; background task stopped | Sync on next app open and on reconnect [[Research Report#^src-82\|82]][[Sources#^src-187\|187]] |
| Build without SQLCipher | `PRAGMA cipher_version` check blocks storing case data [[Sources#^src-185\|185]] |
| Phone lost | Open question (`OQ-17`) |
| Own sync too slow to build | PowerSync: default adapter (`@op-engineering/op-sqlite`) does not run in Expo Go; `@powersync/adapter-sql-js` does [[Sources#^src-188\|188]] |

## 8. Licence and permission

_The event's terms require permission for third-party APIs and datasets ([[Rules]], T&C 06)._

- Expo SDK libraries: open source (licence not re-checked in this pass).
- PowerSync Service: Apache-2.0 [[Sources#^src-189|189]]. Whether the "Open Edition" is free is not stated on the pages read; the 2026-11 research used the pricing page [[Research Report#^src-65|65]].
- No third-party service is called, so no organiser permission is needed for the primary option.

## 9. Open questions

- [x] (decided 2026-12-05, wave 3) `OQ-17` remote revoke: **Proposal:** the server keeps a device record; revoking it rejects the device's token, and on its next contact the app deletes the database and the SecureStore key. A phone that never reconnects keeps encrypted data it cannot unlock without the app login. Owner to decide, then record in [[R16 Security and Privacy|R16]].
- [x] (decided 2026-12-05, wave 3) `OQ-17` key unlock: should reading the key need the phone's biometrics (`requireAuthentication`)? On Android that applies to every read, and the key is invalidated when biometrics change [[Sources#^src-186|186]]. **Proposal (wave 3):** no, [[R07 Offline Capability|R7]]-BR4.
- [x] (decided 2026-12-05, wave 3) Conflict policy per entity (case fields vs append-only visit/note/payment events). **Proposal (wave 3):** [[R07 Offline Capability|R7]]-BR6.
- [x] (decided 2026-12-05, wave 3) How much data each agent holds offline (today's queue only, or a rolling window) and how voice-note audio is queued. **Proposal (wave 3):** [[R07 Offline Capability|R7]]-BR3, R07-BR8.
- [ ] Is PowerSync Open Edition free to self-host? Check its pricing page again.

## Sources

- [[Research Report#5. Data and APIs|Research Report §5]]
- [[03 Data and APIs]]
- [[Research Report#^src-62|62]]–[[Research Report#^src-65|65]] · [[Research Report#^src-82|82]] · [[Sources#^src-185|185]]–[[Sources#^src-189|189]]
