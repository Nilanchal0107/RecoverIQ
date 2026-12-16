import Constants from "expo-constants";

const REQUEST_TIMEOUT_MS = 15_000;
const DEV_HTTP_HOSTS = new Set(["localhost", "127.0.0.1", "10.0.2.2", "[::1]"]);

export class AuthError extends Error {
  constructor(
    readonly code: string,
    readonly detail?: string,
    readonly ruleIds: string[] = [],
  ) {
    super(detail ? `${code}: ${detail}` : code);
  }
}

export type DeviceSession = {
  access_token: string;
  expires_in: number;
  refresh_token: string;
  device_id: string;
  expires_at: string;
  user: { id: string; name: string; role: string; org_unit_id: string | null };
};

export type RefreshedDeviceSession = Pick<DeviceSession, "access_token" | "expires_in" | "refresh_token" | "expires_at">;

export function getApiUrl(): string {
  const extraUrl = Constants.expoConfig?.extra?.apiUrl;
  const rawUrl = typeof extraUrl === "string" && extraUrl.trim()
    ? extraUrl.trim()
    : process.env.EXPO_PUBLIC_API_URL?.trim();
  if (!rawUrl) throw new AuthError("API_NOT_CONFIGURED");

  let url: URL;
  try {
    url = new URL(rawUrl);
  } catch {
    throw new AuthError("API_URL_INVALID");
  }

  const localHttp = __DEV__ && url.protocol === "http:" && DEV_HTTP_HOSTS.has(url.hostname.toLowerCase());
  if (
    (url.protocol !== "https:" && !localHttp) ||
    !url.hostname ||
    url.username ||
    url.password ||
    url.pathname !== "/" ||
    url.search ||
    url.hash
  ) {
    throw new AuthError("API_URL_INVALID");
  }
  return url.origin;
}

function isRecord(value: unknown): value is Record<string, unknown> {
  return typeof value === "object" && value !== null && !Array.isArray(value);
}

export function isDeviceSession(value: unknown): value is DeviceSession {
  if (!isRecord(value) || !isRecord(value.user)) return false;
  return (
    typeof value.access_token === "string" &&
    value.access_token.length > 0 &&
    typeof value.refresh_token === "string" &&
    value.refresh_token.length > 0 &&
    typeof value.device_id === "string" &&
    value.device_id.length > 0 &&
    typeof value.expires_in === "number" &&
    Number.isFinite(value.expires_in) &&
    typeof value.expires_at === "string" &&
    Number.isFinite(Date.parse(value.expires_at)) &&
    typeof value.user.id === "string" &&
    typeof value.user.name === "string" &&
    typeof value.user.role === "string" &&
    (typeof value.user.org_unit_id === "string" || value.user.org_unit_id === null)
  );
}

function isRefreshedDeviceSession(value: unknown): value is RefreshedDeviceSession {
  return (
    isRecord(value) &&
    typeof value.access_token === "string" &&
    value.access_token.length > 0 &&
    typeof value.refresh_token === "string" &&
    value.refresh_token.length > 0 &&
    typeof value.expires_in === "number" &&
    Number.isFinite(value.expires_in) &&
    typeof value.expires_at === "string" &&
    Number.isFinite(Date.parse(value.expires_at))
  );
}

function getErrorCode(value: unknown): string {
  if (isRecord(value) && typeof value.code === "string" && value.code.length > 0) return value.code;
  return "SERVER_ERROR";
}

function post<T>(path: string, body: object, token?: string): Promise<T> {
  return request<T>("POST", path, body, token);
}

/** One API call. Failures throw AuthError with the server's code, or NETWORK when nothing came back. */
export async function request<T>(method: "GET" | "POST", path: string, body?: object, token?: string): Promise<T> {
  const endpoint = `${getApiUrl()}/api${path}`;
  const controller = new AbortController();
  const timeout = setTimeout(() => controller.abort(), REQUEST_TIMEOUT_MS);
  try {
    let response: Response;
    try {
      response = await fetch(endpoint, {
        method,
        headers: {
          ...(body ? { "Content-Type": "application/json" } : {}),
          ...(token ? { Authorization: `Bearer ${token}` } : {}),
        },
        body: body ? JSON.stringify(body) : undefined,
        signal: controller.signal,
      });
    } catch {
      throw new AuthError("NETWORK");
    }
    if (!response.ok) {
      let payload: unknown;
      try {
        payload = await response.json();
      } catch {
        if (controller.signal.aborted) throw new AuthError("NETWORK");
        payload = null;
      }
      const rec = isRecord(payload) ? payload : null;
      const detail = rec && typeof rec.message === "string" ? rec.message : undefined;
      const ruleIds = rec && Array.isArray(rec.rule_ids)
        ? rec.rule_ids.filter((x): x is string => typeof x === "string")
        : [];
      throw new AuthError(getErrorCode(payload), detail, ruleIds);
    }
    if (response.status === 204) return null as T;
    try {
      return (await response.json()) as T;
    } catch {
      throw new AuthError(controller.signal.aborted ? "NETWORK" : "INVALID_RESPONSE");
    }
  } finally {
    clearTimeout(timeout);
  }
}

export const authApi = {
  requestOtp: async (phone: string) => {
    const result = await post<unknown>("/auth/device/otp", { phone });
    if (!isRecord(result) || result.accepted !== true) throw new AuthError("INVALID_RESPONSE");
    return { accepted: true };
  },
  register: async (phone: string, otp: string, device_uid: string) => {
    const result = await post<unknown>("/auth/device/register", { phone, otp, device_uid });
    if (!isDeviceSession(result)) throw new AuthError("INVALID_RESPONSE");
    return result;
  },
  refresh: async (refresh_token: string) => {
    const result = await post<unknown>("/auth/refresh", { refresh_token });
    if (!isRefreshedDeviceSession(result)) throw new AuthError("INVALID_RESPONSE");
    return result;
  },
  logout: (access_token: string) => post<null>("/auth/logout", {}, access_token),
};
