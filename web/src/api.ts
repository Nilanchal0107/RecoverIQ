// The API base comes from VITE_API_BASE_URL (Integration Specs §3); the token lives in sessionStorage, so closing the tab signs out.
const BASE = (import.meta.env.VITE_API_BASE_URL ?? 'http://localhost:8000') as string
const KEY = 'recoveriq.token'

export const getToken = () => sessionStorage.getItem(KEY)
export const signOut = () => sessionStorage.removeItem(KEY)

export class ApiError extends Error {
  constructor(public status: number, public code: string, message: string) { super(message) }
}

async function call<T>(path: string, init: RequestInit = {}): Promise<T> {
  const token = getToken()
  const res = await fetch(`${BASE}/api${path}`, {
    ...init,
    headers: { 'Content-Type': 'application/json', ...(token && { Authorization: `Bearer ${token}` }) },
  })
  const body = await res.json().catch(() => ({}))
  if (res.status === 401 && path !== '/auth/login') signOut() // expired token: the route guard sends the user to sign-in
  if (!res.ok) throw new ApiError(res.status, body.code ?? 'ERROR', body.message ?? 'Something went wrong.')
  return body as T
}

export async function signIn(email: string, password: string) {
  const r = await call<{ access_token: string }>('/auth/login', { method: 'POST', body: JSON.stringify({ email, password }) })
  sessionStorage.setItem(KEY, r.access_token)
}

export type Me = { user: { name: string }; role: string; scope: { kind: string; name?: string }; lender: { name: string; is_synthetic: boolean } }
export type OrgTree = { regions: { id: string; name: string; branches: { id: string; name: string }[] }[] }

export const getMe = () => call<Me>('/me')
export const getOrgUnits = () => call<OrgTree>('/org-units')
