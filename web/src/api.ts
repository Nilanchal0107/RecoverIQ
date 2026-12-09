// The API base comes from VITE_API_BASE_URL (Integration Specs §3). The tokens live in sessionStorage,
// so closing the tab signs out. The access token lasts 15 minutes; the client refreshes it with the
// refresh token, which lasts 12 hours from sign-in (R17-BR6, O45).
const rawBase = (import.meta.env.VITE_API_BASE_URL as string | undefined)?.trim()
const BASE = (rawBase || 'http://localhost:8000').replace(/\/+$/, '')
const KEY = 'recoveriq.session'

type Session = { access: string; refresh: string }
const session = (): Session | null => JSON.parse(sessionStorage.getItem(KEY) ?? 'null')
const keep = (r: { access_token: string; refresh_token: string }) =>
  sessionStorage.setItem(KEY, JSON.stringify({ access: r.access_token, refresh: r.refresh_token }))

export const getToken = () => session()?.access ?? null
export const clearSession = () => sessionStorage.removeItem(KEY)

export type FieldError = { field: string; code: string; message: string }
export class ApiError extends Error {
  constructor(public status: number, public code: string, message: string, public errors: FieldError[] = []) { super(message) }
}

let refreshing: Promise<boolean> | null = null
async function refresh(): Promise<boolean> {
  const s = session()
  if (!s) return false
  // Two calls that fail at the same moment share one refresh, because each refresh token works one time only.
  refreshing ??= fetch(`${BASE}/api/auth/refresh`, {
    method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ refresh_token: s.refresh }),
  }).then(async (res) => {
    if (!res.ok) return false
    keep(await res.json())
    return true
  }).catch(() => false).finally(() => { refreshing = null })
  return refreshing
}

async function send(path: string, init: RequestInit, retry = true): Promise<Response> {
  const token = getToken()
  const isForm = typeof FormData !== 'undefined' && init.body instanceof FormData
  const res = await fetch(`${BASE}/api${path}`, {
    ...init,
    headers: { ...(!isForm && { 'Content-Type': 'application/json' }), ...(token && { Authorization: `Bearer ${token}` }) },
  })
  if (res.status === 401 && token && retry) {
    if (await refresh()) return send(path, init, false)
    clearSession() // the session ended: the route guard sends the user to sign-in
  }
  return res
}

async function call<T>(path: string, init: RequestInit = {}): Promise<T> {
  const res = await send(path, init)
  const body = res.status === 204 ? {} : await res.json().catch(() => ({}))
  if (!res.ok) throw new ApiError(res.status, body.code ?? 'ERROR', body.message ?? 'Something went wrong.', body.errors)
  return body as T
}

export async function signIn(email: string, password: string) {
  keep(await call<{ access_token: string; refresh_token: string }>('/auth/login', { method: 'POST', body: JSON.stringify({ email, password }) }))
}

// O46: the server ends the session and writes an audit event (R15-BR1). Then the tab forgets the tokens.
export async function signOut() {
  if (getToken()) await call('/auth/logout', { method: 'POST' }).catch(() => undefined)
  clearSession()
}

export type Role = 'AGENT' | 'L2' | 'L1' | 'EXEC' | 'SETUP'
export type Me = {
  user: { id: string; name: string }
  role: Role
  rank: number | null
  permissions: string[]
  user_roles: { manage: Role[]; edit: Role[] }
  scope: { kind: string; name?: string }
  lender: { id: string; name: string; demo_mode: boolean; simulated_now: string | null; is_synthetic: boolean } | null
}
export type OrgTree = { regions: { id: string; name: string; branches: { id: string; name: string }[] }[] }
export type User = {
  id: string; role: Role; org_unit_id: string | null; org_unit_name: string | null; name: string
  email: string | null; phone: string | null; state: 'ACTIVE' | 'DEACTIVATED'; created_by: string | null
  last_sign_in_at: string | null; initial_password?: string
}
export type AuditEvent = {
  seq: number; real_time: string; simulated_time: string | null; actor_id: string; actor_name: string | null
  actor_role: string; action: string; entity: string; entity_id: string; result: 'OK' | 'BLOCKED' | 'FLAGGED' | 'REJECTED'
  rule_ids: string[] | null; reason: string | null; payload: Record<string, unknown>; hash: string
}
export type Verify = { ok: boolean; checked: number; first_broken_seq: number | null }

const query = (q: Record<string, string | undefined>) => {
  const p = new URLSearchParams(Object.entries(q).filter(([, v]) => v) as [string, string][]).toString()
  return p ? `?${p}` : ''
}

export const getMe = () => call<Me>('/me')
export const getOrgUnits = () => call<OrgTree>('/org-units')
export const listUsers = () => call<User[]>('/users')
export const createUser = (u: Partial<User>) => call<User>('/users', { method: 'POST', body: JSON.stringify(u) })
export const changeUser = (id: string, u: Partial<User>) => call<User>(`/users/${id}`, { method: 'PATCH', body: JSON.stringify(u) })
export const createFirstExec = (name: string, email: string) =>
  call<User>('/setup/first-exec', { method: 'POST', body: JSON.stringify({ name, email }) })
export const listAuditEvents = (q: Record<string, string | undefined>) =>
  call<{ items: AuditEvent[]; next_cursor: string | null }>(`/audit-events${query(q)}`)
export const verifyChain = () => call<Verify>('/audit-events/verify', { method: 'POST', body: '{}' })

// The CSV export is itself an audit event (R15-BR1), so the server records each download.
export async function downloadAuditCsv(q: Record<string, string | undefined>) {
  const res = await send(`/audit-events${query({ ...q, format: 'csv' })}`, {})
  if (!res.ok) throw new ApiError(res.status, 'ERROR', 'The export failed.')
  const link = document.createElement('a')
  link.href = URL.createObjectURL(await res.blob())
  link.download = 'audit-events.csv'
  link.click()
  URL.revokeObjectURL(link.href)
}

export type ImportResult = {
  id: string
  state: string
  created_count: number
  updated_count: number
  unchanged_count: number
  closed_count: number
  rejected: { row: number; error: string }[]
}

export async function uploadImport(file: File, asOfDate: string) {
  const form = new FormData()
  form.append('file', file)
  if (asOfDate) form.append('as_of_date', asOfDate)
  form.append('is_synthetic', 'true')

  const res = await send('/imports', { method: 'POST', body: form })
  const body = await res.json().catch(() => ({}))
  if (!res.ok) throw new ApiError(res.status, body.code ?? 'ERROR', body.message ?? 'Import failed.', body.errors)
  return body as ImportResult
}

export const getImport = (id: string) => call<ImportResult>(`/imports/${id}`)

export const setSimulatedTime = (simulated_now: string | null) =>
  call<{ simulated_now: string | null; offset: number | null }>('/demo/simulated-time', {
    method: 'PUT',
    body: JSON.stringify({ simulated_now }),
  })
