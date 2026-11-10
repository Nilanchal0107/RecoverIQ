---
type: concept
tags: [mobile, architecture, sync]
created: 2026-11-09
updated: 2026-11-09
source: https://developer.android.com/topic/architecture/data-layer/offline-first
status: seed
---

# Offline-First Sync

> The app treats the phone's own database as the truth. Every action is saved locally first, queued, and sent to the server when signal returns.

## The problem
A field agent in a basement shop or a village with weak signal taps "Visit logged" and the app spins, fails, or loses the entry. Low-star reviews of real collections apps complain about exactly this: daily sync failures and status that never updates.

## The root cause
Most apps assume the network is always there. They write straight to the server, so when the network drops, the write is lost.

## The idea
```
user action ─▶ write to local DB (Room / SQLite) ─▶ add to OUTBOX (id, change, idempotency key)
                                                         │  WorkManager retries when online
                                                         ▼
                                     server /sync/push (applies once per key, in one transaction)
                                     server /sync/pull (changes since my last sync time)
```
- **Client-generated IDs** (UUIDs) let the phone create records offline without clashing with records made elsewhere.
- **Idempotency key per change:** if a push is retried, the server still applies it only once. See [[Idempotency and Webhooks]].
- **Conflicts:**
  - Append-only records (visit check-ins, notes, call logs) never conflict.
  - Shared fields (case status) follow a rule: the server wins for "paid", and last-write-wins plus an audit entry for the rest.
- Google's Android guidance recommends this local-database-as-truth pattern.
- **Avoid Realm / Atlas Device Sync:** it reached end of life on 30 Sep 2025.

Analogy: writing letters while camping. You write them in your notebook, and they're posted the moment you reach a post office. No letter is lost and none is posted twice.

## Where it shows up
- [[Loan Collections in India]]: field agent app (RecoverIQ R5, R7)

## Related
[[Event-Driven Architecture]] · [[Idempotency and Webhooks]]

## Where I learned this
[[03 Data and APIs|Data and API research notes]]
