// Visit check-in location capture, accuracy bands, preview flags, and 15-min cooldown (R06-BR1 to R06-BR8, CR-20).

export const FRESH_FIX_TIMEOUT_MS = 20_000;
export const LAST_KNOWN_MAX_AGE_MS = 10 * 60_000;
export const CLOCK_MISMATCH_MS = 5 * 60_000;
export const CHECKIN_COOLDOWN_MS = 15 * 60_000;

export type AccuracyBand = "GOOD" | "WEAK" | "POOR" | "NONE";
export type FixSource = "FRESH" | "LAST_KNOWN" | "NONE";
export type VisitFlag = "FAR" | "MOCK_LOCATION" | "CLOCK_MISMATCH" | "NO_FIX";

export type RawLocationFix = {
  coords: {
    latitude: number;
    longitude: number;
    accuracy: number | null;
  };
  timestamp: number;
  mocked?: boolean;
};

export type LocationProvider = {
  requestForegroundPermissionsAsync: () => Promise<{ status: string }>;
  getCurrentPositionAsync: () => Promise<RawLocationFix>;
  getLastKnownPositionAsync: (maxAgeMs: number) => Promise<RawLocationFix | null>;
  getUptimeMs: () => Promise<number>;
  nowMs?: () => number;
  freshTimeoutMs?: number;
};

export type CapturedFix = {
  fixSource: FixSource;
  lat: number | null;
  lng: number | null;
  accuracyM: number | null;
  accuracyBand: AccuracyBand;
  mocked: boolean;
  gpsTimeIso: string | null;
  deviceTimeIso: string;
  uptimeMs: number;
};

export function accuracyBandOf(fixSource: FixSource, accuracyM: number | null): AccuracyBand {
  if (fixSource === "NONE" || accuracyM === null || !Number.isFinite(accuracyM)) return "NONE";
  if (accuracyM <= 50) return "GOOD";
  if (accuracyM <= 200) return "WEAK";
  return "POOR";
}

export function haversineDistanceMeters(lat1: number, lng1: number, lat2: number, lng2: number): number {
  const rad = Math.PI / 180;
  const dLat = (lat2 - lat1) * rad;
  const dLng = (lng2 - lng1) * rad;
  const a =
    Math.sin(dLat / 2) ** 2 +
    Math.cos(lat1 * rad) * Math.cos(lat2 * rad) * Math.sin(dLng / 2) ** 2;
  return Math.round(6_371_008.8 * 2 * Math.atan2(Math.sqrt(a), Math.sqrt(1 - a)));
}

export function previewVisitFlags(input: {
  fixSource: FixSource;
  accuracyM: number | null;
  gpsTimeIso: string | null;
  deviceTimeIso: string;
  mocked: boolean;
  distanceM: number | null;
  farVisitKm: number;
}): VisitFlag[] {
  const flags: VisitFlag[] = [];
  if (input.fixSource === "NONE") {
    flags.push("NO_FIX");
  } else {
    const acc = input.accuracyM ?? 0;
    if (input.distanceM !== null && input.distanceM - acc > input.farVisitKm * 1000) {
      flags.push("FAR");
    }
    const gpsMs = input.gpsTimeIso ? Date.parse(input.gpsTimeIso) : NaN;
    const devMs = Date.parse(input.deviceTimeIso);
    if (Number.isFinite(gpsMs) && Number.isFinite(devMs) && Math.abs(gpsMs - devMs) > CLOCK_MISMATCH_MS) {
      flags.push("CLOCK_MISMATCH");
    }
  }
  if (input.mocked) flags.push("MOCK_LOCATION");
  return flags;
}

export function recentCheckInWithinCooldown(
  visits: {
    is_mine?: boolean;
    gps_time?: string | null;
    device_time?: string | null;
    received_at?: string | null;
    created_at?: string | null;
  }[],
  nowMs: number,
): string | null {
  let latestMs = -Infinity;
  let latestIso: string | null = null;
  for (const v of visits) {
    if (v.is_mine === false) continue;
    const iso = v.gps_time ?? v.device_time ?? v.received_at ?? v.created_at;
    if (!iso) continue;
    const ms = Date.parse(iso);
    if (!Number.isFinite(ms)) continue;
    const diff = nowMs - ms;
    if (diff >= 0 && diff < CHECKIN_COOLDOWN_MS && ms > latestMs) {
      latestMs = ms;
      latestIso = iso;
    }
  }
  return latestIso;
}

