import * as Crypto from "expo-crypto";
import * as FileSystem from "expo-file-system";
import * as SecureStore from "expo-secure-store";
import * as SQLite from "expo-sqlite";

// The local database: the cache of pulled records and the outbox (Offline Sync Spec §1, §2; R07-BR4, R07-BR5).
const DB_NAME = "recoveriq.db";
export const DB_KEY_KEY = "recoveriq.db-key";
// Voice notes waiting for upload, in app storage (not the cache, which Android may clear).
export const NOTES_DIR = `${FileSystem.documentDirectory}notes/`;

const SCHEMA = `
CREATE TABLE IF NOT EXISTS outbox (
  seq INTEGER PRIMARY KEY AUTOINCREMENT,  -- capture order
  client_uuid TEXT NOT NULL UNIQUE,       -- also the idempotency key
  action_type TEXT NOT NULL,
  case_id TEXT NOT NULL,
  payload TEXT NOT NULL,
  device_time TEXT NOT NULL,
  gps_time TEXT,
  uptime_ms INTEGER,
  status TEXT NOT NULL DEFAULT 'PENDING',
  reason TEXT
);
CREATE TABLE IF NOT EXISTS records (
  tbl TEXT NOT NULL,
  id TEXT NOT NULL,
  case_id TEXT,
  data TEXT NOT NULL,
  read_only INTEGER NOT NULL DEFAULT 0,  -- left the agent's scope with rows still unsent (R04-BR13)
  PRIMARY KEY (tbl, id)
);
CREATE INDEX IF NOT EXISTS records_case ON records (case_id);
CREATE TABLE IF NOT EXISTS meta (k TEXT PRIMARY KEY, v TEXT NOT NULL);
-- Voice-note audio not yet confirmed by the server; a pull never touches it (R07-BR8, R20-BR5).
CREATE TABLE IF NOT EXISTS audio_queue (
  note_id TEXT PRIMARY KEY,
  uri TEXT NOT NULL,
  sha256 TEXT NOT NULL
);
`;

let dbPromise: Promise<SQLite.SQLiteDatabase> | null = null;

/** The open, encrypted database. Throws SQLCIPHER_MISSING rather than store case data in the clear. */
export function openDb(): Promise<SQLite.SQLiteDatabase> {
  dbPromise ??= open().catch((e) => {
    dbPromise = null;
    throw e;
  });
  return dbPromise;
}

async function open() {
  // The random key is made on the first open, which follows registration; SecureStore keeps it under the
  // Android Keystore, not bound to biometrics, so unsent work survives a biometric change (R07-BR4).
  let key = await SecureStore.getItemAsync(DB_KEY_KEY);
  if (!key) {
    const bytes = await Crypto.getRandomBytesAsync(32);
    key = Array.from(bytes, (b) => b.toString(16).padStart(2, "0")).join("");
    await SecureStore.setItemAsync(DB_KEY_KEY, key);
  }
  const db = await SQLite.openDatabaseAsync(DB_NAME);
  await db.execAsync(`PRAGMA key = "x'${key}'"`);
  const cipher = await db.getFirstAsync<{ cipher_version?: string }>("PRAGMA cipher_version");
  if (!cipher?.cipher_version) {
    await db.closeAsync();
    throw new Error("SQLCIPHER_MISSING");
  }
  await db.execAsync(SCHEMA);
  // The app was killed mid-push: resend those rows; the idempotency key makes that safe (Sync T5).
  await db.runAsync("UPDATE outbox SET status = 'PENDING' WHERE status = 'SENDING'");
  return db;
}

/** Revoked, signed out or re-registered: delete the database and its key. Unsent rows go with it (R07-BR4). */
export async function wipeDb() {
  const db = dbPromise ? await dbPromise.catch(() => null) : null;
  dbPromise = null;
  await db?.closeAsync();
  await SQLite.deleteDatabaseAsync(DB_NAME).catch(() => undefined);  // none yet is fine
  await SecureStore.deleteItemAsync(DB_KEY_KEY);
  await FileSystem.deleteAsync(NOTES_DIR, { idempotent: true });  // unsent voice notes go with the database
}
