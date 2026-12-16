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
