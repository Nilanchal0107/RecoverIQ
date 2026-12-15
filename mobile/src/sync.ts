import { useCallback, useEffect, useRef, useState } from "react";
import { AppState } from "react-native";
import NetInfo from "@react-native-community/netinfo";
import * as Crypto from "expo-crypto";
import { AuthError, request } from "./auth";
import { openDb, wipeDb } from "./db";

// Offline sync: outbox push, then cursor pull (Offline Sync Spec §2, §3; R07-BR5 to R07-BR9, R21-BR8).

export const SCHEMA_VERSION = 1;  // the server's sync_service.SCHEMA_VERSION
const BATCH = 50;  // R07-BR5
export const BACKOFF_MS = [5_000, 30_000, 120_000, 300_000];  // 5 s, 30 s, 2 min, then every 5 min (R07-BR5)
const PULL_EVERY_MS = 60_000;  // R21-BR8

export type ActionType =
  | "VISIT_CHECKIN" | "OUTCOME" | "PROMISE" | "DISPUTE" | "CASH" | "NOTE_TEXT" | "NOTE_VOICE" | "MFI_MEETING" | "CALL_REMINDER";
const LOCAL_TABLE: Record<ActionType, string> = {
  VISIT_CHECKIN: "visits", OUTCOME: "contact_outcomes", PROMISE: "promises", DISPUTE: "disputes", CASH: "payments",
  NOTE_TEXT: "notes", NOTE_VOICE: "notes", MFI_MEETING: "mfi_meetings", CALL_REMINDER: "agent_tasks",
};
const SENT = ["APPLIED", "DUPLICATE", "FLAGGED_VIOLATION"];  // DUPLICATE: already applied, so a success
const UNSENT = ["PENDING", "SENDING"];

type OutboxRow = {
  seq: number; client_uuid: string; action_type: ActionType; case_id: string; payload: string;
  device_time: string; gps_time: string | null; uptime_ms: number | null;
};
type PushResult = { client_uuid: string; result: string; reason?: string };
type Changes = Record<string, { updated: { id: string; case_id?: string }[]; deleted: string[] }>;
export type TokenSource = { current: () => string; refresh: () => Promise<string> };
export type SyncCounts = { pending: number; sent: number; failed: number };
export type FailedRow = { client_uuid: string; action_type: string; case_id: string; reason: string | null };

const listeners = new Set<() => void>();

/** Backoff after `failures` failed attempts in a row (1 = the first failure). */
export function backoffMs(failures: number): number {
  return BACKOFF_MS[Math.min(Math.max(failures, 1), BACKOFF_MS.length) - 1];
}

/** Record an action offline: its local record and its outbox row in one transaction (R07-BR5). */
export async function enqueue(action: ActionType, caseId: string, payload: object, gpsTime: string | null = null) {
  const db = await openDb();
  const id = Crypto.randomUUID();
  const now = new Date().toISOString();
  await db.withTransactionAsync(async () => {
    await db.runAsync(
      "INSERT INTO records (tbl, id, case_id, data) VALUES (?, ?, ?, ?)",
      LOCAL_TABLE[action], id, caseId, JSON.stringify({ id, case_id: caseId, ...payload, created_at: now }),
    );
    // shortcut: uptime_ms stays null until a native uptime (SystemClock.elapsedRealtime) lands with the clock check (TK-17).
    await db.runAsync(
      "INSERT INTO outbox (client_uuid, action_type, case_id, payload, device_time, gps_time) VALUES (?, ?, ?, ?, ?, ?)",
      id, action, caseId, JSON.stringify(payload), now, gpsTime,
    );
  });
  listeners.forEach((l) => l());  // a new row while online pushes at once (Offline Sync Spec §3)
  return id;
}

async function call<T>(tokens: TokenSource, method: "GET" | "POST", path: string, body?: object): Promise<T> {
  try {
    try {
      return await request<T>(method, path, body, tokens.current());
    } catch (e) {
      if (!(e instanceof AuthError) || e.code !== "UNAUTHENTICATED") throw e;
      return await request<T>(method, path, body, await tokens.refresh());  // the 15-minute token ran out
    }
  } catch (e) {
    if (e instanceof AuthError && e.code === "DEVICE_REVOKED") await wipeDb();  // R07-BR4, Sync T11
    throw e;
  }
}

