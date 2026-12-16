import { buildQuery, call } from './client'

export type EscalationCause =
  | 'PTP_BROKEN_REPEAT'
  | 'TASK_OVERDUE'
  | 'LATE_VIOLATION'
  | 'FLAGGED_VISIT'
  | 'DEPOSIT_OVERDUE'
  | 'DEPOSIT_REJECTED'
  | 'CURE_HELD'

export type DisputeType = 'PAID_CLAIM' | 'AMOUNT_WRONG' | 'NOT_MY_LOAN' | 'AGENT_CONDUCT' | 'OTHER'
export type DisputeOutcome = 'RESOLVED_FOR_BORROWER' | 'RESOLVED_FOR_LENDER'

type FollowUpCase = {
  case_id: string
  case_version: number
  case_status: string
  borrower_name: string | null
  loan_account_last4: string
  overdue_amount: number
  dpd: number
}

export type EscalationItem = FollowUpCase & {
  id: string
  cause: EscalationCause
  level: 'L2' | 'L1'
  owner: { id: string; name: string }
  next_action: string
  state: 'OPEN' | 'ACTIONED' | 'CLOSED'
  due_at: string
  created_at: string
  overdue: boolean
}

export type DisputeItem = FollowUpCase & {
  id: string
  type: DisputeType
  note: string | null
  raised_by: { id: string; name: string }
  owner: { id: string; name: string }
  level: 'L2' | 'L1'
  state: 'OPEN' | DisputeOutcome
  due_at: string
  created_at: string
  resolution_note: string | null
  resolved_at: string | null
  overdue: boolean
}

export const CAUSE_LABEL: Record<EscalationCause, string> = {
  PTP_BROKEN_REPEAT: '2nd broken promise in 60 days',
  TASK_OVERDUE: 'Follow-up not done',
  LATE_VIOLATION: 'Rule broken, found on sync',
  FLAGGED_VISIT: 'Flagged visit',
  DEPOSIT_OVERDUE: 'Cash deposit overdue',
  DEPOSIT_REJECTED: 'Cash deposit rejected',
  CURE_HELD: 'Cure held',
}

export const DISPUTE_LABEL: Record<DisputeType, string> = {
  PAID_CLAIM: 'Says it is already paid',
  AMOUNT_WRONG: 'Amount is wrong',
  NOT_MY_LOAN: 'Not their loan',
  AGENT_CONDUCT: 'Agent conduct',
  OTHER: 'Other',
}

type Page<T> = { items: T[]; next_cursor: string | null }
type PageFilters = { state?: string; owner?: 'me'; limit?: string; cursor?: string }

const post = (body: object): RequestInit => ({ method: 'POST', body: JSON.stringify(body) })

export const listEscalations = (filters: PageFilters & { cause?: EscalationCause } = {}) =>
  call<Page<EscalationItem>>(`/escalations${buildQuery(filters)}`, {}, 'Could not load the escalations.')

export const listDisputes = (filters: PageFilters & { type?: DisputeType } = {}) =>
  call<Page<DisputeItem>>(`/disputes${buildQuery(filters)}`, {}, 'Could not load the disputes.')

export const actOnEscalation = (id: string, nextAction: string) =>
  call<EscalationItem>(`/escalations/${id}/actions`, post({ next_action: nextAction }), 'Could not save the next action.')

export const closeEscalation = (id: string, note?: string) =>
  call<EscalationItem>(`/escalations/${id}/close`, post({ note: note || null }), 'Could not close the escalation.')

export const resolveDispute = (id: string, body: { outcome: DisputeOutcome; resolution_note: string }) =>
  call<DisputeItem>(`/disputes/${id}/resolve`, post(body), 'Could not resolve the dispute.')

export const recordPromise = (
  caseId: string,
  body: { version: number; amount: number; due_date: string; borrower_words?: string },
) => call<{ id: string }>(`/cases/${caseId}/promises`, post(body), 'Could not record the promise.')

export const cancelPromise = (promiseId: string, body: { version: number; reason: string }) =>
  call<{ id: string }>(`/promises/${promiseId}/cancel`, post(body), 'Could not cancel the promise.')

export const raiseDispute = (caseId: string, body: { version: number; type: DisputeType; note?: string }) =>
  call<DisputeItem>(`/cases/${caseId}/disputes`, post(body), 'Could not raise the dispute.')