async function withTimeout<T>(promise: Promise<T>, timeoutMs: number): Promise<T> {
  let timer: ReturnType<typeof setTimeout> | null = null;
  try {
    return await Promise.race([
      promise,
      new Promise<never>((_resolve, reject) => {
        timer = setTimeout(() => reject(new Error("GPS_TIMEOUT")), timeoutMs);
      }),
    ]);
  } finally {
    if (timer !== null) clearTimeout(timer);
  }
}

/**
 * R06-BR1/BR3: Request foreground location only; wait up to 20 s for high-accuracy fix,
 * fall back to last-known <= 10 min old, else save NONE without ever blocking check-in.
 */
export async function captureVisitFix(provider: LocationProvider): Promise<CapturedFix> {
  const now = provider.nowMs ?? (() => Date.now());
  const timeoutMs = provider.freshTimeoutMs ?? FRESH_FIX_TIMEOUT_MS;
  let fixSource: FixSource = "NONE";
  let raw: RawLocationFix | null = null;

  try {
    const perm = await provider.requestForegroundPermissionsAsync();
    if (perm.status === "granted") {
      try {
        raw = await withTimeout(provider.getCurrentPositionAsync(), timeoutMs);
        fixSource = "FRESH";
      } catch {
        const last = await provider.getLastKnownPositionAsync(LAST_KNOWN_MAX_AGE_MS).catch(() => null);
        if (last && (!Number.isFinite(last.timestamp) || now() - last.timestamp <= LAST_KNOWN_MAX_AGE_MS)) {
          raw = last;
          fixSource = "LAST_KNOWN";
        }
      }
    }
  } catch {
    fixSource = "NONE";
    raw = null;
  }

  let uptimeMs = 0;
  try {
    const rawUptime = await provider.getUptimeMs();
    uptimeMs = Number.isFinite(rawUptime) ? Math.max(0, Math.round(rawUptime)) : 0;
  } catch {
    uptimeMs = 0;
  }

  const deviceTimeIso = new Date(now()).toISOString();
  if (fixSource === "NONE" || !raw) {
    return {
      fixSource: "NONE",
      lat: null,
      lng: null,
      accuracyM: null,
      accuracyBand: "NONE",
      mocked: false,
      gpsTimeIso: null,
      deviceTimeIso,
      uptimeMs,
    };
  }

  const acc = raw.coords.accuracy !== null && Number.isFinite(raw.coords.accuracy) ? Math.max(0, raw.coords.accuracy) : 0;
  const gpsMs = Number.isFinite(raw.timestamp) ? raw.timestamp : now();
  return {
    fixSource,
    lat: raw.coords.latitude,
    lng: raw.coords.longitude,
    accuracyM: acc,
    accuracyBand: accuracyBandOf(fixSource, acc),
    mocked: Boolean(raw.mocked),
    gpsTimeIso: new Date(gpsMs).toISOString(),
    deviceTimeIso,
    uptimeMs,
  };
}

export const GRACE_ENDS_ISO = "2028-01-01";
const IST_OFFSET_MS = 330 * 60_000;

/** Format UTC epoch milliseconds as IST HH:MM independently of device local timezone (R06-AC6, CR-01). */
export function istHhmm(ms: number): string {
  const ist = new Date(ms + IST_OFFSET_MS);
  const hh = String(ist.getUTCHours()).padStart(2, "0");
  const mm = String(ist.getUTCMinutes()).padStart(2, "0");
  return `${hh}:${mm}`;
}

/** Format UTC epoch milliseconds as IST YYYY-MM-DD independently of device local timezone (CR-04). */
export function istDayIso(ms: number): string {
  const ist = new Date(ms + IST_OFFSET_MS);
  const y = ist.getUTCFullYear();
  const m = String(ist.getUTCMonth() + 1).padStart(2, "0");
  const d = String(ist.getUTCDate()).padStart(2, "0");
  return `${y}-${m}-${d}`;
}

/** Count consecutive recent missed MFI group meetings up to 2 (R15-BR6, CR-14). */
export function countConsecutiveMissedMeetings(
  meetings: { meeting_date: string; attended: boolean; created_at?: string | null }[],
): number {
  const sorted = [...meetings].sort((a, b) => {
    if (a.meeting_date !== b.meeting_date) return a.meeting_date < b.meeting_date ? 1 : -1;
    const ca = a.created_at ?? "";
    const cb = b.created_at ?? "";
    return ca === cb ? 0 : ca < cb ? 1 : -1;
  });
  let streak = 0;
  for (const m of sorted) {
    if (m.attended) break;
    streak += 1;
    if (streak >= 2) break;
  }
  return streak;
}

export type VisitBlockCode =
  | "READ_ONLY"
  | "TERMINAL"
  | "CONDUCT_DISPUTE"
  | "AWAITING_POST"
  | "BEFORE_VISITABLE"
  | "OUTSIDE_WINDOW"
  | "MFI_MEETING_GATE";