async function pushAll(tokens: TokenSource) {
  const db = await openDb();
  for (;;) {
    const rows = await db.getAllAsync<OutboxRow>(
      `SELECT * FROM outbox WHERE status = 'PENDING' ORDER BY seq LIMIT ${BATCH}`,
    );
    if (rows.length === 0) return;
    const marks = rows.map(() => "?").join(",");
    await db.runAsync(`UPDATE outbox SET status = 'SENDING' WHERE seq IN (${marks})`, ...rows.map((r) => r.seq));
    let results: PushResult[];
    try {
      results = (await call<{ results: PushResult[] }>(tokens, "POST", "/sync/push", {
        rows: rows.map((r) => ({
          client_uuid: r.client_uuid, action_type: r.action_type, case_id: r.case_id, device_time: r.device_time,
          gps_time: r.gps_time, uptime_ms: r.uptime_ms, payload: JSON.parse(r.payload),
        })),
      })).results;
    } catch (e) {
      // Network error or 5xx: the same rows go again with backoff; none is dropped (R07-BR5).
      await db.runAsync(`UPDATE outbox SET status = 'PENDING' WHERE seq IN (${marks})`, ...rows.map((r) => r.seq));
      throw e;
    }
    await db.withTransactionAsync(async () => {
      for (const r of results) {
        await db.runAsync("UPDATE outbox SET status = ?, reason = ? WHERE client_uuid = ?", r.result, r.reason ?? null, r.client_uuid);
      }
    });
  }
}

async function pull(tokens: TokenSource, full: boolean) {
  const db = await openDb();
  const cursor = full ? null : (await db.getFirstAsync<{ v: string }>("SELECT v FROM meta WHERE k = 'cursor'"))?.v;
  const query = `schema_version=${SCHEMA_VERSION}${cursor ? `&last_pulled_at=${encodeURIComponent(cursor)}` : ""}`;
  const res = await call<{ changes: Changes; timestamp: string }>(tokens, "GET", `/sync/pull?${query}`);
  await db.withTransactionAsync(async () => {
    // A full resync replaces the cache, except the records of rows not yet sent.
    if (full) await db.runAsync(`DELETE FROM records WHERE id NOT IN (SELECT client_uuid FROM outbox WHERE status IN ('PENDING', 'SENDING'))`);
    for (const [tbl, change] of Object.entries(res.changes)) {
      // The server owns these fields: a pull overwrites the phone's copy (R07-BR6).
      for (const rec of change.updated) {
        await db.runAsync(
          "INSERT INTO records (tbl, id, case_id, data) VALUES (?, ?, ?, ?)"
          + " ON CONFLICT (tbl, id) DO UPDATE SET case_id = excluded.case_id, data = excluded.data, read_only = 0",
          tbl, rec.id, tbl === "cases" ? rec.id : rec.case_id ?? null, JSON.stringify(rec),
        );
      }
      for (const id of change.deleted) {
        if (tbl === "cases") await db.runAsync("UPDATE records SET read_only = 1 WHERE case_id = ?", id);
        else await db.runAsync("DELETE FROM records WHERE tbl = ? AND id = ?", tbl, id);
      }
    }
    // A case out of scope goes once all its rows are resolved; until then it stays read-only (R07-BR3).
    await db.runAsync(
      "DELETE FROM records WHERE read_only = 1 AND case_id NOT IN"
      + " (SELECT case_id FROM outbox WHERE status IN ('PENDING', 'SENDING'))",
    );
    await db.runAsync("INSERT OR REPLACE INTO meta (k, v) VALUES ('cursor', ?)", res.timestamp);
    await db.runAsync("INSERT OR REPLACE INTO meta (k, v) VALUES ('last_synced_at', ?)", new Date().toISOString());
  });
}

/** Push always runs before pull, so the pull already holds the phone's own work (Offline Sync Spec §3). */
export async function syncOnce(tokens: TokenSource) {
  await pushAll(tokens);
  try {
    await pull(tokens, false);
  } catch (e) {
    if (!(e instanceof AuthError) || e.code !== "CURSOR_EXPIRED") throw e;
    await pushAll(tokens);  // R07-BR7, Sync T9: push the outbox, then resync in full
    await pull(tokens, true);
  }
}

