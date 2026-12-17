import { readAgentProfile } from "./cases";
import { openDb } from "./db";
import type {
  AgentProgressEvents,
  AgentProgressPayload,
  CachedProgress,
  ProgressPeriod,
} from "./progressModel";
import { apiCall, type TokenSource } from "./sync";

// M13 My Progress cache & API client (`O23`, `O79`; `R13-BR4`, `R13-BR5`, `User Flows` §5).
const metaKey = (period: ProgressPeriod) => `m13_progress_${period}`;

export async function readCachedProgress(period: ProgressPeriod): Promise<CachedProgress | null> {
  const db = await openDb();
  const row = await db.getFirstAsync<{ v: string }>("SELECT v FROM meta WHERE k = ?", metaKey(period));
  if (!row) return null;
  try {
    return JSON.parse(row.v) as CachedProgress;
  } catch {
    return null;
  }
}

export async function writeCachedProgress(period: ProgressPeriod, payload: CachedProgress): Promise<void> {
  const db = await openDb();
  await db.runAsync("INSERT OR REPLACE INTO meta (k, v) VALUES (?, ?)", metaKey(period), JSON.stringify(payload));
}

export async function refreshProgress(
  tokens: TokenSource,
  agentId: string,
  period: ProgressPeriod,
): Promise<CachedProgress> {
  const progress = await apiCall<AgentProgressPayload>(tokens, "GET", `/leaderboard?period=${period}`);
  const targetId = progress.me?.agent_id || agentId;
  const events = await apiCall<AgentProgressEvents>(
    tokens,
    "GET",
    `/leaderboard/agents/${targetId}/events?period=${period}`,
  ).catch(() => null);
  const cached: CachedProgress = {
    progress,
    events,
    cachedAt: new Date().toISOString(),
  };
  await writeCachedProgress(period, cached);
  return cached;
}

/** Best-effort background refresh of M13 cached snapshot after pull sync (`R13-BR4`). */
export async function syncProgressQuietly(tokens: TokenSource): Promise<void> {
  const prof = await readAgentProfile();
  if (!prof?.id) return;
  await refreshProgress(tokens, prof.id, "CURRENT");
}