export type VisitGateResult = {
  allowed: boolean;
  blocks: VisitBlockCode[];
  ruleIds: string[];
};

/** Evaluate every phone-side visit check-in guard before queueing (R04-AC5, R06-AC6, R15-AC7, CR-01/03/14). */
export function evaluateVisitGates(params: {
  checkAtMs: number;
  contactWindow: { start: string; end: string };
  visitableFromIso: string | null;
  awaitingPostDate: boolean;
  conductDisputeOpen: boolean;
  isMfiPortfolio: boolean;
  missedMfiStreak: number;
  isTerminal: boolean;
  readOnly: boolean;
}): VisitGateResult {
  const blocks: VisitBlockCode[] = [];
  const rules: string[] = [];
  const push = (code: VisitBlockCode, ...ruleCodes: string[]) => {
    blocks.push(code);
    for (const r of ruleCodes) {
      if (!rules.includes(r)) rules.push(r);
    }
  };

  if (params.readOnly) push("READ_ONLY", "R04-BR13");
  if (params.isTerminal) push("TERMINAL", "R21-BR2");
  if (params.conductDisputeOpen) push("CONDUCT_DISPUTE", "R11-BR7");
  if (params.awaitingPostDate) {
    push("AWAITING_POST", "CR-03");
  } else if (params.visitableFromIso) {
    const vfMs = Date.parse(params.visitableFromIso);
    if (Number.isFinite(vfMs) && params.checkAtMs < vfMs) {
      push("BEFORE_VISITABLE", "CR-03", "R04-BR9");
    }
  }
  const hhmm = istHhmm(params.checkAtMs);
  if (!(hhmm >= params.contactWindow.start && hhmm < params.contactWindow.end)) {
    push("OUTSIDE_WINDOW", "CR-01");
  }
  if (params.isMfiPortfolio && params.missedMfiStreak < 2) {
    push("MFI_MEETING_GATE", "R15-BR6", "CR-14");
  }
  return { allowed: blocks.length === 0, blocks, ruleIds: rules };
}

/** Days left in CR-04 IIBF certificate grace when <= 30 days, or null (R15-BR7). */
export function graceDaysRemainingWithin30d(
  profile: {
    iibf_cert_no?: string | null;
    iibf_valid_until?: string | null;
    engaged_before_effective_date?: boolean;
  } | null,
  effectiveNowMs: number,
): number | null {
  if (!profile || !profile.engaged_before_effective_date) return null;
  const todayIso = istDayIso(effectiveNowMs);
  if (profile.iibf_cert_no && profile.iibf_valid_until && profile.iibf_valid_until >= todayIso) {
    return null;
  }
  const todayMs = Date.parse(`${todayIso}T00:00:00Z`);
  const graceMs = Date.parse(`${GRACE_ENDS_ISO}T00:00:00Z`);
  const days = Math.round((graceMs - todayMs) / 86_400_000);
  return days > 0 && days <= 30 ? days : null;
}

export type PhoneWarningItem = { ruleId: string; kind: "CR18" | "CR04" | "GPS_WEAK_OR_POOR" | "GPS_FAR" | "GPS_CLOCK" | "GPS_NO_FIX" };

/** Non-blocking warnings shown on the phone (R15-BR7, CR-18, CR-04, R06). */
export function collectPhoneWarnings(params: {
  borrowerState: string;
  graceDaysLeft: number | null;
  flags?: VisitFlag[];
  accuracyBand?: AccuracyBand;
}): PhoneWarningItem[] {
  const out: PhoneWarningItem[] = [];
  if ((params.borrowerState ?? "").trim().toLowerCase() === "tamil nadu") {
    out.push({ ruleId: "CR-18", kind: "CR18" });
  }
  if (params.graceDaysLeft !== null) {
    out.push({ ruleId: "CR-04", kind: "CR04" });
  }
  const flags = params.flags ?? [];
  if (flags.includes("NO_FIX")) out.push({ ruleId: "R06-BR3", kind: "GPS_NO_FIX" });
  if (flags.includes("FAR")) out.push({ ruleId: "R06-BR5", kind: "GPS_FAR" });
  if (flags.includes("CLOCK_MISMATCH")) out.push({ ruleId: "R06-BR6", kind: "GPS_CLOCK" });
  if (!flags.includes("NO_FIX") && (params.accuracyBand === "WEAK" || params.accuracyBand === "POOR")) {
    out.push({ ruleId: "R06-BR4", kind: "GPS_WEAK_OR_POOR" });
  }
  return out;
}