export async function readCounts(): Promise<SyncCounts> {
  const db = await openDb();
  const rows = await db.getAllAsync<{ status: string; n: number }>("SELECT status, count(*) AS n FROM outbox GROUP BY status");
  const sum = (of: (s: string) => boolean) => rows.filter((r) => of(r.status)).reduce((t, r) => t + r.n, 0);
  return { pending: sum((s) => UNSENT.includes(s)), sent: sum((s) => SENT.includes(s)), failed: sum((s) => s.startsWith("REJECTED")) };
}

export async function readFailed(): Promise<FailedRow[]> {
  const db = await openDb();
  return db.getAllAsync<FailedRow>("SELECT client_uuid, action_type, case_id, reason FROM outbox WHERE status LIKE 'REJECTED%' ORDER BY seq");
}

export type CachedCase = { id: string; status: string; borrower: string | null; unsent: number; readOnly: boolean };

/** Cached cases with their unsent-row count, for the badge (R07-BR9). */
export async function readCases(): Promise<CachedCase[]> {
  const db = await openDb();
  const rows = await db.getAllAsync<{ id: string; data: string; read_only: number; name: string | null; unsent: number }>(
    `SELECT c.id, c.data, c.read_only, json_extract(b.data, '$.name') AS name,
            (SELECT count(*) FROM outbox o WHERE o.case_id = c.id AND o.status IN ('PENDING', 'SENDING')) AS unsent
     FROM records c LEFT JOIN records b ON b.tbl = 'borrowers' AND b.id = json_extract(c.data, '$.borrower_id')
     WHERE c.tbl = 'cases' ORDER BY c.id`,
  );
  return rows.map((r) => ({
    id: r.id, status: JSON.parse(r.data).status, borrower: r.name, unsent: r.unsent, readOnly: r.read_only === 1,
  }));
}

export async function readLastSynced(): Promise<string | null> {
  const db = await openDb();
  return (await db.getFirstAsync<{ v: string }>("SELECT v FROM meta WHERE k = 'last_synced_at'"))?.v ?? null;
}

export type SyncState = { online: boolean; running: boolean; error: string | null; tick: number };

/**
 * Runs sync on every trigger in R21-BR8 while `enabled`: app to the foreground, network back, a new row,
 * every 60 s, and `syncNow` (the "Sync now" button and pull-to-refresh). Failures retry with backoff.
 * Background sync (expo-background-task, best effort) is not wired.
 */
export function useSync(tokens: TokenSource, enabled: boolean, onRevoked: () => void) {
  const [state, setState] = useState<SyncState>({ online: false, running: false, error: null, tick: 0 });
  const running = useRef(false);
  const failures = useRef(0);
  const online = useRef(false);
  const retry = useRef<ReturnType<typeof setTimeout> | null>(null);
  const tokensRef = useRef(tokens);
  tokensRef.current = tokens;

  const syncNow = useCallback(async () => {
    if (running.current || !enabled) return;
    running.current = true;
    setState((s) => ({ ...s, running: true }));
    if (retry.current) clearTimeout(retry.current);
    let error: string | null = null;
    try {
      await syncOnce(tokensRef.current);
      failures.current = 0;
    } catch (e) {
      error = e instanceof AuthError ? e.code : e instanceof Error ? e.message : "SYNC_FAILED";
      if (error === "DEVICE_REVOKED") onRevoked();
      else if (online.current) {
        failures.current += 1;
        retry.current = setTimeout(() => void syncNow(), backoffMs(failures.current));
      }
    } finally {
      running.current = false;
      setState((s) => ({ ...s, running: false, error, tick: s.tick + 1 }));
    }
  }, [enabled, onRevoked]);

  useEffect(() => {
    if (!enabled) return;
    const net = NetInfo.addEventListener((n) => {
      const now = Boolean(n.isConnected);
      const back = now && !online.current;
      online.current = now;
      setState((s) => ({ ...s, online: now }));
      if (back) {
        failures.current = 0;
        void syncNow();
      }
    });
    const app = AppState.addEventListener("change", (s) => { if (s === "active") void syncNow(); });
    // During a backoff the retry timer owns the next attempt, so the 60 s tick does not shorten it.
    const timer = setInterval(() => { if (online.current && failures.current === 0) void syncNow(); }, PULL_EVERY_MS);
    const onRow = () => { if (online.current) void syncNow(); };
    listeners.add(onRow);
    void syncNow();  // the app opened
    return () => {
      net();
      app.remove();
      clearInterval(timer);
      listeners.delete(onRow);
      if (retry.current) clearTimeout(retry.current);
    };
  }, [enabled, syncNow]);

  return { state, syncNow };
}
