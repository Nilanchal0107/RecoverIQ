import { buildQuery, call } from './client'
import type { EscalationItem } from './types'

export const listEscalations = (
  filters: { state?: 'OPEN' | 'ACTIONED' | 'CLOSED'; case_id?: string; limit?: string; cursor?: string } = {},
) =>
  call<{ items: EscalationItem[]; next_cursor: string | null }>(
    `/escalations${buildQuery(filters)}`,
    {},
    'Could not load escalations.',
  )
