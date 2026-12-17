// The API base comes from VITE_API_BASE_URL (Integration Specs §3). The tokens live in sessionStorage,
// so closing the tab signs out. The access token lasts 15 minutes; the client refreshes it with the
// refresh token, which lasts 12 hours from sign-in (R17-BR6, O45).
const rawBase = (import.meta.env.VITE_API_BASE_URL as string | undefined)?.trim()
const BASE = (rawBase || 'http://localhost:8000').replace(/\/+$/, '')
const KEY = 'recoveriq.session'

type Session = { access: string; refresh: string }

const session = (): Session | null => JSON.parse(sessionStorage.getItem(KEY) ?? 'null')

export const keepSession = (tokens: { access_token: string; refresh_token: string }) =>
  sessionStorage.setItem(KEY, JSON.stringify({ access: tokens.access_token, refresh: tokens.refresh_token }))

export const getToken = () => session()?.access ?? null
export const clearSession = () => sessionStorage.removeItem(KEY)

export type FieldError = { field: string; code: string; message: string }

export class ApiError extends Error {
  constructor(
    public status: number,
    public code: string,
    message: string,
    public errors: FieldError[] = [],
    public ruleIds: string[] = [],
  ) {
    super(message)
  }
}

let refreshing: Promise<boolean> | null = null

async function refresh(): Promise<boolean> {
  const current = session()
  if (!current) return false
  // Two calls that fail at the same moment share one refresh, because each refresh token works one time only.
  refreshing ??= fetch(`${BASE}/api/auth/refresh`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ refresh_token: current.refresh }),
  })
    .then(async (res) => {
      if (!res.ok) return false
      keepSession(await res.json())
      return true
    })
    .catch(() => false)
    .finally(() => {
      refreshing = null
    })
  return refreshing
}

export async function send(path: string, init: RequestInit, retry = true): Promise<Response> {
  const token = getToken()
  const isForm = typeof FormData !== 'undefined' && init.body instanceof FormData
  const res = await fetch(`${BASE}/api${path}`, {
    ...init,
    headers: {
      ...(!isForm && { 'Content-Type': 'application/json' }),
      ...(init.headers as Record<string, string> | undefined),
      ...(token && { Authorization: `Bearer ${token}` }),
    },
  })
  if (res.status === 401 && token && retry) {
    if (await refresh()) return send(path, init, false)
    clearSession() // the session ended: the route guard sends the user to sign-in
  }
  return res
}

export async function call<T>(
  path: string,
  init: RequestInit = {},
  fallbackMessage = 'Something went wrong.',
): Promise<T> {
  const res = await send(path, init)
  const body = res.status === 204 ? {} : await res.json().catch(() => ({}))
  if (!res.ok) {
    throw new ApiError(res.status, body.code ?? 'ERROR', body.message ?? fallbackMessage, body.errors, body.rule_ids)
  }
  return body as T
}

export function buildQuery(params: Record<string, string | undefined>): string {
  const entries = Object.entries(params).filter(([, value]) => value) as [string, string][]
  const qs = new URLSearchParams(entries).toString()
  return qs ? `?${qs}` : ''
}

/** Save a file of the API on the computer of the user. The server audits each export (R15-BR9). */
export async function download(path: string, filename: string, failure: string): Promise<void> {
  const res = await send(path, {})
  if (!res.ok) {
    const body = await res.json().catch(() => null)
    throw new ApiError(res.status, body?.code ?? 'ERROR', body?.message ?? failure)
  }
  const link = document.createElement('a')
  link.href = URL.createObjectURL(await res.blob())
  link.download = filename
  link.click()
  URL.revokeObjectURL(link.href)
}
