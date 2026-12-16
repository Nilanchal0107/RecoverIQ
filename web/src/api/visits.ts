import { buildQuery, call } from './client'

export type VisitAccuracyBand = 'GOOD' | 'WEAK' | 'POOR' | 'NONE'
export type VisitFixSource = 'FRESH' | 'LAST_KNOWN' | 'NONE'
export type VisitReviewState = 'NOT_FLAGGED' | 'FLAGGED' | 'ACCEPTED' | 'QUERIED'

export type VisitItem = {
  id: string
  case_id: string
  branch_id: string | null
  loan_account_last4: string
  borrower: {
    name: string | null
    pincode: string
    city: string | null
    state: string
    address: string | null
  }
  agent: {
    id: string
    name: string
  }
  lat: number | null
  lng: number | null
  centroid: {
    lat: number
    lng: number
  } | null
  accuracy_m: number | null
  accuracy_band: VisitAccuracyBand
  fix_source: VisitFixSource
  mocked: boolean
  distance_m: number | null
  flags: string[]
  gps_time: string | null
  device_time: string
  received_at: string
  sync_delay_s: number
  sync_result: 'APPLIED' | 'FLAGGED_VIOLATION'
  rule_ids: string[]
  review_state: VisitReviewState
  reviewed_by: string | null
  reviewed_by_name: string | null
  reviewed_at: string | null
  review_note: string | null
  outcome: {
    who_reached: string
    result: string | null
  } | null
}

export type VisitFilters = {
  review_state?: 'FLAGGED' | 'ACCEPTED' | 'QUERIED' | 'NOT_FLAGGED' | 'ALL'
  agent_id?: string
  from?: string
  to?: string
  limit?: number
  cursor?: string
}

export const listVisits = (filters: VisitFilters = {}) => {
  const query: Record<string, string | undefined> = {
    review_state: filters.review_state,
    agent_id: filters.agent_id,
    from: filters.from,
    to: filters.to,
    limit: filters.limit !== undefined ? String(filters.limit) : undefined,
    cursor: filters.cursor,
  }
  return call<{ items: VisitItem[]; next_cursor: string | null }>(
    `/visits${buildQuery(query)}`,
    {},
    'Could not load visits for review.',
  )
}

export const reviewVisit = (visitId: string, body: { result: 'ACCEPTED' | 'QUERIED'; note: string }) =>
  call<VisitItem>(
    `/visits/${visitId}/review`,
    { method: 'POST', body: JSON.stringify(body) },
    'Could not save visit review.',
  )
