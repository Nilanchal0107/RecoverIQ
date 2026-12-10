import { ApiError, buildQuery, call, send } from './client'
import type { AuditEvent, Verify } from './types'

export const listAuditEvents = (filters: Record<string, string | undefined>) =>
  call<{ items: AuditEvent[]; next_cursor: string | null }>(`/audit-events${buildQuery(filters)}`)

export const verifyChain = () =>
  call<Verify>('/audit-events/verify', { method: 'POST', body: '{}' })

// The CSV export is itself an audit event (R15-BR1), so the server records each download.
export async function downloadAuditCsv(filters: Record<string, string | undefined>) {
  const res = await send(`/audit-events${buildQuery({ ...filters, format: 'csv' })}`, {})
  if (!res.ok) throw new ApiError(res.status, 'ERROR', 'The export failed.')
  const link = document.createElement('a')
  link.href = URL.createObjectURL(await res.blob())
  link.download = 'audit-events.csv'
  link.click()
  URL.revokeObjectURL(link.href)
}
