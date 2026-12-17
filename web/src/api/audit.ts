import { buildQuery, call, download } from './client'
import type { AuditEvent, Verify } from './types'

export const listAuditEvents = (filters: Record<string, string | undefined>) =>
  call<{ items: AuditEvent[]; next_cursor: string | null }>(`/audit-events${buildQuery(filters)}`)

export const verifyChain = () =>
  call<Verify>('/audit-events/verify', { method: 'POST', body: '{}' })

// The CSV export is itself an audit event (R15-BR1), so the server records each download.
export const downloadAuditCsv = (filters: Record<string, string | undefined>) =>
  download(`/audit-events${buildQuery({ ...filters, format: 'csv' })}`, 'audit-events.csv', 'The export failed.')
