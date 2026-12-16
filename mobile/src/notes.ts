import * as FileSystem from "expo-file-system";
import { sha256 } from "@noble/hashes/sha256";
import { bytesToHex } from "@noble/hashes/utils";
import { AuthError, getApiUrl } from "./auth";
import { NOTES_DIR, openDb } from "./db";
import type { TokenSource } from "./sync";

// Voice notes (M07): keep the file until the server confirms its SHA-256 (R07-BR8, R20-BR3, R20-BR5).

export const MAX_RECORD_MS = 120_000;  // R20-BR3: 2 minutes
export const MAX_AUDIO_BYTES = 2 * 1024 * 1024;  // R20-BR3: under 2 MB
export const CORRECTION_DAYS = 7;  // R20-BR7
export const TRANSCRIBE_ATTEMPTS = 3;  // R20-BR6: the server's notes_service.TRANSCRIBE_ATTEMPTS

/** Move a finished recording into app storage and hash it. */
export async function keepRecording(tmpUri: string, noteId: string) {
  await FileSystem.makeDirectoryAsync(NOTES_DIR, { intermediates: true }).catch(() => undefined);
  const uri = `${NOTES_DIR}${noteId}.m4a`;
  await FileSystem.moveAsync({ from: tmpUri, to: uri });
  const base64 = await FileSystem.readAsStringAsync(uri, { encoding: FileSystem.EncodingType.Base64 });
  const bytes = Uint8Array.from(atob(base64), (ch) => ch.charCodeAt(0));
  return { uri, bytes: bytes.length, sha256: bytesToHex(sha256(bytes)) };
}

export async function queueAudio(noteId: string, uri: string, hash: string) {
  const db = await openDb();
  await db.runAsync("INSERT OR REPLACE INTO audio_queue (note_id, uri, sha256) VALUES (?, ?, ?)", noteId, uri, hash);
}

export async function unqueueAudio(noteId: string, uri: string) {
  const db = await openDb();
  await db.runAsync("DELETE FROM audio_queue WHERE note_id = ?", noteId);
  await dropRecording(uri);
}

/** Discard a recording the agent did not save. */
export async function dropRecording(uri: string | null) {
  if (uri) await FileSystem.deleteAsync(uri, { idempotent: true });
}

async function put(noteId: string, uri: string, hash: string, token: string) {
  return FileSystem.uploadAsync(`${getApiUrl()}/api/notes/${noteId}/audio`, uri, {
    httpMethod: "PUT",
    uploadType: FileSystem.FileSystemUploadType.BINARY_CONTENT,
    headers: { Authorization: `Bearer ${token}`, "Content-Type": "audio/aac", "X-Content-SHA256": hash },
  });
}

/**
 * O31, after the JSON queue is empty (R07-BR8): upload each applied voice note's audio, and delete the file
 * only when the server answers with the same SHA-256 (R20-BR5, Sync T10). A 404 means its JSON row is not
 * applied yet: it waits for the next round.
 */
export async function uploadPendingAudio(tokens: TokenSource) {
  const db = await openDb();
  const unsent = await db.getFirstAsync("SELECT 1 FROM outbox WHERE status IN ('PENDING', 'SENDING') LIMIT 1");
  if (unsent) return;
  const queued = await db.getAllAsync<{ note_id: string; uri: string; sha256: string; status: string | null }>(
    "SELECT q.note_id, q.uri, q.sha256, o.status FROM audio_queue q LEFT JOIN outbox o ON o.client_uuid = q.note_id",
  );
  for (const q of queued) {
    const drop = async () => {
      await dropRecording(q.uri);
      await db.runAsync("DELETE FROM audio_queue WHERE note_id = ?", q.note_id);
    };
    // A refused note can never take its audio. A note kept after reassignment can (R04-BR13): try it.
    if (q.status === "REJECTED_INVALID") {
      await drop();
      continue;
    }
    let res: FileSystem.FileSystemUploadResult;
    try {
      res = await put(q.note_id, q.uri, q.sha256, tokens.current());
      if (res.status === 401) res = await put(q.note_id, q.uri, q.sha256, await tokens.refresh());
    } catch {
      throw new AuthError("NETWORK");  // keep the file; sync retries with backoff
    }
    if (res.status === 404) {
      if (q.status?.startsWith("REJECTED")) await drop();
      continue;
    }
    if (res.status !== 200) throw new AuthError(`AUDIO_UPLOAD_${res.status}`);
    const confirmed = (JSON.parse(res.body) as { audio_sha256?: string }).audio_sha256;
    if (confirmed !== q.sha256) throw new AuthError("AUDIO_HASH_MISMATCH");  // keep the file
    await FileSystem.deleteAsync(q.uri, { idempotent: true });
    await db.runAsync("DELETE FROM audio_queue WHERE note_id = ?", q.note_id);
  }
}
