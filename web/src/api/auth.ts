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

// O108: W01's demo panel. Empty when the demo lender is not in demo mode.
export type DemoAccount = { role: 'L2' | 'L1' | 'EXEC'; email: string; password: string }
export const getDemoAccounts = () =>
  call<{ accounts: DemoAccount[]; judge_agent_phone: string | null }>('/demo/accounts', {}, 'Could not load the demo accounts.')
