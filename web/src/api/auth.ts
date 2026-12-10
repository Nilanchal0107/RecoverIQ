import { call, getToken, clearSession, keepSession } from './client'
import type { Me, OrgTree, User } from './types'

export async function signIn(email: string, password: string) {
  const tokens = await call<{ access_token: string; refresh_token: string }>('/auth/login', {
    method: 'POST',
    body: JSON.stringify({ email, password }),
  })
  keepSession(tokens)
}

// O46: the server ends the session and writes an audit event (R15-BR1). Then the tab forgets the tokens.
export async function signOut() {
  if (getToken()) await call('/auth/logout', { method: 'POST' }).catch(() => undefined)
  clearSession()
}

export const getMe = () => call<Me>('/me')
export const getOrgUnits = () => call<OrgTree>('/org-units')

export const createFirstExec = (name: string, email: string) =>
  call<User>('/setup/first-exec', {
    method: 'POST',
    body: JSON.stringify({ name, email }),
  })
